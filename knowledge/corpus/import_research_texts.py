"""Acquire registered fixed public transcriptions into an isolated review area.

This command NEVER registers a book, changes coverage, or enables RAG. HTML bytes
are retained alongside a documented text projection, headings and hashes.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 4_000_000


class ReadingText(HTMLParser):
    """Visible parser-output text, with block boundaries and table separators."""
    BLOCKS = {"p", "div", "h2", "h3", "h4", "h5", "h6", "li", "tr", "blockquote"}
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self, *, require_content_root=False):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.parts = []
        self.headings = []
        self.heading = None
        self.root_seen = False
        self.require_content_root = require_content_root
        self.content_depth = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('id') == 'mw-content-text':
            self.content_depth = len(self.stack)
        classes = set(attrs.get("class", "").split())
        parent_active, parent_skip = self.stack[-1][1:] if self.stack else (False, False)
        root = ("mw-parser-output" in classes and not self.root_seen
                and (not self.require_content_root or self.content_depth is not None))
        if root:
            self.root_seen = True
        active = parent_active or root
        skip = parent_skip or tag in {"script", "style"} or bool(classes & {"mw-editsection", "toc", "noprint", "licenseContainer", "licensetpl"})
        if active and not skip:
            if tag in self.BLOCKS or tag in {"br", "hr"}:
                self.parts.append("\n")
            if tag in {"td", "th"}:
                self.parts.append("\t")
            if re.fullmatch(r"h[2-6]", tag):
                self.heading = (tag, [])
        if tag not in self.VOID:
            self.stack.append((tag, active, skip))

    def handle_endtag(self, tag):
        # HTML void closers cannot accidentally pop the document.
        if tag in self.VOID:
            return
        idx = next((i for i in range(len(self.stack) - 1, -1, -1) if self.stack[i][0] == tag), None)
        if idx is None:
            return
        _, active, skip = self.stack[idx]
        if active and not skip:
            if self.heading and self.heading[0] == tag:
                self.headings.append({"level": int(tag[1]), "title": "".join(self.heading[1]).strip()})
                self.heading = None
            if tag in self.BLOCKS:
                self.parts.append("\n")
        del self.stack[idx:]
        if self.content_depth is not None and len(self.stack) <= self.content_depth:
            self.content_depth = None

    def handle_data(self, data):
        if self.stack and self.stack[-1][1] and not self.stack[-1][2]:
            self.parts.append(data)
            if self.heading:
                self.heading[1].append(data)

    def text(self):
        return re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", "".join(self.parts)).strip() + "\n"


class GlyphReadingText(ReadingText):
    """Do not silently drop image-only characters from the annual tables.

    The alt label is a visible editorial marker, NOT an OCR substitution or a
    collated ancient character. Original image links remain in source.html.
    """
    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag == 'img' and self.stack and self.stack[-1][1] and not self.stack[-1][2]:
            alt = dict(attrs).get('alt', '').strip()
            self.parts.append('〔图字：' + (alt or '原网页无替代文字，须对照图版') + '〕')


def project(raw: bytes, source: dict) -> tuple[str, list[dict]]:
    html = raw.decode("utf-8", errors="strict")
    revision = re.search(r'"wgRevisionId"\s*:\s*(\d+)', html)
    if not revision or revision[1] != source["revision_id"]:
        raise ValueError("页面没有匹配登记的固定修订，停止导入")
    if "creativecommons.org/licenses/by-sa/4.0" not in html:
        raise ValueError("页面授权标记未核对，停止导入")
    annual_table = source['id'] == 'xieji-juan14-wikisource-627109-candidate'
    parser = GlyphReadingText() if annual_table else ReadingText()
    parser.feed(html)
    text = parser.text()
    ziwei = source['id'].startswith('ziwei-quanshu-juan')
    if not parser.root_seen or len(text) < (4000 if annual_table else 6000 if ziwei else 15000):
        raise ValueError("未取得预期规模的正文，不保存错误页为全书")
    headings = parser.headings
    titles = [h["title"] for h in headings]
    if annual_table:
        # This page is one whole electronic volume, not the whole 36-juan work.
        expected = ['甲子', '乙丑', '丙寅', '丁卯', '戊辰', '己巳', '庚午', '辛未', '壬申', '癸酉']
        observed = re.findall(r'太[嵗歲]([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])幹', text)
        if observed != expected or '年表一' not in text or '卷十四' not in text:
            raise ValueError('卷十四甲子至癸酉年表起讫或次序未通过核验')
        headings = [{'level': 2, 'title': hit.strip()} for hit in re.findall(r'(?m)^[\u3000 \t]*(太[嵗歲][甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]幹[^\n]+)', text)]
        if len(headings) != 10:
            raise ValueError('卷十四年表分项不齐，停止投影')
    elif ziwei:
        number = source['id'].split('-juan')[1][0]
        sections = [h for h in headings if h['level'] == 3]
        expected_count = {'1':20, '2':13, '3':20}[number]
        if len(sections) != expected_count:
            raise ValueError(f'紫微卷{number}目录不符：{len(sections)}项，应核{expected_count}项')
        if number == '1' and len([h for h in headings if h['level'] == 4]) != 37:
            raise ValueError('卷一诸星问答37节未齐')
        if number == '2' and not all(any(name in t for t in titles) for name in ('命宫','兄弟','妻妾','子女','财帛','疾厄','迁移','奴仆','官禄','田宅','福德','父母')):
            raise ValueError('卷二十二宫目录未齐')
    elif source["id"].startswith("qiongtong-"):
        expected = {f"三{season}{stem}" for season in "春夏秋冬" for stem in ("甲木", "乙木", "丙火", "丁火", "戊土", "己土", "庚金", "辛金", "壬水", "癸水")}
        if not expected.issubset(titles):
            raise ValueError("十干四季目录不齐，不能标记网页提取完成")
    else:
        sections = [h for h in headings if h["level"] == 3]
        if len(sections) != 63 or not any("贞元" in t or "貞元" in t for t in titles):
            raise ValueError("通神论/六亲论分节目录不符，需人工复核")
    return text, headings


def acquire(source: dict, destination: Path) -> dict:
    if source["kind"] != "electronic_transcription_candidate":
        raise ValueError("只允许登记过的固定电子文本；不自动抓取馆藏或任意网址")
    url = source["source_url"]
    if urlsplit(url).hostname != "zh.wikisource.org" or "oldid=" not in url:
        raise ValueError("未经登记的主机或非固定版本")
    folder = destination / source["id"]
    path = folder / "source.html"
    manifest_path = folder / "manifest.json"
    if path.exists():
        if not manifest_path.exists():
            raise ValueError("残留文件缺少清单；需人工核对，不覆盖")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != manifest["raw_sha256"]:
            raise ValueError("已存原始网页摘要不符，不覆盖")
        existing_text = folder / "reading.txt"
        if existing_text.exists() and sha256(existing_text.read_bytes()).hexdigest() != manifest["text_sha256"]:
            # Projection v1 used platform newlines while hashing logical LF text.
            # Only that identifiable legacy representation may be migrated.
            legacy_newlines = not manifest.get("projection_version") and sha256(
                existing_text.read_text(encoding="utf-8").encode()).hexdigest() == manifest["text_sha256"]
            if not legacy_newlines:
                raise ValueError("待校文本已被修改，不覆盖人工校勘")
    else:
        request = Request(quote(url, safe=":/?=&%"), headers={"User-Agent": "BaguaClassicsCorpus/2.0 (public text research)"})
        # No retries on denied access, proxies, credentials, or alternate endpoints.
        with urlopen(request, timeout=30) as response:
            if urlsplit(response.url).hostname != "zh.wikisource.org":
                raise ValueError("跳转至未登记主机，停止")
            raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("响应超出大小预算")
    text, headings = project(raw, source)
    manifest = {**source, "acquired_at": datetime.now(timezone.utc).isoformat(), "projection_version": 2,
        "raw_sha256": sha256(raw).hexdigest(), "text_sha256": sha256(text.encode()).hexdigest(),
        "characters": len(text), "headings": headings, "page_extraction_complete": True,
        "eligible_for_rag": False, "text_complete": False, "collation_complete": False,
        "projection": "仅抽取 mw-parser-output 文本，去编辑按钮/目录导航/脚本/现代授权模板，添加段落换行与表格列制表符；不改字、不纠错。卷十四图片字以〔图字：原alt〕明确占位，不认作已校文字。原HTML、图片地址和授权声明保留。网页目录检查不等于原刊齐备。"}
    folder.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    (folder / "reading.txt").write_text(text, encoding="utf-8", newline="")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {k: manifest[k] for k in ("id", "characters", "page_extraction_complete", "eligible_for_rag")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args()
    catalog = json.loads((ROOT / "research_sources.json").read_text(encoding="utf-8"))
    for source in catalog["sources"]:
        if source["kind"] == "electronic_transcription_candidate" and (not args.only or source["id"] in args.only):
            print(json.dumps(acquire(source, ROOT / "data" / "research_texts"), ensure_ascii=False))


if __name__ == "__main__":
    main()

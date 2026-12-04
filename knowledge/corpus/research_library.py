"""Read-only, isolated reader for acquired transcriptions awaiting collation.

No database writes or RAG eligibility changes. Chapter offsets and explicit note
markers describe the electronic witness, not an authenticated ancient edition.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlencode

from .import_research_texts import ROOT, project

POLICY = "补证待校文本，不计入正式书库或 AI 引文证据。目录和注解标签取自电子文本，尚未逐页校勘；不得据此声称原刊完整或算法已获验证。"


def section_index(text: str, headings: list[dict]) -> list[dict]:
    """Disjoint electronic sections: concatenating their slices recovers all text."""
    sections, cursor = [], 0
    for index, heading in enumerate(headings):
        match = re.compile(r"^[ \t\u3000]*" + re.escape(heading["title"]) + r"[ \t\u3000]*$", re.MULTILINE).search(text, cursor)
        if not match:
            raise ValueError("目录题名未能按原顺序定位")
        sections.append({"id": f"section-{index + 1}", "title": heading["title"], "level": heading["level"], "start": match.start()})
        cursor = match.end()
    if not sections or sections[0]["start"] > 0:
        sections.insert(0, {"id": "front-matter", "title": "题名与卷首文字", "level": 1, "start": 0})
    for index, section in enumerate(sections):
        section["end"] = sections[index + 1]["start"] if index + 1 < len(sections) else len(text)
        section["characters"] = section["end"] - section["start"]
    return sections


def explicit_layers(text: str) -> list[dict]:
    """Only existing 〈原注：…〉 / 〈任氏曰：…〉 delimiters; never infer authorship."""
    layers, cursor = [], 0
    for match in re.finditer(r"〈(原注|任氏曰)[：:]", text):
        if match.start() < cursor:
            continue
        depth, end = 1, match.end()
        while end < len(text) and depth:
            depth += (text[end] == "〈") - (text[end] == "〉")
            end += 1
        if depth:
            continue  # Broken markers remain unclassified; no invented bracket.
        if match.start() > cursor:
            layers.append({"start": cursor, "end": match.start(), "label": "未分层正文", "kind": "unclassified"})
        layers.append({"start": match.start(), "end": end, "label": "转录标记：" + match[1], "kind": "explicit_marker"})
        cursor = end
    if cursor < len(text):
        layers.append({"start": cursor, "end": len(text), "label": "未分层正文", "kind": "unclassified"})
    return layers


class ResearchTextLibrary:
    def __init__(self, root: Path | None = None, catalog: Path | None = None):
        self.root = Path(root or ROOT / "data" / "research_texts").resolve()
        self.catalog_path = Path(catalog or ROOT / "research_sources.json")

    def registered(self):
        return [s for s in json.loads(self.catalog_path.read_text(encoding="utf-8"))["sources"]
                if s["kind"] == "electronic_transcription_candidate"]

    def _load(self, source_id):
        if not isinstance(source_id, str) or not re.fullmatch(r"[a-z0-9-]{1,100}", source_id):
            raise KeyError("未知补证文本")
        source = next((s for s in self.registered() if s["id"] == source_id), None)
        if source is None:
            raise KeyError("未知补证文本")
        folder = self.root / source_id
        files = [folder / name for name in ("manifest.json", "source.html", "reading.txt")]
        if any(not file.resolve().is_relative_to(self.root) for file in files):
            raise ValueError("文本路径未通过检查")
        manifest = json.loads(files[0].read_text(encoding="utf-8"))
        raw, encoded = files[1].read_bytes(), files[2].read_bytes()
        if (len(raw) > 4_000_000 or len(encoded) > 4_000_000 or manifest.get("id") != source_id
            or manifest.get("revision_id") != source["revision_id"]
            or manifest.get("eligible_for_rag") is not False
            or manifest.get("text_complete") is not False or manifest.get("collation_complete") is not False
            or sha256(raw).hexdigest() != manifest.get("raw_sha256")
            or sha256(encoded).hexdigest() != manifest.get("text_sha256")):
            raise ValueError("固定修订、校验摘要或待校隔离状态不一致")
        text, headings = project(raw, source)
        # Re-project original bytes: changing the TXT and its hash together cannot
        # silently turn an edited witness into the original electronic text.
        if encoded.decode("utf-8") != text or manifest.get("headings") != headings or manifest.get("characters") != len(text):
            raise ValueError("正文或目录与归档网页不一致")
        metadata = {k: source[k] for k in ("id", "title", "work_ids", "source_url", "revision_id", "license", "attribution", "observed")}
        metadata.update(characters=len(text), text_sha256=manifest["text_sha256"], raw_sha256=manifest["raw_sha256"],
            integrity_checked=True, eligible_for_rag=False, text_complete=False, collation_complete=False,
            policy=POLICY, sections=section_index(text, headings),
            reader_href="/knowledge?" + urlencode({"research": source_id}))
        return metadata, text

    def catalog(self):
        items = []
        for source in self.registered():
            try:
                info, _ = self._load(source["id"])
                items.append({k: v for k, v in info.items() if k != "sections"} | {"available": True, "section_count": len(info["sections"])})
            except (OSError, ValueError, KeyError):
                items.append({"id": source["id"], "title": source["title"], "available": False,
                    "eligible_for_rag": False, "note": "未归档或完整性检查未通过；不使用其他版本自动替代。"})
        return {"policy": POLICY, "items": items}

    def metadata(self, source_id):
        return self._load(source_id)[0]

    def page(self, source_id, offset=0, limit=6000):
        info, text = self._load(source_id)
        if type(offset) is not int or not 0 <= offset <= len(text) or type(limit) is not int or not 1 <= limit <= 12000:
            raise ValueError("阅读范围无效")
        end = min(len(text), offset + limit)
        blocks = []
        for layer in explicit_layers(text):
            left, right = max(offset, layer["start"]), min(end, layer["end"])
            if right > left:
                blocks.append({**layer, "start": left, "end": right, "text": text[left:right],
                               "continued_before": left > layer["start"], "continued_after": right < layer["end"]})
        return {"id": source_id, "text_sha256": info["text_sha256"], "offset": offset, "end": end,
                "total_characters": len(text), "text_original": text[offset:end], "blocks": blocks,
                "next_offset": end if end < len(text) else None,
                "previous_offset": max(0, offset - limit) if offset else None,
                "eligible_for_rag": False, "layer_review": "explicit_markers_only_not_collated"}

    def search(self, source_id, keyword, offset=0, limit=30):
        info, text = self._load(source_id)
        if not isinstance(keyword, str) or not 1 <= len(keyword.strip()) <= 80 or type(offset) is not int or not 0 <= offset <= len(text):
            raise ValueError("检索词或位置无效")
        if type(limit) is not int or not 1 <= limit <= 50:
            raise ValueError("检索数量无效")
        keyword = keyword.strip()
        hits, cursor = [], offset
        while len(hits) < limit:
            start = text.find(keyword, cursor)
            if start < 0:
                break
            section = next(s for s in info["sections"] if s["start"] <= start < s["end"])
            end = start + len(keyword)
            hits.append({"start": start, "end": end, "section_id": section["id"], "section_title": section["title"],
                         "before": text[max(0, start - 40):start], "match": text[start:end], "after": text[end:end + 60]})
            cursor = start + 1
        return {"id": source_id, "keyword": keyword, "hits": hits,
                "next_offset": cursor if hits and text.find(keyword, cursor) >= 0 else None,
                "search_mode": "literal_original", "eligible_for_rag": False}

    def download(self, source_id):
        info, text = self._load(source_id)
        return info, text.encode("utf-8")

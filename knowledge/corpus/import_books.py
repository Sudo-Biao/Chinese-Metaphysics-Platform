"""Reproducible, resumable whole-book import from Kanseki Repository.

Only registered public-domain classics, with attributed CC BY-SA transcriptions.
Source bytes, upstream TOC, immutable commit and per-file hashes remain available.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
import time
import urllib.error
import urllib.request

from .book_library import BookLibrary, DEFAULT_DATABASE, ROOT, digest
from .build_catalog import build

LICENSE_EVIDENCE = [
    "https://krx.kanripo.org/edition/CBETA/KR6i0560/",
    "https://www.hcts.uni-heidelberg.de/en/research/heidelberg-research-architecture/digital-humanities-in-east-asian-studies",
]
# Counts include prefaces and appendices, not just numbered juan. Xieji's upstream
# TOC skips juan 14: downloading all files must NOT label this a complete 36-juan text.
SOURCES = [
    dict(repo="KR1a0001", work="zhouyi", title="周易", domains=["yijing"], core=True, count=69, base="TLS 经传校录", start=1),
    dict(repo="KR1a0007", work="zhouyi-zhengyi", title="周易正义", domains=["yijing"], core=True, count=42, base="四库全书·文渊阁《周易注疏》附考证及略例"),
    dict(repo="KR3g0042", work="sanming-tonghui", title="三命通会", domains=["bazi"], count=13, base="四库全书·文渊阁，提要及十二卷"),
    dict(repo="KR3g0048", work="dunjia-yanyi", title="遁甲演义", author="程道生", domains=["qimen"], count=5, base="四库全书·文渊阁，提要及四卷"),
    dict(repo="KR3g0032", work="bufa-xiang-kao", title="卜法详考", author="胡煦", domains=["liuyao"], count=9, base="四库全书·文渊阁，卷首及八卷"),
    dict(repo="KR3g0030", work="jingshi-yizhuan", title="京氏易传", author="京房（题）", domains=["liuyao", "yijing"], count=4, base="四部丛刊，卷首及三卷"),
    dict(repo="KR3g0050", work="xingli-kaoyuan", title="御定星历考原", author="李光地等奉敕编", domains=["date"], count=7, base="四库全书·文渊阁，提要及六卷"),
    dict(repo="KR3g0051", work="xieji-bianfang", title="钦定协纪辨方书", domains=["date"], count=36, base="四库全书·文渊阁，原书三十六卷", gaps=["上游目录缺卷十四；已收其余三十五卷及卷首，不得称全本"]),
    dict(repo="KR3g0019", work="zhaijing", title="宅经", author="旧题黄帝，非作者考定", domains=["fengshui"], count=3, base="四库全书·文渊阁，提要及上下卷"),
    dict(repo="KR3g0024", work="tianyu-jing", title="天玉经", domains=["fengshui"], count=3, base="Kanripo 校录三卷，含外编；底本细节待核", start=1),
    dict(repo="KR5c0045", work="daode-jing", title="道德真经", author="老子（传统归属）", domains=["sanqing", "daily"], count=3, base="正统道藏·涵芬楼版，上下篇；000 为无正文元信息文件", metadata_only=["KR5c0045_000.txt"]),
    dict(repo="KR5c0001", work="qingjing-jing", title="太上老君说常清静妙经", author="佚名，题太上老君说", domains=["sanqing", "daily"], count=1, base="正统道藏·涵芬楼版"),
]


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "BaguaClassicsCorpus/2.0 (public classical-text research)"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                return response.read()
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(attempt + 1)
    raise RuntimeError("unreachable")


def reading_projection(raw: str) -> tuple[str, dict]:
    """Remove only the documented transport markup; never modernize characters."""
    output = []
    pages = []
    offset = 0
    for line in raw.splitlines(keepends=True):
        if line.startswith("#"):
            continue
        for marker in re.findall(r"<pb:([^>]+)>", line):
            pages.append({"locator": marker, "offset": offset})
        line = re.sub(r"<pb:[^>]+>", "", line).replace("¶", "")
        line = re.sub(r"^\*+ ", "", line)
        output.append(line)
        offset += len(line)
    return "".join(output), {
        "projection": "仅移除 Mandoku 的 # 元数据行、<pb:> 页码标记、¶ 和 Org 标题前缀；保留原字、异体字和行序。原始文件另存，可核对。",
        "page_locators": pages,
        "textual_layers": "经传合排本或经注疏合刻本须按原文标记辨层；未自动断言全部层次已校勘。",
        "images": "文本文件不含影印图版；缺图及 OCR 异文仍须对照底本。",
    }


def inventory(config: dict, readme: str) -> list[dict]:
    if config["repo"] == "KR1a0001":
        gua = "乾 坤 屯 蒙 需 訟 師 比 小畜 履 泰 否 同人 大有 謙 豫 隨 蠱 臨 觀 噬嗑 賁 剝 復 无妄 大畜 頤 大過 坎 離 咸 恒 遯 大壯 晉 明夷 家人 睽 蹇 解 損 益 夬 姤 萃 升 困 井 革 鼎 震 艮 漸 歸妹 豐 旅 巽 兌 渙 節 中孚 小過 既濟 未濟".split()
        names = [f"第{i + 1}卦·{name}（卦爻辞与所附传文）" for i, name in enumerate(gua)]
        names += ["系辞上传", "系辞下传", "说卦传", "序卦传", "杂卦传"]
        return [{"key": f"KR1a0001_{i + 1:03}.txt", "title": title} for i, title in enumerate(names)]
    toc: dict[str, list[str]] = {}
    for key, label in re.findall(r"\[\[file:([^:\]]+).*?\]\[([^\]]+)\]\]", readme):
        if re.fullmatch(re.escape(config["repo"]) + r"_\d{3}\.txt", key):
            toc.setdefault(key, []).append(label)
    expected = [f"{config['repo']}_{i:03}.txt" for i in range(config.get("start", 0), config.get("start", 0) + config["count"])]
    if sorted(toc) != expected:
        raise ValueError(f"{config['repo']} 目录与预先核对的清单不一致，停止自动全本登记")
    return [{"key": key, "title": " / ".join(toc[key])} for key in expected if key not in config.get("metadata_only", [])]


def import_book(library: BookLibrary, config: dict) -> dict:
    repo = config["repo"]
    edition = f"{config['work']}-kanripo-{repo.lower()}"
    cache = library.db.path.parent / "books" / repo
    lock = cache / "manifest.json"
    if lock.exists():
        manifest = json.loads(lock.read_text(encoding="utf-8"))
        revision = manifest["source_revision"]
        readme = (cache / "Readme.org").read_text(encoding="utf-8")
        if digest(readme) != manifest["catalog_sha256"]:
            raise ValueError("缓存目录校验失败，禁止以被修改的目录核验全本")
    else:
        revision = json.loads(fetch(f"https://api.github.com/repos/kanripo/{repo}/commits/master"))["sha"]
        readme = fetch(f"https://raw.githubusercontent.com/kanripo/{repo}/{revision}/Readme.org").decode("utf-8")
    units = inventory(config, readme)
    manifest = {
        "edition_id": edition, "repository": f"https://github.com/kanripo/{repo}",
        "source_revision": revision, "expected_units": units,
        "inventory_reviewed": True, "inventory_basis": "已人工查看上游目录并核对预期篇章数；目录快照与固定提交一并归档。",
        "known_gaps": config.get("gaps", []), "domains": config["domains"], "global_core": config.get("core", False),
        "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "license_evidence": LICENSE_EVIDENCE, "rights_verified": True,
        "attribution": "古籍原著属公有领域；电子文本及编排来源 Kanseki Repository / Christian Wittern 与贡献者；依 CC BY-SA 4.0 保留署名与相同方式共享。",
        "retrieved_at": datetime.now(timezone.utc).isoformat(), "collation_status": "not_collated_against_scans",
        "catalog_sha256": digest(readme), "edition_scope": config["base"],
    }
    with library.db.connect() as conn:
        exists = conn.execute("SELECT 1 FROM works WHERE id=?", (config["work"],)).fetchone()
    if not exists:
        library.db.upsert_work({"id": config["work"], "title": config["title"], "author": config.get("author"),
            "domains": config["domains"], "canonicality": "foundational" if config.get("core") else "module_reference"})
    library.db.upsert_edition({"id": edition, "work_id": config["work"], "label": config["base"],
        "source_url": manifest["repository"] + "/tree/" + revision, "source_kind": "kanripo_cc_by_sa",
        "rights": manifest["attribution"], "verification_status": "transcription_requires_scan_collation",
        "bibliographic_note": "固定提交全卷文本；目录齐备不等于校勘完成或图版齐备。"})
    library.register(manifest)
    cache.mkdir(parents=True, exist_ok=True)
    # Data ingestion, not source-code editing: keep byte-for-byte upstream files.
    (cache / "Readme.org").write_text(readme, encoding="utf-8", newline="")
    lock.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    def download(unit):
        path = cache / unit["key"]
        if path.exists():
            raw = path.read_bytes()
            with library.db.connect() as conn:
                stored = conn.execute("SELECT raw_sha256 FROM book_units WHERE edition_id=? AND unit_key=?", (edition, unit["key"])).fetchone()
            if stored and digest(raw.decode("utf-8")) != stored[0]:
                raise ValueError(f"{unit['key']} 缓存原文校验失败，停止覆盖已入库原文")
            return unit, raw
        raw = fetch(f"https://raw.githubusercontent.com/kanripo/{repo}/{revision}/{unit['key']}")
        raw.decode("utf-8", errors="strict")
        path.write_bytes(raw)
        return unit, raw

    with ThreadPoolExecutor(max_workers=3) as pool:
        for unit, raw in pool.map(download, units):
            original = raw.decode("utf-8")
            text, metadata = reading_projection(original)
            if len(search_text := re.sub(r"\s", "", text)) < 20:
                raise ValueError(f"{unit['key']} 内容过短，需人工复核：{search_text}")
            library.put_unit(edition, unit["key"], raw_text=original, text=text, revision=revision,
                source_url=f"https://github.com/kanripo/{repo}/blob/{revision}/{unit['key']}", metadata=metadata)
    book = next(b for b in library.books() if b["edition_id"] == edition)
    return {k: book[k] for k in ("title", "edition_id", "received_count", "expected_count", "characters", "inventory_complete", "known_gaps")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--only", nargs="*", help="Kanripo IDs; omit to ingest all registered books")
    args = parser.parse_args()
    if args.database.exists():
        backup = args.database.with_name("classics.before-whole-books.sqlite3")
        if not backup.exists():
            with sqlite3.connect(args.database) as src, sqlite3.connect(backup) as dst:
                src.backup(dst)
    build(ROOT / "source_catalog.json", args.database)
    library = BookLibrary(args.database)
    failed = []
    for config in SOURCES:
        if args.only and config["repo"] not in args.only:
            continue
        try:
            print(json.dumps(import_book(library, config), ensure_ascii=False), flush=True)
        except Exception as exc:
            failed.append({"repository": config["repo"], "error": str(exc)})
            print(json.dumps(failed[-1], ensure_ascii=False), flush=True)
            if isinstance(exc, urllib.error.HTTPError) and exc.code in (401, 403):
                break  # access restrictions are a stop condition, not a retry target
    integrity_failures = library.validate()
    print(json.dumps({"failed": failed, "integrity_failures": integrity_failures}, ensure_ascii=False), flush=True)
    if failed or integrity_failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

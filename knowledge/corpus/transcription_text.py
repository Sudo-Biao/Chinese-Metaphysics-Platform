"""Readable, searchable text snapshots of whole scan files, isolated from RAG.

Page separators are editorial metadata; recognized characters are never corrected,
normalized, deduplicated or filtered by confidence. A processed page is not a
claim that every printed character or diagram was recognized.
"""
from functools import lru_cache
from pathlib import Path

from .ocr_drafts import ROOT, WARNING, checked_id, read_json, sha256

FLAGS = {"all_pages_processed": True, "text_complete": False,
         "collation_complete": False, "eligible_for_rag": False}


def rendered_page(page, total):
    """The on-disk TXT page format, including an explicit no-detection marker."""
    body = page["text"] if page["block_count"] else "【本页未识别出文字；须对照影印核查，不能认定空白。】"
    return f"\n===== PDF 第 {page['pdf_page']:04d} / {total} 页 =====\n{body}\n"


def volume_notes(source_id, key, source_sha256):
    return [n for n in read_json(ROOT / "transcription_review_notes.json")["notes"]
            if n["source_id"] == source_id and n["file_key"] == key and n["source_sha256"] == source_sha256]


def review_notes(source_id, file, page):
    return [n["reason"] for n in volume_notes(source_id, file["key"], file["sha256"]) if n["pdf_page"] == page]


def reading_addendum(notes):
    """Readable sidecar, not a silent edit of authenticated machine text."""
    lines = ["原页目视补录", "", "以下只补录已对照原图辨读的词句。页码为扫描物理页码；不代替整页校勘，也不改变机器底稿。", ""]
    for n in notes:
        if n.get("witness_reading"):
            lines.extend([f"{n.get('title', n['source_id'])} · {n['file_key']} · PDF 第 {n['pdf_page']} 页",
                          n["witness_reading"], n["reason"], f"底本 SHA-256：{n['source_sha256']}", ""])
    return "\n".join(lines).encode("utf-8")


def ordered_blocks(data):
    blocks = data.get("blocks", [])
    if not isinstance(blocks, list):
        raise ValueError("无效识别框")
    by_id = {}
    for block in blocks:
        if (not isinstance(block, dict) or not isinstance(block.get("id"), int)
                or isinstance(block["id"], bool) or block["id"] in by_id
                or not isinstance(block.get("text"), str)):
            raise ValueError("识别框标识或文本无效，不能静默丢字")
        by_id[block["id"]] = block
    order = data.get("reading_order", [])
    if not isinstance(order, list) or any(not isinstance(i, int) or isinstance(i, bool) for i in order):
        raise ValueError("无效列序")
    # Missing IDs in the proposed order must not remove actual detected text.
    ids = list(dict.fromkeys([i for i in order if i in by_id] + list(by_id)))
    return [by_id[i] for i in ids]


@lru_cache(maxsize=24)
def _snapshot(path, digest):
    return read_json(Path(path), 32 * 1024 * 1024)


class TranscriptionTextLibrary:
    def __init__(self, data=ROOT / "data" / "transcriptions", drafts=None):
        from .ocr_drafts import OCRDraftLibrary
        self.data = Path(data)
        self.drafts = drafts or OCRDraftLibrary()

    def path(self, source_id, file_key, run_id):
        target = (self.data / checked_id(source_id) / checked_id(file_key) / checked_id(run_id)).resolve()
        if not target.is_relative_to(self.data.resolve()):
            raise ValueError("文本路径越界")
        return target

    def _validated(self, source_id, file, run_id):
        folder = self.path(source_id, file["key"], run_id)
        meta = read_json(folder / "manifest.json")
        if (not file.get("local_verified") or meta.get("schema_version") != 1
                or meta.get("source_id") != source_id or meta.get("file_key") != file["key"]
                or meta.get("run_id") != run_id or meta.get("source_sha256") != file.get("sha256")
                or meta.get("page_count") != file["pages"]):
            raise ValueError("文本导出与底本不匹配")
        draft_manifest = self.drafts.run_path(source_id, file["key"], run_id) / "manifest.json"
        if sha256(draft_manifest) != meta.get("ocr_manifest_sha256"):
            raise ValueError("转录凭据已变化，文本导出须重新核验")
        artifacts = meta.get("artifacts")
        if not isinstance(artifacts, dict):
            raise ValueError("无效文本摘要清单")
        for name in ("full-text.txt", "pages.json"):
            target = (folder / name).resolve()
            if not target.is_relative_to(folder) or sha256(target) != artifacts.get(name):
                raise ValueError("文本文件校验失败")
        payload = _snapshot(str(folder / "pages.json"), meta["artifacts"]["pages.json"])
        pages = payload.get("pages", [])
        if (not isinstance(pages, list) or len(pages) != file["pages"]
                or any(not isinstance(p, dict) or p.get("pdf_page") != i or not isinstance(p.get("text"), str)
                       for i, p in enumerate(pages, 1))):
            raise ValueError("导出页序不完整")
        return folder, meta, pages

    def summary(self, source_id, file, run_id):
        try:
            _, meta, _ = self._validated(source_id, file, run_id)
        except (OSError, ValueError, TypeError, KeyError):
            return None
        prefix = f"/api/v1/knowledge/corpus/scans/{source_id}/files/{file['key']}/ocr/{run_id}/text"
        return {"page_count": meta["page_count"], "characters": meta["characters"],
                "empty_detection_pages": meta["empty_detection_pages"],
                "low_score_blocks": meta["low_score_blocks"], "warning": WARNING,
                "status_label": "整册文本已导出·机器初稿待校", **FLAGS,
                "page_api": prefix, "search_api": prefix + "/search", "download_path": prefix + "/download"}

    def page(self, source_id, file, run_id, page):
        if not isinstance(page, int) or isinstance(page, bool) or not 1 <= page <= file["pages"]:
            raise ValueError("页码越界")
        _, _, pages = self._validated(source_id, file, run_id)
        return {**pages[page - 1], "total_pages": file["pages"], "source_sha256": file["sha256"],
                "review_notes": review_notes(source_id, file, page),
                "warning": WARNING, "reading_order_verified": False, **FLAGS}

    def download_path(self, source_id, file, run_id):
        folder, _, _ = self._validated(source_id, file, run_id)
        return folder / "full-text.txt"

    def search(self, source_id, file, run_id, keyword, offset=0, limit=20):
        if (not isinstance(keyword, str) or not keyword.strip() or len(keyword) > 100
                or not isinstance(offset, int) or offset < 0 or not isinstance(limit, int) or not 1 <= limit <= 50):
            raise ValueError("无效检索参数")
        _, _, pages = self._validated(source_id, file, run_id)
        hits = []
        for page in pages:
            text = page["text"]
            start = text.find(keyword)
            if start >= 0:
                left, right = max(0, start - 50), min(len(text), start + len(keyword) + 80)
                hits.append({"pdf_page": page["pdf_page"], "offset": start, "occurrences": text.count(keyword),
                             "snippet": text[left:right]})
        return {"keyword": keyword, "total_pages": len(hits), "offset": offset, "limit": limit,
                "has_more": offset + limit < len(hits), "hits": hits[offset:offset + limit],
                "match_policy": "原字面匹配，不自动简繁替换或改字；OCR 漏识可能导致漏检。", "warning": WARNING, **FLAGS}

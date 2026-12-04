"""Read-only, page-for-page verification of actual text exports and review queues."""
import argparse

from .ocr_drafts import ROOT, checked_id, json_bytes, read_json
from .scan_library import ScanLibrary
from .transcription_text import TranscriptionTextLibrary, ordered_blocks, rendered_page


def audit(sources, run_id, library=None):
    library = library or TranscriptionTextLibrary()
    notes = read_json(ROOT / "transcription_review_notes.json")["notes"]
    rows, failures, queue = [], [], []
    for source in sources:
        for file in source["files"]:
            try:
                folder, meta, pages = library._validated(source["id"], file, run_id)
                whole = (folder / "full-text.txt").read_bytes().decode("utf-8")
                start = whole.find("\n===== PDF 第 ")
                if start < 0 or whole[start:] != "\n".join(rendered_page(p, file["pages"]) for p in pages):
                    raise ValueError("整册 TXT 内文或断页与逐页导出不符")
                characters, blocks_total, low_total = 0, 0, 0
                for page in pages:
                    number = page["pdf_page"]
                    raw = library.drafts.page(source["id"], file, run_id, number)
                    blocks = ordered_blocks(raw)
                    text = "\n".join(b["text"] for b in blocks)
                    count = sum(len(b["text"]) for b in blocks)
                    low = sum(b.get("score", 0) < 0.8 for b in blocks)
                    if (text != page["text"] or count != page["characters"]
                            or low != page["low_score_blocks"] or len(blocks) != page["block_count"]):
                        raise ValueError(f"第 {number} 页与识别框无法逐字回拼")
                    characters += count; blocks_total += len(blocks); low_total += low
                    reasons = []
                    if not blocks:
                        reasons.append("无识别文字；未认定空白")
                    elif count < 80:
                        reasons.append("识别字符少于 80；可能为封面、图表或漏识，需看原图")
                    if blocks and low / len(blocks) >= 0.35:
                        reasons.append("至少 35% 识别框低于 0.8 分；不是人工准确率")
                    reasons.extend(note["reason"] for note in notes if note["source_id"] == source["id"]
                                   and note["file_key"] == file["key"] and note["pdf_page"] == number
                                   and note["source_sha256"] == file["sha256"])
                    if reasons:
                        queue.append({"source_id": source["id"], "file_key": file["key"], "pdf_page": number, "reasons": reasons})
                if (characters != meta["characters"] or low_total != meta["low_score_blocks"]
                        or meta["empty_detection_pages"] != [p["pdf_page"] for p in pages if not p["block_count"]]):
                    raise ValueError("册内统计与逐页文字不一致")
                rows.append({"source_id": source["id"], "file_key": file["key"], "title": source["title"], "label": file["label"],
                             "page_count": len(pages), "characters": characters, "blocks": blocks_total,
                             "low_score_blocks": low_total, "empty_detection_pages": meta["empty_detection_pages"]})
            except (OSError, ValueError, TypeError, KeyError) as error:
                failures.append({"source_id": source["id"], "file_key": file["key"], "error": str(error)})
    return {"schema_version": 1, "run_id": checked_id(run_id), "passed": not failures,
            "file_count": len(rows), "page_count": sum(r["page_count"] for r in rows),
            "characters": sum(r["characters"] for r in rows), "blocks": sum(r["blocks"] for r in rows),
            "all_pages_need_collation": True,
            "review_queue_policy": "优先复核队列，不是全部错误清单；未列入的页同样未校勘。",
            "files": rows, "failures": failures, "priority_review_pages": queue}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default="rapidocr-v6-20261105")
    args = parser.parse_args()
    report = audit(ScanLibrary().catalog(include_ocr=False), args.run_id)
    print(json_bytes(report).decode("utf-8"), end="")
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

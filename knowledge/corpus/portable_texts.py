"""Plain-text reading copies. Not consulted by evidence or inference code."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def catalog():
    index = ROOT / "public_seed" / "texts.json"
    return json.loads(index.read_text("utf-8")) if index.exists() else []


def _checked(item, name, checksum):
    root = (ROOT / "data" / {"ocr": "transcriptions", "research": "research_texts"}[item["kind"]]).resolve()
    filename = {"pages": "pages.json", "text": "full-text.txt" if item["kind"] == "ocr" else "reading.txt"}[name]
    file = (root / item["directory"] / filename).resolve()
    if not file.is_relative_to(root):
        raise ValueError("无效文字路径")
    data = file.read_bytes()
    if hashlib.sha256(data).hexdigest() != item[checksum]:
        raise ValueError("文字校验失败")
    return data


def read(item_id, download=False):
    item = next((i for i in catalog() if i["id"] == item_id), None)
    if item is None:
        raise KeyError(item_id)
    text = _checked(item, "text", "text_sha256")
    if download:
        return text
    if item["kind"] == "ocr":
        from .transcription_text import volume_notes
        snapshot = json.loads(_checked(item, "pages", "pages_sha256"))
        by_page = {}
        for n in volume_notes(snapshot["source_id"], snapshot["file_key"], item.get("source_sha256")):
            by_page.setdefault(n["pdf_page"], []).append(n)
        return [{"page": p["pdf_page"], "text": p["text"],
                 "review_notes": [n["reason"] for n in by_page.get(p["pdf_page"], [])],
                 "witness_readings": [n["witness_reading"] for n in by_page.get(p["pdf_page"], []) if n.get("witness_reading")]}
                for p in snapshot["pages"]]
    body = text.decode("utf-8")
    return [{"page": i // 4000 + 1, "text": body[i:i+4000]} for i in range(0, len(body), 4000)]

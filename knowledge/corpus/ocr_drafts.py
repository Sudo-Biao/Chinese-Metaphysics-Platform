"""Read-only quarantine for scan transcription; never imported by book/RAG indexes."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
WARNING = "机器转录初稿，可能错字、漏列或夹注错序；须对照影印逐页校勘，不作为已核原文或排盘规则证据。"


def checked_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,95}", value):
        raise ValueError("无效转录标识")
    return value


def read_json(path, limit=4 * 1024 * 1024):
    if path.stat().st_size > limit:
        raise ValueError("转录文件超出审查大小")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("无效转录记录")
    return data


def sha256(path):
    from .scan_library import _file_digest
    stat = path.stat()
    return _file_digest(str(path.resolve()), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)


class OCRDraftLibrary:
    def __init__(self, data=ROOT / "data" / "ocr_drafts"):
        self.data = Path(data)

    def run_path(self, source_id, file_key, run_id):
        target = (self.data / checked_id(source_id) / checked_id(file_key) / checked_id(run_id)).resolve()
        if not target.is_relative_to(self.data.resolve()):
            raise ValueError("转录路径超出隔离目录")
        return target

    def _manifest(self, source_id, file, run_id):
        if not file.get("local_verified"):
            raise ValueError("影印原件校验未通过")
        folder = self.run_path(source_id, file["key"], run_id)
        meta = read_json(folder / "manifest.json", 512 * 1024)
        if (meta.get("schema_version") != 1 or meta.get("source_id") != source_id
                or meta.get("file_key") != file["key"] or meta.get("run_id") != run_id
                or meta.get("source_sha256") != file.get("sha256")
                or meta.get("expected_pages") != file["pages"]
                or not isinstance(meta.get("pages"), dict)):
            raise ValueError("转录与归档底本不匹配")
        return folder, meta

    @staticmethod
    def _page_path(folder, page, suffix):
        target = (folder / "pages" / f"{page:04d}.{suffix}").resolve()
        if not target.is_relative_to(folder):
            raise ValueError("转录页路径越界")
        return target

    def _valid_page(self, folder, meta, page):
        record = meta["pages"].get(str(page), {})
        if not isinstance(record, dict):
            return False
        intact = all(self._page_path(folder, page, suffix).is_file()
                   and sha256(self._page_path(folder, page, suffix)) == record.get(field)
                   for suffix, field in (("json", "data_sha256"), ("png", "image_sha256")))
        if not intact:
            return False
        try:
            data = read_json(self._page_path(folder, page, "json"))
            return (data.get("pdf_page") == page and data.get("source_sha256") == meta["source_sha256"]
                    and data.get("pipeline_sha256") == content_hash(meta.get("pipeline", {}))
                    and isinstance(data.get("blocks"), list))
        except (OSError, ValueError, TypeError):
            return False

    def runs(self, source_id, file):
        base = self.run_path(source_id, file["key"], "placeholder").parent
        if not file.get("local_verified") or not base.is_dir():
            return []
        result = []
        for folder in sorted(base.iterdir()):
            if not folder.is_dir():
                continue
            try:
                folder, meta = self._manifest(source_id, file, folder.name)
                pages = [p for p in range(1, file["pages"] + 1) if self._valid_page(folder, meta, p)]
                from .transcription_text import TranscriptionTextLibrary
                text_export = TranscriptionTextLibrary(drafts=self).summary(source_id, file, folder.name)
                result.append({"run_id": folder.name, "processed_pages": len(pages), "available_pages": pages,
                    "text_export": text_export,
                    "suggested_start_page": file.get("reading_start_page") if file.get("reading_start_page") in pages else (pages[0] if pages else None),
                    "expected_pages": file["pages"], "all_pages_processed": len(pages) == file["pages"],
                    "status_label": "机器转录初稿·未校勘", "warning": WARNING,
                    "text_complete": False, "collation_complete": False, "eligible_for_rag": False,
                    "page_api_prefix": f"/api/v1/knowledge/corpus/scans/{source_id}/files/{file['key']}/ocr/{folder.name}/pages/"})
            except (OSError, ValueError, TypeError):
                continue
        return result

    def page(self, source_id, file, run_id, page):
        if not isinstance(page, int) or isinstance(page, bool) or not 1 <= page <= file["pages"]:
            raise ValueError("页码越界")
        folder, meta = self._manifest(source_id, file, run_id)
        if not self._valid_page(folder, meta, page):
            raise ValueError("转录页或对照图未完成或校验失败")
        data = read_json(self._page_path(folder, page, "json"))
        if (data.get("pdf_page") != page or data.get("source_sha256") != file["sha256"]
                or data.get("pipeline_sha256") != content_hash(meta.get("pipeline", {}))
                or not isinstance(data.get("blocks"), list)):
            raise ValueError("转录页与原件不匹配")
        # The public contract cannot be promoted by a flag in an OCR output file.
        return {"pdf_page": page, "total_pages": file["pages"], "blocks": data["blocks"],
                "reading_order": data.get("reading_order", []), "reading_order_verified": False,
                "text_complete": False, "collation_complete": False, "eligible_for_rag": False,
                "warning": WARNING, "source_sha256": file["sha256"],
                "pipeline": meta.get("pipeline", {}),
                "image_path": f"/api/v1/knowledge/corpus/scans/{source_id}/files/{file['key']}/ocr/{run_id}/pages/{page}/image"}

    def image_path(self, source_id, file, run_id, page):
        self.page(source_id, file, run_id, page)  # Same provenance and integrity gate.
        return self._page_path(self.run_path(source_id, file["key"], run_id), page, "png")


def vertical_order(blocks):
    """Approximate right-to-left columns. Raw block order/coordinates remain intact."""
    # This is a review aid, not reconstruction of main-text/commentary hierarchy.
    def center(block):
        points = block["box"]
        return sum(p[0] for p in points) / len(points), min(p[1] for p in points)
    return [b["id"] for b in sorted(blocks, key=lambda b: (-round(center(b)[0] / 12), center(b)[1]))]


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def content_hash(value):
    return hashlib.sha256(json_bytes(value)).hexdigest()

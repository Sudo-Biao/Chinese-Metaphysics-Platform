"""Separate public scan candidates from local text and from collated editions."""
import hashlib
import json
from pathlib import Path
import re
from functools import lru_cache

ROOT = Path(__file__).resolve().parent


@lru_cache(maxsize=8192)
def _file_digest(path: str, size: int, modified_ns: int, changed_ns: int) -> str:
    # Stat fields invalidate the cache whenever an archived file changes.
    hasher = hashlib.sha256()
    with open(path, "rb") as stream:
        while chunk := stream.read(1024 * 1024):
            hasher.update(chunk)
    return hasher.hexdigest()


class ScanLibrary:
    def __init__(self, manifest: Path = ROOT / "scan_sources.json", data: Path = ROOT / "data" / "scans"):
        self.manifest = Path(manifest)
        self.data = Path(data)

    def sources(self):
        return json.loads(self.manifest.read_text(encoding="utf-8"))["sources"]

    def file_path(self, source_id: str, key: str) -> Path:
        if not all(re.fullmatch(r"[a-z0-9-]+", s) for s in (source_id, key)):
            raise ValueError("无效影印标识")
        target = (self.data / source_id / (key + ".pdf")).resolve()
        if not target.is_relative_to(self.data.resolve()):
            raise ValueError("影印路径超出归档目录")
        return target

    def catalog(self, domain: str | None = None, include_ocr: bool = True):
        result = []
        for source in self.sources():
            if domain and domain not in source["domains"]:
                continue
            files = []
            for file in source["files"]:
                path = self.file_path(source["id"], file["key"])
                receipt_path = path.with_suffix(".receipt.json")
                receipt = {}
                try:
                    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
                    if not isinstance(receipt, dict):
                        receipt = {}
                except (OSError, ValueError):
                    pass
                valid = False
                # Hash validation is intentionally explicit; mere existence is not acquisition.
                if path.is_file() and receipt.get("source_url") == file["url"] and receipt.get("pages") == file["pages"]:
                    stat = path.stat()
                    valid = _file_digest(str(path), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns) == receipt.get("sha256")
                entry = {**file, "local_verified": valid,
                    "download_path": f"/api/v1/knowledge/corpus/scans/{source['id']}/files/{file['key']}" if valid else None,
                    "sha256": receipt.get("sha256") if valid else None}
                if include_ocr:
                    from .ocr_drafts import OCRDraftLibrary
                    entry["ocr_drafts"] = OCRDraftLibrary().runs(source["id"], entry)
                files.append(entry)
            archived = all(f["local_verified"] for f in files) and bool(files)
            text_files = [f for f in files if any(r.get("text_export") for r in f.get("ocr_drafts", []))]
            state = "文件归档齐备·待逐页核验和转录" if archived else "已核书目·影印尚未全部归档"
            if text_files:
                state = f"{len(text_files)}/{len(files)} 册文本已导出·待校勘"
            result.append({**source, "files": files, "archived_files": sum(f["local_verified"] for f in files),
                "transcribed_files": len(text_files), "transcribed_pages": sum(f["pages"] for f in text_files),
                "expected_files": len(files), "expected_pages": sum(f["pages"] for f in files),
                "archive_complete": archived, "inventory_complete": False,
                "text_complete": False, "collation_complete": False, "algorithm_verified": False,
                "status_label": state})
        return result

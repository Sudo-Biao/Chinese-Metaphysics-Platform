"""Download the reviewed public scan inventory, never silently promote it to text.

Usage: python -m knowledge.corpus.import_scans --only ditian-qiongtong-1926
Requires pypdf for structural checks. Server startup never runs this importer.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import urllib.error
import urllib.request

from .scan_library import ScanLibrary


def verify_pdf(path: Path, expected: dict) -> dict:
    from pypdf import PdfReader
    raw = path.read_bytes()
    if not raw.startswith(b"%PDF-"):
        raise ValueError("下载内容不是 PDF，不能入库")
    if expected.get("bytes") is not None and len(raw) != expected["bytes"]:
        raise ValueError("文件与登记原件字节数不符，不入库")
    if expected.get("sha1") and hashlib.sha1(raw).hexdigest() != expected["sha1"]:
        raise ValueError("文件与登记来源的 SHA-1 不同，需人工复核版本")
    pdf = PdfReader(path)
    if pdf.is_encrypted or len(pdf.pages) != expected["pages"]:
        raise ValueError("影印页数或加密状态与登记不符")
    # Parsing every page catches broken page trees; it does not check missing leaves.
    for page in pdf.pages:
        if float(page.mediabox.width) <= 0 or float(page.mediabox.height) <= 0:
            raise ValueError("存在无效影印页")
    return {"pages": len(pdf.pages), "sha256": hashlib.sha256(raw).hexdigest(),
            "source_url": expected["url"], "bytes": len(raw),
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "visual_collation": "not_reviewed", "transcription": "not_started"}


LIMIT_BYTES = 200 * 1024 * 1024


def _download_ranges(url, partial, timeout, resume=False, block=512 * 1024):
    """Some large facsimiles close mid-body without raising a socket error.
    Require exact contiguous Content-Range and a stable validator. A previous
    prefix may be reused only for a source with a separately pinned digest.
    """
    start = partial.stat().st_size if resume else 0
    if start < 0 or start >= LIMIT_BYTES:
        raise ValueError("断点长度超出上限")
    total = tag = None
    with partial.open("ab" if resume else "xb") as target:
        while total is None or start < total:
            end = min(start + block, total or LIMIT_BYTES) - 1
            headers = {"User-Agent": "BaguaClassicsCorpus/2.1", "Range": f"bytes={start}-{end}"}
            # Several Commons frontends supply an unquoted ETag. That is not
            # a legal If-Range entity tag; sending it can return the whole file.
            # Validate the actual validator and byte interval on every response.
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as response:
                m = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
                validator = response.headers.get("ETag") or response.headers.get("Last-Modified")
                if response.status != 206 or not m or not validator:
                    raise ValueError("来源未确认分段或版本，停止拼接")
                left, right, length = map(int, m.groups())
                if (not 0 < length <= LIMIT_BYTES or left != start or right != min(end, length-1)
                        or left > right or (total is not None and (total != length or tag != validator))):
                    raise ValueError("字节位置或原件版本改变，停止拼接")
                chunk = response.read(right - left + 2)
                if len(chunk) != right - left + 1:
                    raise ValueError(f"此段未传完整：起点 {left}，应得 {right-left+1} 字节，实收 {len(chunk)}；未将该段写入")
                target.write(chunk)
                start, total, tag = right+1, length, validator


def acquire(library: ScanLibrary, source: dict, file: dict, timeout: int = 30, *, ranged=False, resume=None):
    if not source.get("rights_verified") or not source.get("rights") or not file.get("source_page"):
        raise ValueError("未核验公开再利用依据，停止下载")
    if not file["url"].startswith("https://upload.wikimedia.org/wikipedia/commons/"):
        raise ValueError("仅允许已登记的公开影印来源")
    path = library.file_path(source["id"], file["key"])
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        # Existing bytes are verified, never replaced by a new network version.
        receipt = verify_pdf(path, file)
        receipt_path = path.with_suffix(".receipt.json")
        if receipt_path.exists():
            existing = json.loads(receipt_path.read_text(encoding="utf-8"))
            if not isinstance(existing, dict) or any(existing.get(k) != receipt[k] for k in ("sha256", "source_url", "pages")):
                raise ValueError("已有归档与原接收凭据不符；禁止重签凭据掩盖文件变化")
            return existing  # Preserve the original acquisition time and receipt.
        if not file.get("sha1"):
            raise ValueError("现有文件缺少接收凭据及来源哈希，不能仅凭页数认定已取得登记底本")
    else:
        request = urllib.request.Request(file["url"], headers={"User-Agent": "BaguaClassicsCorpus/2.1"})
        # Keep failed partial bytes for diagnosis, but they never count as an archive.
        partial = path.with_name(path.name + ".partial-" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f"))
        if resume is not None:
            resume = Path(resume).resolve(strict=True)
            if (not ranged or not file.get("sha1") or resume.parent != path.parent
                    or not re.fullmatch(re.escape(path.name) + r"\.partial-\d+", resume.name)):
                raise ValueError("仅允许续传该底本目录内、来源指纹已登记的部分文件")
            partial = resume
        if ranged:
            remaining = file["bytes"] - partial.stat().st_size if resume is not None and file.get("bytes") else None
            if remaining is not None and remaining < 0:
                raise ValueError("断点比登记的整册还大，不覆盖")
            # A nearly complete, hash-pinned PDF needs only one final request.
            # A zero remainder still goes through the full digest + page checks.
            if remaining != 0:
                block = remaining if remaining and remaining <= 8 * 1024 * 1024 else 512 * 1024
                _download_ranges(file["url"], partial, timeout, resume is not None, block=block)
        else:
            with urllib.request.urlopen(request, timeout=timeout) as response, partial.open("xb") as target:
                total = 0
                while chunk := response.read(1024 * 1024):
                    total += len(chunk)
                    if total > LIMIT_BYTES:
                        raise ValueError("超出已审查影印文件大小上限")
                    target.write(chunk)
                size = response.headers.get("Content-Length")
                if size and total != int(size):
                    raise ValueError("下载长度与来源声明不符，保留断点，不入库")
        receipt = verify_pdf(partial, file)
        if path.exists():
            raise FileExistsError("归档目标在下载期间已出现，不覆盖")
        partial.rename(path)
    path.with_suffix(".receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", required=True, help="scan_sources.json 中的版本 ID")
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--ranged", action="store_true", help="逐段验证原始 PDF 的字节范围和版本")
    parser.add_argument("--file-key", help="只取单一册")
    parser.add_argument("--resume-partial", type=Path, help="仅原路径、有固定来源指纹的单册断点")
    args = parser.parse_args()
    # Fail before a download if the PDF verification dependency is unavailable.
    import pypdf  # noqa: F401
    library = ScanLibrary()
    sources = {s["id"]: s for s in library.sources()}
    if set(args.only) - sources.keys():
        parser.error("未知版本 ID")
    if args.file_key and (len(args.only) != 1 or args.file_key not in {f["key"] for f in sources[args.only[0]]["files"]}):
        parser.error("请指定一个版本及其有效册号")
    if args.resume_partial and not (args.file_key and args.ranged):
        parser.error("指定断点时必须指定分段模式及唯一册号")
    for key in args.only:
        source = sources[key]
        for file in source["files"]:
            if args.file_key and file["key"] != args.file_key:
                continue
            print(f"下载并核验：{key}/{file['key']}", flush=True)
            try:
                receipt = acquire(library, source, file, max(1, min(args.timeout, 120)), ranged=args.ranged, resume=args.resume_partial)
                print(json.dumps(receipt, ensure_ascii=False), flush=True)
            except urllib.error.HTTPError as exc:
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                print(f"未入库：HTTP {exc.code}" + (f"；来源要求 Retry-After: {retry_after}" if retry_after else ""), flush=True)
                raise SystemExit(1) from exc
            except (OSError, ValueError) as exc:
                # Including HTTP 401/403: stop, never try mirrors or alternate identities.
                print(f"未入库，停止本轮下载：{type(exc).__name__}: {exc}", flush=True)
                raise SystemExit(1) from exc
    print("文件结构核验通过；仍未逐页校勘，不计入全文库的完整典籍数。")


if __name__ == "__main__":
    main()

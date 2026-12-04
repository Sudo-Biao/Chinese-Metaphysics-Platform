"""Export every page of completed OCR runs as UTF-8 TXT and a portable text bundle."""
import argparse
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import tempfile
import zipfile

from .ocr_drafts import ROOT, WARNING, checked_id, json_bytes, read_json, sha256
from .scan_library import ScanLibrary
from .transcription_text import FLAGS, TranscriptionTextLibrary, ordered_blocks, rendered_page, volume_notes, reading_addendum


def _filename_title(source):
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", source["title"]).strip(". ") or source["id"]


def export_volume(source, file, run_id, library=None):
    library = library or TranscriptionTextLibrary()
    folder = library.path(source["id"], file["key"], run_id)
    if folder.exists():
        # Never overwrite an earlier export, including a hand-corrected text.
        library._validated(source["id"], file, run_id)
        return read_json(folder / "manifest.json")
    draft_folder, draft_meta = library.drafts._manifest(source["id"], file, run_id)
    if (draft_folder / "writer.lock").exists():
        raise ValueError("该册仍在转录，请等写入进程完成后导出")
    if set(draft_meta["pages"]) != {str(i) for i in range(1, file["pages"] + 1)}:
        raise ValueError("尚未处理全部页面，不能导出为整册文本")
    manifest_hash = sha256(draft_folder / "manifest.json")
    pages = []
    for number in range(1, file["pages"] + 1):
        data = library.drafts.page(source["id"], file, run_id, number)
        blocks = ordered_blocks(data)
        pages.append({"pdf_page": number, "text": "\n".join(b["text"] for b in blocks),
                      "characters": sum(len(b["text"]) for b in blocks), "block_count": len(blocks),
                      "low_score_blocks": sum(b.get("score", 0) < 0.8 for b in blocks),
                      "ocr_data_sha256": draft_meta["pages"][str(number)]["data_sha256"]})
    if sha256(draft_folder / "manifest.json") != manifest_hash:
        raise ValueError("导出期间转录凭据变化，停止生成")
    header = [f"{source['title']} · {file['label']}", source["edition_label"],
              "【机器转录初稿／未校勘】", WARNING,
              "本文件逐页保留所有识别框文字，包括序跋、目录、广告、水印或透印误识；不自动补字或简繁转换。",
              "按推测的右起列序换行。夹注层次、卦图和图式不等于已转为结构化内容。",
              "页码为 PDF 物理页码，不是原书叶码。无识别结果不等于空白页。",
              f"底本：{file['source_page']}", f"原件 SHA-256：{file['sha256']}", f"转录批次：{run_id}",
              f"公版依据：{source['rights']}", f"文件页数：{file['pages']}",
              *[f"底本缺项：{gap}" for gap in source.get("known_gaps", [])], ""]
    parts = ["\n".join(header)]
    parts.extend(rendered_page(page, file["pages"]) for page in pages)
    artifacts = {"full-text.txt": "\n".join(parts).encode("utf-8"),
                 "pages.json": json_bytes({"schema_version": 1, "source_id": source["id"], "file_key": file["key"],
                                            "run_id": run_id, "warning": WARNING, **FLAGS, "pages": pages})}
    meta = {"schema_version": 1, "source_id": source["id"], "file_key": file["key"], "run_id": run_id,
            "title": source["title"], "label": file["label"], "edition_label": source["edition_label"],
            "source_sha256": file["sha256"], "ocr_manifest_sha256": manifest_hash, "page_count": len(pages),
            "characters": sum(p["characters"] for p in pages), "low_score_blocks": sum(p["low_score_blocks"] for p in pages),
            "empty_detection_pages": [p["pdf_page"] for p in pages if not p["block_count"]],
            "created_at": datetime.now(timezone.utc).isoformat(), "reading_order_verified": False, **FLAGS,
            "artifacts": {name: hashlib.sha256(data).hexdigest() for name, data in artifacts.items()}}
    folder.parent.mkdir(parents=True, exist_ok=True)
    # Publish the folder only after every artifact is complete; no half-written reader state.
    with tempfile.TemporaryDirectory(prefix="text-export-", dir=folder.parent) as temporary:
        staged = Path(temporary) / "ready"
        staged.mkdir()
        for name, data in {**artifacts, "manifest.json": json_bytes(meta)}.items():
            (staged / name).write_bytes(data)
        staged.rename(folder)
    return meta


def build_bundle(sources, run_id, library=None, output=None):
    from .audit_transcriptions import audit
    if not sources:
        raise ValueError("没有登记底本，不能生成完成包")
    library = library or TranscriptionTextLibrary()
    output = Path(output or ROOT / "data" / "text_bundles" / run_id)
    verification = audit(sources, run_id, library)
    if not verification["passed"]:
        raise ValueError("逐页回拼核验失败，不生成整批文本包")
    files, records, notes = {}, [], []
    for source in sources:
        title = _filename_title(source)
        combined = [source["title"], source["edition_label"], "【已归档各册合并／未校勘的机器转录文本】", WARNING,
                    "仅合并已归档文件，不证明原书卷叶齐全。", *[f"底本缺项：{gap}" for gap in source.get("known_gaps", [])], ""]
        for file in source["files"]:
            folder, meta, _ = library._validated(source["id"], file, run_id)
            name = f"分册文本/{title}--{source['id']}--{file['key']}.txt"
            files[name] = (folder / "full-text.txt").read_bytes()
            files[f"逐页数据/{source['id']}--{file['key']}.json"] = (folder / "pages.json").read_bytes()
            combined.extend([f"\n######## {file['label']} ########\n", files[name].decode("utf-8")])
            records.append({**meta, "txt_path": name})
            notes.extend({**n, "title": source["title"]} for n in volume_notes(source["id"], file["key"], file["sha256"]))
        files[f"按版本合册/{title}--{source['id']}.txt"] = "\n".join(combined).encode("utf-8")
    catalog = {"schema_version": 1, "run_id": run_id, "source_count": len(sources), "file_count": len(records),
               "page_count": sum(r["page_count"] for r in records), "characters": sum(r["characters"] for r in records),
               "sources": [{"id": s["id"], "title": s["title"], "edition_label": s["edition_label"],
                            "known_gaps": s.get("known_gaps", []), "inventory_complete": False} for s in sources],
               "warning": WARNING, **FLAGS, "files": records}
    files["文本目录.json"] = json_bytes(catalog)
    files["逐页核验与优先复核.json"] = json_bytes(verification)
    if any(n.get("witness_reading") for n in notes):
        files["原页目视补录.txt"] = reading_addendum(notes)
    files["阅读说明.txt"] = ("古籍整册文本包\n\n分册文本：每个归档 PDF 的整册 TXT。\n按版本合册：按来源登记册序合并，同名异本不合并，不证明原书无缺卷。\n"
                            "逐页数据：可供程序读取的文本、物理页码及原 OCR 页摘要。\n\n" + WARNING + "\n"
                            "逐页核验与优先复核：校验文本与识别框逐字一致，列出优先看原图的页；不是全文人工校勘。\n"
                            "全部页面已处理不代表原书无缺叶或文字无遗漏；竖排、夹注、卦图和透印仍需人工核验。\n"
                            "未做自动简繁替换、润色、补字或删去低分识别。此包不替代原件及逐页识别框。\n"
                            "本批仅包含下载归档的影印版本，不替换项目内已有的周易等文字底本。\n").encode("utf-8")
    if output.exists():
        # Re-running identical work is safe; changed or manually edited deliverables are protected.
        for name, data in files.items():
            if (output / name).read_bytes() != data:
                raise ValueError("已有文本包发生变化，拒绝覆盖")
        with zipfile.ZipFile(output / "古籍整册转录文本.zip") as archive:
            if set(archive.namelist()) != set(files) or any(archive.read(name) != data for name, data in files.items()):
                raise ValueError("已有压缩包校验失败，拒绝覆盖")
        return output, catalog
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bundle-", dir=output.parent) as temporary:
        staged = Path(temporary) / "ready"
        staged.mkdir()
        with zipfile.ZipFile(staged / "古籍整册转录文本.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in files.items():
                target = staged / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                archive.writestr(name, data)
        staged.rename(output)
    return output, catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default="rapidocr-v6-20261105")
    parser.add_argument("--ready-only", action="store_true", help="导出已完成的册，不把未完成册打包成全书")
    args = parser.parse_args()
    checked_id(args.run_id)
    sources = ScanLibrary().catalog(include_ocr=False)
    library = TranscriptionTextLibrary()
    failures = []
    for source in sources:
        for file in source["files"]:
            try:
                meta = export_volume(source, file, args.run_id, library)
                print(f"已导出 {source['title']} / {file['label']}：{meta['page_count']} 页，{meta['characters']} 个机器识别字符", flush=True)
            except FileNotFoundError:
                failures.append(f"{source['title']}/{file['label']}：尚无可导出的完整转录")
            except (OSError, ValueError) as error:
                failures.append(f"{source['title']}/{file['label']}：{error}")
    if failures:
        for failure in failures:
            print(f"尚未导出：{failure}", flush=True)
        if not args.ready_only:
            raise SystemExit(1)
        return
    output, catalog = build_bundle(sources, args.run_id, library)
    print(f"文本包完成：{catalog['file_count']} 个 PDF / {catalog['page_count']} 页 / {catalog['characters']} 个识别字符；{output}", flush=True)


if __name__ == "__main__":
    main()

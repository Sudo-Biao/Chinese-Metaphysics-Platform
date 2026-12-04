"""Local, resumable, whole-file OCR into quarantine, with immutable page witnesses.

Requires the separate requirements-corpus-ocr.txt environment and pdftoppm.
No network, LLM repair, automatic simplification, database write or PDF alteration.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import os
from pathlib import Path
import subprocess
import tempfile

from .scan_library import ScanLibrary
from .ocr_drafts import OCRDraftLibrary, content_hash, json_bytes, read_json, sha256, vertical_order

PARAMS = {"Global.log_level": "warning", "Global.text_score": 0.0, "Global.max_side_len": 2400,
          "Det.limit_side_len": 1280, "EngineConfig.onnxruntime.intra_op_num_threads": 2,
          "EngineConfig.onnxruntime.inter_op_num_threads": 1}


def replace_checkpoint(path, meta):
    # Only this run's generated checkpoint is replaced; PDF/page bytes are immutable.
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix="checkpoint-", suffix=".tmp", delete=False) as out:
        out.write(json_bytes(meta))
        temporary = Path(out.name)
    os.replace(temporary, path)


def transcribe(source_id, file_key, run_id, pdftoppm, first=1, last=None):
    from rapidocr import RapidOCR
    import rapidocr
    from PIL import Image

    scans = ScanLibrary()
    source = next((s for s in scans.catalog(include_ocr=False) if s["id"] == source_id), None)
    file = next((f for f in source["files"] if f["key"] == file_key), None) if source else None
    if not file or not file["local_verified"]:
        raise ValueError("先归档并验证登记底本，不能转录任意未核来源")
    last = file["pages"] if last is None else last
    if not 1 <= first <= last <= file["pages"]:
        raise ValueError("无效页码范围")
    renderer = Path(pdftoppm).resolve(strict=True)
    if not renderer.is_file():
        raise ValueError("需要 pdftoppm 可执行文件")
    models = Path(rapidocr.__file__).parent / "models"
    names = {"Det": "PP-OCRv6_det_small.onnx", "Cls": "ch_ppocr_mobile_v2.0_cls_mobile.onnx", "Rec": "PP-OCRv6_rec_small.onnx"}
    # Explicit bundled paths prevent an implicit model download on a missing file.
    if any(not (models / name).is_file() for name in names.values()):
        raise ValueError("缺少本地模型；停止，不自动联网下载")
    pipeline = {"id": "rapidocr-vertical-draft-v1", "params": PARAMS, "render_long_side": 2200,
                "renderer": "pdftoppm", "renderer_sha256": sha256(renderer),
                "packages": {p: importlib.metadata.version(p) for p in ("rapidocr", "onnxruntime", "numpy", "Pillow")},
                "models": {name: sha256(models / name) for name in names.values()},
                "reading_order": "approximate right-to-left columns; not reviewed",
                "network": "disabled by local-model preflight; scans never uploaded"}
    identity = {"schema_version": 1, "source_id": source_id, "file_key": file_key, "run_id": run_id,
                "source_sha256": file["sha256"], "expected_pages": file["pages"], "pipeline": pipeline}
    drafts = OCRDraftLibrary()
    folder = drafts.run_path(source_id, file_key, run_id)
    (folder / "pages").mkdir(parents=True, exist_ok=True)
    checkpoint = folder / "manifest.json"
    lock = folder / "writer.lock"
    # Exclusive creation: a concurrent process or crashed writer requires inspection.
    with lock.open("x", encoding="utf-8") as handle:
        handle.write(str(os.getpid()))
    try:
        if checkpoint.exists():
            meta = read_json(checkpoint)
            if any(meta.get(k) != v for k, v in identity.items()):
                raise ValueError("底本或模型参数发生变化；请使用新的 run-id，不能覆盖旧初稿")
        else:
            meta = {**identity, "created_at": datetime.now(timezone.utc).isoformat(), "pages": {}}
            replace_checkpoint(checkpoint, meta)
        params = {**PARAMS, **{f"{stage}.model_path": str(models / name) for stage, name in names.items()}}
        engine = RapidOCR(params=params)
        for page in range(first, last + 1):
            if sha256(scans.file_path(source_id, file_key)) != file["sha256"]:
                raise ValueError("转录期间底本文件发生变化，停止")
            if str(page) in meta["pages"]:
                drafts.page(source_id, file, run_id, page)
                print(f"已核对并跳过 {page}/{file['pages']}", flush=True)
                continue
            stem = folder / "pages" / f"{page:04d}"
            if stem.with_suffix(".png").exists() or stem.with_suffix(".json").exists():
                raise ValueError(f"第 {page} 页存在未入凭据的文件，需检查中断结果，不覆盖")
            subprocess.run([str(renderer), "-f", str(page), "-l", str(page), "-scale-to", "2200", "-png", "-singlefile",
                            str(scans.file_path(source_id, file_key)), str(stem)], check=True, timeout=90,
                           capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            image = stem.with_suffix(".png")
            with Image.open(image) as opened:
                width, height = opened.size
            result = engine(str(image))
            boxes = [] if result.boxes is None else result.boxes.tolist()
            texts = list(result.txts or [])
            scores = list(result.scores or [])
            if len(boxes) != len(texts) or len(scores) != len(texts):
                raise ValueError("识别框与文本数量不一致")
            blocks = [{"id": i, "text": text, "score": float(score), "box": box}
                      for i, (text, score, box) in enumerate(zip(texts, scores, boxes))]
            data = {"schema_version": 1, "pdf_page": page, "source_sha256": file["sha256"],
                    "pipeline_sha256": content_hash(pipeline), "image_size": [width, height],
                    "blocks": blocks, "reading_order": vertical_order(blocks), "reading_order_verified": False,
                    "text_complete": False, "collation_complete": False, "eligible_for_rag": False}
            payload = json_bytes(data)
            with stem.with_suffix(".json").open("xb") as out:
                out.write(payload)
            meta["pages"][str(page)] = {"data_sha256": hashlib.sha256(payload).hexdigest(), "image_sha256": sha256(image),
                "blocks": len(blocks), "characters": sum(len(b["text"]) for b in blocks),
                "low_score_blocks": sum(b["score"] < 0.8 for b in blocks), "review_status": "not_reviewed"}
            meta["updated_at"] = datetime.now(timezone.utc).isoformat()
            replace_checkpoint(checkpoint, meta)
            print(f"待校初稿 {page}/{file['pages']}：{len(blocks)} 个识别框，不代表该页完整或正确", flush=True)
        print(f"已处理 {len(meta['pages'])}/{file['pages']} 页；仍未校勘，未写入原典检索库。", flush=True)
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--file", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--pdftoppm", required=True)
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int)
    args = parser.parse_args()
    transcribe(args.source, args.file, args.run_id, args.pdftoppm, args.first, args.last)


if __name__ == "__main__":
    main()

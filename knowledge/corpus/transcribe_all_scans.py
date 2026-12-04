"""Bounded local OCR queue for every registered scan; waits for all workers."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

from .ocr_drafts import checked_id
from .scan_library import ScanLibrary
from .export_transcriptions import build_bundle, export_volume


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default="rapidocr-v6-20261105")
    parser.add_argument("--pdftoppm", required=True)
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--only", nargs="+")
    args = parser.parse_args()
    checked_id(args.run_id)
    scans = ScanLibrary().catalog(include_ocr=False)
    if args.only:
        if set(args.only) - {s["id"] for s in scans}:
            parser.error("存在未登记版本")
        scans = [s for s in scans if s["id"] in args.only]
    tasks = [(s, f) for s in scans for f in s["files"]]
    if not tasks or any(not f["local_verified"] for _, f in tasks):
        parser.error("有未归档或校验失败的原件；不启动批量转录")
    # Largest jobs first: avoid leaving a large volume alone at the end.
    tasks.sort(key=lambda task: task[1]["pages"], reverse=True)
    root = Path(__file__).resolve().parents[2]
    logs = root / "logs" / "corpus-transcription" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    logs.mkdir(parents=True)
    print(f"批量整册转录：{len(tasks)} 个 PDF / {sum(f['pages'] for _, f in tasks)} 页 / {args.workers} 个本地进程", flush=True)
    print(f"逐册日志：{logs}", flush=True)

    def run(task):
        source, file = task
        name = f"{source['id']}--{file['key']}"
        log_path = logs / f"{name}.log"
        print(f"开始 {name}：{file['pages']} 页", flush=True)
        command = [sys.executable, "-X", "utf8", "-m", "knowledge.corpus.transcribe_scan",
                   "--source", source["id"], "--file", file["key"], "--run-id", args.run_id,
                   "--pdftoppm", str(Path(args.pdftoppm).resolve())]
        with log_path.open("xb") as log:
            completed = subprocess.run(command, cwd=root, stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        print(f"{'完成' if completed.returncode == 0 else '失败'} {name}：退出码 {completed.returncode}", flush=True)
        if completed.returncode == 0:
            try:
                meta = export_volume(source, file, args.run_id)
                print(f"整册 TXT 已生成 {name}：{meta['characters']} 个识别字符，未校勘", flush=True)
            except (OSError, ValueError) as error:
                print(f"文本导出失败 {name}：{error}", flush=True)
                return 1, name, log_path
        return completed.returncode, name, log_path

    failed = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for future in as_completed([pool.submit(run, task) for task in tasks]):
            code, name, path = future.result()
            if code:
                failed.append(name)
                print(f"请检查：{path}", flush=True)
    if failed:
        print("未完成的册：" + ", ".join(failed), flush=True)
        raise SystemExit(1)
    if not args.only:
        output, catalog = build_bundle(scans, args.run_id)
        print(f"整批文本包：{output}（{catalog['page_count']} 页）", flush=True)
    print("所选 PDF 已完成逐页处理和整册 TXT 导出；机器初稿仍须独立校勘。", flush=True)


if __name__ == "__main__":
    main()

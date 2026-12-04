"""Import rights-cleared local transcriptions or OCR output from JSON Lines.

The importer refuses material unless its manifest explicitly records that reuse
rights were checked.  OCR output remains tagged as OCR and must not be presented
as a collated quotation until its edition verification status is upgraded.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from knowledge.corpus.database import CorpusDatabase


def import_jsonl(database: Path, manifest_path: Path, jsonl_path: Path) -> dict[str, int]:
    manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("rights_verified") is not True:
        raise ValueError("manifest.rights_verified must be true before text ingestion")
    edition_id = str(manifest["edition_id"])
    raw = jsonl_path.read_bytes()
    document_id = str(manifest.get("document_id") or (
        "local-" + hashlib.sha256(raw).hexdigest()[:24]
    ))
    db = CorpusDatabase(database)
    db.initialize()
    with db.connect() as conn:
        if conn.execute("SELECT 1 FROM editions WHERE id=?", (edition_id,)).fetchone() is None:
            raise ValueError(f"edition must be cataloged before import: {edition_id}")
    db.upsert_source_document({
        "id": document_id,
        "edition_id": edition_id,
        "source_url": manifest["source_url"],
        "document_kind": manifest.get("document_kind", "local_transcription"),
        "revision_id": manifest.get("revision_id"),
        "revision_timestamp": manifest.get("revision_timestamp"),
        "content_sha256": hashlib.sha256(raw).hexdigest(),
        "local_path": str(jsonl_path.resolve()),
        "rights_verified": True,
    })
    passages: list[dict[str, Any]] = []
    for number, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        record = json.loads(line)
        if "text_original" not in record:
            raise ValueError(f"line {number}: text_original is required")
        record["source_document_id"] = document_id
        record.setdefault("sequence_no", len(passages))
        passages.append(record)
    inserted = db.add_passages(edition_id, passages)
    return {"passages_read": len(passages), "passages_inserted": inserted, **db.stats()}


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=root / "data" / "classics.sqlite3")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--jsonl", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(
        import_jsonl(args.database, args.manifest, args.jsonl),
        ensure_ascii=False, indent=2,
    ))


if __name__ == "__main__":
    main()

"""Build the read-only public corpus *content* into a new local search database.

The distribution contains data rows, not SQL, a binary database or its free
pages. Account storage is completely separate. Never replace an existing DB.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from .database import CorpusDatabase
from .book_library import initialize as initialize_books

ROOT = Path(__file__).resolve().parent
FORMAT = "bagua-public-corpus/1"
# No account, model, conversation, annotation author, import log or local path.
COLUMNS = {k: v.split() for k, v in (
    ("works", "id title author dynasty domains_json description canonicality"),
    ("editions", "id work_id label source_url source_kind rights verification_status bibliographic_note content_sha256 retrieved_at"),
    ("source_documents", "id edition_id source_url document_kind revision_id revision_timestamp retrieved_at content_sha256 rights_verified"),
    ("concepts", "id domain name parent_id aliases_json"),
    ("passages", "id edition_id source_document_id volume chapter section page_locator sequence_no text_original text_normalized editorial_note text_sha256"),
    ("passage_concepts", "passage_id concept_id relation"),
    ("variants", "id passage_id compared_edition_id variant_text relation editorial_note"),
    ("rules", "id domain school name premises_json conclusion_json exceptions_json priority implementation_status notes"),
    ("rule_sources", "rule_id passage_id relation quote confidence"),
    ("rule_conflicts", "rule_a rule_b conflict_type resolution_policy note"),
    ("book_manifests", "edition_id manifest_json"),
    ("book_units", "edition_id unit_key sequence_no title source_url revision raw_text raw_sha256 text_original text_sha256 source_metadata_json"),
    ("book_chunks", "edition_id unit_key start_offset end_offset text_normalized"),
)}


def expand_book(values, directory):
    """Store readable book TXT once. Rebuild only the original *textual*
    Kanripo page/line markers for existing edition integrity checks."""
    cols = COLUMNS["book_units"]
    obj = dict(zip(cols, values))
    edition, key = obj["edition_id"], obj["unit_key"]
    if not re.fullmatch("[a-z0-9-]+", edition) or not re.fullmatch(r"[A-Za-z0-9_-]+\.txt", key):
        raise ValueError("Invalid edition or chapter key")
    repo = edition.rsplit("-kanripo-", 1)[-1]
    folder = "KR" + repo[2:] if "-kanripo-" in edition and repo.startswith("kr") else edition
    rel = folder + "/" + key
    ref, raw = obj["text_original"], obj["raw_text"]
    if ref != {"txt": rel} or not isinstance(raw, dict) or raw.get("txt") != rel or set(raw) - {"txt", "insert"}:
        raise ValueError("Invalid book TXT reference")
    root = (directory.parent / "data/books").resolve()
    path = (root / rel).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Invalid edition path")
    body = path.read_bytes().decode("utf-8")
    if hashlib.sha256(body.encode()).hexdigest() != obj["text_sha256"]:
        raise ValueError("Book TXT checksum mismatch: " + rel)
    parts, cursor = [], 0
    for at, marker in raw.get("insert", []):
        if type(at) is not int or not cursor <= at <= len(body) or not isinstance(marker, str):
            raise ValueError("Invalid edition locator")
        parts.extend((body[cursor:at], marker))
        cursor = at
    source = "".join(parts) + body[cursor:]
    if hashlib.sha256(source.encode()).hexdigest() != obj["raw_sha256"]:
        raise ValueError("Book source locator mismatch: " + rel)
    obj.update(raw_text=source, text_original=body)
    return [obj[c] for c in cols]


def source_bytes(path: Path, expected_sha: str) -> bytes:
    """Read the pinned source form used by rules, without shipping a second
    full copy. The existing source-file digest remains the final authority."""
    path = Path(path)
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() == expected_sha:
        return body
    if not (ROOT / "public_seed/manifest.json").is_file() or path.parent.parent.resolve() != (ROOT / "data/books").resolve():
        raise ValueError("底本文字摘要不符，停止使用该版本")
    ensure_public_corpus()
    store = CorpusDatabase(ROOT / "data/classics.sqlite3")
    with store.connect() as cx:
        row = cx.execute("SELECT raw_text,text_original FROM book_units WHERE unit_key=? AND raw_sha256=?",
                         (path.name, expected_sha)).fetchone()
    if row is None or row["text_original"].encode("utf-8") != body:
        raise ValueError("纯文字卷与登记版本不符")
    raw = row["raw_text"].encode("utf-8")
    if hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError("原卷定位重建校验未通过")
    return raw


def ensure_public_corpus(directory: Path | None = None, database: Path | None = None) -> bool:
    directory = Path(directory) if directory is not None else ROOT / "public_seed"
    database = Path(database) if database is not None else ROOT / "data" / "classics.sqlite3"
    if database.exists() or not directory.exists():
        return False
    meta = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if meta["format"] != FORMAT or set(meta["counts"]) != set(COLUMNS):
        raise ValueError("Invalid public corpus manifest")
    parts = meta["parts"]
    if not parts or [p["file"] for p in parts] != [f"rows-{i:03}.jsonl" for i in range(len(parts))]:
        raise ValueError("Invalid public corpus parts")
    database.parent.mkdir(parents=True, exist_ok=True)
    fd, fn = tempfile.mkstemp(dir=database.parent, prefix=".public-corpus-", suffix=".tmp")
    os.close(fd)
    temp = Path(fn)
    try:
        store = CorpusDatabase(temp)
        store.initialize()
        with store.connect() as cx:
            initialize_books(cx)
            cx.execute("BEGIN")
            cx.execute("PRAGMA defer_foreign_keys=ON")
            counts = dict.fromkeys(COLUMNS, 0)
            inserts = {t: f"INSERT INTO {t} ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})"
                       for t, cols in COLUMNS.items()}
            for part in parts:
                source = directory / part["file"]
                if source.is_symlink() or not re.fullmatch("[0-9a-f]{64}", part["sha256"]):
                    raise ValueError("Invalid public corpus part")
                shard = source.read_bytes()
                if hashlib.sha256(shard).hexdigest() != part["sha256"]:
                    raise ValueError("Public corpus file checksum mismatch: " + source.name)
                for line in shard.splitlines():
                    table, values = json.loads(line)
                    if table not in COLUMNS or not isinstance(values, list) or len(values) != len(COLUMNS[table]):
                        raise ValueError("Unknown public corpus record")
                    if table == "book_units":
                        values = expand_book(values, directory)
                    cx.execute(inserts[table], values)
                    counts[table] += 1
            if counts != meta["counts"] or cx.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Public corpus completeness check failed")
            if cx.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("Public corpus integrity check failed")
        try:
            # Both operations publish a completed file and refuse an existing
            # destination, even if another launcher finished during our build.
            if os.name == "nt":
                os.rename(temp, database)
            else:
                os.link(temp, database)
        except FileExistsError:
            return False
        return True
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    print("Public corpus restored." if ensure_public_corpus() else "No restoration needed.")

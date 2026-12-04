"""Validate corpus provenance and evidence invariants.

Run with ``python -m knowledge.corpus.validate``.  A non-zero exit means the
corpus must not be advertised as evidence-safe.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .database import CorpusDatabase, SCHEMA_VERSION


def validate(database: str | Path) -> dict[str, Any]:
    db = CorpusDatabase(database)
    failures: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    with db.connect() as conn:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            failures.append({"check": "sqlite_integrity", "detail": integrity})

        foreign_keys = [dict(row) for row in conn.execute("PRAGMA foreign_key_check")]
        if foreign_keys:
            failures.append({"check": "foreign_keys", "rows": foreign_keys})

        schema_row = conn.execute(
            "SELECT value FROM metadata WHERE key='schema_version'"
        ).fetchone()
        schema_value = int(schema_row[0]) if schema_row else None
        if schema_value != SCHEMA_VERSION:
            failures.append({
                "check": "schema_version", "expected": SCHEMA_VERSION,
                "actual": schema_value,
            })

        bad_quotes = [dict(row) for row in conn.execute(
            """SELECT rs.rule_id,rs.passage_id,rs.quote
               FROM rule_sources rs JOIN passages p ON p.id=rs.passage_id
               WHERE instr(p.text_original,rs.quote)=0"""
        )]
        if bad_quotes:
            failures.append({"check": "verbatim_rule_quotes", "rows": bad_quotes})

        unsupported_rules = [dict(row) for row in conn.execute(
            """SELECT r.id,r.domain,r.name FROM rules r
               WHERE NOT EXISTS(SELECT 1 FROM rule_sources rs WHERE rs.rule_id=r.id)"""
        )]
        if unsupported_rules:
            warnings.append({
                "check": "rules_without_primary_source",
                "count": len(unsupported_rules), "rows": unsupported_rules,
            })

        empty_documents = conn.execute(
            """SELECT COUNT(*) FROM source_documents sd
               WHERE NOT EXISTS(SELECT 1 FROM passages p WHERE p.source_document_id=sd.id)"""
        ).fetchone()[0]
        if empty_documents:
            warnings.append({"check": "source_documents_without_passages", "count": empty_documents})

        unverified_evidence = [dict(row) for row in conn.execute(
            """SELECT DISTINCT rs.rule_id,sd.id AS source_document_id,sd.source_url
               FROM rule_sources rs JOIN passages p ON p.id=rs.passage_id
               JOIN source_documents sd ON sd.id=p.source_document_id
               WHERE sd.rights_verified<>1"""
        )]
        if unverified_evidence:
            failures.append({"check": "evidence_from_unverified_source", "rows": unverified_evidence})

        stats = db.stats()
        by_domain = [dict(row) for row in conn.execute(
            """SELECT domain,COUNT(*) AS rules,
               SUM(CASE WHEN implementation_status='implemented' THEN 1 ELSE 0 END) AS implemented
               FROM rules GROUP BY domain ORDER BY domain"""
        )]
        by_edition = [dict(row) for row in conn.execute(
            """SELECT e.id,w.title,e.label,e.verification_status,
               COUNT(DISTINCT sd.id) AS source_documents,COUNT(DISTINCT p.id) AS passages
               FROM editions e JOIN works w ON w.id=e.work_id
               LEFT JOIN source_documents sd ON sd.edition_id=e.id
               LEFT JOIN passages p ON p.edition_id=e.id
               GROUP BY e.id ORDER BY e.id"""
        )]
    from .book_library import BookLibrary
    library = BookLibrary(database)
    failures.extend(library.validate())
    books = library.books()
    for book in books:
        if not book["inventory_complete"]:
            warnings.append({"check": "incomplete_book", "edition_id": book["edition_id"],
                "missing_units": book["missing_units"], "known_gaps": book.get("known_gaps", [])})
    return {
        "valid": not failures,
        "schema_version": SCHEMA_VERSION,
        "stats": stats,
        "rules_by_domain": by_domain,
        "editions": by_edition,
        "failures": failures,
        "warnings": warnings,
        "whole_books": [{k: b[k] for k in ("title", "edition_id", "received_count", "expected_count", "inventory_complete", "characters")} for b in books],
        "module_book_coverage": library.coverage(),
    }


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=root / "data" / "classics.sqlite3")
    args = parser.parse_args()
    result = validate(args.database)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

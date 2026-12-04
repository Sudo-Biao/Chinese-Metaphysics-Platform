"""Seed reviewed conditional rules and bind every source quote verbatim."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from knowledge.corpus.database import CorpusDatabase


def seed(database: Path, rules_path: Path) -> dict[str, int]:
    payload = json.loads(rules_path.read_text(encoding="utf-8"))
    records: list[dict[str, Any]] = payload["rules"]
    db = CorpusDatabase(database)
    db.initialize()
    linked = 0
    for record in records:
        sources = record.pop("sources", [])
        db.upsert_rule(record)
        for source in sources:
            with db.connect() as conn:
                rows = conn.execute(
                    """SELECT p.id FROM passages p
                       WHERE p.edition_id=? AND instr(p.text_original,?) > 0
                       ORDER BY p.sequence_no,p.id""",
                    (source["edition_id"], source["quote"]),
                ).fetchall()
            if not rows:
                raise ValueError(
                    f"source quote not found verbatim for {record['id']}: {source['quote']}"
                )
            for row in rows[:1]:
                db.link_rule_source(
                    record["id"], row["id"], relation=source["relation"],
                    quote=source["quote"], confidence=source["confidence"],
                )
                linked += 1
    conflicts = payload.get("conflicts", [])
    for conflict in conflicts:
        db.link_rule_conflict(
            conflict["rule_a"], conflict["rule_b"],
            conflict_type=conflict["conflict_type"],
            resolution_policy=conflict.get("resolution_policy"),
            note=conflict.get("note"),
        )
    return {
        "rules_seeded": len(records), "evidence_links_written": linked,
        "conflicts_seeded": len(conflicts), **db.stats(),
    }


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=root / "data" / "classics.sqlite3")
    parser.add_argument("--rules", type=Path, default=root / "qimen_rules.json")
    args = parser.parse_args()
    print(json.dumps(seed(args.database, args.rules), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

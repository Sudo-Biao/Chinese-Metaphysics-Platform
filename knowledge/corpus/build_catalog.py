"""Initialize the corpus database from the checked-in source catalog."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from knowledge.corpus.database import CorpusDatabase


def build(catalog_path: Path, database_path: Path) -> dict[str, int]:
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    db = CorpusDatabase(database_path)
    db.initialize()
    for work in catalog["works"]:
        db.upsert_work(work)
        for edition in work.get("editions", []):
            db.upsert_edition({**edition, "work_id": work["id"]})
    return db.stats()


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", type=Path, default=root / "source_catalog.json")
    parser.add_argument("--database", type=Path, default=root / "data" / "classics.sqlite3")
    args = parser.parse_args()
    print(json.dumps(build(args.catalog, args.database), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

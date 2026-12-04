"""Seed a cross-module concept taxonomy and link literal mentions in source text."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from knowledge.corpus.database import CorpusDatabase


def seed(database: Path, taxonomy_path: Path) -> dict[str, int]:
    taxonomy = json.loads(taxonomy_path.read_text(encoding="utf-8"))["concepts"]
    db = CorpusDatabase(database)
    db.initialize()
    ids: dict[tuple[str, str], int] = {}
    for item in taxonomy:
        ids[(item["domain"], item["name"])] = db.add_concept(
            item["domain"], item["name"], aliases=item.get("aliases", [])
        )
    for item in taxonomy:
        parent = item.get("parent")
        if parent:
            ids[(item["domain"], item["name"])] = db.add_concept(
                item["domain"], item["name"],
                parent_id=ids[(item["domain"], parent)],
                aliases=item.get("aliases", []),
            )

    links = 0
    for item in taxonomy:
        concept_id = ids[(item["domain"], item["name"])]
        terms = [item["name"], *item.get("aliases", [])]
        passage_ids: set[int] = set()
        for term in terms:
            if len(term) < 2:
                continue
            passage_ids.update(
                int(row["id"])
                for row in db.search(term, domain=item["domain"], limit=1000)
            )
        for passage_id in passage_ids:
            db.link_passage_concept(passage_id, concept_id, "literal_mention")
            links += 1
    return {"concepts_seeded": len(taxonomy), "passage_concept_links": links, **db.stats()}


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=root / "data" / "classics.sqlite3")
    parser.add_argument("--taxonomy", type=Path, default=root / "concept_taxonomy.json")
    args = parser.parse_args()
    print(json.dumps(seed(args.database, args.taxonomy), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

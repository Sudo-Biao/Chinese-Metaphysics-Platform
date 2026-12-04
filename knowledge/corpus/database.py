"""SQLite corpus store with edition, passage, variant and rule provenance.

The corpus deliberately separates source text from interpretation.  A rule may
only claim classical support through ``rule_sources`` records pointing to a
specific passage in a specific edition.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import Path
from typing import Any, Iterable

from .normalization import normalize_search_text


SCHEMA_VERSION = 2


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class _ClosingConnection(sqlite3.Connection):
    """SQLite's default context commits but does not close its file handle."""
    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            self.close()


class CorpusDatabase:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=20, factory=_ClosingConnection)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def initialize(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS works (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    author TEXT,
                    dynasty TEXT,
                    domains_json TEXT NOT NULL,
                    description TEXT,
                    canonicality TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS editions (
                    id TEXT PRIMARY KEY,
                    work_id TEXT NOT NULL REFERENCES works(id),
                    label TEXT NOT NULL,
                    source_url TEXT NOT NULL,
                    source_kind TEXT NOT NULL,
                    rights TEXT NOT NULL,
                    verification_status TEXT NOT NULL,
                    bibliographic_note TEXT,
                    content_sha256 TEXT,
                    retrieved_at TEXT
                );
                CREATE TABLE IF NOT EXISTS source_documents (
                    id TEXT PRIMARY KEY,
                    edition_id TEXT NOT NULL REFERENCES editions(id),
                    source_url TEXT NOT NULL,
                    document_kind TEXT NOT NULL,
                    revision_id TEXT,
                    revision_timestamp TEXT,
                    retrieved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    content_sha256 TEXT,
                    local_path TEXT,
                    rights_verified INTEGER NOT NULL DEFAULT 0,
                    UNIQUE(edition_id, source_url, revision_id)
                );
                CREATE TABLE IF NOT EXISTS passages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    edition_id TEXT NOT NULL REFERENCES editions(id),
                    source_document_id TEXT REFERENCES source_documents(id),
                    volume TEXT,
                    chapter TEXT,
                    section TEXT,
                    page_locator TEXT,
                    sequence_no INTEGER NOT NULL,
                    text_original TEXT NOT NULL,
                    text_normalized TEXT NOT NULL,
                    editorial_note TEXT,
                    text_sha256 TEXT NOT NULL,
                    UNIQUE(edition_id, text_sha256)
                );
                CREATE TABLE IF NOT EXISTS variants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    passage_id INTEGER NOT NULL REFERENCES passages(id),
                    compared_edition_id TEXT REFERENCES editions(id),
                    variant_text TEXT NOT NULL,
                    relation TEXT NOT NULL,
                    editorial_note TEXT
                );
                CREATE TABLE IF NOT EXISTS concepts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    domain TEXT NOT NULL,
                    name TEXT NOT NULL,
                    parent_id INTEGER REFERENCES concepts(id),
                    aliases_json TEXT NOT NULL DEFAULT '[]',
                    UNIQUE(domain, name)
                );
                CREATE TABLE IF NOT EXISTS passage_concepts (
                    passage_id INTEGER NOT NULL REFERENCES passages(id),
                    concept_id INTEGER NOT NULL REFERENCES concepts(id),
                    relation TEXT NOT NULL DEFAULT 'mentions',
                    PRIMARY KEY(passage_id, concept_id, relation)
                );
                CREATE TABLE IF NOT EXISTS annotations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    passage_id INTEGER NOT NULL REFERENCES passages(id),
                    annotation_type TEXT NOT NULL,
                    author_or_model TEXT NOT NULL,
                    text TEXT NOT NULL,
                    evidence_status TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    CHECK(annotation_type IN (
                        'punctuation','translation','commentary','modern_interpretation',
                        'safety_note','textual_note','uncertainty'
                    ))
                );
                CREATE TABLE IF NOT EXISTS rules (
                    id TEXT PRIMARY KEY,
                    domain TEXT NOT NULL,
                    school TEXT NOT NULL,
                    name TEXT NOT NULL,
                    premises_json TEXT NOT NULL,
                    conclusion_json TEXT NOT NULL,
                    exceptions_json TEXT NOT NULL DEFAULT '[]',
                    priority INTEGER NOT NULL DEFAULT 0,
                    implementation_status TEXT NOT NULL,
                    notes TEXT
                );
                CREATE TABLE IF NOT EXISTS rule_sources (
                    rule_id TEXT NOT NULL REFERENCES rules(id),
                    passage_id INTEGER NOT NULL REFERENCES passages(id),
                    relation TEXT NOT NULL,
                    quote TEXT NOT NULL,
                    confidence TEXT NOT NULL,
                    PRIMARY KEY(rule_id, passage_id, relation)
                );
                CREATE TABLE IF NOT EXISTS rule_conflicts (
                    rule_a TEXT NOT NULL REFERENCES rules(id),
                    rule_b TEXT NOT NULL REFERENCES rules(id),
                    conflict_type TEXT NOT NULL,
                    resolution_policy TEXT,
                    note TEXT,
                    PRIMARY KEY(rule_a, rule_b, conflict_type)
                );
                CREATE TABLE IF NOT EXISTS import_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    importer TEXT NOT NULL,
                    edition_id TEXT REFERENCES editions(id),
                    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    finished_at TEXT,
                    status TEXT NOT NULL,
                    source_count INTEGER NOT NULL DEFAULT 0,
                    passage_count INTEGER NOT NULL DEFAULT 0,
                    error TEXT
                );
                CREATE VIRTUAL TABLE IF NOT EXISTS passages_fts USING fts5(
                    text_original, text_normalized, volume, chapter, section,
                    content='passages', content_rowid='id', tokenize='unicode61'
                );
                CREATE TRIGGER IF NOT EXISTS passages_ai AFTER INSERT ON passages BEGIN
                    INSERT INTO passages_fts(rowid,text_original,text_normalized,volume,chapter,section)
                    VALUES(new.id,new.text_original,new.text_normalized,new.volume,new.chapter,new.section);
                END;
                CREATE TRIGGER IF NOT EXISTS passages_ad AFTER DELETE ON passages BEGIN
                    INSERT INTO passages_fts(passages_fts,rowid,text_original,text_normalized,volume,chapter,section)
                    VALUES('delete',old.id,old.text_original,old.text_normalized,old.volume,old.chapter,old.section);
                END;
                CREATE TRIGGER IF NOT EXISTS passages_au AFTER UPDATE ON passages BEGIN
                    INSERT INTO passages_fts(passages_fts,rowid,text_original,text_normalized,volume,chapter,section)
                    VALUES('delete',old.id,old.text_original,old.text_normalized,old.volume,old.chapter,old.section);
                    INSERT INTO passages_fts(rowid,text_original,text_normalized,volume,chapter,section)
                    VALUES(new.id,new.text_original,new.text_normalized,new.volume,new.chapter,new.section);
                END;
                """
            )
            conn.execute(
                "INSERT OR REPLACE INTO metadata(key,value) VALUES('schema_version',?)",
                (str(SCHEMA_VERSION),),
            )

    def upsert_work(self, record: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO works(id,title,author,dynasty,domains_json,description,canonicality)
                   VALUES(?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET title=excluded.title,author=excluded.author,
                   dynasty=excluded.dynasty,domains_json=excluded.domains_json,
                   description=excluded.description,canonicality=excluded.canonicality""",
                (
                    record["id"], record["title"], record.get("author"),
                    record.get("dynasty"), _json(record.get("domains", [])),
                    record.get("description"), record.get("canonicality", "reference"),
                ),
            )

    def upsert_edition(self, record: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO editions(id,work_id,label,source_url,source_kind,rights,
                   verification_status,bibliographic_note,content_sha256,retrieved_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET source_url=excluded.source_url,label=excluded.label,
                   source_kind=excluded.source_kind,rights=excluded.rights,
                   verification_status=excluded.verification_status,
                   bibliographic_note=excluded.bibliographic_note,
                   content_sha256=COALESCE(excluded.content_sha256,editions.content_sha256),
                   retrieved_at=COALESCE(excluded.retrieved_at,editions.retrieved_at)""",
                (
                    record["id"], record["work_id"], record["label"],
                    record["source_url"], record["source_kind"], record["rights"],
                    record["verification_status"], record.get("bibliographic_note"),
                    record.get("content_sha256"), record.get("retrieved_at"),
                ),
            )

    def add_passages(self, edition_id: str, passages: Iterable[dict[str, Any]]) -> int:
        inserted = 0
        with self.connect() as conn:
            for index, passage in enumerate(passages):
                # ``text_original`` is evidentiary data.  Whitespace may carry
                # layout meaning, so only use ``strip`` to test emptiness and
                # never write the stripped value back to the source field.
                original = str(passage["text_original"])
                if not original.strip():
                    continue
                normalized = str(
                    passage.get("text_normalized") or normalize_search_text(original)
                ).strip()
                cursor = conn.execute(
                    """INSERT OR IGNORE INTO passages(
                       edition_id,source_document_id,volume,chapter,section,page_locator,sequence_no,
                       text_original,text_normalized,editorial_note,text_sha256)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        edition_id, passage.get("source_document_id"),
                        passage.get("volume"), passage.get("chapter"),
                        passage.get("section"), passage.get("page_locator"),
                        passage.get("sequence_no", index), original, normalized,
                        passage.get("editorial_note"), _sha256(original),
                    ),
                )
                inserted += int(cursor.rowcount > 0)
        return inserted

    def replace_document_passages(
        self, edition_id: str, source_document_id: str, passages: Iterable[dict[str, Any]]
    ) -> int:
        """Reconcile one document without invalidating stable evidence links.

        Re-importing a revision must not delete and recreate an unchanged
        passage: rule evidence, annotations and variant records refer to the
        passage id.  Existing content hashes are therefore updated in place.
        Obsolete, unreferenced derived passages are removed; a passage carrying
        human or rule evidence is retained for audit instead of being silently
        destroyed.
        """
        prepared = list(passages)
        inserted = 0
        retained_ids: set[int] = set()
        with self.connect() as conn:
            for index, passage in enumerate(prepared):
                original = str(passage["text_original"])
                if not original.strip():
                    continue
                normalized = str(
                    passage.get("text_normalized") or normalize_search_text(original)
                )
                digest = _sha256(original)
                cursor = conn.execute(
                    """INSERT OR IGNORE INTO passages(
                       edition_id,source_document_id,volume,chapter,section,page_locator,sequence_no,
                       text_original,text_normalized,editorial_note,text_sha256)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        edition_id, source_document_id, passage.get("volume"),
                        passage.get("chapter"), passage.get("section"),
                        passage.get("page_locator"), passage.get("sequence_no", index),
                        original, normalized, passage.get("editorial_note"), digest,
                    ),
                )
                inserted += int(cursor.rowcount > 0)
                row = conn.execute(
                    "SELECT id FROM passages WHERE edition_id=? AND text_sha256=?",
                    (edition_id, digest),
                ).fetchone()
                if row is None:
                    raise RuntimeError("passage reconciliation failed")
                passage_id = int(row["id"])
                retained_ids.add(passage_id)
                # Keep the source bytes and identity stable while refreshing
                # segmentation metadata derived from this exact revision.
                conn.execute(
                    """UPDATE passages SET source_document_id=?,volume=?,chapter=?,section=?,
                       page_locator=?,sequence_no=?,text_normalized=?,editorial_note=? WHERE id=?""",
                    (
                        source_document_id, passage.get("volume"), passage.get("chapter"),
                        passage.get("section"), passage.get("page_locator"),
                        passage.get("sequence_no", index), normalized,
                        passage.get("editorial_note"), passage_id,
                    ),
                )

            old_ids = [
                int(row[0]) for row in conn.execute(
                    "SELECT id FROM passages WHERE source_document_id=?", (source_document_id,)
                ) if int(row[0]) not in retained_ids
            ]
            for passage_id in old_ids:
                protected = conn.execute(
                    """SELECT
                       EXISTS(SELECT 1 FROM rule_sources WHERE passage_id=?) OR
                       EXISTS(SELECT 1 FROM annotations WHERE passage_id=?) OR
                       EXISTS(SELECT 1 FROM variants WHERE passage_id=?)""",
                    (passage_id, passage_id, passage_id),
                ).fetchone()[0]
                if protected:
                    continue
                conn.execute("DELETE FROM passage_concepts WHERE passage_id=?", (passage_id,))
                conn.execute("DELETE FROM passages WHERE id=?", (passage_id,))
        return inserted

    def upsert_source_document(self, record: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO source_documents(
                   id,edition_id,source_url,document_kind,revision_id,revision_timestamp,
                   content_sha256,local_path,rights_verified)
                   VALUES(?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET revision_id=excluded.revision_id,
                   revision_timestamp=excluded.revision_timestamp,
                   content_sha256=COALESCE(excluded.content_sha256,source_documents.content_sha256),
                   local_path=COALESCE(excluded.local_path,source_documents.local_path),
                   rights_verified=excluded.rights_verified""",
                (
                    record["id"], record["edition_id"], record["source_url"],
                    record["document_kind"], record.get("revision_id"),
                    record.get("revision_timestamp"), record.get("content_sha256"),
                    record.get("local_path"), int(record.get("rights_verified", False)),
                ),
            )

    def upsert_rule(self, record: dict[str, Any]) -> None:
        """Store a conditional rule; conclusions are never treated as quotations."""
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO rules(id,domain,school,name,premises_json,conclusion_json,
                   exceptions_json,priority,implementation_status,notes)
                   VALUES(?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET domain=excluded.domain,school=excluded.school,
                   name=excluded.name,premises_json=excluded.premises_json,
                   conclusion_json=excluded.conclusion_json,
                   exceptions_json=excluded.exceptions_json,priority=excluded.priority,
                   implementation_status=excluded.implementation_status,notes=excluded.notes""",
                (
                    record["id"], record["domain"], record["school"], record["name"],
                    _json(record.get("premises", [])), _json(record.get("conclusion", {})),
                    _json(record.get("exceptions", [])), record.get("priority", 0),
                    record.get("implementation_status", "documented_not_implemented"),
                    record.get("notes"),
                ),
            )

    def link_rule_source(
        self,
        rule_id: str,
        passage_id: int,
        *,
        relation: str,
        quote: str,
        confidence: str,
    ) -> None:
        """Bind a rule to an exact quote after verifying it occurs in the passage."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT text_original FROM passages WHERE id=?", (passage_id,)
            ).fetchone()
            if row is None:
                raise ValueError(f"unknown passage: {passage_id}")
            if quote not in row["text_original"]:
                raise ValueError("rule quote must be an exact substring of text_original")
            conn.execute(
                """INSERT OR REPLACE INTO rule_sources(
                   rule_id,passage_id,relation,quote,confidence) VALUES(?,?,?,?,?)""",
                (rule_id, passage_id, relation, quote, confidence),
            )

    def add_concept(
        self, domain: str, name: str, *, parent_id: int | None = None,
        aliases: Iterable[str] = (),
    ) -> int:
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO concepts(domain,name,parent_id,aliases_json) VALUES(?,?,?,?)
                   ON CONFLICT(domain,name) DO UPDATE SET parent_id=excluded.parent_id,
                   aliases_json=excluded.aliases_json""",
                (domain, name, parent_id, _json(list(aliases))),
            )
            return int(conn.execute(
                "SELECT id FROM concepts WHERE domain=? AND name=?", (domain, name)
            ).fetchone()[0])

    def link_passage_concept(
        self, passage_id: int, concept_id: int, relation: str = "mentions"
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO passage_concepts(passage_id,concept_id,relation) VALUES(?,?,?)",
                (passage_id, concept_id, relation),
            )

    def link_rule_conflict(
        self, rule_a: str, rule_b: str, *, conflict_type: str,
        resolution_policy: str | None = None, note: str | None = None,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO rule_conflicts(
                   rule_a,rule_b,conflict_type,resolution_policy,note) VALUES(?,?,?,?,?)""",
                (rule_a, rule_b, conflict_type, resolution_policy, note),
            )

    def search(self, query: str, *, domain: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        query = query.strip()
        if not query:
            return []
        normalized_query = normalize_search_text(query)
        sql = """
            SELECT p.id,p.volume,p.chapter,p.section,p.page_locator,p.text_original,
                   e.id AS edition_id,e.label AS edition_label,
                   COALESCE(sd.source_url,e.source_url) AS source_url,
                   e.source_url AS edition_source_url,sd.revision_id,sd.revision_timestamp,
                   e.verification_status,
                   w.id AS work_id,w.title,w.author,w.dynasty,w.domains_json,
                   bm25(passages_fts) AS rank
            FROM passages_fts
            JOIN passages p ON p.id=passages_fts.rowid
            JOIN editions e ON e.id=p.edition_id
            LEFT JOIN source_documents sd ON sd.id=p.source_document_id
            JOIN works w ON w.id=e.work_id
            WHERE passages_fts MATCH ?
        """
        params: list[Any] = [normalized_query]
        if domain:
            sql += " AND w.domains_json LIKE ?"
            params.append(f'%"{domain}"%')
        sql += " ORDER BY rank LIMIT ?"
        params.append(limit)
        with self.connect() as conn:
            rows: list[dict[str, Any]] = []
            # unicode61 treats long unspaced CJK runs inconsistently. For CJK
            # queries, deterministic substring search is the authoritative path.
            if not re.search(r"[\u3400-\u9fff]", normalized_query):
                try:
                    rows = [dict(row) for row in conn.execute(sql, params)]
                except sqlite3.OperationalError:
                    rows = []
            # unicode61 does not reliably segment unspaced classical Chinese.
            # Exact substring fallback preserves recall and does not rewrite text.
            if rows:
                return rows
            like_sql = """
                SELECT p.id,p.volume,p.chapter,p.section,p.page_locator,p.text_original,
                       e.id AS edition_id,e.label AS edition_label,
                       COALESCE(sd.source_url,e.source_url) AS source_url,
                       e.source_url AS edition_source_url,sd.revision_id,sd.revision_timestamp,
                       e.verification_status,w.id AS work_id,w.title,w.author,w.dynasty,
                       w.domains_json,0.0 AS rank
                FROM passages p
                JOIN editions e ON e.id=p.edition_id
                LEFT JOIN source_documents sd ON sd.id=p.source_document_id
                JOIN works w ON w.id=e.work_id
                WHERE (p.text_original LIKE ? OR p.text_normalized LIKE ?)
            """
            like_params: list[Any] = [f"%{query}%", f"%{normalized_query}%"]
            if domain:
                like_sql += " AND w.domains_json LIKE ?"
                like_params.append(f'%"{domain}"%')
            like_sql += " ORDER BY p.sequence_no,p.id LIMIT ?"
            like_params.append(limit)
            return [dict(row) for row in conn.execute(like_sql, like_params)]

    def renormalize_passages(self) -> int:
        """Rebuild derived search text after a normalization upgrade."""
        updated = 0
        with self.connect() as conn:
            for row in conn.execute("SELECT id,text_original,text_normalized FROM passages"):
                normalized = normalize_search_text(row["text_original"])
                if normalized != row["text_normalized"]:
                    conn.execute(
                        "UPDATE passages SET text_normalized=? WHERE id=?",
                        (normalized, row["id"]),
                    )
                    updated += 1
        return updated

    def prune_empty_source_documents(self) -> int:
        """Remove source rows that own no independently retrievable passage.

        Wikisource overview pages often transclude the same text as their
        volume pages.  Edition-level content hashes already deduplicate those
        passages, so retaining an ownerless overview row would inflate source
        coverage without adding evidence.
        """
        with self.connect() as conn:
            cursor = conn.execute(
                """DELETE FROM source_documents
                   WHERE NOT EXISTS(
                       SELECT 1 FROM passages p WHERE p.source_document_id=source_documents.id
                   )""",
            )
            return max(cursor.rowcount, 0)

    def passage_context(self, passage_id: int, *, window: int = 1) -> dict[str, Any] | None:
        """Return a passage with neighboring paragraphs from the same edition/chapter."""
        with self.connect() as conn:
            target = conn.execute(
                """SELECT p.*,e.label AS edition_label,
                   COALESCE(sd.source_url,e.source_url) AS source_url,
                   e.source_url AS edition_source_url,sd.revision_id,sd.revision_timestamp,
                   w.title AS work_title
                   FROM passages p JOIN editions e ON e.id=p.edition_id
                   LEFT JOIN source_documents sd ON sd.id=p.source_document_id
                   JOIN works w ON w.id=e.work_id WHERE p.id=?""", (passage_id,)
            ).fetchone()
            if target is None:
                return None
            neighbors = conn.execute(
                """SELECT id,sequence_no,section,text_original FROM passages
                   WHERE edition_id=? AND chapter IS ? AND sequence_no BETWEEN ? AND ?
                   ORDER BY sequence_no,id""",
                (
                    target["edition_id"], target["chapter"],
                    target["sequence_no"] - window, target["sequence_no"] + window,
                ),
            ).fetchall()
            result = dict(target)
            result["context"] = [dict(row) for row in neighbors]
            return result

    def rule_evidence(self, rule_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            rule = conn.execute("SELECT * FROM rules WHERE id=?", (rule_id,)).fetchone()
            if rule is None:
                return None
            evidence = conn.execute(
                """SELECT rs.relation,rs.quote,rs.confidence,p.id AS passage_id,
                   p.volume,p.chapter,p.section,e.label AS edition_label,
                   COALESCE(sd.source_url,e.source_url) AS source_url,
                   e.source_url AS edition_source_url,sd.revision_id,sd.revision_timestamp,
                   w.title AS work_title
                   FROM rule_sources rs JOIN passages p ON p.id=rs.passage_id
                   JOIN editions e ON e.id=p.edition_id
                   LEFT JOIN source_documents sd ON sd.id=p.source_document_id
                   JOIN works w ON w.id=e.work_id
                   WHERE rs.rule_id=? ORDER BY p.id""", (rule_id,)
            ).fetchall()
            result = dict(rule)
            for field in ("premises_json", "conclusion_json", "exceptions_json"):
                result[field.removesuffix("_json")] = json.loads(result.pop(field))
            result["evidence"] = [dict(row) for row in evidence]
            conflicts = conn.execute(
                """SELECT rc.conflict_type,rc.resolution_policy,rc.note,
                   CASE WHEN rc.rule_a=? THEN rc.rule_b ELSE rc.rule_a END AS other_rule_id,
                   r.name AS other_rule_name
                   FROM rule_conflicts rc JOIN rules r ON r.id=(
                       CASE WHEN rc.rule_a=? THEN rc.rule_b ELSE rc.rule_a END)
                   WHERE rc.rule_a=? OR rc.rule_b=?""",
                (rule_id, rule_id, rule_id, rule_id),
            ).fetchall()
            result["conflicts"] = [dict(row) for row in conflicts]
            return result

    def list_rules(
        self, *, domain: str | None = None, implementation_status: str | None = None
    ) -> list[dict[str, Any]]:
        sql = "SELECT id,domain,school,name,priority,implementation_status,notes FROM rules WHERE 1=1"
        params: list[Any] = []
        if domain:
            sql += " AND domain=?"
            params.append(domain)
        if implementation_status:
            sql += " AND implementation_status=?"
            params.append(implementation_status)
        sql += " ORDER BY domain,priority DESC,id"
        with self.connect() as conn:
            return [dict(row) for row in conn.execute(sql, params)]

    def catalog(self, *, domain: str | None = None) -> list[dict[str, Any]]:
        sql = """
            SELECT w.id,w.title,w.author,w.dynasty,w.domains_json,w.canonicality,
                   e.id AS edition_id,e.label AS edition_label,e.source_url,
                   e.source_kind,e.rights,e.verification_status,
                   COUNT(DISTINCT sd.id) AS source_documents,
                   COUNT(DISTINCT p.id) AS passages
            FROM works w LEFT JOIN editions e ON e.work_id=w.id
            LEFT JOIN source_documents sd ON sd.edition_id=e.id
            LEFT JOIN passages p ON p.edition_id=e.id
            WHERE 1=1
        """
        params: list[Any] = []
        if domain:
            sql += " AND w.domains_json LIKE ?"
            params.append(f'%"{domain}"%')
        sql += " GROUP BY w.id,e.id ORDER BY w.title,e.id"
        with self.connect() as conn:
            rows = []
            for raw in conn.execute(sql, params):
                row = dict(raw)
                row["domains"] = json.loads(row.pop("domains_json"))
                rows.append(row)
            return rows

    def stats(self) -> dict[str, int]:
        with self.connect() as conn:
            return {
                table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in (
                    "works", "editions", "source_documents", "passages", "variants",
                    "concepts", "passage_concepts", "annotations", "rules", "rule_sources",
                    "rule_conflicts", "import_runs",
                )
            }

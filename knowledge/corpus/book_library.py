"""Whole-edition storage. Complete files are authoritative; chunks are only indexes.

Never infer completeness from passage counts. A book needs a reviewed inventory,
every expected unit, immutable source revisions and verifiable original bytes.
Directory completeness is NOT textual collation or algorithm validation.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .database import CorpusDatabase
from .normalization import normalize_search_text, normalize_fidelity_text, fidelity_search_aliases
from .textual_layers import textual_structure
from .reading_context import expand_unit, reader_link, reviewed_sections
from .annotation_boundaries import search_text, excluded_annotations

ROOT = Path(__file__).resolve().parent
DEFAULT_DATABASE = ROOT / "data" / "classics.sqlite3"
GENERIC_QUERY_TERMS = {"周易", "易经", "八字", "六爻", "紫微", "斗数", "奇门", "遁甲", "风水", "择日", "如何", "什么", "确定", "分析", "请问"}


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def verify_unit_record(row) -> None:
    """Check bytes and derived reading text, never just a separately stored hash."""
    for field, checksum in (("raw_text", "raw_sha256"), ("text_original", "text_sha256")):
        if digest(row[field]) != row[checksum]:
            raise ValueError("正文摘要不一致，停止阅读与引用")
    metadata = json.loads(row["source_metadata_json"])
    if "archived_html_sha256" in metadata:
        from .portable_witness import verify_text_witness
        verify_text_witness(row, metadata)
        return
    if "-kanripo-" in row["edition_id"]:
        from .import_books import reading_projection
        projected, metadata = reading_projection(row["raw_text"])
        if projected != row["text_original"] or metadata != json.loads(row["source_metadata_json"]):
            raise ValueError("阅读正文或定位与原始文件不一致，停止阅读与引用")
    from .pinned_ziwei import EDITION, verify_record
    if row['edition_id'] == EDITION:
        verify_record(row)
    from .pinned_zengshan import EDITION as ZENGSHAN, verify_record as verify_zengshan
    if row['edition_id'] == ZENGSHAN:
        verify_zengshan(row)


def search_form(text: str) -> str:
    # A derived index only: manuscript line breaks must not prevent phrase search.
    return "".join(normalize_search_text(text).split())


def initialize(conn) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS book_manifests (
            edition_id TEXT PRIMARY KEY REFERENCES editions(id),
            manifest_json TEXT NOT NULL,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS book_units (
            edition_id TEXT NOT NULL REFERENCES book_manifests(edition_id),
            unit_key TEXT NOT NULL,
            sequence_no INTEGER NOT NULL,
            title TEXT NOT NULL,
            source_url TEXT NOT NULL,
            revision TEXT NOT NULL,
            raw_text TEXT NOT NULL,
            raw_sha256 TEXT NOT NULL,
            text_original TEXT NOT NULL,
            text_sha256 TEXT NOT NULL,
            source_metadata_json TEXT NOT NULL,
            PRIMARY KEY(edition_id,unit_key)
        );
        CREATE TABLE IF NOT EXISTS book_chunks (
            edition_id TEXT NOT NULL,
            unit_key TEXT NOT NULL,
            start_offset INTEGER NOT NULL,
            end_offset INTEGER NOT NULL,
            text_normalized TEXT NOT NULL,
            PRIMARY KEY(edition_id,unit_key,start_offset),
            FOREIGN KEY(edition_id,unit_key) REFERENCES book_units(edition_id,unit_key)
        );
    """)


def segment(text: str, size: int = 700):
    """Lossless consecutive spans, including short verses and repeated phrases."""
    if size < 1:
        raise ValueError("chunk size must be positive")
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = max(text.rfind(c, start + size // 2, end) for c in "。；！？\n")
            if boundary >= start:
                end = boundary + 1
        yield start, end, text[start:end]
        start = end


class BookLibrary:
    def __init__(self, database: str | Path = DEFAULT_DATABASE):
        self.db = CorpusDatabase(database)

    def available(self) -> bool:
        if not self.db.path.exists():
            return False
        with self.db.connect() as conn:
            return conn.execute("SELECT 1 FROM sqlite_master WHERE name='book_manifests'").fetchone() is not None

    def register(self, manifest: dict[str, Any]) -> None:
        required = ("edition_id", "expected_units", "source_revision", "license", "license_evidence", "attribution")
        if any(not manifest.get(key) for key in required):
            raise ValueError("全书清单必须包含版本、预期篇章、固定修订与授权依据")
        keys = [unit["key"] for unit in manifest["expected_units"]]
        if len(keys) != len(set(keys)):
            raise ValueError("全书目录存在重复篇章标识")
        if not manifest.get("rights_verified"):
            raise ValueError("未确认再利用权限，不允许导入正文")
        with self.db.connect() as conn:
            initialize(conn)
            conn.execute("""INSERT INTO book_manifests(edition_id,manifest_json) VALUES(?,?)
                ON CONFLICT(edition_id) DO UPDATE SET manifest_json=excluded.manifest_json,
                updated_at=CURRENT_TIMESTAMP""", (manifest["edition_id"], json.dumps(manifest, ensure_ascii=False)))

    def put_unit(self, edition: str, key: str, *, raw_text: str, text: str,
                 source_url: str, revision: str, metadata: dict | None = None) -> None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT manifest_json FROM book_manifests WHERE edition_id=?", (edition,)).fetchone()
            if row is None:
                raise ValueError("请先登记全书目录")
            manifest = json.loads(row[0])
            inventory = {u["key"]: (i, u) for i, u in enumerate(manifest["expected_units"])}
            if key not in inventory or revision != manifest["source_revision"]:
                raise ValueError("正文不属于登记目录或固定修订")
            if not raw_text.strip() or not text.strip() or not source_url.startswith("https://"):
                raise ValueError("正文或来源无效")
            index, unit = inventory[key]
            conn.execute("""INSERT INTO book_units VALUES(?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(edition_id,unit_key) DO UPDATE SET sequence_no=excluded.sequence_no,
                title=excluded.title,source_url=excluded.source_url,revision=excluded.revision,
                raw_text=excluded.raw_text,raw_sha256=excluded.raw_sha256,text_original=excluded.text_original,
                text_sha256=excluded.text_sha256,source_metadata_json=excluded.source_metadata_json""",
                (edition, key, index, unit["title"], source_url, revision, raw_text, digest(raw_text),
                 text, digest(text), json.dumps(metadata or {}, ensure_ascii=False)))
            # Only this derived index is replaced. Original legacy evidence IDs are untouched.
            conn.execute("DELETE FROM book_chunks WHERE edition_id=? AND unit_key=?", (edition, key))
            conn.executemany("INSERT INTO book_chunks VALUES(?,?,?,?,?)",
                [(edition, key, start, end, search_form(chunk)) for start, end, chunk in segment(text)])

    def books(self, domain: str | None = None) -> list[dict]:
        if not self.available():
            return []
        with self.db.connect() as conn:
            rows = conn.execute("""SELECT b.manifest_json,e.label AS edition_label,e.verification_status,
                w.id AS work_id,w.title,w.author FROM book_manifests b
                JOIN editions e ON e.id=b.edition_id JOIN works w ON w.id=e.work_id ORDER BY w.title""").fetchall()
            result = []
            for row in rows:
                m = json.loads(row["manifest_json"])
                if domain and domain not in m.get("domains", []) and not m.get("global_core"):
                    continue
                units = [dict(u) for u in conn.execute("""SELECT unit_key,title,revision,length(text_original) AS characters,
                    raw_sha256,text_sha256 FROM book_units WHERE edition_id=? ORDER BY sequence_no""", (m["edition_id"],))]
                valid = {u["unit_key"] for u in units if u["characters"] and u["revision"] == m["source_revision"]}
                missing = [u for u in m["expected_units"] if u["key"] not in valid]
                complete = not missing and m.get("inventory_reviewed", False) and not m.get("known_gaps")
                electronic = not missing and bool(m.get('registered_electronic_text_complete'))
                result.append({**m, **{k: row[k] for k in ("edition_label", "verification_status", "work_id", "title", "author")},
                    "units": units, "expected_count": len(m["expected_units"]), "received_count": len(valid),
                    "missing_units": missing, "characters": sum(u["characters"] for u in units),
                    "inventory_complete": complete,
                    "registered_electronic_text_complete": electronic,
                    "status": "inventory_complete_collation_pending" if complete else
                        "electronic_text_complete_collation_pending" if electronic else "incomplete",
                    "status_label": "目录齐备·待逐页校勘" if complete else
                        "登记电子全文齐备·古刊全貌待核" if electronic else "未收齐或待核验"})
            return sorted(result, key=lambda b: (not b.get("global_core", False), b["title"]))

    def unit(self, edition: str, key: str, offset: int = 0, limit: int = 12000) -> dict | None:
        if not self.available():
            return None
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM book_units WHERE edition_id=? AND unit_key=?", (edition, key)).fetchone()
            if row is None:
                return None
            registered = conn.execute("SELECT manifest_json FROM book_manifests WHERE edition_id=?", (edition,)).fetchone()
            spec = json.loads(registered[0]) if registered else {}
            if (not spec.get("rights_verified") or row["revision"] != spec.get("source_revision")
                    or key not in {unit["key"] for unit in spec.get("expected_units", [])}):
                raise ValueError("阅读版本、授权或目录与登记不一致")
            verify_unit_record(row)
            text = row["text_original"]
            offset = max(0, min(offset, len(text)))
            end = min(offset + min(max(limit, 1), 30000), len(text))
            annotations = [note for note in excluded_annotations(edition, text)
                           if note['start'] < end and note['end'] > offset]
            return {k: row[k] for k in ("edition_id", "unit_key", "title", "source_url", "revision", "raw_sha256", "text_sha256")} | {
                "text_original": text[offset:end], "offset": offset, "next_offset": end if end < len(text) else None,
                "total_characters": len(text), "source_metadata": json.loads(row["source_metadata_json"]),
                "previous_offset": max(0, offset - min(max(limit, 1), 30000)) if offset else None,
                "context_complete": offset == 0 and end == len(text),
                "excluded_annotations": annotations,
                "annotation_note": ("本页含明确署名的现代增订按语。为保持电子传本原貌仍显示原字；这些按语不作为古籍作者原文进入引用和推理。" if annotations else ""),
                "textual_structure": textual_structure(edition, key, row["revision"], text),
                "sections": reviewed_sections(edition, key, row["revision"], text)}

    def meaning_contexts(self, keys, module, works):
        """Retrieve full reading windows; attach roles only after literal edition checks."""
        from .meaning_units import catalog_for, locate
        from .reviewed_sections import checked_section
        if self.db.path.resolve() != DEFAULT_DATABASE.resolve():
            return []
        menu, rows = catalog_for(module), {}
        for key in dict.fromkeys(keys):
            if key not in menu or (w := menu[key].source).work not in works:
                continue
            if w not in rows:
                rows[w] = (checked_section(w.unit) if not w.edition else
                           self.section_context(w.edition, w.unit, w.chapter) if w.chapter else
                           self.selected_context(w.edition, w.unit, budget=22000))
                rows[w]['meaning_marks'] = []
            rows[w]['meaning_marks'].append(locate(rows[w], key))
        return list(rows.values())

    def reviewed_contexts(self, query: str, module: str, works: list[str]) -> list[dict]:
        # This pinned scan collection belongs to the deployed corpus, not an
        # arbitrary user/import/test database. Never leak it into other stores.
        if self.db.path.resolve() != DEFAULT_DATABASE.resolve():
            return []
        from .reviewed_sections import search_sections
        return search_sections(query, module=module, work_ids=works)

    def linked_contexts(self, query: str, module: str, works: list[str]) -> list[dict]:
        if self.db.path.resolve() != DEFAULT_DATABASE.resolve() or module != 'date':
            return []
        from .linked_sections import date_contexts
        return date_contexts(self, query, works)

    def checked_context(self, hit: dict) -> dict:
        """Bind a retrieval window to intact, fixed-edition bytes, not to OCR drafts.

        This verifies storage integrity and offsets, NOT textual collation or
        whether a cited statement supports a particular interpretation.
        """
        if hit.get("eligible_for_rag") is False or not hit.get("unit_key"):
            raise ValueError("未核转录或旧摘录不能作为整书上下文")
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM book_units WHERE edition_id=? AND unit_key=?",
                (hit["edition_id"], hit["unit_key"])).fetchone()
            manifest = conn.execute("""SELECT b.manifest_json,e.label AS edition_label,e.verification_status,
                w.title AS work_title,w.id AS work_id FROM book_manifests b
                JOIN editions e ON e.id=b.edition_id JOIN works w ON w.id=e.work_id WHERE b.edition_id=?""",
                (hit["edition_id"],)).fetchone()
        if row is None or manifest is None:
            raise ValueError("未找到固定版本正文")
        spec = json.loads(manifest[0])
        if (row["revision"] != spec["source_revision"] or row["revision"] != hit.get("revision_id")
                or row["unit_key"] not in {u["key"] for u in spec["expected_units"]}
                or not spec.get("rights_verified")):
            raise ValueError("目录、授权或修订不一致")
        verify_unit_record(row)
        start, end = hit.get("context_start"), hit.get("context_end")
        if (type(start) is not int or type(end) is not int
                or not 0 <= start < end <= len(row["text_original"])
                or row["text_original"][start:end] != hit.get("context_original")):
            raise ValueError("检索上下文与原文位置不一致")
        sections = reviewed_sections(row["edition_id"], row["unit_key"], row["revision"], row["text_original"])
        selected = [s for s in sections if start <= s["start"] and s["end"] <= end]
        whole_unit = start == 0 and end == len(row["text_original"])
        whole_section = bool(selected and selected[0]["start"] == start and selected[-1]["end"] == end)
        return {**hit, "source_url": row["source_url"], "revision_id": row["revision"],
            "title": manifest["work_title"], "work_id": manifest["work_id"], "chapter": row["title"],
            "edition_label": manifest["edition_label"], "verification_status": manifest["verification_status"],
            "license": spec["license"], "attribution": spec["attribution"],
            "raw_sha256": row["raw_sha256"], "text_sha256": row["text_sha256"],
            "context_sha256": digest(hit["context_original"]), "integrity_checked": True,
            "text_status_note": spec.get('text_status_note', '固定电子正文，尚未逐页影印校勘') +
                (' 卷内另有明确署名的现代按语，保留电子见证原字，但不得作为古籍作者原文引用。'
                 if excluded_annotations(row['edition_id'], hit['context_original']) else ''),
            "excluded_annotations": excluded_annotations(row['edition_id'], hit['context_original']),
            "textual_structure": textual_structure(row["edition_id"], row["unit_key"], row["revision"], row["text_original"]),
            "context_complete": whole_unit, "section_complete": whole_section,
            "context_scope": "whole_unit" if whole_unit else "whole_section" if whole_section else "unit_window",
            "section_titles": [s["title"] for s in selected],
            "section_spans": [{k: s[k] for k in ("title", "start", "end", "boundary_review")} for s in selected],
            "context_scope_label": "完整篇卷正文" if whole_unit else "完整关联篇章" if whole_section else "卷内连续正文（非整卷）",
            "unit_characters": len(row["text_original"]), "omitted_before": start,
            "omitted_after": len(row["text_original"]) - end,
            "reader_href": reader_link(row["edition_id"], row["unit_key"], start)}

    def selected_context(self, edition: str, key: str, *, budget: int = 6000) -> dict:
        """Read a server-selected chapter by identity, not by fuzzy topic search.

        The selected page must still satisfy edition, inventory and byte checks.
        Selection is navigation, not evidence that the chapter answers a query.
        """
        book = next((b for b in self.books() if b["edition_id"] == edition), None)
        if not book or not book["inventory_complete"]:
            raise ValueError("所选篇目不属于目录齐备的固定版本")
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM book_units WHERE edition_id=? AND unit_key=?", (edition, key)).fetchone()
        if row is None:
            raise ValueError("所选篇目不存在")
        verify_unit_record(row)
        sections = reviewed_sections(edition, key, row["revision"], row["text_original"])
        context = expand_unit(row["text_original"], 0, 1, budget=budget, sections=sections)
        return self.checked_context({"id": f"book:{edition}:{key}:selected", "edition_id": edition, "unit_key": key,
            "revision_id": row["revision"], "inventory_complete": True, "book_status": book["status_label"],
            "global_core": book.get("global_core", False), **context})

    def section_context(self, edition: str, unit: str, title: str) -> dict:
        """Read an explicitly indexed complete section of a verified edition.

        Server-owned method requirements use this path; arbitrary headings or
        incomplete search windows must not be promoted to complete chapters.
        """
        with self.db.connect() as conn:
            row = conn.execute('SELECT * FROM book_units WHERE edition_id=? AND unit_key=?',
                               (edition, unit)).fetchone()
        if row is None:
            raise ValueError('所需篇章正文未登记')
        sections = reviewed_sections(edition, unit, row['revision'], row['text_original'])
        matched = [s for s in sections if s['title'] == title]
        if len(matched) != 1:
            raise ValueError('所需篇界未核对或正文版本不符')
        section = matched[0]
        start, end = section['start'], section['end']
        result = self.checked_context({'id': f'book:{edition}:{unit}:section:{title}',
            'edition_id': edition, 'unit_key': unit, 'revision_id': row['revision'],
            'context_start': start, 'context_end': end,
            'context_original': row['text_original'][start:end]})
        result.update(section_complete=True, context_scope='whole_section',
            context_scope_label='完整关联篇章（固定电子本篇界，非影印校勘）',
            section_titles=[title], boundary_review=section['boundary_review'])
        return result

    def coverage(self) -> dict:
        plan = json.loads((ROOT / "module_books.json").read_text(encoding="utf-8"))
        books = self.books()
        complete = {b["work_id"] for b in books if b["inventory_complete"]}
        electronic = complete | {b['work_id'] for b in books if b.get('registered_electronic_text_complete')}
        catalog = json.loads((ROOT / "source_catalog.json").read_text(encoding="utf-8"))
        titles = {w["id"]: w["title"] for w in catalog["works"]}
        titles.update({b["work_id"]: b["title"] for b in books})
        titles["ditiansui-renzhu"] = "滴天髓·任氏注文（须独立核本）"
        modules = []
        for module in plan["modules"]:
            required = module["required_works"]
            missing = [w for w in required if w not in complete]
            modules.append({**module, "missing_full_works": missing,
                "missing_full_work_titles": [titles.get(w, w) for w in missing],
                "missing_text_works": [w for w in required if w not in electronic],
                "missing_text_work_titles": [titles.get(w, w) for w in required if w not in electronic],
                "electronic_witness_pending_works": [w for w in required if w in electronic and w not in complete],
                "electronic_witness_pending_titles": [titles.get(w, w) for w in required if w in electronic and w not in complete],
                "registered_text_requirement_met": all(w in electronic for w in required),
                "features": [{**f, "missing_full_works": [w for w in f["works"] if w not in complete]}
                             for f in module.get("feature_requirements", [])],
                "book_requirement_met": not missing,
                "algorithm_verified": False})
        return {"core_works": plan["core_works"], "modules": modules,
            "book_count": len(books), "inventory_complete_count": sum(b["inventory_complete"] for b in books),
            "registered_text_complete_count": sum(b['inventory_complete'] or b.get('registered_electronic_text_complete', False) for b in books),
            "note": "目录齐备仅指该登记版本；不代表无讹脱、图版齐备、经注层次已校勘或算法已逐条实现。"}

    def module_support(self, module_id: str) -> dict | None:
        """Bibliography, not a fabricated proof of a chart or a legacy sentence."""
        coverage = self.coverage()
        module = next((m for m in coverage["modules"] if m["id"] == module_id), None)
        if module is None:
            return None
        required = set(module["required_works"]) | set(coverage["core_works"]) | set(module.get('reference_works', []))
        books = []
        for book in self.books():
            if book["work_id"] not in required:
                continue
            item = {k: book[k] for k in ("edition_id", "work_id", "title", "edition_label",
                "status_label", "inventory_complete", "received_count", "expected_count",
                "source_revision", "license", "attribution")}
            item.update(known_gaps=book.get("known_gaps", []), global_core=bool(book.get("global_core")))
            item["reader_href"] = reader_link(book["edition_id"], book["expected_units"][0]["key"])
            books.append(item)
        from .scan_library import ScanLibrary
        scans = [s for s in ScanLibrary().catalog() if set(s["works"]) & required]
        return {**module, "books": books, "scans": scans,
                "policy": "书目是研究依据入口，不等于此盘规则已验证；共通经典不替代专门术法全本。"}

    def daily_reading(self, ordinal: int) -> dict | None:
        """A transparent reading schedule, not a divination or auspice claim."""
        book = next((b for b in self.books("yijing") if b["work_id"] == "zhouyi"
                     and b["inventory_complete"]), None)
        if not book:
            return None
        index = (ordinal - 1) % len(book["expected_units"])
        unit = book["expected_units"][index]
        page = self.unit(book["edition_id"], unit["key"], limit=30000)
        from .daily_reader_guide import daily_reader_guide
        return {"title": book["title"], "chapter": unit["title"], "edition_id": book["edition_id"],
            "unit_key": unit["key"], "edition_label": book["edition_label"],
            "text_original": page["text_original"], "source_url": page["source_url"],
            "schedule_index": index + 1, "schedule_length": len(book["expected_units"]),
            "next_offset": page["next_offset"], "license": book["license"], "attribution": book["attribution"],
            "reading_guide": daily_reader_guide(book["edition_id"], unit["key"], page["text_original"]),
            "note": "按公历日期序号循环读完整经传，属于项目编排；不是占卜、每日卦象或个人吉凶判断。"}

    def search(self, terms: list[str], *, domain: str | None = None, limit: int = 4,
               core_only: bool = False, specialist_only: bool = False,
               context_budget: int = 12000, work_ids: list[str] | None = None) -> list[dict]:
        if limit <= 0:
            return []
        books = [b for b in self.books(domain) if (not core_only or b.get("global_core"))
                 and (not specialist_only or not b.get("global_core"))
                 and (work_ids is None or b['work_id'] in work_ids)]
        if not books:
            return []
        normalized = list(dict.fromkeys(''.join(normalize_fidelity_text(t).split()) for t in terms if len(t.strip()) >= 2))[:12]
        if not normalized:
            return []
        by_id = {b["edition_id"]: b for b in books}
        with self.db.connect() as conn:
            # SQLite instr treats user %/_ as literal characters, unlike LIKE.
            query_forms = list(dict.fromkeys(form for term in normalized for form in fidelity_search_aliases(term)))
            where = " OR ".join("instr(c.text_normalized,?)>0" for _ in query_forms)
            marks = ",".join("?" for _ in by_id)
            rows = conn.execute(f"""SELECT c.*,u.title AS chapter,u.source_url,u.revision,
                substr(u.text_original,c.start_offset+1,c.end_offset-c.start_offset) AS text_original
                FROM book_chunks c JOIN book_units u USING(edition_id,unit_key)
                WHERE c.edition_id IN ({marks}) AND ({where})""", [*by_id, *query_forms]).fetchall()
            source_cache = {}

            def source_context(row):
                key = (row["edition_id"], row["unit_key"])
                if key not in source_cache:
                    source = conn.execute("SELECT text_original FROM book_units WHERE edition_id=? AND unit_key=?", key).fetchone()[0]
                    sections = reviewed_sections(row["edition_id"], row["unit_key"], row["revision"], source)
                    source_cache[key] = (source, sections)
                return source_cache[key]

            ranked = []
            for row in rows:
                source, sections = source_context(row)
                compared = ''.join(normalize_fidelity_text(search_text(row['edition_id'], source,
                    row['start_offset'], row['end_offset'])).split())
                hits = [t for t in normalized if t in compared]
                if not hits:
                    continue
                specific_hits = [t for t in hits if t not in GENERIC_QUERY_TERMS]
                score = sum((0.3 if t in GENERIC_QUERY_TERMS else min(len(t), 8))
                            * (1 + min(compared.count(t), 3)) for t in hits) + len(specific_hits) ** 2 * 3
                book = by_id[row["edition_id"]]
                chapter = search_form(row["chapter"])
                score += sum(14 for t in normalized if t not in GENERIC_QUERY_TERMS and t in chapter)
                # A reviewed chapter heading outranks incidental repeated mentions
                # elsewhere. This changes retrieval priority, never source wording.
                source, sections = source_context(row)
                matching_sections = [s for s in sections
                    if s["start"] < row["end_offset"] and s["end"] > row["start_offset"]
                    and any(t in search_form(source[max(s["start"], row["start_offset"]):min(s["end"], row["end_offset"])]) for t in hits)]
                if book.get('context_prefer_sections') and not matching_sections:
                    continue  # A match only in the volume title is not a body chapter.
                section_titles = [search_form(s["title"]) for s in matching_sections]
                score += sum(14 for t in specific_hits if any(t in title for title in section_titles))
                if book.get('context_prefer_sections') and len(matching_sections) > 1:
                    # A 700-character index span can straddle two long chapters.
                    # Requiring both can exceed the budget and degrade to a cut
                    # window. Anchor to the best matching complete chapter;
                    # the next chapter remains independently searchable.
                    def chapter_match(section):
                        heading = search_form(section['title'])
                        overlap = search_form(source[max(section['start'], row['start_offset']):
                                                     min(section['end'], row['end_offset'])])
                        return sum(100 for term in specific_hits if term in heading) + sum(
                            min(overlap.count(term), 3) for term in specific_hits)
                    matching_sections = [max(matching_sections, key=chapter_match)]
                if any(term in chapter for term in ("提要", "目录", "目次", "原目", "考证", "御制", "进表")):
                    if not any(term in "".join(normalized) for term in ("提要", "目录", "目次", "原目", "考证", "御制", "进表")):
                        score -= 45
                if book["work_id"] == "zhouyi" and any(t in normalized for t in ("周易", "易经", "系辞", "说卦", "十翼")):
                    score += 25
                # An index chunk can begin before the matching heading. Anchor to
                # the matching part, so unrelated leading lines do not prevent
                # expansion to the whole reviewed section.
                anchor_start = max(row["start_offset"], matching_sections[0]["start"]) if matching_sections else row["start_offset"]
                anchor_end = min(row["end_offset"], matching_sections[-1]["end"]) if matching_sections else row["end_offset"]
                ranked.append((score, row, book, anchor_start, anchor_end))
            ranked.sort(key=lambda r: (-r[0], r[1]["edition_id"], r[1]["unit_key"], r[1]["start_offset"]))
            result = []
            seen_units: dict[tuple, int] = {}
            for score, row, book, anchor_start, anchor_end in ranked:
                unit_key = (row["edition_id"], row["unit_key"])
                if seen_units.get(unit_key, 0) >= 2:
                    continue
                source, sections = source_context(row)
                context = expand_unit(source, anchor_start, anchor_end,
                    budget=max(context_budget, min(book.get('minimum_chapter_budget', 0), 30000)),
                    sections=sections, prefer_sections=book.get('context_prefer_sections', False))
                # Several chunks from one short unit expand to the same complete text.
                if any(r["edition_id"] == row["edition_id"] and r["unit_key"] == row["unit_key"]
                       and r["context_start"] == context["context_start"] and r["context_end"] == context["context_end"]
                       for r in result):
                    continue
                result.append({"id": f"book:{row['edition_id']}:{row['unit_key']}:{row['start_offset']}",
                    "title": book["title"], "work_id": book["work_id"], "edition_id": row["edition_id"],
                    "edition_label": book["edition_label"], "verification_status": book["verification_status"],
                    "chapter": row["chapter"], "unit_key": row["unit_key"], "source_url": row["source_url"],
                    "revision_id": row["revision"], "text_original": row["text_original"],
                    "text_status_note": book.get('text_status_note', '固定电子正文，尚未逐页影印校勘'),
                    **context, "start_offset": row["start_offset"], "end_offset": row["end_offset"], "score": score,
                    "inventory_complete": book["inventory_complete"], "book_status": book["status_label"],
                    "global_core": book.get("global_core", False),
                    "reader_url": f"/api/v1/knowledge/corpus/books/{row['edition_id']}/units/{row['unit_key']}?offset={context['context_start']}",
                    "reader_href": reader_link(row["edition_id"], row["unit_key"], context["context_start"]),
                    "license": book["license"], "attribution": book["attribution"]})
                # Duplicate chunks must not consume the unit's result quota.
                seen_units[unit_key] = seen_units.get(unit_key, 0) + 1
                if len(result) >= limit:
                    break
            return result

    def validate(self) -> list[dict]:
        failures = []
        if not self.available():
            return failures
        with self.db.connect() as conn:
            for row in conn.execute("SELECT * FROM book_units"):
                ident = {"edition_id": row["edition_id"], "unit_key": row["unit_key"]}
                try:
                    verify_unit_record(row)
                except (ValueError, TypeError):
                    failures.append({**ident, "check": "raw_reading_projection"})
                for field, checksum in (("raw_text", "raw_sha256"), ("text_original", "text_sha256")):
                    if digest(row[field]) != row[checksum]:
                        failures.append({**ident, "check": checksum})
                cursor = 0
                for chunk in conn.execute("SELECT * FROM book_chunks WHERE edition_id=? AND unit_key=? ORDER BY start_offset",
                                          (row["edition_id"], row["unit_key"])):
                    if chunk["start_offset"] != cursor or chunk["end_offset"] <= cursor or chunk["text_normalized"] != search_form(row["text_original"][chunk["start_offset"]:chunk["end_offset"]]):
                        failures.append({**ident, "check": "lossless_index"})
                    cursor = chunk["end_offset"]
                if cursor != len(row["text_original"]):
                    failures.append({**ident, "check": "unindexed_text"})
        return failures

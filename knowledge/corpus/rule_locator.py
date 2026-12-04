"""Cross-edition comparison candidates, never silently rebound primary evidence."""
from functools import lru_cache

from .book_library import verify_unit_record
from .normalization import normalize_search_text
from .reading_context import reader_link
from .comparison_glyphs import comparison_text, comparison_notes


@lru_cache(maxsize=8192)
def _character(value):
    return "".join(c for c in normalize_search_text(value) if c.isalnum())


def folded_with_offsets(text):
    chars, offsets = [], []
    for offset, value in enumerate(comparison_text(text)):
        folded = _character(value)
        chars.extend(folded)
        offsets.extend([offset] * len(folded))
    return "".join(chars), offsets


class RuleBookLocator:
    def __init__(self, library):
        self.library = library
        self._works = {}

    def _units(self, work_id):
        if not self.library.available():
            return []
        if work_id not in self._works:
            books = {b["edition_id"]: b for b in self.library.books() if b["work_id"] == work_id}
            result = []
            with self.library.db.connect() as conn:
                rows = conn.execute("""SELECT u.* FROM book_units u JOIN editions e ON e.id=u.edition_id
                    WHERE e.work_id=? ORDER BY u.edition_id,u.sequence_no""", (work_id,)).fetchall()
            for row in rows:
                book = books.get(row["edition_id"])
                if (not book or not book.get("rights_verified") or row["revision"] != book["source_revision"]
                        or row["unit_key"] not in {unit["key"] for unit in book["expected_units"]}):
                    raise ValueError("全书版本或授权不符")
                verify_unit_record(row)
                folded, offsets = folded_with_offsets(row["text_original"])
                result.append((dict(row), book, folded, offsets))
            self._works[work_id] = result
        return self._works[work_id]

    def locate(self, witness):
        base = {"status": "not_located", "matches": [], "match_count": 0,
                "collation_verified": False, "rule_application_verified": False,
                "note": "只为同书异版对读定位；不改旧引文，不自动换绑底本，不据匹配判定规则已验证。"}
        query, _ = folded_with_offsets(witness.get("quote", ""))
        if len(query) < 8:
            return {**base, "status": "query_too_short"}
        try:
            with self.library.db.connect() as conn:
                source = conn.execute("""SELECT p.text_original,p.edition_id,e.work_id FROM passages p
                    JOIN editions e ON e.id=p.edition_id WHERE p.id=?""", (witness["passage_id"],)).fetchone()
            if not source or witness["quote"] not in source["text_original"]:
                raise ValueError("旧段落证据不符")
            units = self._units(source["work_id"])
            if not units:
                return {**base, "status": "whole_edition_missing"}
            matches, count = [], 0
            for row, book, folded, offsets in units:
                cursor = 0
                while (position := folded.find(query, cursor)) >= 0:
                    cursor = position + 1
                    count += 1
                    if len(matches) >= 8:
                        continue
                    start, end = offsets[position], offsets[position + len(query) - 1] + 1
                    original = row["text_original"][start:end]
                    matches.append({"edition_id": row["edition_id"], "unit_key": row["unit_key"],
                        "title": book["title"], "edition_label": book["edition_label"], "chapter": row["title"],
                        "revision": row["revision"], "text_sha256": row["text_sha256"],
                        "start": start, "end": end, "text_original": original,
                        "comparison_glyphs": comparison_notes(original) + comparison_notes(witness["quote"]),
                        "match_kind": "verbatim" if original == witness["quote"] else "character_form_candidate",
                        "same_edition": row["edition_id"] == source["edition_id"],
                        "reader_href": reader_link(row["edition_id"], row["unit_key"], max(0, start - 160)),
                        "inventory_complete": book["inventory_complete"]})
            return {**base, "status": "located_for_comparison" if count else "not_located", "matches": matches,
                    "match_count": count, "ambiguous": count > 1, "omitted_matches": max(0, count - len(matches))}
        except (ValueError, TypeError, KeyError):
            return {**base, "status": "integrity_failed", "note": "原文或版本完整性检查未通过；未提供对读位置。"}

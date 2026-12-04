"""Expand an index hit to a whole source unit, with honest budget boundaries.

Offsets are Unicode code points in the unchanged reading projection. A long
volume window is never called a complete chapter. No generated text repairs gaps.
"""
from urllib.parse import urlencode
import hashlib
import json
from pathlib import Path
import re


def reviewed_sections(edition: str, unit: str, revision: str, text: str) -> list[dict]:
    from .pinned_ziwei import EDITION, sections_for_text
    if edition == EDITION:
        return sections_for_text(unit, revision, text)
    from .pinned_zengshan import EDITION as ZENGSHAN, sections_for_text as zengshan_sections
    if edition == ZENGSHAN:
        return zengshan_sections(unit, revision, text)
    inventory = json.loads((Path(__file__).with_name("section_inventory.json")).read_text(encoding="utf-8"))
    spec = next((s for s in inventory["units"] if s["edition_id"] == edition and s["unit_key"] == unit), None)
    if not spec or spec["revision"] != revision or hashlib.sha256(text.encode("utf-8")).hexdigest() != spec["text_sha256"]:
        return []
    if 'bounded_sections' in spec:
        result = []
        for entry in spec['bounded_sections']:
            boundaries = [list(re.finditer(r"^[ \u3000]+" + re.escape(title) + r"(?=[(\r\n]|$)", text, re.MULTILINE))
                          for title in (entry['title'], entry['next_heading'])]
            if any(len(matches) != 1 for matches in boundaries):
                return []
            start, end = (matches[0].start() for matches in boundaries)
            if start >= end or (result and start < result[-1]['end']):
                return []
            result.append({'title': entry['title'], 'start': start, 'end': end, 'boundary_review': spec['boundary_review']})
        return result
    starts = []
    for title in spec["headings"]:
        matches = list(re.finditer(r"^[ \u3000]+" + re.escape(title) + r"(?=[(\r\n]|$)", text, re.MULTILINE))
        if len(matches) != 1:
            return []  # ambiguous boundaries must fail closed, never guess
        starts.append(matches[0].start())
    if starts != sorted(set(starts)):
        return []
    return [{"title": title, "start": starts[i], "end": starts[i + 1] if i + 1 < len(starts) else len(text),
             "boundary_review": spec["boundary_review"]} for i, title in enumerate(spec["headings"])]


def reader_link(edition: str, unit: str = "", offset: int = 0) -> str:
    return "/knowledge?" + urlencode({"edition": edition, "unit": unit, "offset": offset})


def passage_link(source, start, end):
    if source.get('reviewed_section_id'):
        if source.get('meaning_marks'):
            return '/knowledge?' + urlencode({'reviewed':source['reviewed_section_id'],'start':start,'end':end,
                                               'revision':source['text_sha256']})
        return source['reader_href']
    href = reader_link(source['edition_id'], source['unit_key'], start)
    if source.get('meaning_marks') and source.get('text_sha256'):
        href += '&' + urlencode({'start': start, 'end': end, 'revision': source['text_sha256']})
    return href


def expand_unit(text: str, hit_start: int, hit_end: int, *, budget: int = 12000, sections: list[dict] | None = None, prefer_sections=False) -> dict:
    budget = max(1, min(int(budget), 30000))
    total = len(text)
    hit_start = max(0, min(hit_start, total))
    hit_end = max(hit_start, min(hit_end, total))
    selected = [s for s in (sections or []) if s["start"] < hit_end and s["end"] > hit_start]
    section_complete = False
    if (prefer_sections and selected and selected[0]['start'] <= hit_start
            and selected[-1]['end'] >= hit_end and selected[-1]['end'] - selected[0]['start'] <= budget):
        start, end = selected[0]['start'], selected[-1]['end']
        section_complete = True
    elif total <= budget:
        start, end = 0, total
    elif selected and selected[0]["start"] <= hit_start and selected[-1]["end"] >= hit_end and selected[-1]["end"] - selected[0]["start"] <= budget:
        start, end = selected[0]["start"], selected[-1]["end"]
        section_complete = True
    else:
        start = max(0, min(hit_start - budget // 3, total - budget))
        end = min(total, start + budget)
        # Prefer manuscript line boundaries without discarding the match.
        boundary = text.find("\n", start, min(hit_start, start + 300))
        if start and boundary >= 0:
            start = boundary + 1
        boundary = text.rfind("\n", max(hit_end, end - 300), end)
        if end < total and boundary >= 0:
            end = boundary + 1
    complete = start == 0 and end == total
    return {
        "context_original": text[start:end], "context_start": start, "context_end": end,
        "context_scope": "whole_unit" if complete else "whole_section" if section_complete else "unit_window",
        "context_scope_label": "完整篇卷正文" if complete else "完整关联篇章（原题头篇界）" if section_complete else "卷内连续正文（非整卷）",
        "section_complete": section_complete, "section_titles": [s["title"] for s in selected],
        "context_complete": complete, "unit_characters": total,
        "omitted_before": start, "omitted_after": total - end,
        "next_offset": end if end < total else None,
    }

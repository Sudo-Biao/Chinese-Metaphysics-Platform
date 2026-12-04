"""Explicitly reviewed whole chapters from archived scans, not promoted OCR.

Separate from full-edition completeness. The manifest is code-reviewed and
hash-pinned; scan bytes and rights must still validate at read time. A model
request can search these chapters but cannot register or amend one.
"""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode

from .normalization import normalize_fidelity_text
from .scan_library import ScanLibrary, _file_digest

ROOT = Path(__file__).resolve().parent
MANIFEST_SHA256 = "8809543239bcaeb6f75f7cf61ad7eb962a5abb984647b466c416e50e40f6a427"
ADDITIONAL_MANIFESTS = {
    "reviewed_dayounian.json": "1444eab98ceb5a03782c1b86a2c298a7907c5624d1db2108453f0b4e1c96fd37",
    "reviewed_yangzhai_menzhu.json": "c6ebffb3e2076f240efca57afb9a0ea93fa130cbe4b27670f97a90fae2dbde9e",
    "reviewed_liuyao_method_boundaries.json": "8a5b9ef1e2e063f87d71afc5ca66fa67fa667aacd11316ad6702aa0927d0a61b",
    "reviewed_yangzhai_layers.json": "a68a40d2dc8023ba478b01dfde75b623174b4146132821a1b44fd90b9d88b783",
    "reviewed_qimen_sections.json": "43e863b2b27f5109b2b7b4fc36ae53559ca4e6891d4f682eb99afa1c3c951856",
    "reviewed_sanming_sections.json": "47170cce78a7791e53e1c69660ded96f1787b6b44958a8f8faf04ad09067cca7",
    "reviewed_ziping_pianguan.json": "987823e32256945bbf81458ca687105bf1b871482aed5d98c2a0ab5097dcc525",
    "reviewed_bazhai_dialogues.json": "a0f6d5b5dd674fb67699154749a4b1f7a6397601e6c18d5a6d3118a57ab6eae4",
}


def catalog():
    raw = (ROOT / "reviewed_sections.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError("篇章校录清单变化，须重新复核，不自动采用")
    value = json.loads(raw)
    for section in value['sections']:
        section['_manifest_sha256'] = MANIFEST_SHA256
        section['_policy'] = value['policy']
    for filename, expected in ADDITIONAL_MANIFESTS.items():
        extra_raw = (ROOT / filename).read_bytes()
        if hashlib.sha256(extra_raw).hexdigest() != expected:
            raise ValueError("篇章校录清单变化，须重新复核，不自动采用")
        extra = json.loads(extra_raw)
        value['sections'].extend({**s, '_manifest_sha256': expected, '_policy': extra['policy']} for s in extra['sections'])
    value['policy'] = '各项独立标明版本、正文篇界及附图缺项；助手目视复核不是全书校勘或专家认证。'
    return value


def text_receipt(section):
    # All fields derive from a code-pinned transcription manifest. No OCR
    # draft or arbitrary PDF can enter this path by adding a receipt.
    return {"manifest": section["_manifest_sha256"], "source": section["source_sha256"],
            "text": hashlib.sha256(section["text"].encode()).hexdigest(),
            "source_id": section["source_id"], "file_key": section["file_key"]}


def checked_section(section_id):
    manifest = catalog()
    section = next((s for s in manifest["sections"] if s["id"] == section_id), None)
    if section is None:
        raise KeyError("未知校录篇章")
    scans = ScanLibrary()
    source = next(s for s in scans.sources() if s["id"] == section["source_id"])
    file = next(f for f in source["files"] if f["key"] == section["file_key"])
    if not source.get("rights_verified") or section["work_id"] not in source["works"]:
        raise ValueError("底本授权或作品对应未核")
    path = scans.file_path(source["id"], file["key"])
    try:
        stat = path.stat()
    except FileNotFoundError:
        # Only the text-only release has publication receipts. A present but
        # changed PDF must always fail, never fall back to a receipt.
        receipts = json.loads((ROOT / "public_seed/reviewed-witnesses.json").read_bytes())
        if receipts.get(section_id) != text_receipt(section):
            raise ValueError("本篇没有与固定转录和底本相符的发布校验记录")
        local_scan = False
    else:
        if _file_digest(str(path), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns) != section["source_sha256"]:
            raise ValueError("影印底本摘要改变，不能沿用篇章校录")
        local_scan = True
    text = section["text"]
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    from .reviewed_diagrams import checked_diagrams
    diagrams = checked_diagrams(section_id, section['source_sha256'])
    return {"id": "reviewed:" + section_id, "reviewed_section_id": section_id,
            "edition_id": source["id"] + "-reviewed-sections", "unit_key": section_id,
            "title": section["title"], "chapter": section["chapter"], "work_id": section["work_id"],
            "edition_label": source["edition_label"], "source_url": file["url"], "source_sha256": section["source_sha256"],
            "revision_id": section['_manifest_sha256'], "text_sha256": digest, "context_sha256": digest,
            "context_original": text, "text_original": text, "context_start": 0, "context_end": len(text),
            "unit_characters": len(text), "context_complete": False, "section_complete": section.get('section_complete', True),
            "context_scope": ("reviewed_bounded_unit" if section.get('bounded_unit') else
                              "reviewed_whole_section" if section.get('section_complete', True) else 'reviewed_commentary_text'),
            **({"bounded_unit": section['bounded_unit']} if section.get('bounded_unit') else {}),
            "context_scope_label": section.get('scope_label', "影印复核完整篇章（非全书校勘）"),
            "section_titles": [section["chapter"]], "omitted_before": 0, "omitted_after": 0,
            "inventory_complete": False, "book_collation_complete": False, "expert_review": False,
            "integrity_checked": True, "eligible_for_rag": True, "global_core": False,
            "verification_status": "assistant_visual_chapter_review_not_expert_certification",
            "text_status_note": section['_policy'] + ("" if local_scan else " 本包只含文字。底本文件摘要在发布时核对；当前按已固定的转录逐字校验，可循公开链接对照原页。"),
            "local_scan_available": local_scan, "boundary_review": section["boundary"],
            "variant_notes": section.get('variant_notes', []),
            "transcription_corrections": section.get('transcription_corrections', []),
            "layout_scope": section.get('layout_scope', {}),
            "commentary_text_complete": section.get('commentary_text_complete', False),
            "illustrations": diagrams, "illustrations_transcribed": diagrams is not None,
            "pdf_pages": section["pdf_pages"], "printed_leaves": section["printed_leaves"],
            "reader_href": "/knowledge?" + urlencode({"reviewed": section_id}),
            "scan_href": f"/api/v1/knowledge/corpus/scans/{source['id']}/files/{file['key']}" if local_scan else None,
            "license": source["rights"], "attribution": section.get('attribution', "国图藏本；1926年文明书局刊，秦慎安校勘；本项目助手逐列转录复核")}


def search_sections(query, *, module, work_ids):
    if module not in ('bazi', 'qimen', 'yangzhai', 'liuyao', 'fengshui'):
        return []
    normalized = normalize_fidelity_text(query)
    selected = [s for s in catalog()["sections"] if s["work_id"] in work_ids and module in s.get('modules', ['bazi'])
                and any(normalize_fidelity_text(topic) in normalized for topic in s["topics"])]
    return [checked_section(s["id"]) for s in selected]

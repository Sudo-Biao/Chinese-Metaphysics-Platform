"""Truthful presentation contract for classical-text-derived statements.

Attribution to a work is not proof of a verbatim quotation.  Until a statement
is bound to a collated corpus passage, the UI must identify it as an
unverified attributed excerpt, a modern paraphrase, or a project synthesis.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List


ROLE_LABELS = {
    "attributed_excerpt_unverified": "传本归属待核",
    "traditional_commentary_unverified": "传统注文归属待核",
    "modern_paraphrase": "现代整理释义",
    "project_synthesis": "项目推导",
    "verified_verbatim": "已核古籍原文",
}


def _infer_role(statement: Dict[str, Any]) -> str:
    source = str(statement.get("source") or "")
    topic = str(statement.get("topic") or "")
    if source == "紫微格局" or not source.startswith("《"):
        return "project_synthesis"
    if source == "《滴天髓》" and topic == "十干原文":
        return "attributed_excerpt_unverified"
    if "任注" in source:
        return "traditional_commentary_unverified"
    if topic == "经典断语":
        return "attributed_excerpt_unverified"
    return "modern_paraphrase"


def enrich_classical_statements(statements: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Add evidence metadata while preserving existing consumer fields."""
    enriched: List[Dict[str, Any]] = []
    for raw in statements:
        statement = dict(raw)
        role = statement.get("text_role") or _infer_role(statement)
        source_work = statement.get("source_work") or statement.get("source") or ""
        verified = role == "verified_verbatim"
        statement.update({
            "source_work": source_work,
            "text_role": role,
            "text_role_label": ROLE_LABELS.get(role, role),
            "source_status": "collated_passage_verified" if verified else "requires_edition_and_passage_collation",
            "is_verified_verbatim": verified,
            "display_source": source_work if verified else f"据{source_work}相关材料整理" if source_work else "项目整理",
            "citation": {
                "edition_id": statement.get("edition_id"),
                "passage_id": statement.get("passage_id"),
                "locator": statement.get("locator"),
                "verification": "verified" if verified else "unverified",
            },
        })
        enriched.append(statement)
    return enriched


def build_statement_bundle(statements: Iterable[Dict[str, Any]], *, module_id: str | None = None) -> Dict[str, Any]:
    items = enrich_classical_statements(statements)
    bundle = {
        "available": bool(items),
        "count": len(items),
        "statements": items,
        "evidence_policy": {
            "verified_verbatim_count": sum(1 for item in items if item["is_verified_verbatim"]),
            "unverified_count": sum(1 for item in items if not item["is_verified_verbatim"]),
            "rule": "未绑定校勘版本与正文段落的内容不得标为古籍逐字原文",
        },
    }
    if module_id:
        from knowledge.corpus.book_library import BookLibrary
        try:
            support = BookLibrary().module_support(module_id)
            bundle["full_book_support"] = support
            works = {"《穷通宝鉴》": "qiongtong-baojian", "《滴天髓》": "ditiansui",
                     "《滴天髓·任注》": "ditiansui-renzhu", "《子平真诠》": "ziping-zhenquan",
                     "《紫微斗数全书》": "ziwei-quanshu"}
            for item in items:
                work = works.get(item.get("source"))
                if not work or not support:
                    continue
                books = [b for b in support["books"] if b["work_id"] == work]
                item["source_fulltext"] = {"work_id": work,
                    "inventory_complete": any(b["inventory_complete"] for b in books),
                    "reader_hrefs": [b["reader_href"] for b in books],
                    "note": "全书入库不能反向证明这条整理释义已经逐句校勘。"}
        except Exception as exc:
            from core.log import log_failure
            log_failure(module_id, "whole_book_support", exc)
            bundle["full_book_support"] = {"available": False, "error": "全书依据读取失败，不能据旧断语声称全本支撑。"}
    return bundle

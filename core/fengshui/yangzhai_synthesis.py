"""阳宅三要条件合参；门主灶关系不采用权重加减。"""
from typing import Any, Dict

def synthesize_zhaixiang(result: Dict[str, Any]) -> Dict[str, Any]:
    decision = result.get("decision") or {}
    if not decision:
        return {"available": False}
    factors = [{"module": r["label"], "factor": f"{r['from']}{r['to']}·{r['younian']}",
                "polarity": "中", "weight": 0, "note": r["judgment"],
                "condition": r} for r in (result.get("relations") or {}).values()]
    if (result.get("mingua_match") or {}).get("available"):
        factors.append({"module": "命卦相配", "factor": "生命福元另参", "polarity": "中", "weight": 0,
                        "note": result["mingua_match"].get("summary", "") + "与门主灶两套关系同时保留，不以命卦加分覆盖门主灶相克。", "condition": result["mingua_match"]})
    return {"available": True, "diagnostic_only": True, "grade": result["grade"],
            "decision": decision, "factors": factors, "composite_score": None,
            "composite_label": decision["label"], "composite_desc": decision["reason"],
            "chain_text": " → ".join(f["note"] for f in factors)}

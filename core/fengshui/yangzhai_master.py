"""阳宅总论：保留本法条件与独立时间层，不跨方法加权定宅运。"""
from core.answer_contract import finalize_master_synthesis
from .yangzhai_synthesis import synthesize_zhaixiang
from .temporal_context import temporal_dimensions


def build_yangzhai_master_synthesis(result):
    data = result
    synthesis = synthesize_zhaixiang(data)
    if not synthesis.get("available"):
        return {"available": False}
    decision = synthesis["decision"]
    dims = [{"dim": f["module"], "quality": "中", "verdict": f["factor"] + "：" + f["note"],
             "conditions": f.get("condition", {})} for f in synthesis["factors"]]
    dims.extend(temporal_dimensions(data, "yangzhai"))
    return finalize_master_synthesis({
        "available": True, "diagnostic_only": True, "overall_quality": "中",
        "decision_model": {**decision, "status_label": decision["label"]},
        "headline": decision["reason"], "dimension_verdicts": dims,
        "integrated_paragraphs": [d["verdict"] for d in dims],
        "master_advice": "；".join(decision["pending"]), "house_type": data.get("house_type", ""),
        "sitting": data.get("sitting_mountain", ""), "facing": data.get("facing_mountain", ""),
        "grade": synthesis.get("grade", decision["label"]),
    }, "yangzhai")

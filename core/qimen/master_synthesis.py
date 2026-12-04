"""奇门总解读保留用神、主客、宫层和起局时间，不以宫分差判成败。"""
from core.answer_contract import finalize_master_synthesis
from core.calendar.reading_context import moment_context, shichen_window


def build_qimen_master_synthesis(result):
    ys = result.get("yong_shen") or {}
    if not ys and not result.get("ju_type"):
        return {"available": False}
    purpose = result.get("purpose") or result.get("question", "")
    decision = ys.get("decision_model") or {"type": "conditional_rule_graph", "status_label": "按用事核验主客与宫层",
        "established": False, "reason": ys.get("verdict") or "用神定位后核验主客、旺相、门迫、空墓刑与制化；不据门星标签累计分数定成败。"}
    dims = [{"dim": "用神落宫", "quality": "中",
             "verdict": ys.get("name", "") + "；落" + ys.get("palace", "未定位"),
             "selection": {k: ys.get(k) for k in ("type", "marker", "selection_status", "other_palace", "participants")}}]
    dims.extend({"dim": d["dim"], "quality": "中", "verdict": d["text"]} for d in ys.get("judgment_dimensions", []))
    current, _ = moment_context(result.get("datetime"))
    dims.append(current)
    paras = [d["verdict"] for d in dims]
    if result.get("datetime"):
        paras.append(shichen_window(result["datetime"]))
    return finalize_master_synthesis({
        "available": True, "diagnostic_only": True, "decision_model": decision,
        "headline": decision.get("reason", ""), "overall_quality": "中", "purpose": purpose,
        "ju": f"{result.get('ju_type', '')}{result.get('ju_number', '')}局·{result.get('jieqi', '')}{result.get('yuan', '')}",
        "dimension_verdicts": dims, "integrated_paragraphs": paras,
        "master_advice": "依本局核对取用宫及相关宫的具体条件；起局时辰不等于事情的期限，不据盘面保证诉讼胜负、寻人结果或疾病轻重。",
        "methodology": result.get("methodology", {}),
    }, "qimen", purpose)

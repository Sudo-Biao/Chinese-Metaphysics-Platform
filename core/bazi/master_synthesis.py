"""八字汇总只消费本命条件、分域分析及岁运记录，不再平均吉凶标签。"""
from core.answer_contract import finalize_master_synthesis
from core.calendar.reading_context import moment_context


def fortune_context(chart):
    cf = chart.get("current_fortune") or {}
    if not cf.get("available"):
        return ""
    dy, ln = cf.get("current_dayun") or {}, cf.get("current_liunian") or {}
    dy_text = '大运'+dy['ganzhi'] if dy.get('ganzhi') else cf.get('time_status_label', '未定位当前大运')
    text = f"后天运程：{dy_text}，{cf.get('current_year', '')}年流年{ln.get('ganzhi', '')}。"
    for label, row in (("大运", dy), ("流年", ln)):
        decision = row.get("transit_decision") or {}
        reason = decision.get("reason") or decision.get("summary") or row.get("summary") or ""
        if reason:
            text += "\n\n" + (str(reason) if decision.get("pillar_reading") else label + "：" + str(reason).rstrip("。") + "。")
    return text


def build_master_synthesis(chart):
    synth = chart.get("mingju_synthesis") or {}
    if not synth.get("available"):
        return {"available": False}
    dims = [{"domain": f["module"], "quality": "中", "verdict": f["factor"] + "：" + f["note"]}
            for f in synth.get("factors", [])]
    for key, label in (("career", "事业"), ("wealth", "财运"), ("marriage", "婚姻"), ("health", "健康")):
        aspect = (chart.get("life_aspects") or {}).get(key) or {}
        if aspect:
            dims.append({"domain": label, "quality": "中", "verdict": aspect.get("analysis", ""),
                         "conditions": aspect.get("conditional_analysis", {})})
    temporal = fortune_context(chart)
    if temporal:
        dims.append({"domain": "运程", "quality": "中", "verdict": temporal})
    current, _ = moment_context(chart.get('analysis_time'), recorded_query=True)
    dims.append(current)
    return finalize_master_synthesis({
        "available": True, "diagnostic_only": True, "decision_model": synth.get("decision_model", {}),
        "headline": synth["composite_desc"], "overall_quality": "中",
        "day_master": synth.get("day_master", ""), "ming_label": synth["composite_label"],
        "dimension_verdicts": dims, "integrated_paragraphs": [d["verdict"] for d in dims],
        "master_advice": next((s["text"] for s in ((chart.get("life_aspects") or {}).get("career") or {}).get("reading_sections", [])
                               if s["title"]=="换成日常语言"), "把本命看作长期背景，把所查年份的大运和流年看作这一时期新加入的干支。"),
        "methodology": chart.get("methodology", {}),
    }, "bazi")

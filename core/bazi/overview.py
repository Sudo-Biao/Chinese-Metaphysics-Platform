"""同一份条件分析的阅读摘要；不另造总分、人生品级或取用结论。"""


def synthesize_overview(chart):
    from .synthesis import synthesize_mingju
    from .master_synthesis import fortune_context
    synthesis = chart.get("mingju_synthesis") or synthesize_mingju(chart)
    if not synthesis.get("available"):
        return {"available": False}
    ys = chart.get("yong_shen") or {}
    paras = [{"title": "日主立命", "text": synthesis["day_master"] + "日主；" + synthesis["factors"][0]["note"]},
             {"title": "格局成破", "text": "月令格局候选：" + (chart.get("pattern") or "未定") + "；" + synthesis["composite_desc"]},
             {"title": "用神趋避", "text": ys.get("analysis", "分别核验月令格局、调候与扶抑，不能从描述首字或固定优先级取用。")}]
    paras.extend({"title": f["module"], "text": f["factor"] + "：" + f["note"]} for f in synthesis["factors"][1:])
    fortune = fortune_context(chart)
    if fortune:
        paras.append({"title": "当前运程", "text": fortune})
    return {"available": True, "diagnostic_only": True, "quality": "中",
            "headline": synthesis["day_master"] + "·" + synthesis["composite_label"],
            "day_master": synthesis["day_master"], "pattern": chart.get("pattern", ""),
            "pattern_status": synthesis["composite_label"], "yong_shen_wx": ys.get("yong_shen_wx", ""),
            "ji_shen_wx": ys.get("ji_shen_wx", ""), "verdict_line": synthesis["composite_desc"],
            "decision_model": synthesis["decision_model"], "paragraphs": paras}

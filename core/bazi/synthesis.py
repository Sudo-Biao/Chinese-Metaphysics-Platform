"""八字全盘合参：依据结构事实和分路条件，不由加权总分定人生品级。"""
from .yongshen_conditions import analyze_yongshen_routes, stem_evidence
from .application_readings import month_line, candidate_line


def synthesize_mingju(chart):
    dm = chart.get("day_master")
    if not dm:
        return {"available": False}
    ys = chart.get("yong_shen") or analyze_yongshen_routes(chart)
    si = chart.get("strength_info") or {}
    evidence = stem_evidence(chart)
    dm_wx = chart.get("day_master_wuxing", "")
    roots = [r for r in evidence if r["exposure"] == "藏" and r["element"] == dm_wx]
    factors = [{"module": "月令与通根", "factor": "月令状态与藏干根气分别核对", "weight": 0,
                "polarity": "中", "note": "月令" + si.get("monthly_status", "未定") + "；"
                + ("同五行根见" + "、".join(r["location"] + r["stem"] + r["root_level"] for r in roots)
                   if roots else "四支未见同五行藏根；仍须合印比生扶") }]
    evaluation = (chart.get("geju_cheng_bai") or {}).get("condition_evaluation") or {}
    for route in evaluation.get("route_checks", []):
        premises = route.get("premises") or []
        text = "；".join(p["condition"] + ("：具备" if p["matched"] else "：未具") for p in premises)
        text += "；" + "；".join(route.get("unresolved_conditions") or [route.get("requires", "")])
        factors.append({"module": "格局分路", "factor": route.get("route", ""),
                        "weight": 0, "polarity": "中", "note": text.strip("；")})
    th = chart.get("tiaohou") or {}
    for stem in (th.get("primary"), th.get("secondary"), th.get("secondary2")):
        if not stem:
            continue
        loc = (th.get("stem_locations") or {}).get(stem, {})
        locations = (loc.get("exposed") or []) + (loc.get("hidden") or [])
        factors.append({"module": "调候透藏", "factor": "候选" + stem, "weight": 0, "polarity": "中",
                        "note": "、".join(locations) if locations else "本盘未见；不等于可以直接据此定格局成败"})
    for check in th.get("condition_checks", []):
        factors.append({"module": "调候条件", "factor": check["condition"], "weight": 0, "polarity": "中",
                        "note": ("结构符合；" if check.get("matched") else "结构不符；") + check.get("scope", "")})
    for combination in evaluation.get("stem_combinations", []):
        factors.append({"module": "位置与合化", "factor": combination["stems"] + "合", "weight": 0, "polarity": "中",
                        "note": "、".join(combination["pillars"]) + "；" + combination["note"]})
    status = (chart.get("pattern")+"候选") if chart.get("pattern") else dm+"日主"
    from .master_synthesis import fortune_context
    fortune_note = fortune_context(chart)
    description = month_line(chart)
    if roots:
        places = list(dict.fromkeys(r["location"] for r in roots))
        description += "日主同类根见" + "、".join(places) + "。"
        clashed = list(dict.fromkeys(r["location"] for r in si.get("root_checks", []) if r.get("clashed_by")))
        if clashed:
            description += "其中" + "、".join(clashed) + "与原局他支相冲，根与冲同时存在。"
    else:
        supporters = [r for r in si.get("support_locations", []) if r["exposure"]=="透"]
        description += ("四支无同类藏根；明处的生扶来自" + "、".join(r["location"]+r["stem"]+r["ten_god"] for r in supporters) + "。"
                        if supporters else "四支未见同类藏根，年、月、时干也未透印比。")
    description += candidate_line({**evaluation, "pattern":chart.get("pattern","")})
    unresolved = list(dict.fromkeys(c for r in evaluation.get("route_checks", [])
                                   for c in r.get("unresolved_conditions", [])))
    decision = {"type": "conditional_rule_graph", "status": "conditional_routes", "status_label": status,
                "reason": description, "unresolved_conditions": unresolved,
                "source_chapter_ids": evaluation.get("source_chapter_ids", []),
                "established": False, "score_decides": False,
                "limitations": ["透藏、位置与月令已分别核验；未核定的制化效力不能用有无或加分顶替"]}
    return {"available": True, "day_master": dm + dm_wx, "strength": chart.get("strength", ""),
            "pattern": chart.get("pattern", ""), "quality": "中",
            "yong_shen_wx": ys.get("yong_shen_wx", ""), "ji_shen_wx": ys.get("ji_shen_wx", ""),
            "factors": factors, "composite_score": None, "composite_label": status,
            "composite_desc": description, "chain_text": " → ".join(f["factor"] + "：" + f["note"] for f in factors) + ("；" + fortune_note if fortune_note else ""),
            "diagnostic_only": True, "decision_model": decision, "current_fortune_note": fortune_note}

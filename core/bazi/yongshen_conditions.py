"""分法取用：事实、候选路线和成败判断互不冒充。

格局「用神」指月令之用，调候候选指寒暖燥湿所需，两者不是同一字段。
旧字段只容纳已经成立的全局用忌，未定时留空；所有候选及所在柱位仍返回。
"""
from core.constants import CANGGAN, TIANGAN_WUXING, WUXING_SHENG, WUXING_KE, SHISHEN

PILLARS = (("year_pillar", "年"), ("month_pillar", "月"),
           ("day_pillar", "日"), ("hour_pillar", "时"))


def stem_evidence(chart):
    dm = chart["day_master"]
    records = []
    for key, label in PILLARS:
        pillar = chart[key]
        branch = pillar["dizhi"]
        for index, stem in enumerate(CANGGAN[branch]):
            records.append({"pillar": label, "location": label + "支" + branch,
                            "stem": stem, "element": TIANGAN_WUXING[stem],
                            "ten_god": SHISHEN[(dm, stem)], "exposure": "藏",
                            "root_level": ("本气", "中气", "余气")[index]})
        if key != "day_pillar":
            stem = pillar["tiangan"]
            records.append({"pillar": label, "location": label + "干", "stem": stem,
                            "element": TIANGAN_WUXING[stem],
                            "ten_god": SHISHEN[(dm, stem)], "exposure": "透"})
    for record in records:
        if record["exposure"] == "透":
            record["same_stem_roots"] = [r["location"] for r in records
                                        if r["exposure"] == "藏" and r["stem"] == record["stem"]]
    return records


def analyze_yongshen_routes(chart):
    from .tiaohou_yongshen import analyze_tiaohou_in_chart, analyze_geju_cheng_bai
    from knowledge.bazi_classical import SHIGAN_JIJUE

    dm = chart["day_master"]
    dm_wx = TIANGAN_WUXING[dm]
    evidence = stem_evidence(chart)
    seal_wx = next(wx for wx, target in WUXING_SHENG.items() if target == dm_wx)
    officer_wx = next(wx for wx, target in WUXING_KE.items() if target == dm_wx)
    th = chart.get("tiaohou") or analyze_tiaohou_in_chart(chart)
    pattern = chart.get("pattern", "")
    ge = chart.get("geju_cheng_bai") or analyze_geju_cheng_bai(chart, pattern)
    primary = th.get("primary", "")
    routes = [
        {"method": "调候", "candidate_stems": [s for s in
            (primary, th.get("secondary"), th.get("secondary2")) if s],
         "locations": th.get("stem_locations", {}), "checks": th.get("condition_checks", []),
         "established": False, "source_chapter_id": th.get("source_chapter_id", ""),
         "reason": th.get("verdict", "没有所选月令的调候条目")},
        {"method": "月令格局", "candidate_pattern": pattern,
         "evaluation": ge.get("condition_evaluation", {}),
         "month_hidden_stems": CANGGAN[chart["month_pillar"]["dizhi"]],
         "established": False,
         "reason": "按月令取格及成败救应分路；格局之用不能被调候候选覆盖。"},
        {"method": "扶抑", "element_relations": {
             "印": seal_wx, "比劫": dm_wx, "食伤": WUXING_SHENG[dm_wx],
             "财": WUXING_KE[dm_wx], "官杀": officer_wx},
         "day_master_roots": [r for r in evidence if r["exposure"] == "藏" and r["element"] == dm_wx],
         "support_locations": [r for r in evidence if r["element"] in (dm_wx, seal_wx)],
         "drain_control_locations": [r for r in evidence if r["element"] not in (dm_wx, seal_wx)],
         "season": (chart.get("strength_info") or {}).get("monthly_basis", {}),
         "established": False,
         "reason": "已分别核印比、食伤财官的透藏和通根；数量不等于有效力量，须结合位置、生克制化与月令。"},
    ]
    shigan = SHIGAN_JIJUE.get(dm, {})
    return {
        "yong_shen_wx": "", "xi_shen_wx": "", "ji_shen_wx": "", "chou_shen_wx": "",
        "strength": chart.get("strength", "未评定"),
        "status": "conditional_routes", "status_label": "分路取用·逐项合参",
        "analysis": "调候、月令格局与扶抑分别列出实际盘中条件；本盘没有据完整条件核定的唯一用忌，不能据候选配置行业、颜色或方向。",
        "tiao_hou": {"stem": primary, "wuxing": TIANGAN_WUXING.get(primary, ""),
                     "desc": th.get("desc", ""), "source": th.get("source", ""),
                     "candidate_only": True, "details": th},
        "gejv": {"pattern": pattern, "condition_evaluation": ge.get("condition_evaluation", {})},
        "yong_source": "各法独立保留来源与条件，不采用调候大于格局大于扶抑的统一排序",
        "shigan": {"jijue": shigan.get("口诀", ""), "xiji": shigan.get("喜忌", "")},
        "routes": routes, "stem_evidence": evidence,
        "wuxing_colors": {"木": "#27ae60", "火": "#e74c3c", "土": "#f39c12", "金": "#95a5a6", "水": "#3498db"},
        "recommendations": {}, "diagnostic_only": True,
    }

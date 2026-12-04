"""
core/bazi/analyzer.py
=====================
Static analysis of a BaZi chart:
  • Ten Gods (十神) for every stem/branch
  • Day-master strength (身强/身弱)
  • Pattern detection (格局)
  • Shensha (神煞) identification

Bugs fixed:
  B-01 — WUXING_MAP renamed to WUXING (single definition in constants)
  B-12 — Shensha now uses complete table including 禄神 and 羊刃
"""
from __future__ import annotations
from typing import Dict, List, Any, Optional
from .seasonal import seasonal_basis

from core.constants import (
    SHISHEN, CANGGAN, WUXING, TIANGAN_WUXING, DIZHI_WUXING,
    WUXING_SHENG, WUXING_KE, SHENSHA,
    get_wuxing_strength, TIANGAN_INDEX,
    MAJOR_PATTERNS, SPECIAL_PATTERNS,
    SHENSHA_EXTENDED, ZHUAN_WANG_GE, HUA_QI_GE, get_sanhe_group,
)


# ─────────────────────────────────────────────────────────────
# Ten Gods
# ─────────────────────────────────────────────────────────────

def get_shishen(day_master: str, stem: str) -> str:
    """Return the Ten God name for *stem* relative to *day_master*."""
    return SHISHEN.get((day_master, stem), "")


def annotate_pillars(chart: Dict[str, Any]) -> Dict[str, Any]:
    """
    Add visible, main-hidden and every-hidden-stem Ten Gods to each pillar.
    Returns the mutated chart.
    """
    dm = chart["day_master"]
    for pk in ("year_pillar", "month_pillar", "day_pillar", "hour_pillar"):
        p = chart[pk]
        p["shishen_gan"] = get_shishen(dm, p["tiangan"])
        # Ten God of branch = Ten God of its main (first) hidden stem
        main_hidden = CANGGAN.get(p["dizhi"], [])
        p["shishen_zhi"] = get_shishen(dm, main_hidden[0]) if main_hidden else ""
        p["canggan_shishen"] = [{"stem": stem, "shishen": get_shishen(dm, stem)}
                               for stem in main_hidden]
    return chart


def summarize_shishen(chart: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Count Ten God occurrences across all stems (天干) and hidden stems (藏干).
    Returns list of {shishen, count, stems} sorted by count descending.
    """
    dm = chart["day_master"]
    counter: Dict[str, Dict] = {}

    pillars = [chart["year_pillar"], chart["month_pillar"],
               chart["day_pillar"], chart["hour_pillar"]]

    for p in pillars:
        # Visible stems
        ss = get_shishen(dm, p["tiangan"])
        if ss:
            counter.setdefault(ss, {"count": 0, "stems": []})
            counter[ss]["count"] += 1
            counter[ss]["stems"].append(p["tiangan"])
        # Hidden stems
        for h in p.get("canggan", []):
            ss_h = get_shishen(dm, h)
            if ss_h:
                counter.setdefault(ss_h, {"count": 0, "stems": []})
                counter[ss_h]["count"] += 1
                counter[ss_h]["stems"].append(h)

    result = []
    month_dz = chart["month_pillar"]["dizhi"]
    for ss, info in counter.items():
        wx = TIANGAN_WUXING.get(info["stems"][0], "") if info["stems"] else ""
        result.append({
            "shishen": ss,
            "count":   info["count"],
            "stems":   info["stems"],
            "strength": get_wuxing_strength(wx, month_dz) if wx else "",
        })
    result.sort(key=lambda x: x["count"], reverse=True)
    return result


# ─────────────────────────────────────────────────────────────
# Day-master strength
# ─────────────────────────────────────────────────────────────

_HELP_SHISHEN  = {"比肩", "劫财", "正印", "偏印"}
_DRAIN_SHISHEN = {"食神", "伤官", "正财", "偏财", "正官", "七杀"}


def calculate_strength(chart: Dict[str, Any]) -> Dict[str, Any]:
    """月令、根气、透藏、冲合各层分列；计数不能裁定全局强弱。"""
    from .yongshen_conditions import stem_evidence
    from core.constants import LIUCHONG
    dm = chart["day_master"]
    dm_wx = TIANGAN_WUXING[dm]
    month = chart["month_pillar"]["dizhi"]
    season = get_wuxing_strength(dm_wx, month)
    records = stem_evidence(chart)
    roots = [r for r in records if r["exposure"] == "藏" and r["element"] == dm_wx]
    branches = [(name, chart[key]["dizhi"]) for key, name in
                (("year_pillar","年"),("month_pillar","月"),("day_pillar","日"),("hour_pillar","时"))]
    root_checks = []
    for root in roots:
        branch = root["location"][-1]
        root_checks.append({**root, "clashed_by": [{"pillar": name, "branch": b} for name,b in branches
                            if LIUCHONG.get(branch) == b],
                            "effective": None, "note": "同类藏干为通根结构；冲根不等于拔根，须核月令与会合救应"})
    supports = [r for r in records if r["ten_god"] in _HELP_SHISHEN]
    drains = [r for r in records if r["ten_god"] in _DRAIN_SHISHEN]
    combo_checks = []
    all_dz = {b for _, b in branches}
    for kind, groups in (("三合", [("寅午戌","火"),("申子辰","水"),("巳酉丑","金"),("亥卯未","木")]),
                         ("三会", [("寅卯辰","木"),("巳午未","火"),("申酉戌","金"),("亥子丑","水")])):
        for group, element in groups:
            hits = [b for b in group if b in all_dz]
            if len(hits) >= 2:
                combo_checks.append({"type": kind, "required_branches": list(group), "present": hits,
                    "members_complete": len(hits) == 3, "target_element": element, "transformed": None,
                    "exposed_target": [r for r in records if r["exposure"] == "透" and r["element"] == element],
                    "counter_branches": [b for b in all_dz if any(LIUCHONG.get(h) == b for h in hits)],
                    "note": "合会支齐不代表合化，半会也不作半合；不对根气作固定加分"})
    return {
        "strength": "旺衰分层合参", "monthly_status": season, "monthly_basis": seasonal_basis(dm_wx, month),
        "assessment_status": "conditional_not_numeric", "deling": season == "旺", "deqi": season in ("旺","相"),
        "root_checks": root_checks, "support_locations": supports, "drain_control_locations": drains,
        "combination_checks": combo_checks, "same_stem_root_count": sum(r["stem"] == dm for r in roots),
        "assessment_note": "月令季节背景、藏干根气、印比透藏及克泄耗按柱位分别核查；根受冲和合会齐支不自动化气。不以数量判身强弱。",
        "help_score": len(supports), "drain_score": len(drains),
        "count_usage": "仅为出现次数统计，不含日主自身，不用于定格、取用或行运吉凶",
    }


def detect_pattern(chart: Dict[str, Any]) -> Dict[str, Any]:
    """按月令取格，保留俱透与特殊格的分支，不以强弱计数或固定品级抢格。"""
    from .yongshen_conditions import stem_evidence
    dm = chart["day_master"]
    month = chart["month_pillar"]["dizhi"]
    canggan = CANGGAN[month]
    records = stem_evidence(chart)
    visible = [r for r in records if r["exposure"] == "透"]
    lu = {"甲":"寅","乙":"卯","丙":"巳","丁":"午","戊":"巳","己":"午","庚":"申","辛":"酉","壬":"亥","癸":"子"}
    yangren = {"甲":"卯","丙":"午","戊":"午","庚":"酉","壬":"子"}

    def named(stem):
        god = get_shishen(dm, stem)
        if month == lu[dm]:
            return "建禄格"
        if yangren.get(dm) == month:
            return "月刃格"
        return "月劫格" if god in ("比肩", "劫财") else god + "格"

    transparent = [s for s in canggan if any(r["stem"] == s for r in visible)]
    considered = transparent or canggan[:1]
    if month == lu[dm] or yangren.get(dm) == month:
        considered = canggan[:1]
    candidates = []
    for stem in considered:
        candidates.append({"pattern": named(stem), "month_stem": stem, "ten_god": get_shishen(dm,stem),
                           "exposed_positions": [r["location"] for r in visible if r["stem"] == stem],
                           "basis": "月令透干" if stem in transparent else "月令本气起查",
                           "established": False})
    special = []
    dzs = {chart[k]["dizhi"] for k in ("year_pillar","month_pillar","day_pillar","hour_pillar")}
    for name, data in ZHUAN_WANG_GE.items():
        if dm not in data["stems"]:
            continue
        controlling = next(wx for wx, target in WUXING_KE.items() if target == data["element"])
        special.append({"pattern": name, "branch_overlap": sorted(dzs & data["required_zhi"]),
            "opposing_stems": [r for r in records if r["element"] == controlling],
            "established": False, "status": "专旺须专章条件；不以三支加分或强弱标签定格"})
    for name, data in HUA_QI_GE.items():
        if dm not in data["stems_pair"]:
            continue
        other = next(s for s in data["stems_pair"] if s != dm)
        matched = [r for r in visible if r["stem"] == other and r["pillar"] in ("月","时")]
        if matched:
            controlling = next(wx for wx, target in WUXING_KE.items() if target == data["element"])
            special.append({"pattern": name, "adjacent_partner": matched,
                "season_match": month in data["month_zhi"],
                "opposing_stems": [r for r in records if r["element"] == controlling],
                "established": False, "status": "日干五合结构；须核争合、化气与根气，不即化格"})
    supports = [r for r in records if r["ten_god"] in _HELP_SHISHEN]
    special.append({"pattern": "从格审查", "support_locations": supports,
                    "established": False, "status": "不以财官食计数和少印比阈值定真从；须另核从势、根气及救应"})
    selected = candidates[0]["pattern"]
    return {"pattern": selected, "desc": f"以{month}月令起查{selected}，保留全部透藏候选及成败救应；此处不是格局成败或人生品级。",
            "method": "月令分路", "status": "multiple_candidates" if len(candidates)>1 else "structural_candidate",
            "status_label": "月令俱透·须分路合参" if len(candidates)>1 else "月令格局结构候选",
            "candidates": candidates, "special_candidates": special, "established": False,
            "source_chapter_ids": ["ziping-yongshen-1926", "ziping-chengbai-1926"],
            "selection_note": "第一项仅沿月藏干顺序供页面导航；不以正官高于七杀等固定顺序判唯一格局。"}


# ─────────────────────────────────────────────────────────────
# Shensha (神煞) — B-12 fixed: full table including 禄神/羊刃
# ─────────────────────────────────────────────────────────────

def find_shensha(chart: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    Find all active Shensha (神煞) in the chart.
    Checks each pillar's DiZhi against the Shensha lookup table
    using the day-master TianGan as the reference key.

    Returns list of {name, dizhi, pillar}.
    """
    dm = chart["day_master"]
    year_dz  = chart["year_pillar"]["dizhi"]
    result: List[Dict[str, str]] = []

    pillar_map = {
        "年支": chart["year_pillar"]["dizhi"],
        "月支": chart["month_pillar"]["dizhi"],
        "日支": chart["day_pillar"]["dizhi"],
        "时支": chart["hour_pillar"]["dizhi"],
    }

    for sha_name, sha_data in SHENSHA.items():
        # 天乙贵人 / 文昌贵人 / 禄神 / 羊刃 — keyed by TianGan
        if dm in sha_data:
            active_branches = sha_data[dm]
            for pillar_label, dz in pillar_map.items():
                if dz in active_branches:
                    result.append({
                        "name":   sha_name,
                        "dizhi":  dz,
                        "pillar": pillar_label,
                    })

        # 驿马 / 华盖 — keyed by DiZhi (usually year or day branch)
        elif year_dz in sha_data:
            active_branches = sha_data[year_dz]
            for pillar_label, dz in pillar_map.items():
                if dz in active_branches:
                    result.append({
                        "name":   sha_name,
                        "dizhi":  dz,
                        "pillar": pillar_label,
                    })

    # ── Extended shensha (将星/桃花/孤辰/寡宿/劫煞/亡神/咸池/魁罡/金舆/红艳) ──
    year_zhi = chart["year_pillar"]["dizhi"]
    day_zhi  = chart["day_pillar"]["dizhi"]

    # Group-based (寅午戌 etc.) — checked against year zhi
    from core.constants import SANHE_GROUPS
    year_group = get_sanhe_group(year_zhi)

    GROUP_SHENSHA = ["将星", "桃花", "孤辰", "寡宿", "劫煞", "亡神", "咸池", "灾煞"]
    for sha_name in GROUP_SHENSHA:
        sha_data = SHENSHA_EXTENDED.get(sha_name, {})
        for group_key, target_zhi in sha_data.items():
            if year_zhi in group_key:
                for pl, dz in pillar_map.items():
                    if dz == target_zhi:
                        result.append({"name": sha_name, "dizhi": dz, "pillar": pl})
                break

    # 魁罡 (specific ganzhi combos)
    kuigang = SHENSHA_EXTENDED.get("魁罡", {})
    day_gan  = chart["day_pillar"]["tiangan"]
    if day_gan in kuigang and day_zhi in kuigang[day_gan]:
        result.append({"name": "魁罡", "dizhi": day_zhi, "pillar": "日支（魁罡贵格）"})

    # 金舆 / 红艳煞 / 天厨贵人 / 学堂 / 词馆 — keyed by day stem
    for sha_name in ["金舆", "红艳煞", "天厨贵人", "学堂", "词馆"]:
        sha_data = SHENSHA_EXTENDED.get(sha_name, {})
        if dm in sha_data:
            for pl, dz in pillar_map.items():
                if dz in sha_data[dm]:
                    result.append({"name": sha_name, "dizhi": dz, "pillar": pl})

    # 天罗 / 地网 — 仅丙丁/壬癸日主见特定地支
    for sha_name in ["天罗", "地网"]:
        sha_data = SHENSHA_EXTENDED.get(sha_name, {})
        if dm in sha_data:
            for pl, dz in pillar_map.items():
                if dz in sha_data[dm]:
                    result.append({"name": sha_name, "dizhi": dz, "pillar": pl})

    # 天德贵人 / 月德贵人 — 以月支查，看其他柱天干是否匹配
    month_zhi = chart["month_pillar"]["dizhi"]
    pillar_gan_map = {
        "年干": chart["year_pillar"]["tiangan"],
        "月干": chart["month_pillar"]["tiangan"],
        "日干": chart["day_pillar"]["tiangan"],
        "时干": chart["hour_pillar"]["tiangan"],
    }
    for sha_name in ["天德贵人", "月德贵人"]:
        sha_data = SHENSHA_EXTENDED.get(sha_name, {})
        targets = sha_data.get(month_zhi, [])
        for pl, gan in pillar_gan_map.items():
            if gan in targets:
                result.append({"name": sha_name, "dizhi": gan, "pillar": pl})

    # 国印 — 以年干查地支
    year_gan = chart["year_pillar"]["tiangan"]
    guoyin = SHENSHA_EXTENDED.get("国印", {})
    if year_gan in guoyin:
        for pl, dz in pillar_map.items():
            if dz in guoyin[year_gan]:
                result.append({"name": "国印", "dizhi": dz, "pillar": pl})

    return result


# ─────────────────────────────────────────────────────────────
# Master analyze function
# ─────────────────────────────────────────────────────────────

def analyze_chart(chart: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run full static analysis on a chart dict (from build_chart).
    Mutates and returns the chart with analysis results attached.
    """
    # Shared by the chart page and server-side Agent replay. Method boundaries
    # must accompany both paths, not exist only in one HTTP response wrapper.
    chart["methodology"] = {
        "calendar": "lunar-python + 节气历法公共层",
        "school": "子平法结构化合参（旺衰、格局、调候并列）",
        "strict_cross_school_consensus": False,
        "limitations": ["月令、根气、透藏与成败救应分路核验；不以计数总分定强弱或格局。各法的未决制化效力仍须核对专章"],
    }
    annotate_pillars(chart)
    chart["shishen_summary"] = summarize_shishen(chart)
    chart["strength_info"]   = calculate_strength(chart)
    chart["strength"]        = chart["strength_info"]["strength"]
    chart["pattern_info"]    = detect_pattern(chart)
    chart["pattern"]         = chart["pattern_info"]["pattern"]
    chart["pattern_desc"]    = chart["pattern_info"]["desc"]
    chart["shensha"]         = find_shensha(chart)
    
    # ── 调候用神（《穷通宝鉴》）+ 子平真诠格局成败救应 ──
    try:
        from core.bazi.tiaohou_yongshen import (
            analyze_tiaohou_in_chart, analyze_geju_cheng_bai,
        )
        chart["tiaohou"] = analyze_tiaohou_in_chart(chart)
        # 如果格局是 8 大正格之一，加入成败救应分析
        pattern_name = chart["pattern_info"].get("pattern", "")
        geju = analyze_geju_cheng_bai(chart, pattern_name)
        if geju.get("available"):
            chart["geju_cheng_bai"] = geju
    except Exception:
        pass
    
    return chart

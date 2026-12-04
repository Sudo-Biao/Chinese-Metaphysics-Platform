"""
core/bazi/applications.py
=========================
Applied BaZi readings: career, marriage, health, wealth, naming.

Bugs fixed:
  B-09 — All methods now use chart['day_pillar']['tiangan'] (the unified
          dict key) instead of the old bazi['日柱']['天干'] pattern.
  B-13 — shishen_analysis accessed by key 'shishen' not '数量'.
"""
from __future__ import annotations
from typing import Dict, Any

from core.constants import (
    TIANGAN_WUXING, WUXING_KE, LIUCHONG, LIUHE, CANGGAN,
)
from .application_readings import career_reading, wealth_reading, marriage_reading, element_reading


# ─────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────

def _dm(chart: Dict) -> str:
    """Return the day master TianGan from a chart dict. (B-09 fix)"""
    return chart["day_master"]


def _dm_wx(chart: Dict) -> str:
    return TIANGAN_WUXING[_dm(chart)]


def _wuxing_count(chart: Dict) -> Dict[str, int]:
    """Count wuxing occurrences across all visible + hidden stems."""
    counts: Dict[str, int] = {"木": 0, "火": 0, "土": 0, "金": 0, "水": 0}
    for pk in ("year_pillar", "month_pillar", "day_pillar", "hour_pillar"):
        p = chart[pk]
        wx = TIANGAN_WUXING.get(p["tiangan"])
        if wx: counts[wx] += 1
        for h in CANGGAN[p["dizhi"]]:
            wx_h = TIANGAN_WUXING.get(h)
            if wx_h: counts[wx_h] += 1
    return counts


# ─────────────────────────────────────────────────────────────
# Career analysis
# ─────────────────────────────────────────────────────────────

def career_analysis(chart: Dict) -> Dict[str, Any]:
    """事业按财官印食的实际位置与月令分路；不由日干或数量推荐行业。"""
    context = _topic_conditions(chart, {"正官", "七杀", "正印", "偏印", "食神", "伤官", "正财", "偏财"})
    lead, sections = career_reading(chart, context)
    sections += _topic_transit_reading(context)
    return {"topic": "事业", "day_master": _dm(chart), "day_master_wx": _dm_wx(chart),
            "strength": chart.get("strength", ""), "lucky_wuxing": [], "career_fields": [],
            "shishen_advice": [], "analysis": lead, "reading_sections": sections,
            "conditional_analysis": context, "diagnostic_only": True,
            "advice": ["职事是传统象义；具体岗位以技能、经历和工作条件为准。"]}


def _topic_conditions(chart, gods):
    from .yongshen_conditions import stem_evidence
    from .geju_conditions import analyze_geju_conditions
    from .qisha_conditions import analyze_qisha_conditions
    records = stem_evidence(chart)
    pattern = chart.get("pattern", "")
    checked = analyze_qisha_conditions(chart) if pattern == "七杀格" else analyze_geju_conditions(chart, pattern)
    return {"status": "conditional_routes", "status_label": "依盘分路·合参作用条件",
            "relevant_stems": [r for r in records if r["ten_god"] in gods],
            "pattern": pattern, "route_checks": checked.get("route_checks", []),
            "stem_combinations": checked.get("stem_combinations", []),
            "source_chapter_ids": checked.get("source_chapter_ids", []),
            "strength_conditions": chart.get("strength_info") or {},
            "temporal_conditions": _temporal_conditions(chart, gods),
            "scope": "实际盘面结构及传统条件解释，不是现实结果预测或职业、财务建议"}


def _temporal_conditions(chart, gods):
    """分域取同一份岁运事实：不重排、不用五行同类替代喜忌成败。"""
    fortune = chart.get('current_fortune') or {}
    if not fortune.get('available'):
        return {'available':False, 'layers':[], 'note':'本次没有完整岁运数据，不补造运程'}
    layers = []
    from .analyzer import get_shishen
    for key, label in [('current_dayun','大运'),('current_liunian','流年')]:
        item = fortune.get(key)
        if not item:
            continue
        gz = item.get('ganzhi', '')
        if len(gz) != 2:
            continue
        relations = []
        for pk, pn in [('year_pillar','年支'),('month_pillar','月支'),('day_pillar','日支'),('hour_pillar','时支')]:
            branch = chart[pk]['dizhi']
            for mapping, kind in [(LIUCHONG,'六冲'),(LIUHE,'六合')]:
                if mapping.get(gz[1]) == branch:
                    relations.append({'type':kind, 'from':label+gz[1], 'to':pn+branch,
                                      'effect_established':None})
        god = get_shishen(chart['day_master'], gz[0])
        hidden = (item.get('interactions') or {}).get('hidden_ten_gods', [])
        layers.append({'layer':label, 'ganzhi':gz, 'ten_god':god, 'topic_stem':god in gods,
                       'topic_hidden':[h for h in hidden if h['ten_god'] in gods],
                       'topic_relevant':god in gods or any(h['ten_god'] in gods for h in hidden),
                       'palace_relations':relations, 'transit_decision':item.get('transit_decision',{}),
                       'interactions':item.get('interactions',{}),
                       'note':'合冲是已核结构；其作用须与本命月令、根气及制化分路同看，不直接推出现实事件。'})
    return {'available':bool(layers), 'time_status_label':fortune.get('time_status_label',''), 'layers':layers,
            'suiyun':fortune.get('suiyun'), 'source_scope':'本命与岁运分层合参，未将单个十神等同专题结论'}


def _topic_transit_reading(context, palace=False):
    texts = []
    for v in context['temporal_conditions']['layers']:
        links = [r for r in v['palace_relations'] if r['to'].startswith('日支')] if palace else []
        if not v['topic_relevant'] and not links:
            continue
        gz = v['ganzhi']
        evidence = ([f"{gz[0]}透{v['ten_god']}"] if v['topic_stem'] else [])
        evidence += [f"{gz[1]}藏{h['stem']}{h['ten_god']}" for h in v['topic_hidden']]
        evidence += [f"{gz[1]}与{r['to']}{r['type']}" for r in links]
        texts.append(v['layer']+gz+'，'+'、'.join(evidence)+'。')
    return [{'title':'所查年份的岁运', 'text':''.join(texts)}] if texts else []


# ─────────────────────────────────────────────────────────────
# Marriage / relationship analysis
# ─────────────────────────────────────────────────────────────

def marriage_analysis(chart: Dict, gender: str) -> Dict[str, Any]:
    """星与宫并核，合冲同时保留，不将其中一个标签当成婚姻结论。"""
    if gender not in ("male", "female", "男", "女"):
        raise ValueError("传统配偶星取法需要明确的性别参数")
    male = gender in ("male", "男")
    spouse_gods = {"正财", "偏财"} if male else {"正官", "七杀"}
    context = _topic_conditions(chart, spouse_gods)
    spouse_palace = chart["day_pillar"]["dizhi"]
    relations = []
    for key, name in (("year_pillar","年"),("month_pillar","月"),("hour_pillar","时")):
        branch = chart[key]["dizhi"]
        if LIUCHONG.get(spouse_palace) == branch:
            relations.append({"type": "六冲", "from": "日支" + spouse_palace, "to": name + "支" + branch,
                              "established_effect": None, "note": "冲的实际作用须核两支根气、月令与会合；不等于婚变"})
        if LIUHE.get(spouse_palace) == branch:
            relations.append({"type": "六合", "from": "日支" + spouse_palace, "to": name + "支" + branch,
                              "established_effect": None, "note": "合而化、合而不化与合绊分别核查；不等于关系稳定"})
    context["palace_relations"] = relations
    context["spouse_method"] = "男命财星、女命官杀的传统取法；用于说明所选体系，不评价现代伴侣关系"
    text, sections = marriage_reading(chart, context, relations)
    sections += _topic_transit_reading(context, palace=True)
    return {"topic": "婚姻", "spouse_palace": spouse_palace,
            "spouse_stars": list(dict.fromkeys(r["stem"] for r in context["relevant_stems"])),
            "clash_present": any(r["type"] == "六冲" for r in relations),
            "harmony_present": any(r["type"] == "六合" for r in relations),
            "quality": "配偶星与宫位条件合参", "analysis": text, "reading_sections": sections,
            "conditional_analysis": context, "diagnostic_only": True,
            "advice": ["星与宫是传统取象；现实中的关系以双方的相处和意愿为准。"]}


# ─────────────────────────────────────────────────────────────
# Health analysis
# ─────────────────────────────────────────────────────────────

# 五脏六腑表里取传统文献《灵枢·本输》，非个人身体指标。
_WUXING_ORGANS = {"木":"肝、胆", "火":"心、小肠", "土":"脾、胃", "金":"肺、大肠", "水":"肾、膀胱"}


def health_analysis(chart: Dict) -> Dict[str, Any]:
    """只展示五行记录与传统文化对应，不从出生信息生成个人疾病判断。"""
    distribution = _wuxing_count(chart)
    lead, sections = element_reading(chart, distribution)
    return {
        "topic": "五行与传统养生文化", "assessment_type": "cultural_correspondence",
        "day_master_wx": _dm_wx(chart), "wx_distribution": distribution,
        "dm_organ": "", "dm_condition": "", "weak_element": "", "weak_organ": "",
        "cultural_correspondences": [
            {"element": wx, "traditional_organ": organs, "personal_diagnosis": False}
            for wx, organs in _WUXING_ORGANS.items()],
        "analysis": lead, "reading_sections": sections,
        "advice": ["五行与脏腑是传统文化对应，并非个人体检结果。有症状时请按实际病史就医。"],
        "medical_assessment_available": False,
    }


# ─────────────────────────────────────────────────────────────
# Wealth analysis
# ─────────────────────────────────────────────────────────────

def wealth_analysis(chart: Dict) -> Dict[str, Any]:
    """财星的透藏根气、食伤财官与比劫分路，取消财星计数评级。"""
    context = _topic_conditions(chart, {"正财", "偏财", "比肩", "劫财", "食神", "伤官", "正官", "七杀"})
    wealth = [r for r in context["relevant_stems"] if r["ten_god"] in ("正财", "偏财")]
    lead, sections = wealth_reading(chart, context)
    sections += _topic_transit_reading(context)
    return {"topic": "财星条件", "level": "财星分路合参", "wealth_wx": WUXING_KE[_dm_wx(chart)],
            "wealth_stems": list(dict.fromkeys(r["stem"] for r in wealth)),
            "analysis": lead, "reading_sections": sections,
            "conditional_analysis": context, "diagnostic_only": True,
            "advice": ["财星指这张盘里的生克位置；实际收支和投资以财务记录为准。"]}

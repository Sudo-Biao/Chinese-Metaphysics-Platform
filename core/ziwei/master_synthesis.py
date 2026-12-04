"""
core/ziwei/master_synthesis.py
==============================
紫微斗数·综合论断（总汇合参 — 全功能激活后的最终汇总层）。

紫微以十二宫分论人生各域；一次完整读盘，须把命宫之命格、连同财帛/官禄/夫妻/
疾厄/福德各要宫之吉凶，及当前大限流年，合参于一处，成「一人·分宫吉凶·此运休咎」
之总论：单点（各要宫吉凶速览）→ 组合（命格×各宫×行运）→ 汇总（总评+总建议）。
"""
from __future__ import annotations
from typing import Dict, Any, List
from core.answer_contract import finalize_master_synthesis
from core.ziwei.condition_analysis import palace_scope

# 要宫 → 人生域
_KEY_PALACES = {
    "官禄宫": "事业", "财帛宫": "财运", "夫妻宫": "婚姻",
    "疾厄宫": "健康", "福德宫": "福分", "田宅宫": "家宅",
}


def _palace_verdict(palace: Dict[str, Any], chart: Dict[str, Any]) -> Dict[str, Any]:
    context = palace_scope(chart, palace)
    if not context.get("available"):
        return {"quality": "中", "verdict": "本宫定位资料不足，不能建立三方四正合参。", "condition_scope": context}
    # Colour is only navigation. A single 忌 or a positive numerical sum is not
    # a final domain verdict; both sides remain visible with their locations.
    quality = {"conditional_support": "吉", "conditional_caution": "凶"}.get(context["status"], "中")
    return {"quality": quality, "verdict": context["narrative"], "condition_scope": context,
            "status": context["status"], "status_label": context["status_label"]}


def build_ziwei_master_synthesis(chart: Dict[str, Any]) -> Dict[str, Any]:
    overview = chart.get("overview", {}) or {}
    synth = chart.get("mingge_synthesis", {}) or {}
    cf = chart.get("current_fortune", {}) or {}
    palaces = chart.get("palaces", []) or []

    if not overview.get("available") and not synth.get("available"):
        return {"available": False}

    ming_q = synth.get("composite_label", "") or overview.get("quality", "")
    ming_quality = overview.get("quality", "中")
    headline_ming = overview.get("headline", "")

    # ── 单点：各要宫吉凶速览 ──
    dims: List[Dict[str, Any]] = []
    for p in palaces:
        nm = p.get("name", "")
        if nm in _KEY_PALACES:
            v = _palace_verdict(p, chart)
            dims.append({"domain": _KEY_PALACES[nm], "palace": nm,
                         "quality": v["quality"], "verdict": v["verdict"],
                         "status_label": v.get("status_label", "资料不足"), "condition_scope": v["condition_scope"]})
    # 要宫排序：事业/财运/婚姻/健康/福分/家宅
    order = ["事业", "财运", "婚姻", "健康", "福分", "家宅"]
    dims.sort(key=lambda d: order.index(d["domain"]) if d["domain"] in order else 99)

    # 行运
    yun_line = ""
    if cf.get("available"):
        dx = cf.get("daxian", {}) or {}
        ln = cf.get("liunian", {}) or {}
        rng = dx.get("range", [])
        rng_s = f"{rng[0]}-{rng[1]}岁" if isinstance(rng, (list, tuple)) and len(rng) == 2 else ""
        yun_line = (f"现行大限{dx.get('palace', '')}（{rng_s}，坐{('、'.join(dx.get('major_stars', [])[:2]) or '无正曜')}），"
                    f"{cf.get('daxian_tone', '')}。" if dx else cf.get('decade_note', ''))
        if ln and ln.get('palace'):
            yun_line += f"{cf.get('current_year', '')}年流年入{ln['palace']}。"
        dims.append({"domain": "行运", "palace": dx.get("palace", ""),
                     "quality": "中",
                     "verdict": yun_line})

    # 当下时辰（此刻 × 命宫地支冲合 — 纳当下合参）
    moment_line = ""
    try:
        from core.calendar.current_moment import current_sizhu
        mo = current_sizhu()
        hour_zhi = mo.get("hour_zhi", "")
        soul = chart.get("soul_palace", {}) or {}
        soul_zhi = soul.get("earthly_branch", "") or soul.get("branch", "")
        from core.constants import LIUCHONG as _CHONG, LIUHE as _HE
        rel, mq = "平", "中"
        if soul_zhi and hour_zhi:
            if _CHONG.get(soul_zhi) == hour_zhi:
                rel, mq = f"冲命宫（{soul_zhi}）", "中"
            elif _HE.get(soul_zhi) == hour_zhi:
                rel, mq = f"合命宫（{soul_zhi}）", "中"
            else:
                rel, mq = "与命宫无冲合", "中"
        moment_line = (f"此刻{mo.get('hour_name', '')}（{mo.get('hour_gz', '')}时），时支{rel}；"
                       "这里只记录冲合关系，未建立《全书》应事规则，不据此单条判谋事成败。")
        dims.append({"domain": "当下", "palace": "", "quality": mq, "verdict": moment_line})
    except Exception:
        pass

    # ── 综合总评 ──
    # 要宫分数保留为诊断导航；总评服从命格条件图，不由各宫“吉/凶”平均产生。
    decision = synth.get("decision_model", {}) or {}
    decision_status = decision.get("status", "insufficient_evidence")
    if decision_status == "conditional_support_incomplete":
        overall_q, headline = "吉", "现有支持条件较多，但古籍品级与具体人生结果仍待制化链完备。"
    elif decision_status == "conditional_caution_requires_remedy_check":
        overall_q, headline = "凶", "现有牵制条件较多，须继续检查三方扶助、制化、救应与行运。"
    elif decision_status == "mixed_requires_resolution":
        overall_q, headline = "中", "支持与牵制条件并存，不能以分宫分数平均成单一吉凶。"
    else:
        overall_q, headline = "中", "现有证据不足，不宣布古籍格局品级或固定人生结论。"

    # ── 汇总段落 ──
    paras: List[str] = []
    paras.append(f"综观全盘，{headline_ming or ming_q}。" + (synth.get("composite_desc", "") or ""))
    if dims:
        dom_bits = [f"{d['domain']}：{d.get('status_label', '条件待核')}"
                    for d in dims if d["domain"] not in ("行运", "当下")]
        if dom_bits:
            paras.append("分宫合参为" + "；".join(dom_bits) + "。每项均展开本宫、三合与对宫星曜，不由单宫加减分排列人生领域高下。")
    if yun_line:
        paras.append("叠以行运：" + yun_line + "须把本命、大限、流年条件并列，当前不以单层宣布十年或一岁的固定休咎。")
    if moment_line:
        paras.append("当下时间附记：" + moment_line + "此项不参与命盘、行运或应事结论。")

    advice = "先核对本命三方、四化落宫与大限流年的共同作用，再针对实际领域给建议；煞忌或吉化单独出现均不直接决定成败。"
    advice += "具体解说须说明哪一宫、哪一星、何种会照以及尚未排除的制约，不以原文单句或单宫标签直接替现实作决定。"

    return finalize_master_synthesis({
        "available": True,
        "headline": headline,
        "overall_quality": overall_q,
        "ming_label": ming_q or ming_quality,
        "dimension_verdicts": dims,
        "integrated_paragraphs": paras,
        "master_advice": advice,
        "decision_model": decision,
        "diagnostic_only": True,
        "condition_analysis": synth.get("condition_analysis", {}),
        "methodology": {"school": "三方宫位条件整理；飞星与运限另层呈现",
                        "limitations": decision.get("unresolved_conditions", [])},
    }, "ziwei")

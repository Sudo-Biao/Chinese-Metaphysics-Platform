"""
core/ziwei/overview.py
======================
紫微斗数·命盘总论合成（综合总论层）。

紫微诸结果（命宫主星庙旺、命格评定、格局成破、三方四正会照、身宫命主、四化引动）
原散见各处。本引擎以「命主立命」为纲，织之成篇，扣命主作答，并提炼命格定盘
（评等+主星）置顶 hero。仿八字 overview 之法。
"""
from __future__ import annotations
from typing import Dict, Any, List

def _stars_with_bright(palace: Dict[str, Any]) -> str:
    out = []
    for s in palace.get("major_stars", []) or []:
        nm = s.get("name", "")
        br = s.get("brightness", "")
        out.append(f"{nm}（{br}）" if br else nm)
    return "、".join(out) if out else "无主星（借对宫）"


def synthesize_overview(chart: Dict[str, Any]) -> Dict[str, Any]:
    palaces = chart.get("palaces", []) or []
    if not palaces:
        return {"available": False}

    md = chart.get("metadata", {}) or {}
    ins = chart.get("insights", {}) or {}
    rating = ins.get("rating", {}) or {}
    patterns = ins.get("patterns", {}) or {}
    sj = chart.get("sanjiao_analysis", {}) or {}

    ming = next((p for p in palaces if p.get("is_soul")), None)
    body = next((p for p in palaces if p.get("is_body")), None)
    if not ming:
        return {"available": False}

    paras: List[Dict[str, str]] = []

    # ① 立命主星
    ming_stars = _stars_with_bright(ming)
    minor = "、".join(s.get("name", "") for s in (ming.get("minor_stars", []) or [])[:4])
    p1 = f"命宫坐{ming.get('earthly_branch','')}，主星{ming_stars}"
    if minor:
        p1 += f"，辅以{minor}"
    p1 += "。命宫为一身之主，定其禀赋、格局与终身气象。"
    paras.append({"title": "立命主星", "text": p1})

    # ② 命格评定
    overall = rating.get("overall", "")
    bright = rating.get("bright_in_sfsz", []) or []
    fallen = rating.get("fallen_in_sfsz", []) or []
    detriment = rating.get('detriment_in_sfsz', []) or []
    p2 = f"命宫及三方四正的主星亮度统计带为「{overall.replace('格', '') or '待核'}」；这是工程分组，不是古籍命格品级。"
    if bright:
        p2 += f"庙旺得地记录：{('、'.join(bright))}；仍须按各星的实际落宫、同宫及会照条件核对，不直接据此宣布成格。"
    if fallen:
        p2 += f"落陷记录：{('、'.join(fallen))}；须同时核对扶助与制化，不由亮度标签直接推定相应领域的现实事件。"
    if detriment:
        p2 += f"不得地记录：{'、'.join(detriment)}；本盘七级表中的‘不’不等于‘陷’，不可套入落陷分支。"
    paras.append({"title": "主星亮度记录", "text": p2})

    # ③ 格局成破
    good = patterns.get("good", []) or []
    bad = patterns.get("bad", []) or []
    if good or bad:
        p3 = ""
        if good:
            gnames = "、".join(g.get("name", "") for g in good)
            p3 += f"检测到格局候选：{gnames}；成立前提、未齐条件及破格项在条件明细逐项列出，不能把结构命中直接写成已成吉格。"
        if bad:
            bnames = "、".join(b.get("name", "") for b in bad)
            p3 += f"另有牵制结构候选：{bnames}；仍须核对同宫、会照、制化及救应，不等同现实事件已经确定。"
        paras.append({"title": "格局成破", "text": p3})

    # ④ 三方四正会照
    conv = sj.get("converging_stars", []) or []
    if conv:
        cs = "、".join(f"{c.get('star','')}（{c.get('palace','')}"
                      + (f"·化{c.get('mutagen','')}" if c.get('mutagen') else "") + "）"
                      for c in conv[:5])
        p4 = f"三方四正会照：{cs}。诸宫之星汇于命宫，吉星拱照则助力广，煞忌交冲则牵掣多。"
        paras.append({"title": "三方四正", "text": p4})

    # ⑤ 身宫命主
    soul_star = md.get("soul_star", "")
    body_star = md.get("body_star", "")
    wuxing_ju = md.get("five_elements", "")
    p5 = f"命主{soul_star}、身主{body_star}，{wuxing_ju}。"
    if body:
        bstars = _stars_with_bright(body)
        p5 += f"身宫坐{body.get('earthly_branch','')}（{body.get('name','')}），主星{bstars}——身宫主后天趋向、中年后渐显。"
    paras.append({"title": "身宫命主", "text": p5})

    # 5.5 当前运限（大限流年并入 — 后天之行运）
    cf = chart.get("current_fortune", {}) or {}
    if cf.get("available"):
        dx = cf.get("daxian", {}) or {}
        ln = cf.get("liunian", {}) or {}
        rng = dx.get("range", [])
        rng_s = f"{rng[0]}-{rng[1]}岁" if isinstance(rng, (list, tuple)) and len(rng) == 2 else ""
        stars = "、".join(dx.get("major_stars", [])[:3]) or "无主星（借对宫论）"
        pcf = f"现行大限行{dx.get('palace','')}（{dx.get('branch','')}，{rng_s}），坐{stars}。{cf.get('daxian_tone','')}。"
        if ln and ln.get("palace"):
            lstars = "、".join(ln.get("major_stars", [])[:2]) or "无主星"
            pcf += f"{cf.get('current_year','')}年流年入{ln.get('palace','')}（{lstars}）。"
        paras.append({"title": "当前运限", "text": pcf})

    # ⑥ 条件总评。亮度 rating 仅作兼容诊断带，不再直接映射人生吉凶。
    try:
        from core.ziwei.synthesis import synthesize_mingge
        conditional = synthesize_mingge(chart)
    except Exception:
        conditional = {}
    decision = conditional.get("decision_model", {}) or {}
    status = decision.get("status", "insufficient_evidence")
    q = {
        "conditional_support_incomplete": "吉",
        "conditional_caution_requires_remedy_check": "凶",
        "mixed_requires_resolution": "中",
        "insufficient_evidence": "中",
    }.get(status, "中")
    tone = conditional.get("composite_desc") or "当前证据不足，不能由亮度分宣布古籍格局品级。"
    tone = f"{conditional.get('composite_label', '古籍品级未定')}：{tone}"
    paras.append({"title": "命格总评", "text": tone})

    # 摘要
    headline = f"{ming.get('earthly_branch','')}命·{ming_stars}"
    if good:
        headline += f"·{good[0].get('name','')}候选"

    return {
        "available": True,
        "headline": headline,
        "quality": q,
        "rating": overall,
        "rating_scope": "brightness_diagnostic_only",
        "classical_grade_status": "undetermined",
        "decision_model": decision,
        "ming_branch": ming.get("earthly_branch", ""),
        "ming_stars": ming_stars,
        "soul_star": soul_star,
        "body_star": body_star,
        "five_elements": wuxing_ju,
        "top_pattern": good[0].get("name", "") if good else "",
        "verdict_line": tone,
        "paragraphs": paras,
    }

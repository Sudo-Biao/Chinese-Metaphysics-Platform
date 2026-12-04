"""
core/date_selection/consistency_audit.py
========================================
择日·一致性审核引擎（确定性层）。

核查跨模块矛盾：首选日分数高而力量推理链评弱、建除宜事而老黄历忌（或反之）、
黄道吉日却凶煞重、首选日竟犯岁破月破等。可测试、可复现。
"""
from __future__ import annotations
from typing import Dict, Any, List

_SEV_RANK = {"矛盾": 3, "注意": 2, "提示": 1}


def audit_consistency(result: Dict[str, Any]) -> Dict[str, Any]:
    findings: List[Dict[str, Any]] = []
    best = result.get("best_days", []) or []
    ausp = result.get("auspicious_days", []) or []
    top = best[0] if best else (ausp[0] if ausp else None)
    if not top:
        return {"available": True, "summary": {"矛盾": 0, "注意": 0, "提示": 0},
                "verdict": "本月无吉日可选，无可审核。", "findings": [], "clean": True}

    purpose = result.get("purpose", "")
    syn = result.get("zeri_synthesis", {}) or {}
    decision = top.get("selection_decision") or {}
    summarized = syn.get("selection_decision") or {}
    # Compare the same engine decision, not two independently thresholded scores.
    if decision and summarized and decision != summarized:
        findings.append({
            "id": "score_vs_force", "severity": "矛盾",
            "title": "候选条件 · 与综合卡不一致",
            "modules": ["首选吉日", "吉日力量推理链"],
            "detail": "综合卡与所选日期携带的条件对象不同。",
            "suggestion": "回到同一日期的规则记录，不用分数阈值替换条件。",
        })

    # ② 建除宜事 vs 老黄历宜忌（建除忌而黄历宜，或反之）
    od = str(top.get("officer_detail", ""))
    yi = top.get("yi", []) or []
    ji = top.get("ji", []) or []
    from .selector import PURPOSE_ALIASES, PURPOSE_YI_KEYWORDS, PURPOSE_JI_KEYWORDS
    key = PURPOSE_ALIASES.get(purpose, purpose)
    yi_hit = any(k in yi for k in PURPOSE_YI_KEYWORDS.get(key, []))
    ji_hit = any(k in ji for k in PURPOSE_JI_KEYWORDS.get(key, []))
    officer_avoids = bool((top.get('officer_condition') or {}).get('against_names'))
    pending = {r['name'] for r in (top.get('shensha_purpose') or {}).get('against', []) if not r.get('resolved_by_grade')}
    officer_avoids = officer_avoids and bool(pending & set((top.get('officer_condition') or {}).get('against_names', [])))
    if yi_hit and officer_avoids:
        findings.append({
            "id": "officer_vs_huangli", "severity": "注意",
            "title": "建除忌此事 · 老黄历却宜",
            "modules": ["建除十二神", "老黄历宜忌"],
            "detail": f"{top.get('officer','')}日对「{purpose}」的专条忌项尚未解决，而原历表列宜。",
            "suggestion": "核同一用事的原文和现有规则来源；不得另选通用吉日标签或假定吉神已经化解。",
        })
    if ji_hit:
        findings.append({
            "id": "huangli_ji", "severity": "矛盾",
            "title": "老黄历此日正忌所择之事",
            "modules": ["老黄历宜忌"],
            "detail": f"老黄历明列此日忌「{purpose}」，却被选为首选。",
            "suggestion": "老黄历忌某事者，纵分数较高亦不宜强用此事；当于吉日中另取不忌之日。",
        })

    # ③ 黄道吉日却凶煞重
    xs = top.get("xiong_sha", []) or []
    if (top.get("huangdao") or "黄道" in str(top.get("day_god_type", ""))) and len(xs) >= 4:
        findings.append({
            "id": "huangdao_but_sha", "severity": "提示",
            "title": "黄道与多个凶煞记录并存",
            "modules": ["黄道吉日", "凶煞"],
            "detail": f"该日虽属黄道吉日，然值{len(xs)}凶煞（{('、'.join(str(x) for x in xs[:3]))}等）。",
            "suggestion": "黄道与凶煞分别记录；须核凶煞是否正忌本事及有无制化，不能预设黄道必能解煞。",
        })

    # ④ 首选日犯岁破或月破；二者证据等级不可混同。
    month_rule = decision.get("month_break_condition") or {}
    if top.get("is_year_breaker") or (top.get("is_month_breaker") and month_rule.get("rejects_purpose") is not False):
        is_year = bool(top.get("is_year_breaker"))
        findings.append({
            "id": "top_is_breaker", "severity": "矛盾" if is_year else "注意",
            "title": "首选日竟犯" + ("岁破" if is_year else "月破"),
            "modules": ["首选吉日", "岁破月破"],
            "detail": ("首选日触发项目日支冲太岁保守过滤，候选池不应重新纳入。" if is_year
                       else month_rule.get("note", "首选日月破的具体用事分支未提供。")),
            "suggestion": "核原筛选条件，不以个人加分或展示层重算重新纳入。",
        })

    n_conflict = sum(1 for f in findings if f["severity"] == "矛盾")
    n_attn = sum(1 for f in findings if f["severity"] == "注意")
    n_tip = sum(1 for f in findings if f["severity"] == "提示")
    findings.sort(key=lambda f: -_SEV_RANK.get(f["severity"], 0))

    if n_conflict:
        verdict = f"发现 {n_conflict} 处跨模块矛盾，首选日宜复核或另择。"
    elif n_attn:
        verdict = f"未见硬性矛盾，有 {n_attn} 处需权衡之张力。"
    elif n_tip:
        verdict = f"各模块结论协调，余 {n_tip} 处常规提示。"
    else:
        verdict = "首选日各模块结论协调，无矛盾。"

    return {
        "available": True,
        "summary": {"矛盾": n_conflict, "注意": n_attn, "提示": n_tip},
        "verdict": verdict,
        "findings": findings,
        "clean": n_conflict == 0 and n_attn == 0,
    }

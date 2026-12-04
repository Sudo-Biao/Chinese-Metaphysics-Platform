"""
core/date_selection/synthesis.py
================================
择日·吉日力量综合推理链（子模块互助集成层）。

仿八字/玄空 synthesis：择日诸子模块（建除十二神、黄道黑道、吉神、凶煞、
二十八宿、岁破月破、老黄历宜忌）原各自成断，本引擎择「首选吉日」汇于一条
可见推理链。权重保留为诊断信息；最终可用性服从 selector 的条件规则优先级，
不允许通用吉神以加分抵消本事专忌或岁破。
"""
from __future__ import annotations
from typing import Dict, Any, List

_OFFICER_W = {"大吉": 2, "吉": 1, "吉凶互见": 0, "次吉": 1, "小吉": 1, "凶": -1, "大凶": -2}
_STAR_W = {"吉": 1, "大吉": 2, "凶": -1, "中": 0, "平": 0}


def synthesize_zeri(result: Dict[str, Any]) -> Dict[str, Any]:
    best = result.get("best_days", []) or []
    ausp = result.get("auspicious_days", []) or []
    top = best[0] if best else (ausp[0] if ausp else None)
    if not top:
        return {"available": False}

    purpose = result.get("purpose", "")
    factors: List[Dict[str, Any]] = []
    score = 0

    # ① 建除十二神
    on = top.get("officer_nature", "")
    w = _OFFICER_W.get(on, 0)
    score += w
    factors.append({"module": "建除十二神", "factor": f"{top.get('officer','')}日（{on}）",
                    "polarity": "利" if w > 0 else ("害" if w < 0 else "中"), "weight": w,
                    "note": (top.get("officer_detail", "") or "")[:42]})

    # ② 黄道黑道
    hd = top.get("huangdao")
    dg = top.get("day_god", "")
    dgt = top.get("day_god_type", "")
    if hd or "黄道" in str(dgt):
        score += 1
        factors.append({"module": "黄道吉日", "factor": f"黄道·{dg}", "polarity": "利", "weight": 1,
                        "note": "黄道为通用助力，仍须核对本事专宜专忌"})
    elif "黑道" in str(dgt):
        score -= 1
        factors.append({"module": "黑道凶日", "factor": f"黑道·{dg}", "polarity": "害", "weight": -1,
                        "note": "黑道凶日，须吉神化解方可用"})

    # ③ 吉神（天德月德等）
    js = []
    if top.get("tiande"):
        js.append("天德")
    if top.get("yuede"):
        js.append("月德")
    extra = top.get("ji_shen", []) or []
    if isinstance(extra, list):
        js += [str(x) for x in extra[:4]]
    js = list(dict.fromkeys(j for j in js if j))   # 去重保序
    if js:
        w = min(len(js), 3)
        score += w
        factors.append({"module": "吉神", "factor": "、".join(js[:4]), "polarity": "利", "weight": w,
                        "note": "德神为条件性助力；克冲刑破与本事专忌仍须另核"})

    # ④ 凶煞
    xs = top.get("xiong_sha", []) or []
    if isinstance(xs, list) and xs:
        w = -min(len(xs), 3)
        score += w
        factors.append({"module": "凶煞", "factor": "、".join(str(x) for x in xs[:4]),
                        "polarity": "害", "weight": w, "note": "凶煞临值，须避其所忌、以吉神制之"})

    # ⑤ 二十八宿
    sn = top.get("star_nature", "")
    w = _STAR_W.get(sn, 0)
    score += w
    factors.append({"module": "二十八宿", "factor": f"{top.get('star','')}宿（{sn or '中'}）",
                    "polarity": "利" if w > 0 else ("害" if w < 0 else "中"), "weight": w,
                    "note": "二十八宿值日，定其宜忌之事"})

    # ⑥ 岁破月破
    if top.get("is_year_breaker"):
        score -= 5
        factors.append({"module": "岁破", "factor": "犯岁破", "polarity": "害", "weight": -5,
                        "note": "日支冲太岁按项目保守策略过滤，不借山方原文冒称所有用事的日法"})
    elif top.get("is_month_breaker"):
        score -= 3
        factors.append({"module": "月破", "factor": "犯月破", "polarity": "害", "weight": -3,
                        "note": ((top.get("selection_decision") or {}).get("month_break_condition") or {}).get("note", "须核月破具体用事分支")})

    # ⑦ 老黄历宜忌与所择之事
    yi = top.get("yi", []) or []
    ji = top.get("ji", []) or []
    from .selector import PURPOSE_ALIASES, PURPOSE_YI_KEYWORDS, PURPOSE_JI_KEYWORDS
    key = PURPOSE_ALIASES.get(purpose, purpose)
    yi_hit = any(k in yi for k in PURPOSE_YI_KEYWORDS.get(key, []))
    ji_hit = any(k in ji for k in PURPOSE_JI_KEYWORDS.get(key, []))
    if yi_hit:
        score += 1
        factors.append({"module": "老黄历宜忌", "factor": f"宜「{purpose}」", "polarity": "利", "weight": 1,
                        "note": "老黄历此日正宜所择之事，名实相符"})
    elif ji_hit:
        score -= 2
        factors.append({"module": "老黄历宜忌", "factor": f"忌「{purpose}」", "polarity": "害", "weight": -2,
                        "note": "老黄历此日忌所择之事，虽分数尚可亦须慎用"})

    # ⑧ 最终评定由条件规则决定，综合力只作解释性诊断。
    decision = top.get("selection_decision", {}) or {}
    eligibility = decision.get("eligibility", "mixed")
    if eligibility == "preferred":
        label, desc = "优先候选", "本事专宜规则同向，且未触发高优先级否决；实际用时与未决分支仍须核对。"
    elif eligibility == "candidate":
        label, desc = "条件候选", "至少一项本事专宜成立；其余通用吉凶与个人条件尚须合参。"
    elif eligibility == "mixed":
        label, desc = "条件相杂", "专属规则未形成同向结论，不应仅凭通用分数称为吉日。"
    elif eligibility == "review":
        label, desc = "有待复核", decision.get("reason", "须核具体用事与未决分支。")
    else:
        label, desc = "未入候选", decision.get("reason", "触发本事专忌或项目过滤条件。")

    seg = []
    for f in factors:
        pol = {"利": "＋", "害": "－", "中": "·"}.get(f["polarity"], "·")
        seg.append(f"〔{f['module']}〕{pol}{f['factor']}")
    chain_text = "　→　".join(seg) + f"　⟹　{label}（规则：{decision.get('reason','待合参')}；诊断分{score:+d}）"

    return {
        "available": True,
        "top_date": top.get("date", ""),
        "top_ganzhi": top.get("ganzhi", ""),
        "factors": factors,
        "composite_score": score,
        "diagnostic_score": score,
        "selection_decision": decision,
        "diagnostic_only": True,
        "decision_model": {"status_label": label, "reason": desc, "established": False, "score_decides": False},
        "decision_basis": "条件规则优先；诊断分不得跨级抵消",
        "composite_label": label,
        "composite_desc": desc,
        "chain_text": chain_text,
    }

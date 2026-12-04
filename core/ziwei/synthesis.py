"""
core/ziwei/synthesis.py
=======================
紫微斗数·命格条件综合推理链（子模块互助集成层）。

仿八字 synthesis：紫微诸子模块（命宫主星庙旺、三方四正明暗、格局成破、
煞星交冲、四化引动）原各自成断，本引擎将其汇于一条可见推理链——以命宫主星
立基，叠加三方会照之明暗、格局之成破、煞星之多寡、四化之引动，每因子标明
【来源模块·利/害/中·诊断权重】，形成条件状态。分值只帮助检查信息覆盖，
不冒充《紫微斗数全书》的上中下格裁决。
"""
from __future__ import annotations
from typing import Dict, Any, List
from core.ziwei.condition_analysis import build_condition_analysis, STATUS_LABELS

_SHA = {"擎羊", "陀罗", "火星", "铃星", "地空", "地劫"}
_BRIGHT_OK = {"庙", "旺", "得"}
_FALLEN = {"陷", "不"}


def synthesize_mingge(chart: Dict[str, Any]) -> Dict[str, Any]:
    palaces = chart.get("palaces", []) or []
    if not palaces:
        return {"available": False}

    ins = chart.get("insights", {}) or {}
    rating = ins.get("rating", {}) or {}
    bsp = chart.get("birth_sihua", {}) or {}

    ming = next((p for p in palaces if p.get("is_soul")), None)
    if not ming:
        return {"available": False}
    analysis = build_condition_analysis(chart)
    if not analysis.get("available"):
        return {"available": False}
    sfsz_idx = set(analysis["scope"]["scope_indices"])

    factors: List[Dict[str, Any]] = []
    score = 0

    # ① 命宫主星 + 庙旺（立基）
    ming_majors = ming.get("major_stars", []) or []
    if ming_majors:
        names = []
        bright_n = 0
        for s in ming_majors:
            br = s.get("brightness", "")
            names.append(f"{s.get('name','')}（{br}）" if br else s.get("name", ""))
            if br in _BRIGHT_OK:
                bright_n += 1
            elif br in _FALLEN:
                bright_n -= 1
        if bright_n > 0:
            score += 2
            pol, w = "利", 2
            note = "命宫有庙旺得地主星；此为亮度条件，须继续核对同宫、三方与四化制约"
        elif bright_n < 0:
            score -= 2
            pol, w = "害", -2
            note = "命宫有落陷记录；须核对三方扶助及制化，不由亮度单项判定禀赋高下"
        else:
            pol, w = "中", 0
            note = "命宫主星平和"
        factors.append({"module": "命宫主星", "factor": "、".join(names), "polarity": pol,
                        "weight": w, "note": note})
    else:
        factors.append({"module": "命宫主星", "factor": "命宫无主星", "polarity": "中",
                        "weight": 0, "note": "命无正曜，须核对对宫及财官会照；不把对宫星直接改写成本宫坐守"})

    # ② 三方四正明暗
    bright = rating.get("bright_in_sfsz", []) or []
    fallen = rating.get("fallen_in_sfsz", []) or []
    detriment = rating.get('detriment_in_sfsz', []) or []
    if bright:
        score += min(len(bright), 3)
        factors.append({"module": "三方四正", "factor": f"{len(bright)}星庙旺得地会照", "polarity": "利",
                        "weight": min(len(bright), 3),
                        "note": "庙旺得地者：" + "、".join(bright) + "；亮度不能取代逐星条件判断"})
    if fallen:
        score -= min(len(fallen), 3)
        factors.append({"module": "三方四正", "factor": f"{len(fallen)}星落陷", "polarity": "害",
                        "weight": -min(len(fallen), 3),
                        "note": "落陷者：" + "、".join(fallen) + "；另查同宫、会照及四化是否存在制约或救应"})
    if detriment:
        factors.append({'module': '三方四正', 'factor': '、'.join(detriment) + '不得地',
                        'polarity': '中', 'weight': 0,
                        'note': '本盘七级表中的“不”不等于“陷”；分别合看守照、四化与制化，不借落陷旧注另断。'})

    # ③ 格局成破
    for candidate in analysis["pattern_checks"]:
        evidence = "；".join(str(item) for item in candidate["evidence"])
        breaks = "；".join(str(item) for item in candidate["break_conditions"])
        factors.append({"module": "格局成破", "factor": f"格局候选·{candidate['name']}", "polarity": "中",
                        "weight": 0, "note": candidate["status_label"] + "。"
                        + ("盘面依据：" + evidence + "。" if evidence else "")
                        + ("制约：" + breaks + "。" if breaks else "") + candidate["note"]})

    # ④ 煞星交冲（命宫三方四正）
    sha_found = []
    for p in palaces:
        if p.get("index") in sfsz_idx:
            for s in (p.get("minor_stars", []) or []) + (p.get("adj_stars", []) or []):
                if s.get("name") in _SHA:
                    sha_found.append(f"{s.get('name')}（{p.get('name','')}）")
    if sha_found:
        pen = min(len(sha_found), 3)
        score -= pen
        factors.append({"module": "煞星", "factor": f"{len(sha_found)}煞入命三方", "polarity": "害",
                        "weight": -pen, "note": "、".join(sha_found) + "；须逐宫核对制化，不能由煞星数量直接推定事件"})

    # ⑤ 四化引动（生年四化落命宫三方四正）
    sihua = (bsp.get("sihua", {}) or {}) if bsp.get("available") else {}
    for hua in ("化禄", "化权", "化科"):
        h = sihua.get(hua, {}) or {}
        if h.get("palace_idx") in sfsz_idx:
            score += 1
            factors.append({"module": "四化引动", "factor": f"{hua}·{h.get('star','')}入{h.get('palace','')}",
                            "polarity": "利", "weight": 1,
                            "note": f"生年{hua}照命三方，{('增福禄' if hua=='化禄' else '掌权柄' if hua=='化权' else '增名声')}"})
    hj = sihua.get("化忌", {}) or {}
    if hj.get("palace_idx") in sfsz_idx:
        score -= 1
        factors.append({"module": "四化引动", "factor": f"化忌·{hj.get('star','')}入{hj.get('palace','')}",
                        "polarity": "害", "weight": -1,
                        "note": "生年化忌冲扰命三方，主该宫之事纠缠、损耗"})

    # ⑥ 条件裁决。《全书》要求三方守照、生克制化与落宫合参，并未给出
    # 本项目这组加权阈值。因此分数只作诊断，结论由正反条件是否并存决定。
    # Compatibility factors may aggregate brightness. The result state instead
    # follows the complete, located condition records (including auxiliary stars).
    details = analysis["scope"]
    supporting = details["supporting_conditions"]
    opposing = details["opposing_conditions"]
    unresolved = list(analysis["unresolved_conditions"])
    if not (chart.get("insights", {}) or {}).get("patterns"):
        unresolved.append("格局成破数据缺失")

    if details["missing"]:
        label = "证据不足"
        desc = "三方四正宫位资料未齐，不把未取得的宫位当作没有扶助或牵制。"
        decision_status = "insufficient_evidence"
    elif supporting and opposing:
        label = "命格条件相参"
        desc = "支持与牵制条件并存，须逐条处理成格、破格、救应与生克制化，不能由总分裁成单一品级。"
        decision_status = "mixed_requires_resolution"
    elif supporting:
        label = "现有条件偏利（待完备）"
        desc = "目前观察到支持条件，但资料与制化链未完备，不据此外推固定人生结果。"
        decision_status = "conditional_support_incomplete"
    elif opposing:
        label = "现有条件偏阻（待救应）"
        desc = "目前观察到牵制条件，仍须检查三方扶助、制化、行运与反例。"
        decision_status = "conditional_caution_requires_remedy_check"
    else:
        label = "证据不足"
        desc = "当前模块没有形成足以裁决的支持或牵制链。"
        decision_status = "insufficient_evidence"

    if details["supporting_conditions"]:
        desc += " 本盘扶助线索：" + "、".join(details["supporting_conditions"]) + "。"
    if details["opposing_conditions"]:
        desc += " 同时见：" + "、".join(details["opposing_conditions"]) + "；不可按数量相抵。"

    seg = []
    for f in factors:
        pol = {"利": "＋", "害": "－", "中": "·"}.get(f["polarity"], "·")
        seg.append(f"〔{f['module']}〕{pol}{f['factor']}")
    chain_text = "　→　".join(seg) + f"　⟹　{label}（诊断分{score:+d}，非古籍品级）"

    # 后天行运（大限流年并入，单列不改先天命格评定）
    cf = chart.get("current_fortune", {}) or {}
    fortune_note = ""
    if cf.get("available"):
        dx = cf.get("daxian", {}) or {}
        ln = cf.get("liunian", {}) or {}
        chain_text += f"　‖后天‖　〔现行大限〕{dx.get('palace','')}（{('、'.join(dx.get('major_stars', [])[:2]) or '无主星')}）"
        if ln and ln.get("palace"):
            chain_text += f" · {cf.get('current_year','')}年流年{ln.get('palace','')}"
        fortune_note = cf.get("daxian_tone", "")

    return {
        "available": True,
        "ming_branch": ming.get("earthly_branch", ""),
        "rating": rating.get("overall", ""),
        "factors": factors,
        "composite_score": score,
        "diagnostic_score": score,
        "composite_label": label,
        "composite_desc": desc,
        "classical_grade_status": "undetermined",
        "condition_analysis": analysis,
        "decision_model": {
            "status": decision_status,
            "status_label": STATUS_LABELS.get(decision_status, label),
            "supporting_conditions": supporting,
            "opposing_conditions": opposing,
            "unresolved_conditions": unresolved,
            "rule_ids": [
                "ziwei-quanshu-sanfang-grade",
                "ziwei-quanshu-star-palace-control",
                "ziwei-quanshu-year-stem-sihua",
            ],
            "prohibition": "不得以诊断总分代替三方守照、生克制化、落宫和成破救应裁决",
        },
        "current_fortune_note": fortune_note,
        "chain_text": chain_text,
    }

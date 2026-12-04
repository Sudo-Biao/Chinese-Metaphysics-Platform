"""
core/ziwei/consistency_audit.py
===============================
紫微斗数·命盘一致性审核引擎（确定性层）。

紫微诸子模块各自成断，彼此可能潜藏矛盾：命格评等高而推理链评弱、吉格凶格并见
未明孰主、命宫主星陷而仍评上格、煞忌交冲而命格仍高……本引擎据已知矛盾型态
确定性核查，产出结构化「审核发现」，每条标明涉及模块、轻重、缘由、建议。
可测试、可复现；其上另有 AI 审定层。
"""
from __future__ import annotations
from typing import Dict, Any, List
from core.ziwei.condition_analysis import palace_scope

_SEV_RANK = {"矛盾": 3, "注意": 2, "提示": 1}

# 评等 / 推理链评定 → 三级（高/中/低），以便比对
_RATING_TIER = {"上格": 2, "中上格": 2, "中格": 1, "平格": 1, "中下格": 0, "下格": 0}
_SHA = {"擎羊", "陀罗", "火星", "铃星", "地空", "地劫"}
_FALLEN = {"陷", "不"}


def audit_consistency(chart: Dict[str, Any]) -> Dict[str, Any]:
    findings: List[Dict[str, Any]] = []

    palaces = chart.get("palaces", []) or []
    ins = chart.get("insights", {}) or {}
    rating = ins.get("rating", {}) or {}
    patterns = ins.get("patterns", {}) or {}
    fs = ins.get("feihua_summary", {}) or {}
    mg = chart.get("mingge_synthesis", {}) or {}
    ming = next((p for p in palaces if p.get("is_soul")), None)

    overall = rating.get("overall", "")
    comp = mg.get("composite_label", "")
    # 仍比较旧亮度带与条件图，以暴露旧接口可能误导；审核建议不得把亮度带当古籍品级。
    r_tier = _RATING_TIER.get(overall)

    # Brightness and a conditional synthesis are different dimensions, not
    # grades to subtract. Do not manufacture a conflict or prescribe a downgrade.
    if overall and comp:
        findings.append({
            "id": "rating_scope_distinction", "severity": "提示",
            "title": "亮度统计与条件合参须分开阅读",
            "modules": ["主星亮度记录", "命盘条件综合"],
            "detail": f"旧接口亮度带「{overall}」与条件状态「{comp}」计算口径不同。",
            "suggestion": "前者只记录主星亮度，后者保留支持与牵制条件；不能相减、升降档，也不能任选其中一项代替古籍定格。",
        })

    # ② 吉格 + 凶格并存
    good = patterns.get("good", []) or []
    bad = patterns.get("bad", []) or []
    if good and bad:
        findings.append({
            "id": "good_bad_coexist",
            "severity": "提示",
            "title": "不同格局候选并见 · 核对成破条件",
            "modules": ["格局成破"],
            "detail": f"支持结构候选（{('、'.join(g.get('name','') for g in good))}），"
                      f"牵制结构候选（{('、'.join(b.get('name','') for b in bad))}）。",
            "suggestion": "分别核对每一候选的坐守、会照、未齐条件、制约与救应；候选同时出现本身不是硬性数据矛盾，更不证明已经成格。",
        })

    # ③ 命宫主星落陷 vs 命格评等高
    if ming and r_tier == 2:
        majors = ming.get("major_stars", []) or []
        fallen_majors = [s.get("name", "") for s in majors if s.get("brightness", "") in _FALLEN]
        if fallen_majors:
            findings.append({
                "id": "ming_fallen_but_high",
                "severity": "注意",
                "title": "本宫落陷与三方亮度记录并存",
                "modules": ["命宫主星", "命格评等"],
                "detail": f"命宫主星{('、'.join(fallen_majors))}落陷，主星聚合亮度带为「{overall}」。",
                "suggestion": "聚合统计不能遮蔽本宫记录；逐项展开相关宫星，不由一个均值宣布救应已经成立。",
            })

    # ④ 煞忌交冲 vs 命格评等高
    soul_chong = fs.get("soul_chong", []) or []
    double_ji = fs.get("double_ji", []) or []
    sj_idx = set(palace_scope(chart, ming).get("scope_indices", [])) if ming else set()
    sha_n = sum(1 for p in palaces if p.get("index") in sj_idx
                for s in (p.get("minor_stars", []) or []) + (p.get("adj_stars", []) or [])
                if s.get("name") in _SHA)
    if r_tier == 2 and (soul_chong or sha_n >= 3):
        bits = []
        if soul_chong:
            bits.append(f"{len(soul_chong)}化忌冲命")
        if sha_n >= 3:
            bits.append(f"{sha_n}煞入命三方")
        findings.append({
            "id": "shaji_vs_high",
            "severity": "注意",
            "title": "亮度统计未覆盖煞忌与飞化条件",
            "modules": ["煞星四化", "命格评等"],
            "detail": f"另有{('、'.join(bits))}的记录，不属于主星亮度均值的计算内容。",
            "suggestion": "回到实际起宫、落宫与星曜核对，并区分生年四化和宫干飞化；不得按煞忌个数下调古籍品级，也不得用亮度分抵消这些条件。",
        })

    # ⑤ 空宫坐命
    if ming and not (ming.get("major_stars") or []):
        findings.append({
            "id": "empty_ming",
            "severity": "提示",
            "title": "命宫无正曜 · 借星论命",
            "modules": ["命宫主星"],
            "detail": "命宫无主星（空宫），须借对宫（迁移宫）主星论命。",
            "suggestion": "展开对宫和两三合宫的实际星曜记录；借照不等于把对宫星移入本宫，也不单凭空宫推断性情。",
        })

    # ⑥ 双忌叠宫
    if double_ji:
        gongs = list(dict.fromkeys(d.get("to", "") for d in double_ji if d.get("to")))
        findings.append({
            "id": "double_ji_warn",
            "severity": "提示",
            "title": "本命化忌宫另见忌入 · 须区分层次",
            "modules": ["四化飞星"],
            "detail": "宫干飞化记录与本命化忌在" + "、".join(gongs) + "相逢；链路为" + "；".join(f"{d.get('from','')}化忌{d.get('star','')}入{d.get('to','')}" for d in double_ji) + "。",
            "suggestion": "此项核对起宫、所化星曜和落宫，不把同宫计数直接当作灾损严重度；飞星解释还须补充对应流派方法证据。",
        })

    n_conflict = sum(1 for f in findings if f["severity"] == "矛盾")
    n_attn = sum(1 for f in findings if f["severity"] == "注意")
    n_tip = sum(1 for f in findings if f["severity"] == "提示")
    findings.sort(key=lambda f: -_SEV_RANK.get(f["severity"], 0))

    if n_conflict:
        verdict = f"发现 {n_conflict} 处跨模块矛盾，宜审定后再据以论命。"
    elif n_attn:
        verdict = f"未见硬性矛盾，有 {n_attn} 处需权衡之张力。"
    elif n_tip:
        verdict = f"当前核对范围内有 {n_tip} 处阅读提示；不代表全部传统论法已通过审核。"
    else:
        verdict = "当前已实现的核对项未发现矛盾，不代表所有传统判断均已验证。"

    return {
        "available": True,
        "summary": {"矛盾": n_conflict, "注意": n_attn, "提示": n_tip},
        "verdict": verdict,
        "findings": findings,
        "clean": n_conflict == 0 and n_attn == 0,
    }

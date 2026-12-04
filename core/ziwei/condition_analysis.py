"""Trace the existing chart's conditions without inventing a second chart.

The book supplies an order of examination, not a numerical scoring formula.
This layer preserves locations, counterconditions, pattern candidates and time
layers. It does not treat observing a combination as proving its efficacy.
Electronic witnesses below were re-read on 2026-11-10; ancient print collation
and a complete star-by-palace control model are NOT claimed as completed.
"""
from __future__ import annotations

from typing import Any

METHOD_BASIS = [
    {"title": "《紫微斗数全书》卷一·太微赋", "quote": "星临庙旺，再观生克之机。命坐强宫，细察制化之理。",
     "plain": "庙旺只是考察的一层；仍须结合星曜之间的作用和所在宫位，不能由亮度分代替完整判断。",
     "url": "https://zh.wikisource.org/zh-hans/紫微斗數全書/卷一"},
    {"title": "《紫微斗数全书》卷三·谈星要论", "quote": "第一看命宫吉凶庙旺化吉化忌生克。次看身主吉凶生克。三看迁移财帛官禄三方星辰刑冲克破。",
     "plain": "先看命宫，再核身主及迁移、财帛、官禄等相关宫位；本宫与会照条件须同时保留，不能只摘一颗星的断语。",
     "url": "https://zh.wikisource.org/zh-hans/紫微斗數全書/卷三"},
    {"title": "《紫微斗数全书》卷三·论二限太岁吉凶", "quote": "须详大限独守吉凶何如，小限独守吉凶何如，太岁独守吉凶何如。",
     "plain": "大限、小限、流年各有自己的宫位和条件；先分别核对，再看相逢、对照，不能把三个层次混成一项结论。",
     "url": "https://zh.wikisource.org/zh-hans/紫微斗數全書/卷三"},
]

STATUS_LABELS = {
    "mixed_requires_resolution": "支持与牵制并见，须逐项合参",
    "conditional_support": "观察到支持条件，仍须核对制约",
    "conditional_caution": "观察到牵制条件，仍须核对救应",
    "insufficient_evidence": "盘面资料不足",
}
_AUXILIARIES = {"左辅", "右弼", "文昌", "文曲", "天魁", "天钺", "禄存"}
_OBSTRUCTIONS = {"擎羊", "陀罗", "火星", "铃星", "地空", "地劫"}
_BRIGHT = {"庙", "旺", "得"}
_FALLEN = {"陷", "不", "落"}
_HUA = {"禄": "化禄", "权": "化权", "科": "化科", "忌": "化忌"}


def stars(palace: dict) -> list[dict]:
    rows = []
    for group in ("major_stars", "minor_stars", "adj_stars"):
        for star in palace.get(group, []) or []:
            star = star if isinstance(star, dict) else {"name": str(star)}
            if star.get("name"):
                rows.append({"name": star["name"], "brightness": star.get("brightness", ""),
                             "mutagen": _HUA.get(star.get("mutagen"), star.get("mutagen", "")),
                             "group": group, "palace": palace.get("name", ""),
                             "palace_idx": palace.get("index"), "branch": palace.get("earthly_branch", "")})
    return rows


def describe_star(star: dict) -> str:
    detail = "·".join(str(star[k]) for k in ("brightness", "mutagen") if star.get(k))
    return f"{star['name']}（{detail}）" if detail else star["name"]


def palace_scope(chart: dict, anchor: dict) -> dict[str, Any]:
    """Actual four-palace geometry and natal transformations; no star-count vote."""
    index = anchor.get("index")
    if type(index) is not int or not 0 <= index < 12:
        return {"available": False, "missing": ["本宫索引缺失或无效"]}
    indices = [index, (index + 4) % 12, (index + 8) % 12, (index + 6) % 12]
    by_index = {p.get("index"): p for p in chart.get("palaces", []) if isinstance(p, dict)}
    rows, all_stars, missing = [], [], []
    for offset, idx in enumerate(indices):
        palace = by_index.get(idx)
        if palace is None:
            missing.append(f"三方四正第 {idx + 1} 宫资料缺失")
            continue
        star_rows = stars(palace); all_stars.extend(star_rows)
        majors = [s for s in star_rows if s["group"] == "major_stars"]
        auxiliaries = [s for s in star_rows if s["group"] != "major_stars"]
        role = ["本宫", "三合宫", "三合宫", "对宫"][offset]
        description = f"{role}：{palace.get('name', '')}（{palace.get('earthly_branch', '')}），"
        description += "主星" + ("、".join(map(describe_star, majors)) or "未见正曜记录")
        if auxiliaries:
            description += "；辅杂曜" + "、".join(map(describe_star, auxiliaries))
        rows.append({"palace_idx": idx, "palace": palace.get("name", ""), "branch": palace.get("earthly_branch", ""),
                     "role": role, "stars": star_rows, "description": description + "。"})
    supporting, opposing = [], []
    for star in all_stars:
        location = f"{star['palace']}的{describe_star(star)}"
        if star["name"] in _AUXILIARIES or star["mutagen"] in ("化禄", "化权", "化科") or (star["group"] == "major_stars" and star["brightness"] in _BRIGHT):
            supporting.append(location)
        if star["name"] in _OBSTRUCTIONS or star["mutagen"] == "化忌" or (star["group"] == "major_stars" and star["brightness"] in _FALLEN):
            opposing.append(location)
    if missing:
        status = "insufficient_evidence"
    elif supporting and opposing:
        status = "mixed_requires_resolution"
    elif supporting:
        status = "conditional_support"
    elif opposing:
        status = "conditional_caution"
    else:
        status = "insufficient_evidence"
    own_row = next((r for r in rows if r["palace_idx"] == index), None)
    own = own_row["description"] if own_row else "本宫资料不足。"
    adjacent = "；".join(f"{r['palace']}（{r['branch']}）：" + ("、".join(describe_star(s) for s in r["stars"] if s["group"] == "major_stars") or "未见正曜记录") for r in rows if r["palace_idx"] != index)
    narrative = own + ("三方对照为" + adjacent + "。" if adjacent else "")
    if supporting:
        narrative += "可察扶助条件：" + "、".join(supporting) + "。"
    if opposing:
        narrative += "同时核对牵制条件：" + "、".join(opposing) + "。"
    if own_row and not any(s["group"] == "major_stars" and s["palace_idx"] == index for s in all_stars):
        narrative += "本宫无正曜，另列对宫供借照核对，不把对宫星移动为本宫坐守。"
    narrative += "这些是盘面条件记录，扶助与牵制不按数量相抵，具体生克、制化和应事仍须逐条核定。"
    return {"available": True, "anchor_palace": anchor.get("name", ""), "scope_indices": indices,
            "palaces": rows, "supporting_conditions": supporting, "opposing_conditions": opposing,
            "missing": missing, "status": status, "status_label": STATUS_LABELS[status], "narrative": narrative}


def pattern_checks(chart: dict) -> list[dict]:
    patterns = (chart.get("insights") or {}).get("patterns") or {}
    rows = []
    for kind in ("good", "bad"):
        for item in patterns.get(kind, []) or []:
            breaks = item.get("break_conditions", []) or []
            partial = bool(item.get("is_partial"))
            label = "条件未齐" if partial else "见制约，须核成破" if breaks else "结构命中，尚非最终定格"
            rows.append({"name": item.get("name", ""), "kind": kind,
                         "status_label": label, "is_partial": partial,
                         "evidence": item.get("evidence", []) or [], "break_conditions": breaks,
                         "meaning": item.get("meaning", ""),
                         "note": "沿用本次格局检测的条件记录；命中候选不能省略破格、救应与版本前提。"})
    return rows


def layer_relations(daxian: dict | None, liunian: dict | None, xiaoxian: dict | None) -> list[dict]:
    rows = []
    layers = [("大限", daxian), ("流年太岁", liunian), ("小限", xiaoxian)]
    for i, (left_name, left) in enumerate(layers):
        for right_name, right in layers[i + 1:]:
            if not left or not right or type(left.get("palace_idx")) is not int or type(right.get("palace_idx")) is not int:
                continue
            delta = (right["palace_idx"] - left["palace_idx"]) % 12
            relation = "同宫" if delta == 0 else "对照" if delta == 6 else "三合照会" if delta in (4, 8) else "分别落宫"
            rows.append({"left": left_name, "right": right_name, "relation": relation,
                         "description": f"{left_name}在{left.get('palace', '')}（{left.get('branch', '')}），{right_name}在{right.get('palace', '')}（{right.get('branch', '')}）：{relation}。"})
    return rows


def build_condition_analysis(chart: dict) -> dict:
    palaces = chart.get("palaces", []) or []
    soul = next((p for p in palaces if p.get("is_soul") or p.get("name") == "命宫"), None)
    if not soul:
        return {"available": False}
    scope = palace_scope(chart, soul)
    if not scope.get("available"):
        return scope
    body = next((p for p in palaces if p.get("is_body")), None)
    natal = (chart.get("birth_sihua") or {}).get("sihua") or {}
    hua_text = "；".join(f"{hua}：{record.get('star', '')}入{record.get('palace', '')}" for hua, record in natal.items())
    patterns = pattern_checks(chart)
    from .star_clause_conditions import evaluate_star_clauses
    star_clauses = evaluate_star_clauses(chart)
    from .palace_text_context import build_palace_text_contexts
    palace_texts = build_palace_text_contexts(chart)
    steps = [
        {"title": "命身定位", "description": f"命宫位于{soul.get('earthly_branch', '')}。" + (f"身宫位于{body.get('name', '')}（{body.get('earthly_branch', '')}）。" if body else "身宫资料未返回。")},
        {"title": "本宫与三方四正", "description": scope["narrative"]},
        {"title": "生年四化落宫", "description": (hua_text + "。生年四化与宫干飞化、大限四化分层核对。") if hua_text else "本次未取得生年四化明细。"},
        {"title": "格局成破", "description": "；".join(p["name"] + "：" + p["status_label"] for p in patterns) or "本次检测未返回格局候选；不能据此反证不存在任何格局。"},
    ]
    flight = chart.get("feihua_chains") or {}
    if flight.get("available"):
        steps.append({"title": "宫干飞化另层核对", "description": "本盘已附宫干飞化链，作为飞星层单列；不把其禄忌链规则直接当作三合派格局成败的同义条件。"})
    limits = list(scope["missing"])
    if not body:
        limits.append("身宫记录缺失")
    if len(natal) < 4:
        limits.append("生年四化落点未齐四项")
    limits.extend(["逐星与宫位的生克制化尚未形成完整、逐条校本的规则模型", "本次资料不足以宣布原书最终格局品级或具体事件必然发生"])
    return {"available": True, "schema_version": 2, "scope": scope, "steps": steps,
            "star_clause_conditions": star_clauses,
            "palace_text_contexts": palace_texts,
            "pattern_checks": patterns, "method_basis": METHOD_BASIS, "unresolved_conditions": limits,
            "source_note": "所引为公开电子校录本的方法条文，未冒充原刻影像逐字校勘；上列现代解释不是古籍原文。"}

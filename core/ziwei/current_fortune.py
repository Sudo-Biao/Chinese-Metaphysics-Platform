"""
core/ziwei/current_fortune.py
=============================
紫微斗数·当前运限（大限流年并入主读盘 — 时间维度）。

原紫微主读盘（六件套）只断本命十二宫，不言「现行何大限、今年流年落何宫」。
然紫微之用，正在以大限流年行运叠盘。本模块据命盘已有之 decadal_range（大限
年龄段）、ages（小限虚岁）、decadal_stem（大限宫干），萃取「当前大限宫 + 当年
流年宫 + 大限四化」，供 overview/synthesis/perspectives 织入。
"""
from __future__ import annotations
from typing import Dict, Any, List, Optional
from core.ziwei.condition_analysis import layer_relations, STATUS_LABELS


_JI = {"紫微", "天府", "天相", "天梁", "太阳", "太阴", "天机", "天同", "武曲",
       "禄存", "天魁", "天钺", "左辅", "右弼", "文昌", "文曲"}
_SHA = {"擎羊", "陀罗", "火星", "铃星", "地空", "地劫", "化忌"}
_BRIGHT = {"庙", "旺", "得", "利"}
_FALLEN = {"陷", "不", "落"}
_STEM_MAP = {
    "jiaHeavenly": "甲", "yiHeavenly": "乙", "bingHeavenly": "丙",
    "dingHeavenly": "丁", "wuHeavenly": "戊", "jiHeavenly": "己",
    "gengHeavenly": "庚", "xinHeavenly": "辛", "renHeavenly": "壬",
    "guiHeavenly": "癸",
}


def _star_names(stars) -> List[str]:
    out = []
    for s in stars or []:
        if isinstance(s, dict):
            out.append(s.get("name", ""))
        else:
            out.append(str(s))
    return [x for x in out if x]


def _scope_indices(palace: Dict[str, Any]) -> List[int]:
    """本宫、两三合宫、对宫；不得只凭本宫一颗星下结论。"""
    index = int(palace.get("index", 0))
    return [index, (index + 4) % 12, (index + 8) % 12, (index + 6) % 12]


def _stars_with_context(palaces: List[Dict[str, Any]], indices: List[int]) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    for palace in palaces:
        if palace.get("index") not in indices:
            continue
        for layer in ("major_stars", "minor_stars", "adj_stars"):
            for star in palace.get(layer, []) or []:
                if isinstance(star, dict):
                    rows.append({
                        "name": star.get("name", ""),
                        "brightness": star.get("brightness", ""),
                        "mutagen": star.get("mutagen", ""),
                        "palace": palace.get("name", ""),
                        "layer": layer,
                    })
                else:
                    rows.append({"name": str(star), "brightness": "", "mutagen": "",
                                 "palace": palace.get("name", ""), "layer": layer})
    return [row for row in rows if row["name"]]


def _evaluate_scope(
    palaces: List[Dict[str, Any]], anchor: Dict[str, Any],
    transformations: List[Dict[str, Any]], *, layer: str,
) -> Dict[str, Any]:
    indices = _scope_indices(anchor)
    rows = _stars_with_context(palaces, indices)
    supports = sorted({row["name"] for row in rows if row["name"] in _JI})
    oppositions = sorted({row["name"] for row in rows if row["name"] in _SHA})
    bright = sorted({row["name"] for row in rows if row["brightness"] in _BRIGHT})
    fallen = sorted({row["name"] for row in rows if row["brightness"] in _FALLEN})
    hua_in = [item for item in transformations
              if item.get("target_palace_idx") in indices]
    beneficial_hua = [item for item in hua_in if item.get("hua_type") in {"化禄", "化权", "化科"}]
    adverse_hua = [item for item in hua_in if item.get("hua_type") == "化忌"]

    conditions: List[Dict[str, Any]] = [
        {"factor": "三方四正", "status": "evaluated", "palace_indices": indices,
         "palaces": [p.get("name", "") for p in palaces if p.get("index") in indices]},
        {"factor": "吉凶守照", "status": "mixed" if supports and oppositions else
         "support" if supports else "opposition" if oppositions else "insufficient",
         "supports": supports, "oppositions": oppositions},
        {"factor": "庙旺落陷", "status": "mixed" if bright and fallen else
         "support" if bright else "opposition" if fallen else "insufficient",
         "bright": bright, "fallen": fallen},
        {"factor": "四化入三方", "status": "mixed" if beneficial_hua and adverse_hua else
         "support" if beneficial_hua else "opposition" if adverse_hua else "not_observed",
         "transformations": hua_in},
    ]

    for item in conditions:
        parts = []
        for key, label in (("palaces", "实际宫位"), ("supports", "扶助线索"), ("oppositions", "牵制线索"), ("bright", "庙旺记录"), ("fallen", "落陷记录")):
            if item.get(key):
                parts.append(label + "：" + "、".join(item[key]))
        if item.get("transformations"):
            parts.append("；".join(f"{h.get('target_star', '')}{h.get('hua_type', '')}入{h.get('target_palace_name', '')}" for h in item["transformations"]))
        item["description"] = "；".join(parts) or "当前范围未观察到该项，不能据此认定完全不存在。"

    has_support = bool(supports or bright or beneficial_hua)
    has_opposition = bool(oppositions or fallen or adverse_hua)
    if has_support and has_opposition:
        verdict = "吉凶相参，须逐宫追踪生克制化"
        status = "mixed_requires_resolution"
    elif has_support:
        verdict = "现有条件偏向有助，但须复核生克制化与落宫"
        status = "conditional_support"
    elif has_opposition:
        verdict = "现有条件偏向受阻，仍须检查制化与救应"
        status = "conditional_caution"
    else:
        verdict = "证据不足，不据单宫或单星定吉凶"
        status = "insufficient_evidence"

    return {
        "layer": layer,
        "anchor_palace": anchor.get("name", ""),
        "scope_indices": indices,
        "conditions": conditions,
        "status": status,
        "status_label": STATUS_LABELS[status],
        "verdict": verdict,
        "rule_ids": [
            "ziwei-quanshu-sanfang-grade",
            "ziwei-quanshu-star-palace-control",
        ] + (["ziwei-quanshu-liunian-sanfang"] if layer == "流年" else []),
        "limitations": [
            "吉曜、煞曜分类沿用项目既有表，尚待逐星绑定《全书》原文",
            "当前裁决不把星数差、庙旺分或四化数量直接等同最终祸福",
            "尚未完整实现星曜五行与宫位五行的逐项生克制化图",
        ],
    }


def build_ziwei_current_fortune(chart: Dict[str, Any], birth_year: int,
                                current_year: Optional[int] = None) -> Dict[str, Any]:
    if current_year is None:
        from .year_basis import reference_lunar_year
        current_year = reference_lunar_year()
    palaces = chart.get("palaces", []) or []
    if not palaces or not birth_year:
        return {"available": False}

    age = current_year - birth_year + 1   # 虚岁

    daxian_pal = None
    liunian_pal = None
    xiaoxian_pal = None
    for p in palaces:
        dr = p.get("decadal_range")
        if dr and isinstance(dr, (list, tuple)) and len(dr) == 2:
            try:
                if int(dr[0]) <= age <= int(dr[1]):
                    daxian_pal = p
            except Exception:
                pass
        if age in (p.get("ages", []) or []):
            # iztro-py 的 ages 字段是小限年龄数组，不是流年太岁宫。
            xiaoxian_pal = p

    if age < 1:
        return {'available': False, 'current_year': current_year, 'age': age, 'reason': '所选农历年早于出生年。'}

    # 大限四化（若可算）
    decade_sihua: List[Dict[str, Any]] = []
    try:
        from core.ziwei.chart import calculate_decade_feihua
        stem_record = (daxian_pal or {}).get('decadal_stem', '')
        dstem = _STEM_MAP.get(stem_record, stem_record)
        if dstem:
            decade_sihua = calculate_decade_feihua(
                palaces, dstem, int(daxian_pal.get("index", 0))
            )
    except Exception:
        decade_sihua = []

    # 《全书》所说“太岁”按当年年支定位，不再把依赖库的 ages（小限）误作流年。
    try:
        from core.constants import DIZHI, TIANGAN
        year_branch = DIZHI[(current_year - 1984) % 12]
        year_stem = TIANGAN[(current_year - 1984) % 10]
        liunian_pal = next((p for p in palaces if p.get("earthly_branch") == year_branch), None)
    except Exception:
        year_branch = ""
        year_stem = ""

    annual_sihua: List[Dict[str, Any]] = []
    try:
        from core.ziwei.chart import SHIGAN_SIHUA
        star_to_palace: Dict[str, Dict[str, Any]] = {}
        for palace in palaces:
            for star in (palace.get("major_stars", []) or []) + (palace.get("minor_stars", []) or []):
                name = star.get("name", "") if isinstance(star, dict) else str(star)
                if name:
                    star_to_palace[name] = palace
        for hua_type, star_name in SHIGAN_SIHUA.get(year_stem, {}).items():
            target = star_to_palace.get(star_name, {})
            annual_sihua.append({
                "hua_type": hua_type, "target_star": star_name,
                "target_palace_idx": target.get("index", -1),
                "target_palace_name": target.get("name", "未知"),
            })
    except Exception:
        annual_sihua = []

    dx = {
        "palace_idx": daxian_pal.get("index"),
        "palace": daxian_pal.get("name", ""),
        "branch": daxian_pal.get("earthly_branch", ""),
        "stem": _STEM_MAP.get(daxian_pal.get("decadal_stem", ""),
                              daxian_pal.get("decadal_stem", "")),
        "range": daxian_pal.get("decadal_range", []),
        "major_stars": _star_names(daxian_pal.get("major_stars")),
        "minor_stars": _star_names(daxian_pal.get("minor_stars")),
    } if daxian_pal else None
    ln = None
    if liunian_pal:
        ln = {
            "palace_idx": liunian_pal.get("index"),
            "palace": liunian_pal.get("name", ""),
            "branch": liunian_pal.get("earthly_branch", ""),
            "major_stars": _star_names(liunian_pal.get("major_stars")),
            "year": current_year,
            "age": age,
            "method": "当年年支太岁入宫",
        }

    daxian_decision = _evaluate_scope(
        palaces, daxian_pal, decade_sihua, layer="大限"
    ) if daxian_pal else None
    liunian_decision = (_evaluate_scope(
        palaces, liunian_pal, annual_sihua, layer="流年"
    ) if liunian_pal else None)
    dx_tone = daxian_decision['verdict'] if daxian_decision else ''

    xiaoxian = None
    if xiaoxian_pal:
        xiaoxian = {
            "palace_idx": xiaoxian_pal.get("index"),
            "palace": xiaoxian_pal.get("name", ""),
            "branch": xiaoxian_pal.get("earthly_branch", ""),
            "age": age,
            "method": "按本次虚岁查小限所在宫位；与流年太岁宫分别核对。",
            "method_id": "iztro_palace_ages",
        }

    return {
        "available": True,
        "current_year": current_year,
        "age": age,
        "daxian": dx,
        "decade_note": '' if dx else ('尚未到本局首限。' if any((p.get('decadal_range') or [0])[0] > age for p in palaces) else '此岁不在本盘列出的大限范围。'),
        "liunian": ln,
        "xiaoxian": xiaoxian,
        "layer_relations": layer_relations(dx, ln, xiaoxian),
        "decade_sihua": decade_sihua,
        "annual_sihua": annual_sihua,
        "daxian_decision": daxian_decision,
        "liunian_decision": liunian_decision,
        "daxian_tone": dx_tone,
        "methodology": {
            "rules": [
                "ziwei-quanshu-daxian-direction",
                "ziwei-quanshu-year-stem-sihua",
                "ziwei-quanshu-sanfang-grade",
                "ziwei-quanshu-liunian-sanfang",
                "ziwei-quanshu-star-palace-control",
            ],
            "age_convention": "所选农历年号减出生农历年号加一，正月初一换年。",
            "limitations": [
                "此处按农历年号看年盘，不以立春或公历生日换虚岁。",
                "大限顺逆与起限委托版本化依赖计算，输出保留其宫位范围供核验",
                "流年太岁宫与小限分别输出，不再混用",
            ],
        },
    }

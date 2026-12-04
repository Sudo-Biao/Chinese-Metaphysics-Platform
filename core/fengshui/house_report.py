"""同宅两法对照：玄空与门主灶各保留自身条件，不以命卦覆盖，也不把三要误称峦头形法。"""
from typing import Any, Dict, Optional
from core.fengshui.xuankong import calculate_xuankong_chart as _xuankong
from core.fengshui.yangzhai_sanyao import synthesize_full_judgment

_DIR_GONG = {"北": 1, "西南": 2, "东": 3, "东南": 4, "中": 5, "西北": 6, "西": 7, "东北": 8, "南": 9}

def _liqi_at(xk: Dict[str, Any], direction: str) -> Dict[str, Any]:
    lt = xk.get("luantou_summary") or {}
    gong = _DIR_GONG.get(direction)
    pj = xk.get("palace_judgments") or {}
    pjd = pj.get(gong, pj.get(str(gong), {}))
    states = [label for key, label in (("wang_directions", "旺"), ("shuai_directions", "衰"), ("sha_directions", "煞"))
              if direction in (lt.get(key) or [])]
    return {"direction": direction, "liqi": "、".join(states) or "未核",
            "star_nature": pjd.get("nature", ""), "short": pjd.get("short", ""),
            "palace_facts": (xk.get("combined") or {}).get(gong, (xk.get("combined") or {}).get(str(gong), {})),
            "site_verified": False}

def _combine(liqi: str, xing_jx: str) -> Dict[str, str]:
    return {"level": f"飞星{liqi}·游年{xing_jx}", "q": "中",
            "note": "两套规则并列核对；缺项不是平吉，相同标签也不构成现实居住结果。"}

def build_unified_house_report(sitting_mountain: str, year: int,
                               men: str, zhu: str, zao: str,
                               zao_facing: Optional[str] = None,
                               birth_year: Optional[int] = None,
                               gender: Optional[str] = None, birth_datetime=None,
                               birth_timezone="Asia/Shanghai", analysis_year=None,
                               site_observations=None) -> Dict[str, Any]:
    from .birth_boundary import resolve_birth_year
    boundary = resolve_birth_year(birth_year, birth_datetime, birth_timezone)
    try:
        xk = _xuankong(year, sitting_mountain=sitting_mountain, analysis_year=analysis_year)
        from core.fengshui.xuankong_luantou import enrich_xuankong_luantou
        enrich_xuankong_luantou(xk, site_observations)
    except (ValueError, TypeError) as exc:
        return {"available": False, "error": f"玄空输入无效：{exc}"}
    yz = synthesize_full_judgment(men, zhu, zao, zao_facing=zao_facing)
    if not yz.get("success"):
        return {"available": False, "error": yz.get("error")}
    mm = None
    if birth_year:
        from core.fengshui.yangzhai_mingua import analyze_mingua_match
        mm = analyze_mingua_match(yz["men"], yz["zhu"], yz["zao"], boundary["effective_year"], gender)
        mm["methodology"]["year_boundary"] = boundary["label"]
        mm["birth_boundary"] = boundary
    items = []
    for role, key, relation_keys in (("门", "men", ("men_zhu", "men_zao")),
                                     ("主", "zhu", ("men_zhu", "zhu_zao")),
                                     ("灶", "zao", ("men_zao", "zhu_zao"))):
        node = yz[key]
        facts = _liqi_at(xk, node["direction"])
        relations = [yz["relations"][k] for k in relation_keys]
        labels = "；".join(r["label"] + r["younian"] + "·" + r["wuxing_relation"] for r in relations)
        combined = _combine(facts["liqi"], labels)
        items.append({"role": role, "gua": node["gua"], "direction": node["direction"],
                      "liqi": facts["liqi"], "star_nature": facts["star_nature"],
                      "liqi_short": facts["short"], "palace_facts": facts["palace_facts"],
                      "xingfa": "分路合参", "xingfa_label": labels, "relations": relations,
                      "mingua_layer": (mm or {}).get(key + "_younian"),
                      "combine": combined["level"], "combine_q": "中", "note": combined["note"]})
    return {"available": True, "diagnostic_only": True, "house_type": yz["house_type"], "birth_boundary": boundary,
            "sitting_mountain": xk["sitting_mountain"], "facing_mountain": xk["facing_mountain"],
            "yun": xk["yun"], "liqi_verdict": xk["verdict"], "liqi_level": "neutral",
            "xingfa_grade": yz["grade"], "method_label": "玄空 × 门主灶（非实地峦头勘测）",
            "menzhu_ju": yz["menzhu_ju"].get("ming", ""), "mingua_match": mm, "cross_items": items,
            "wang_directions": xk["luantou_summary"]["wang_directions"],
            "shuai_directions": xk["luantou_summary"]["shuai_directions"],
            "sha_directions": xk["luantou_summary"]["sha_directions"],
            "year":year, "analysis_year":xk['analysis_year'], "analysis_period":xk['analysis_period'],
            "site_observations":xk['site_observations'], "site_analysis":xk['luantou'],
            "unified_quality": "中", "unified_verdict": f"逐处保留飞星、门主灶、生命福元的结果；已记录{len(site_observations or [])}方用户观察，尚非专业现场核验，不作加权定级或居住保证。",
            "headline": f"{yz['house_type']}·飞星与三要条件对照"}

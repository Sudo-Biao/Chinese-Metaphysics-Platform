"""紫微生年四化与来因宫定位。按声明的依赖定位规则，不混称生年忌宫，不生成固定人生结论。"""
from __future__ import annotations
from typing import Dict, Any, List, Optional

# 十二宫飞星派含义（四化落宫之象）
PALACE_THEME: Dict[str, str] = {
    "命宫": "自身、性格、一生总格", "兄弟宫": "手足、母亲、合作、财库（成就位）",
    "夫妻宫": "配偶、婚姻、异性缘、内心情感", "子女宫": "子女、桃花、合伙、性、晚辈",
    "财帛宫": "财富、现金流、价值观、赚钱方式", "疾厄宫": "身体、健康、情绪、潜意识、脾性",
    "迁移宫": "外出、社会、机遇、外缘、晚年", "交友宫": "朋友、同事、人际、竞争对手",
    "仆役宫": "朋友、同事、人际、竞争对手",
    "官禄宫": "事业、工作、考运、丈夫（女命）", "事业宫": "事业、工作、考运、丈夫（女命）",
    "田宅宫": "不动产、家庭、财库、根基", "福德宫": "福分、兴趣、精神、寿元、祖荫",
    "父母宫": "父母、长辈、文书、上司、相貌",
}

HUA_MEANING: Dict[str, Dict[str, str]] = {
    "化禄": {"nature": "吉", "d": "福源、财源、顺遂、缘起、喜悦——此宫之事得财得缘、轻松有得"},
    "化权": {"nature": "吉", "d": "权柄、掌控、能量、成就、变动——此宫之事主导有力、能成大局"},
    "化科": {"nature": "吉", "d": "名声、贵人、文采、化解、平顺——此宫之事得名得助、逢凶化吉"},
    "化忌": {"nature": "凶", "d": "执念、亏欠、课题、是非、收藏——此宫之事最在意、最易困、为一生须了之债"},
}

_MUT_MAP = {"禄": "化禄", "权": "化权", "科": "化科", "忌": "化忌",
            "化禄": "化禄", "化权": "化权", "化科": "化科", "化忌": "化忌"}


def _stem_of_year(chart: Dict[str, Any]) -> str:
    cd = chart.get("metadata", {}).get("chinese_date", "")
    return cd.split()[0][0] if cd else ""


def extract_birth_sihua(chart: Dict[str, Any]) -> Dict[str, Any]:
    """自各宫之星汇集生年四化（禄权科忌 → 星 + 落宫）。"""
    out: Dict[str, Dict[str, Any]] = {}
    for p in chart.get("palaces", []):
        pname = p.get("name", "")
        for s in (p.get("major_stars", []) or []) + (p.get("minor_stars", []) or []):
            if not isinstance(s, dict):
                continue
            mut = s.get("mutagen") or ""
            hua = _MUT_MAP.get(mut)
            if hua and hua not in out:
                out[hua] = {
                    "star": s.get("name", ""),
                    "palace": pname,
                    "palace_idx": p.get("index"),
                    "theme": PALACE_THEME.get(pname, ""),
                }
    return out


def analyze_laiyin(chart: Dict[str, Any], birth_sihua: Dict[str, Any],
                   year_stem: str) -> Dict[str, Any]:
    """Dependency-documented origin-palace policy; distinct from natal 忌."""
    matches = [p for p in chart.get("palaces", [])
               if year_stem in "甲乙丙丁戊己庚辛壬癸" and year_stem
               and p.get("heavenly_stem") == year_stem]
    candidates = [p for p in matches if p.get("earthly_branch") in "寅卯辰巳午未申酉戌亥"
                  and p.get("earthly_branch")]
    ji = birth_sihua.get("化忌") or {}
    source = {"title": "iztro 官方文档·十二宫·来因宫", "url": "https://docs.iztro.com/learn/palace",
              "scope": "本项目依赖采用的定位规则；不是《紫微斗数全书》原文或全派校勘",
              "rule": "生年干与宫干同，子丑不取来因"}
    result = {"available": len(candidates) == 1, "year_stem": year_stem,
              "candidates": [{"palace": p.get("name"), "branch": p.get("earthly_branch"), "index": p.get("index")} for p in matches],
              "ji_palace": ji.get("palace", ""), "ji_star": ji.get("star", ""),
              "source": source, "established": None, "structural_only": True}
    if len(candidates) != 1:
        return {**result, "palace": "", "theme": "", "desc": "来因宫未唯一定位：须补齐本命年干及宫干支，不能取列表第一项或生年忌宫替代。"}
    p = candidates[0]
    name = p.get("name", "")
    desc = f"来因宫定位在【{name}】（{p.get('earthly_branch')}宫干{year_stem}与生年干同；不取子丑）。"
    if ji:
        desc += f" 生年化忌为{ji.get('star', '')}入【{ji.get('palace', '')}】，两种位置分别记录。"
    desc += "这里只确定所选规则的位置，不据此推断因果债务、性格或人生结局。"
    return {**result, "palace": name, "palace_idx": p.get("index"), "theme": PALACE_THEME.get(name, ""), "desc": desc}


def interpret_birth_sihua(birth_sihua: Dict[str, Any]) -> Dict[str, Any]:
    """Keep actual transformations and positional relations separate from outcomes."""
    rows = []
    for hua in ("化禄", "化权", "化科", "化忌"):
        info = birth_sihua.get(hua)
        if info:
            rows.append({"hua": hua, "star": info["star"], "palace": info["palace"],
                         "nature": "条件合参", "established": None,
                         "desc": f"{hua}·{info['star']}入【{info['palace']}】；须核该星庙陷、同宫与会照、年干例外和限年层次，不由化名直接推现实得失。"})
    lu, ji = birth_sihua.get("化禄"), birth_sihua.get("化忌")
    relation, geju = "", ""
    if lu and ji:
        li, jiidx = lu.get("palace_idx"), ji.get("palace_idx")
        if isinstance(li, int) and isinstance(jiidx, int):
            relation = "同宫" if li == jiidx else "对宫" if (li - jiidx) % 12 == 6 else "分落"
        else:
            relation = "同宫" if lu["palace"] == ji["palace"] else "宫序未提供"
        geju = f"生年禄：{lu['star']}入【{lu['palace']}】；生年忌：{ji['star']}入【{ji['palace']}】。位置关系为{relation}，不是救应、冲破或损益已经成立。"
    return {"rows": rows, "lu_ji_geju": geju, "relation": relation}


def build_birth_sihua_panel(chart: Dict[str, Any]) -> Dict[str, Any]:
    """生年四化盘 + 来因宫 总成（飞星派论命起手）。"""
    bs = extract_birth_sihua(chart)
    if not bs:
        return {"available": False}
    year_stem = _stem_of_year(chart)
    laiyin = analyze_laiyin(chart, bs, year_stem)
    interp = interpret_birth_sihua(bs)
    return {
        "available": True,
        "year_stem": year_stem,
        "sihua": bs,
        "laiyin": laiyin,
        "interpretation": interp["rows"],
        "lu_ji_geju": interp["lu_ji_geju"],
        "summary": (laiyin.get("desc", "") if laiyin.get("available") else "")
                   + (("　" + interp["lu_ji_geju"]) if interp["lu_ji_geju"] else ""),
    }

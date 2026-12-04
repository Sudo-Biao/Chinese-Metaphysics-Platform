"""
core/bazi/forecaster.py
=======================
Time-based fortune forecasting:
  • DaYun  (大运) — 10-year luck cycles
  • LiuNian (流年) — yearly fortune
  • LiuYue  (流月) — monthly fortune

Bugs fixed:
  B-07 — season quality now uses 旺/相/休/囚/死 vocabulary
  B-08 — DaYun start age uses exact solar-day-distance ÷ 3 method
  B-11 — DaYun GanZhi sequence starts correctly from the next Jié
"""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Tuple, Optional
import math

from core.constants import (
    TIANGAN, DIZHI, TIANGAN_INDEX, DIZHI_INDEX,
    TIANGAN_WUXING, DIZHI_WUXING, WUXING, WUXING_SHENG, WUXING_KE,
    get_month_gan, get_wuxing_strength,
)
from core.calendar.ganzhi import ganzhi_from_index, ganzhi_index
from core.calendar.solar_terms import nearest_jie, get_jie_dates
from .seasonal import seasonal_basis

# ─────────────────────────────────────────────────────────────
# Interaction analysis helpers
# ─────────────────────────────────────────────────────────────

# 地支三合局 (each group shares the same element)
_SANHE_GROUPS: List[Tuple[str, str, str]] = [
    ("寅","午","戌"), ("申","子","辰"),
    ("巳","酉","丑"), ("亥","卯","未"),
]
# 地支六冲
_LIUCHONG: Dict[str, str] = {
    "子":"午","午":"子","丑":"未","未":"丑",
    "寅":"申","申":"寅","卯":"酉","酉":"卯",
    "辰":"戌","戌":"辰","巳":"亥","亥":"巳",
}
# 地支六合
_LIUHE: Dict[str, str] = {
    "子":"丑","丑":"子","寅":"亥","亥":"寅",
    "卯":"戌","戌":"卯","辰":"酉","酉":"辰",
    "巳":"申","申":"巳","午":"未","未":"午",
}
# 三刑（《滴天髓》完整四类）：
#   无礼之刑：子刑卯、卯刑子
#   恃势之刑：寅刑巳、巳刑申、申刑寅
#   无恩之刑：丑刑戌、戌刑未、未刑丑
#   自刑：辰、午、酉、亥
_SANXING: Dict[str, str] = {
    "寅":"巳","巳":"申","申":"寅",
    "子":"卯","卯":"子",
    "丑":"戌","戌":"未","未":"丑",
    "辰":"辰","午":"午","酉":"酉","亥":"亥",  # 自刑
}


def _analyze_dayun_interactions(chart, dy_gan, dy_zhi):
    from .transit_relations import analyze_transit_relations
    return analyze_transit_relations(chart, dy_gan, dy_zhi, '大运')


def _analyze_liunian_taisu(chart, ly_gan, ly_zhi, year):
    from .transit_relations import analyze_transit_relations
    return analyze_transit_relations(chart, ly_gan, ly_zhi, f'{year}流年')


# ─────────────────────────────────────────────────────────────
# DaYun start age (B-08 fixed)
# ─────────────────────────────────────────────────────────────

def _dayun_start_age(birth_dt: datetime, gender: str,
                     year_gan: str) -> float:
    """
    Calculate the exact DaYun start age using the traditional
    solar-day-distance ÷ 3 method.

    Rule:
      阳男 / 阴女 → forward direction (顺), count to next Jié
      阴男 / 阳女 → reverse direction (逆), count to previous Jié
    """
    from core.constants import TIANGAN_INDEX
    # Yin/Yang of year TianGan: even index = 阳 (甲丙戊庚壬), odd = 阴
    year_yang = (TIANGAN_INDEX[year_gan] % 2 == 0)
    male = gender in ("male", "男")

    forward = (year_yang and male) or (not year_yang and not male)

    prev_jie, next_jie = nearest_jie(birth_dt)

    if forward:
        target = next_jie
    else:
        target = prev_jie

    if target is None:
        raise ValueError('起运所需交节时刻缺失，不能以公历月初代替节气')

    delta_days = abs((target - birth_dt).total_seconds() / 86400)
    # Traditional: 3 days = 1 year, 1 day = 4 months
    age = delta_days / 3.0
    return round(age, 2)


# ─────────────────────────────────────────────────────────────
# DaYun sequence (B-11 fixed)
# ─────────────────────────────────────────────────────────────

def _dayun_direction(gender: str, year_gan: str) -> int:
    """Return +1 (forward/顺) or -1 (reverse/逆)."""
    from core.constants import TIANGAN_INDEX
    year_yang = (TIANGAN_INDEX[year_gan] % 2 == 0)
    male = gender in ("male", "男")
    forward = (year_yang and male) or (not year_yang and not male)
    return 1 if forward else -1


def birth_in_jie_clock(chart: dict) -> datetime:
    """Recover the actual input instant, never subtract apparent time from CST."""
    original = chart.get('birth_clock_dt') or (chart.get('true_solar_time') or {}).get('original')
    if not original and chart.get('true_solar_time'):
        raise ValueError('真太阳时盘缺少原始钟表时刻，不能重算交节距离')
    dt = datetime.fromisoformat(original or chart['birth_dt'])
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone(timedelta(hours=8))).replace(tzinfo=None)
    return dt


def calculate_dayun(chart: Dict[str, Any], gender: str,
                    birth_year: int, num_periods: int = 10) -> List[Dict[str, Any]]:
    """
    Calculate *num_periods* DaYun 10-year luck cycles.

    Starting point: the GanZhi immediately after (or before, if 逆)
    the month pillar's GanZhi in the 60-cycle.  (B-11 fix)
    """
    year_gan   = chart["year_pillar"]["tiangan"]
    month_gan  = chart["month_pillar"]["tiangan"]
    month_zhi  = chart["month_pillar"]["dizhi"]

    direction  = _dayun_direction(gender, year_gan)
    start_age  = _dayun_start_age(
        birth_in_jie_clock(chart), gender, year_gan
    )

    # Current 60-cycle index of the month pillar
    month_idx  = ganzhi_index(month_gan, month_zhi)

    dayun_list = []
    for i in range(num_periods):
        # Each period advances/retreats by (i+1) steps from month pillar
        idx = (month_idx + direction * (i + 1)) % 60
        dy_gan, dy_zhi = ganzhi_from_index(idx)

        period_start_age  = start_age + i * 10
        period_end_age    = start_age + (i + 1) * 10
        period_start_year = birth_year + math.floor(period_start_age)
        period_end_year   = birth_year + math.floor(period_end_age)

        # Quality — does the DaYun wuxing help or hinder the day master?
        dm_wx   = TIANGAN_WUXING[chart["day_master"]]
        dy_wx   = TIANGAN_WUXING[dy_gan]
        # 兼容 chart 是否已含 strength 字段（来自 analyzer）
        strength_label = chart.get("strength", "")
        if isinstance(strength_label, dict):
            strength_label = strength_label.get("strength", "中和")
        if not strength_label:
            # 即时计算
            try:
                from core.bazi.analyzer import calculate_strength
                strength_info = calculate_strength(chart)
                strength_label = strength_info.get("strength", "中和")
            except Exception:
                strength_label = "中和"
        interactions = _analyze_dayun_interactions(chart, dy_gan, dy_zhi)
        transit_decision = _assess_transit_quality(chart, dy_wx, strength_label, pillar=(dy_gan,dy_zhi), layer='大运', interactions=interactions)
        quality = transit_decision["quality"]

        dayun_list.append({
            "index":       i + 1,
            "tiangan":     dy_gan,
            "dizhi":       dy_zhi,
            "start_age":   round(period_start_age, 1),
            "end_age":     round(period_end_age, 1),
            "start_year":  period_start_year,
            "end_year":    period_end_year,
            "quality":     quality,
            "transit_decision": transit_decision,
            "dm_shishen":  _shishen_label(chart["day_master"], dy_gan),
            "warnings":    interactions["warnings"],
            "interactions": interactions,
            "auspicious":  interactions["auspicious"],
            "clash_day_zhi": interactions["clash_day_zhi"],
        })

    return dayun_list


def _shishen_label(dm: str, stem: str) -> str:
    from core.constants import SHISHEN
    return SHISHEN.get((dm, stem), "")


def _assess_quality(dm_wx: str, target_wx: str, strength: str) -> str:
    """
    Backward-compatible generic fallback.

    New forecasting paths use ``_assess_transit_quality``.  This helper only
    applies the basic five-role relation when no chart context is available.
    """
    resource = next((wx for wx, produced in WUXING_SHENG.items() if produced == dm_wx), "")
    officer = next((wx for wx, controlled in WUXING_KE.items() if controlled == dm_wx), "")
    helps = target_wx in (dm_wx, resource)
    drains = target_wx in (WUXING_SHENG.get(dm_wx, ""), WUXING_KE.get(dm_wx, ""), officer)

    if "强" in str(strength) or "旺" in str(strength):
        if drains: return "吉"
        if helps: return "凶"
    elif "弱" in str(strength):
        if helps: return "吉"
        if drains: return "凶"
    return "平"


def _assess_transit_quality(chart: Dict[str, Any], target_wx: str,
                            strength: str | Dict[str, Any] = "", *, pillar=None,
                            layer="运柱", interactions=None) -> Dict[str, Any]:
    """Conditionally assess one transit element without pretending it is the whole luck.

    This replaces the old one-bit ``身强/身弱 × 天干五行`` conclusion.  The
    return value keeps ``quality`` for API compatibility, but records the
    element's ten-god role, useful/avoid god precedence, pattern exceptions and
    the still-uncomputed branch/pillar interactions.
    """
    dm = chart.get("day_master", "")
    dm_wx = TIANGAN_WUXING.get(dm, "")
    if isinstance(strength, dict):
        strength = strength.get("strength") or strength.get("label") or ""
    strength = strength or chart.get("strength", "中和")
    if isinstance(strength, dict):
        strength = strength.get("strength") or strength.get("label") or "中和"

    def _source_of(mapping: Dict[str, str], target: str) -> str:
        return next((source for source, generated in mapping.items() if generated == target), "")

    roles = {
        dm_wx: "比劫",
        _source_of(WUXING_SHENG, dm_wx): "印星",
        WUXING_SHENG.get(dm_wx, ""): "食伤",
        WUXING_KE.get(dm_wx, ""): "财星",
        _source_of(WUXING_KE, dm_wx): "官杀",
    }
    role = roles.get(target_wx, "未定")
    yong = chart.get("yong_shen", {}) or {}
    yong_wx = yong.get("yong_shen_wx", "")
    xi_wx = yong.get("xi_shen_wx", "")
    ji_wx = yong.get("ji_shen_wx", "")
    pattern = chart.get("pattern", "")
    geju = chart.get("geju_cheng_bai", {}) or {}
    geju_status = geju.get("status") or geju.get("result") or "未完成逐项核验"
    premises = [
        f"日主五行={dm_wx}", f"运干五行={target_wx}", f"十神角色={role}",
        f"旺衰标签={strength}", f"格局={pattern or '未定'}",
    ]
    exceptions: List[str] = [
        "这里只评运干一项；运支藏干、刑冲合害、岁运并临与命局成破另行裁决",
        "旺衰、格局、调候的取用优先级存在流派差异",
    ]
    rule_ids = ["bazi-sanming-zhengguan-month-command-first"]
    status = "conditional"

    if target_wx and target_wx == yong_wx:
        quality = "吉"
        reason = f"运干五行同当前用神{yong_wx}，构成支持条件；仍须检查地支及格局是否反转"
    elif target_wx and target_wx == ji_wx:
        quality = "凶"
        reason = f"运干五行同当前忌神{ji_wx}，构成不利条件；是否成灾仍取决于旺衰和制化"
    elif target_wx and target_wx == xi_wx:
        quality = "吉"
        reason = f"运干五行同喜神{xi_wx}，为次级支持，不能代替用神与格局审查"
    elif pattern == "正官格" and role == "官杀":
        quality = "平"
        status = "requires_pattern_capacity_check"
        reason = "正官再临不能仅按身强弱定吉凶；须核月令、财印、伤官、官多及日主承载"
        rule_ids += [
            "bazi-sanming-zhengguan-success-conditions",
            "bazi-sanming-zhengguan-break-conditions",
            "bazi-sanming-official-count-conditioned-by-capacity",
        ]
    elif pattern.startswith(("从", "专旺", "化气")):
        quality = "平"
        status = "school_dependent_special_pattern"
        reason = f"{pattern}不可套普通扶抑规则；须先确认真从/专旺/化气是否成立及是否破格"
    elif strength in ("身强", "身旺"):
        favorable = role in ("食伤", "财星", "官杀")
        quality = "吉" if favorable else ("凶" if role in ("印星", "比劫") else "平")
        reason = (f"按一般扶抑层，身强见{role}属泄耗克的候选支持"
                  if favorable else f"按一般扶抑层，身强见{role}可能增其偏盛；格局调候可改判")
    elif strength in ("身弱", "身衰"):
        favorable = role in ("印星", "比劫")
        quality = "吉" if favorable else ("凶" if role in ("食伤", "财星", "官杀") else "平")
        reason = (f"按一般扶抑层，身弱见{role}属生扶候选"
                  if favorable else f"按一般扶抑层，身弱见{role}可能加重泄耗克；从格成立时可反转")
    else:
        quality = "平"
        status = "insufficient_conditions"
        reason = f"此项按运干{target_wx}列为{role}；要定位其在本命的作用，须配入运支与四柱。"

    result = {
        "model": "conditional_transit_rule_graph",
        "quality": quality,
        "status": status,
        "role": role,
        "reason": reason,
        "premises": premises,
        "exceptions": exceptions,
        "pattern_status": geju_status,
        "canonical_single_standard": False,
        "evidence_rule_ids": rule_ids,
        "limitations": ["未将本条摘要冒充完整岁运结论"],
    }
    keys = (("year_pillar","年柱"), ("month_pillar","月柱"), ("day_pillar","日柱"), ("hour_pillar","时柱"))
    missing = [name for key,name in keys if (chart.get(key) or {}).get('dizhi') not in DIZHI
               or (chart.get(key) or {}).get('tiangan') not in TIANGAN]
    if dm not in TIANGAN: missing.append("日主")
    if not pillar or pillar[0] not in TIANGAN or pillar[1] not in DIZHI: missing.append(layer+"干支")
    if missing:
        result['missing_inputs'] = missing
        result['resolution'] = '补齐' + '、'.join(missing) + '后可对照月令、原局藏干与合冲。'
        if status == 'insufficient_conditions': result['reason'] += result['resolution']
        return result
    from .transit_relations import analyze_transit_relations, read_transit
    gan, branch = pillar
    facts = interactions if interactions is not None else analyze_transit_relations(chart, gan, branch, layer)
    reading = read_transit(chart, gan, branch, layer, facts)
    result['stem_assessment'] = {'role': role, 'quality': quality, 'status': status}
    if status != 'insufficient_conditions':
        result['stem_assessment']['reason'] = reason
    result.update(reason=reading['reason'], pillar_reading=reading, display_label=reading['heading'])
    if status == 'insufficient_conditions':
        result['status'] = 'natal_transit_structure'
        result['stem_assessment']['status'] = 'no_global_preference'
    return result


# ─────────────────────────────────────────────────────────────
# LiuNian (流年)
# ─────────────────────────────────────────────────────────────

def calculate_liunian(chart: Dict[str, Any], gender: str,
                      birth_year: int,
                      from_year: Optional[int] = None,
                      to_year: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Return yearly fortune for years [from_year, to_year].
    Defaults to birth_year through birth_year+80.
    """
    if from_year is None:
        from_year = birth_year
    if to_year is None:
        to_year = birth_year + 80

    dm = chart["day_master"]
    dm_wx = TIANGAN_WUXING[dm]
    strength = chart.get("strength", "中和")

    result = []
    for yr in range(from_year, to_year + 1):
        # 1984 = 甲子 year (index 0)
        idx = (yr - 1984) % 60
        ly_gan, ly_zhi = ganzhi_from_index(idx)
        ly_wx = TIANGAN_WUXING[ly_gan]
        taisu = _analyze_liunian_taisu(chart, ly_gan, ly_zhi, yr)
        transit_decision = _assess_transit_quality(chart, ly_wx, strength, pillar=(ly_gan,ly_zhi), layer='流年', interactions=taisu)
        quality = transit_decision["quality"]

        result.append({
            "year":        yr,
            "tiangan":     ly_gan,
            "dizhi":       ly_zhi,
            "age":         yr - birth_year,
            "shishen_gan": _shishen_label(dm, ly_gan),
            "shishen_zhi": (taisu['hidden_ten_gods'][0]['ten_god'] if taisu['hidden_ten_gods'] else ''),
            "hidden_ten_gods": taisu['hidden_ten_gods'],
            "interactions": taisu,
            "quality":     quality,
            "transit_decision": transit_decision,
            "summary":     _liunian_summary(dm, ly_gan, ly_zhi, quality, transit_decision),
            "warnings":    taisu["warnings"],
            "auspicious":  taisu["auspicious"],
            "tags":        taisu["tags"],
            "is_benming_chong": taisu["is_benming_chong"],
        })
    return result


def _liunian_summary(dm: str, ly_gan: str, ly_zhi: str, quality: str,
                     decision: Optional[Dict[str, Any]] = None) -> str:
    ss_gan = _shishen_label(dm, ly_gan)
    wx_gan = TIANGAN_WUXING.get(ly_gan, "")
    if (decision or {}).get('pillar_reading'):
        return decision['reason']
    reason = (decision or {}).get("reason", "单一流年干仅作条件输入")
    return f"{ly_gan}{ly_zhi}年，运干为{ss_gan}（{wx_gan}），条件倾向{quality}：{reason}"


# ─────────────────────────────────────────────────────────────
# LiuYue (流月) — B-07 fixed: uses 旺/相/休/囚/死
# ─────────────────────────────────────────────────────────────

def calculate_liuyue(chart: Dict[str, Any], year: int,
                     liunian_gan: str) -> List[Dict[str, Any]]:
    """
    Calculate 12 monthly fortunes for a given LiuNian year.

    Month DiZhi sequence: 寅(1)卯(2)…丑(12)
    Month TianGan: calculated by 五虎遁年起月法 using the LiuNian year's TianGan.
    (B-06/B-07 fixed)
    """
    dm = chart["day_master"]
    dm_wx = TIANGAN_WUXING[dm]
    strength = chart.get("strength", "中和")

    month_dizhi_seq = ["寅","卯","辰","巳","午","未","申","酉","戌","亥","子","丑"]
    result = []

    for i, m_zhi in enumerate(month_dizhi_seq):
        m_gan = get_month_gan(liunian_gan, m_zhi)
        m_wx  = TIANGAN_WUXING[m_gan]
        # B-07 fix: use 旺/相/休/囚/死 for month season effect
        season_status = get_wuxing_strength(dm_wx, m_zhi)

        from core.bazi.transit_relations import analyze_transit_relations
        interactions = analyze_transit_relations(chart, m_gan, m_zhi, '流月')
        transit_decision = _assess_transit_quality(chart, m_wx, strength, pillar=(m_gan,m_zhi), layer='流月', interactions=interactions)
        quality = transit_decision["quality"]
        # 月令旺衰是一个条件，不是吉凶。身旺未必喜再旺，衰弱也不
        # 自动等于凶；不得覆盖取用层尚待解决的条件。
        final_quality = quality

        result.append({
            "month_num":    i + 1,
            "tiangan":      m_gan,
            "dizhi":        m_zhi,
            "shishen_gan":  _shishen_label(dm, m_gan),
            "season_status": season_status,
            "season_basis": seasonal_basis(dm_wx, m_zhi),
            "quality":      final_quality,
            "transit_decision": transit_decision,
            "interactions": interactions,
            "summary": f"{m_gan}{m_zhi}月，日主月令状态为{season_status}；"
                       + transit_decision.get("reason", "须合参原局取用及本月干支作用，不以旺衰单项定吉凶。"),
        })
    return result


def _liuyue_summary(m_gan: str, m_zhi: str, quality: str, status: str) -> str:
    if quality == "吉":
        return f"{m_gan}{m_zhi}月，日主{status}，月运顺畅"
    elif quality == "凶":
        return f"{m_gan}{m_zhi}月，日主{status}，月运有阻，宜低调"
    return f"{m_gan}{m_zhi}月，日主{status}，月运平稳"


# ─────────────────────────────────────────────────────────────
# 流日 (LiuRi) — Daily fortune
# ─────────────────────────────────────────────────────────────

def calculate_liuri(chart: Dict[str, Any], year: int, month: int,
                    liunian_gan: str) -> List[Dict[str, Any]]:
    """
    Calculate daily fortune for a given year-month.
    Day GanZhi uses the standard 60-cycle counting from a known anchor.
    """
    dm = chart["day_master"]
    dm_wx = TIANGAN_WUXING[dm]
    strength = chart.get("strength", "中和")

    import calendar
    days_in_month = calendar.monthrange(year, month)[1]

    # Anchor: 2000-01-07 = 甲子日 (cycle index 0)
    anchor = datetime(2000, 1, 7)
    result = []

    for d in range(1, days_in_month + 1):
        dt = datetime(year, month, d)
        delta = (dt - anchor).days
        idx = delta % 60
        d_gan, d_zhi = ganzhi_from_index(idx)
        d_wx = TIANGAN_WUXING[d_gan]
        transit_decision = _assess_transit_quality(chart, d_wx, strength, pillar=(d_gan,d_zhi), layer='流日')
        quality = transit_decision["quality"]

        result.append({
            "day":         d,
            "date":        f"{year}-{month:02d}-{d:02d}",
            "tiangan":     d_gan,
            "dizhi":       d_zhi,
            "shishen_gan": _shishen_label(dm, d_gan),
            "quality":     quality,
            "transit_decision": transit_decision,
        })
    return result


# ─────────────────────────────────────────────────────────────
# 流时 (LiuShi) — Hourly fortune for a given day
# ─────────────────────────────────────────────────────────────

def calculate_liushi(chart: Dict[str, Any], year: int, month: int,
                     day: int) -> List[Dict[str, Any]]:
    """
    Calculate 12 two-hour period fortunes for a specific day.
    Hour TianGan calculated by 五鼠遁日起时法 using day's TianGan.
    """
    dm = chart["day_master"]
    dm_wx = TIANGAN_WUXING[dm]
    strength = chart.get("strength", "中和")

    # Get this day's GanZhi
    from core.constants import get_hour_gan
    anchor = datetime(2000, 1, 7)
    dt = datetime(year, month, day)
    delta = (dt - anchor).days
    idx = delta % 60
    d_gan, _ = ganzhi_from_index(idx)

    hour_dizhi = ["子","丑","寅","卯","辰","巳","午","未","申","酉","戌","亥"]
    hour_ranges = [
        "23:00-01:00","01:00-03:00","03:00-05:00","05:00-07:00",
        "07:00-09:00","09:00-11:00","11:00-13:00","13:00-15:00",
        "15:00-17:00","17:00-19:00","19:00-21:00","21:00-23:00",
    ]

    result = []
    for i, h_zhi in enumerate(hour_dizhi):
        h_gan = get_hour_gan(d_gan, h_zhi)
        h_wx = TIANGAN_WUXING[h_gan]
        transit_decision = _assess_transit_quality(chart, h_wx, strength, pillar=(h_gan,h_zhi), layer='流时')
        quality = transit_decision["quality"]

        result.append({
            "hour_idx":    i,
            "tiangan":     h_gan,
            "dizhi":       h_zhi,
            "time_range":  hour_ranges[i],
            "shishen_gan": _shishen_label(dm, h_gan),
            "quality":     quality,
            "transit_decision": transit_decision,
        })
    return result

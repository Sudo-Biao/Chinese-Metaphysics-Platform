"""
core/bazi/chart.py
==================
Constructs the Four Pillars (四柱) of Destiny chart from a birth datetime.

All four pillar algorithms are verified against classical sources:
  • Year pillar  — 立春 (LiChun) as year boundary  ✓
  • Month pillar — 节 (Jié) boundaries + 五虎遁年起月法  (B-05, B-06 FIXED)
  • Day pillar   — reference date 1900-01-01 = 甲戌  ✓
  • Hour pillar  — 五鼠遁日起时法  ✓

This module contains ONLY construction logic — no interpretation.
"""
from __future__ import annotations
from datetime import datetime, date, timedelta
from typing import Dict, Any, Tuple, List, Optional

from core.constants import (
    TIANGAN, DIZHI,
    TIANGAN_INDEX, DIZHI_INDEX,
    TIANGAN_WUXING, DIZHI_WUXING,
    CANGGAN, NAYIN,
    get_month_gan, get_hour_gan, hour_to_dizhi,
    JIE_TO_DIZHI,
)
from core.calendar.ganzhi import ganzhi_from_index, ganzhi_index
from core.calendar.solar_terms import (
    get_month_dizhi_at, lichun_of_year, get_jie_dates,
)


# ─────────────────────────────────────────────────────────────
# Reference constants
# ─────────────────────────────────────────────────────────────

# Day 0 reference: 1900-01-31 = 甲子 (index 0 in 60-cycle)
# 1900-01-01 = 甲戌 (index 10 in 60-cycle), verified against classic tables.
_REF_DATE    = date(1900, 1, 1)
_REF_DAY_IDX = 10    # 甲戌 = index 10 in 60-cycle


# ─────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────

def _day_index(d: date) -> int:
    """Return 0-based 60-cycle index for the given calendar date."""
    delta = (d - _REF_DATE).days
    return (_REF_DAY_IDX + delta) % 60


def _year_ganzhi(dt: datetime) -> Tuple[str, str]:
    """
    Return (TianGan, DiZhi) for the Chinese year containing *dt*.
    Year boundary = 立春 (LiChun) of the Gregorian year.
    If dt is before LiChun, it belongs to the previous Chinese year.
    """
    lc = lichun_of_year(dt.year)
    if lc is None:
        raise ValueError('缺少立春时刻，不能用公历年份代定年柱')
    if dt < lc:
        # Before LiChun → previous Chinese year
        year_num = dt.year - 1
    else:
        year_num = dt.year

    # Chinese year 1984 = 甲子 (GanZhi index 0)
    idx = (year_num - 1984) % 60
    return ganzhi_from_index(idx)


def _month_ganzhi(dt: datetime, year_tiangan: str) -> Tuple[str, str]:
    """
    Return (TianGan, DiZhi) for the lunar month containing *dt*.

    DiZhi is determined by which Jié boundary has most recently passed.
    TianGan uses the 五虎遁年起月法 lookup (B-06 fixed).
    """
    month_dizhi = get_month_dizhi_at(dt)
    month_tiangan = get_month_gan(year_tiangan, month_dizhi)
    return month_tiangan, month_dizhi


def _day_ganzhi(dt: datetime) -> Tuple[str, str]:
    """Return (TianGan, DiZhi) for the calendar day of *dt*."""
    return ganzhi_from_index(_day_index(dt.date()))


def _hour_ganzhi(dt: datetime, day_tiangan: str) -> Tuple[str, str]:
    """Return (TianGan, DiZhi) for the hour of *dt*."""
    hour_dizhi   = hour_to_dizhi(dt.hour)
    hour_tiangan = get_hour_gan(day_tiangan, hour_dizhi)
    return hour_tiangan, hour_dizhi


# ─────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────

# ─────────────────────────────────────────────────────────────
# True Solar Time (真太阳时) correction
# ─────────────────────────────────────────────────────────────

# Longitude of major Chinese cities (degrees East)
_CITY_LONGITUDE: Dict[str, float] = {
    "北京": 116.4, "上海": 121.5, "广州": 113.3, "深圳": 114.1,
    "成都": 104.1, "重庆": 106.5, "武汉": 114.3, "西安": 108.9,
    "南京": 118.8, "杭州": 120.2, "天津": 117.2, "沈阳": 123.4,
    "哈尔滨": 126.6, "长春": 125.3, "济南": 117.0, "郑州": 113.6,
    "合肥": 117.3, "南昌": 115.9, "福州": 119.3, "厦门": 118.1,
    "长沙": 113.0, "南宁": 108.3, "贵阳": 106.7, "昆明": 102.7,
    "兰州": 103.8, "西宁": 101.8, "银川": 106.3, "乌鲁木齐": 87.6,
    "拉萨": 91.1, "呼和浩特": 111.7, "太原": 112.5, "石家庄": 114.5,
    "南宁": 108.3, "海口": 110.3, "香港": 114.2, "澳门": 113.5,
    "台北": 121.5, "高雄": 120.3,
}

# Standard meridian for China Standard Time (UTC+8): 120°E
_STANDARD_MERIDIAN = 120.0

def _equation_of_time(dt: datetime) -> float:
    from core.calendar.solar_time import equation_of_time
    return equation_of_time(dt)


def apply_true_solar_time(dt: datetime, longitude: float) -> datetime:
    """
    Correct a datetime to True Solar Time (真太阳时).
    
    Formula: TST = Standard_Time + 4min*(longitude - 120°) + EquationOfTime
    
    Args:
        dt: Birth datetime in China Standard Time (UTC+8)
        longitude: Birth location longitude in degrees East
    
    Returns:
        Corrected datetime representing True Solar Time
    """
    from core.calendar.solar_time import apparent_solar_datetime
    return apparent_solar_datetime(dt, longitude)


def longitude_from_city(city_name: str) -> Optional[float]:
    """Look up longitude for a Chinese city name (partial match)."""
    if not city_name:
        return None
    # Never map a one-character fragment such as 京 or 广 to a guessed city.
    matches = {lon for city, lon in _CITY_LONGITUDE.items() if city in city_name}
    return next(iter(matches)) if len(matches) == 1 else None


def build_pillar(label: str, tiangan: str, dizhi: str) -> Dict[str, Any]:
    """Build a full pillar dict from stem + branch."""
    gz_name = tiangan + dizhi
    return {
        "label":       label,
        "tiangan":     tiangan,
        "dizhi":       dizhi,
        "nayin":       NAYIN.get(gz_name),
        "canggan":     CANGGAN.get(dizhi, []),
        "wuxing_gan":  TIANGAN_WUXING.get(tiangan),
        "wuxing_zhi":  DIZHI_WUXING.get(dizhi),
    }


def build_chart(
    year: int, month: int, day: int,
    hour: int, minute: int = 0,
    longitude: Optional[float] = None,
    city: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Build the complete four-pillars chart for a birth datetime.
    If longitude or city is provided, applies True Solar Time correction.
    """
    clock_dt = datetime(year, month, day, hour, minute)
    dt = clock_dt

    # ── 真太阳时校正 ──
    true_solar_info = None
    if longitude is None and city:
        longitude = longitude_from_city(city)
    if longitude is not None:
        corrected = apply_true_solar_time(dt, longitude)
        diff_min = round((corrected - dt).total_seconds() / 60, 1)
        true_solar_info = {
            "original": dt.strftime("%Y-%m-%d %H:%M"),
            "corrected": corrected.strftime("%Y-%m-%d %H:%M"),
            "longitude": longitude,
            "city": city or "",
            "diff_minutes": diff_min,
        }
        dt = corrected  # Local apparent time only for day/hour boundaries.

    # The ephemeris gives UTC+08 instants. Comparing a corrected *clock label*
    # to an uncorrected Jie mixes time frames and can swap a month or a year.
    # Solar longitude crosses a boundary at one instant, independent of city.
    y_gan, y_zhi = _year_ganzhi(clock_dt)
    m_gan, m_zhi = _month_ganzhi(clock_dt, y_gan)
    d_gan, d_zhi = _day_ganzhi(dt)
    h_gan, h_zhi = _hour_ganzhi(dt, d_gan)

    # ── 胎元 (Conception Pillar) ──
    # 胎元 = 月柱天干 + 1, 月柱地支 + 3
    ty_gan = TIANGAN[(TIANGAN.index(m_gan) + 1) % 10]
    ty_zhi = DIZHI[(DIZHI.index(m_zhi) + 3) % 12]

    # ── 命宫 (Fate Palace) ──
    # 命宫地支 = 14 - 月支序号 - 时支序号 (mod 12, 1-based)
    m_idx = DIZHI.index(m_zhi) + 1  # 子=1
    h_idx = DIZHI.index(h_zhi) + 1
    mg_zhi_idx = (14 - m_idx - h_idx) % 12
    mg_zhi = DIZHI[mg_zhi_idx]
    mg_gan = get_month_gan(y_gan, mg_zhi) if mg_zhi in DIZHI else y_gan

    # ── 身宫 (Body Palace) ──
    # 身宫地支 = 月支序号 + 时支序号 - 2 (mod 12)
    sg_zhi_idx = (m_idx + h_idx - 2) % 12
    sg_zhi = DIZHI[sg_zhi_idx]
    sg_gan = get_month_gan(y_gan, sg_zhi) if sg_zhi in DIZHI else y_gan

    # ── 人元司令分野 ──
    renyuan = _get_renyuan_siling(m_zhi, clock_dt)

    result = {
        "birth_dt":     dt.isoformat(),
        "birth_clock_dt": clock_dt.isoformat(),
        "birth_clock_timezone": "UTC+08:00",
        "time_basis": {
            "method_id": "bazi-jie-instant-day-hour-selected-clock-v2",
            "jie_comparison_clock": clock_dt.isoformat(),
            "jie_timezone": "UTC+08:00",
            "day_hour_clock": dt.isoformat(),
            "day_hour_method": "地方视太阳时、午夜换日" if true_solar_info else "UTC+08:00钟表时、午夜换日",
            "note": "年柱、月柱和节后实历时长按同一UTC+08:00时刻比较；日柱、时柱按所选钟表时或真太阳时，不把两种时间直接相减。",
            "astronomy_source": "https://www.hko.gov.hk/tc/gts/time/24solarterms.htm",
        },
        "year_pillar":  build_pillar("年柱", y_gan, y_zhi),
        "month_pillar": build_pillar("月柱", m_gan, m_zhi),
        "day_pillar":   build_pillar("日柱", d_gan, d_zhi),
        "hour_pillar":  build_pillar("时柱", h_gan, h_zhi),
        "day_master":   d_gan,
        "day_master_wuxing": TIANGAN_WUXING[d_gan],
        "taiyuan":      {"tiangan": ty_gan, "dizhi": ty_zhi, "label": f"{ty_gan}{ty_zhi}"},
        "minggong":     {"tiangan": mg_gan, "dizhi": mg_zhi, "label": f"{mg_gan}{mg_zhi}"},
        "shengong":     {"tiangan": sg_gan, "dizhi": sg_zhi, "label": f"{sg_gan}{sg_zhi}"},
        "renyuan_siling": renyuan,
    }
    if true_solar_info:
        result["true_solar_time"] = true_solar_info
    return result


def _get_renyuan_siling(month_zhi: str, dt: datetime) -> Dict[str, Any]:
    from .seasonal import commander_context
    return commander_context(month_zhi, dt)


def get_all_stems_and_branches(chart: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """
    Return (all_tiangan, all_dizhi) present in the chart
    including hidden stems (藏干) from each branch.
    """
    pillars = ["year_pillar", "month_pillar", "day_pillar", "hour_pillar"]
    tg: List[str] = []
    dz: List[str] = []
    hidden: List[str] = []

    for pk in pillars:
        p = chart[pk]
        tg.append(p["tiangan"])
        dz.append(p["dizhi"])
        hidden.extend(p.get("canggan", []))

    return tg + hidden, dz

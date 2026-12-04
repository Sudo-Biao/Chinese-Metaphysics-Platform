"""
core/calendar/solar_terms.py
=============================
Shared 节气 (Jié-Qì) calculations, with source and accuracy boundaries.

Uses the pinned lunar_python solar-term table, cross-checked against HKO
minute-resolution examples. Missing calculations do not become noon times.
All datetime objects are timezone-naive China Standard Time (UTC+8).
"""
from datetime import datetime, timedelta
from functools import lru_cache
from importlib.metadata import version as package_version
from typing import Optional, Tuple, List

# ─────────────────────────────────────────────────────────────
# 1. Legacy geometric diagnostic retained only for comparison
# ─────────────────────────────────────────────────────────────
# Each of 24 solar terms corresponds to 15° increments of solar longitude,
# starting at 小寒 = 285°.
_TERM_LONGITUDES = {
    "小寒":285, "大寒":300, "立春":315, "雨水":330,
    "惊蛰":345, "春分":  0, "清明": 15, "谷雨": 30,
    "立夏": 45, "小满": 60, "芒种": 75, "夏至": 90,
    "小暑":105, "大暑":120, "立秋":135, "处暑":150,
    "白露":165, "秋分":180, "寒露":195, "霜降":210,
    "立冬":225, "小雪":240, "大雪":255, "冬至":270,
}

def _ephem_solarterm(year: int, name: str) -> Optional[datetime]:
    """Legacy geometric-longitude diagnostic, NOT the production term clock.

    Its geometric hlong crossing differed from HKO's 2026 LIDONG by about
    five minutes. Binary-search step size never established time accuracy.
    """
    try:
        import ephem, math
        target_lon = _TERM_LONGITUDES.get(name)
        if target_lon is None:
            return None

        # 二分搜索初值：节气大约每 15.2 天一个（精确 ephem 二分逼近至 1 秒精度）
        term_order = list(_TERM_LONGITUDES.keys()).index(name)
        approx_doy = int(term_order * 15.2) + 5
        approx_date = datetime(year, 1, 1) + timedelta(days=approx_doy)

        lo = ephem.Date(approx_date - timedelta(days=20))
        hi = ephem.Date(approx_date + timedelta(days=20))
        sun = ephem.Sun()

        # Binary search for exact moment sun crosses target longitude
        for _ in range(60):
            mid = (lo + hi) / 2
            sun.compute(mid, epoch=mid)
            lon_deg = float(sun.hlong) * 180.0 / math.pi

            # Handle wrap-around at 0°/360°
            diff = (lon_deg - target_lon + 360) % 360
            if diff > 180:
                hi = mid
            else:
                lo = mid
            if hi - lo < 1.0 / 86400:   # ~1 second precision
                break

        dt_utc = ephem.Date(lo).datetime()
        dt_cst = dt_utc + timedelta(hours=8)   # UTC → CST
        return dt_cst.replace(tzinfo=None)
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────
# 2. Public API
# ─────────────────────────────────────────────────────────────

SOLAR_TERM_NAMES: List[str] = [
    "小寒", "大寒", "立春", "雨水", "惊蛰", "春分",
    "清明", "谷雨", "立夏", "小满", "芒种", "夏至",
    "小暑", "大暑", "立秋", "处暑", "白露", "秋分",
    "寒露", "霜降", "立冬", "小雪", "大雪", "冬至",
]

# Jié (节) — the 12 terms that open a new lunar month pillar
JIE_NAMES: List[str] = [
    "小寒", "立春", "惊蛰", "清明", "立夏", "芒种",
    "小暑", "立秋", "白露", "寒露", "立冬", "大雪",
]

# In-memory cache to avoid recomputing
_cache: dict = {}
_cache_meta: dict = {}


@lru_cache(maxsize=256)
def _lunar_term_year(year: int) -> tuple:
    from lunar_python import Solar
    table = Solar.fromYmd(year, 7, 1).getLunar().getJieQiTable()
    result = []
    for name in SOLAR_TERM_NAMES:
        # Documented API: 冬至 is PREVIOUS year's; DONG_ZHI is this year's.
        value = table['DONG_ZHI' if name == '冬至' else name]
        instant = datetime(value.getYear(), value.getMonth(), value.getDay(),
                           value.getHour(), value.getMinute(), value.getSecond())
        if instant.year != year:
            raise ValueError('节气年份与查询不一致')
        result.append((name, instant))
    return tuple(result)


def _get_solarterm_dt(year: int, name: str) -> Optional[datetime]:
    """
    Return the datetime of *name* solar term in *year* (CST, no timezone).
    The seconds are library output resolution, not certified accuracy.
    """
    key = (year, name)
    if key in _cache:
        return _cache[key]

    result = None
    method = "unavailable"
    precision = "unknown"

    provider_version = None
    if name in SOLAR_TERM_NAMES:
        try:
            result = dict(_lunar_term_year(year))[name]
            provider_version = package_version('lunar-python')
            method = 'lunar_python_sxwnl_solar_terms'
            precision = 'seconds_output_not_seconds_accuracy'
        except Exception:
            result = None

    _cache[key] = result
    _cache_meta[key] = {
        "year": year, "term": name, "datetime": result.isoformat() if result else None,
        "method": method, "precision": precision,
        "provider_version": provider_version,
        "documentation": "https://6tail.cn/calendar/lunar.jieqi.html",
        "timezone": "UTC+08:00 fixed conversion",
        "limitations": [
            "当前为 lunar_python 寿星天文历算法结果；秒级输出不等于秒级精度认证",
            "已与香港天文台2026年全年24个节气分钟时刻交叉核对，差异不超过30秒（测试容差60秒）；不能外推为全部历史年份已核或秒级认证",
            "采用固定UTC+08时间，不自动改用出生地法定时区；历史历法与古代平气另行处理",
            "库不可用时返回缺失，不回退为正午或已知有偏差的几何黄经时刻",
        ],
    }
    return result


def get_solarterm_provenance(year: int, name: str) -> dict:
    """Return the calculation method and precision instead of hiding fallbacks."""
    _get_solarterm_dt(year, name)
    return dict(_cache_meta.get((year, name), {}))


def get_jie_dates(year: int) -> List[Tuple[str, datetime]]:
    """
    Return list of (jie_name, datetime) for all 12 Jié in *year*,
    sorted chronologically.
    """
    result = []
    for name in JIE_NAMES:
        dt = _get_solarterm_dt(year, name)
        if dt is None:
            raise RuntimeError(f"缺少{year}年{name}交节时刻，禁止用残缺节表决定月支")
        result.append((name, dt))
    result.sort(key=lambda x: x[1])
    return result


def get_month_dizhi_at(dt: datetime) -> str:
    """
    Return the lunar-month DiZhi for a given datetime,
    determined by which Jié boundary has most recently passed.
    """
    from core.constants import JIE_TO_DIZHI

    for year in (dt.year, dt.year - 1):
        for name, jie_dt in reversed(get_jie_dates(year)):
            if dt >= jie_dt:
                return JIE_TO_DIZHI[name]

    # 最后尝试独立历法库的节月柱；绝不按公历月份静默映射月支。
    try:
        lunar = _lunar_of(dt)
        getter = getattr(lunar, "getMonthInGanZhiExact", None)
        ganzhi = getter() if getter else lunar.getMonthInGanZhi()
        branch = ganzhi[-1:] if ganzhi else ""
        if branch in "子丑寅卯辰巳午未申酉戌亥":
            return branch
    except Exception as exc:
        raise RuntimeError(
            f"无法取得 {dt.isoformat()} 的节气月支；已禁止按公历月份近似回退"
        ) from exc
    raise RuntimeError(f"无法取得 {dt.isoformat()} 的节气月支；历法结果无效")


def nearest_jie(dt: datetime) -> Tuple[Optional[datetime], Optional[datetime]]:
    """Return (previous_jie_dt, next_jie_dt) bracketing *dt* for DaYun calculation."""
    all_jie: List[datetime] = []
    for year in (dt.year - 1, dt.year, dt.year + 1):
        for _, jie_dt in get_jie_dates(year):
            all_jie.append(jie_dt)
    all_jie.sort()

    prev_jie: Optional[datetime] = None
    next_jie: Optional[datetime] = None
    for jie_dt in all_jie:
        if jie_dt <= dt:
            prev_jie = jie_dt
        else:
            next_jie = jie_dt
            break
    return prev_jie, next_jie


def lichun_of_year(year: int) -> Optional[datetime]:
    """Return the datetime of 立春 for the given Gregorian year."""
    return _get_solarterm_dt(year, "立春")


# ─────────────────────────────────────────────────────────────
# 权威历法 helper（节气/干支统一出口 — 各模块一律走此，杜绝自造）
#
# 历史教训：六爻月令、奇门元、择日月支/节气名 四个同根 bug，皆因模块
# 绕过底座、自造 月支/节气 转换。今以下函数为唯一权威出口，全部基于
# lunar_python 节气历，确保跨模块一致、可回归。
# ─────────────────────────────────────────────────────────────

def _lunar_of(dt: datetime):
    """取 lunar_python Lunar 对象（节气历基准）。"""
    from lunar_python import Solar
    return Solar.fromYmdHms(dt.year, dt.month, dt.day,
                            getattr(dt, "hour", 0), getattr(dt, "minute", 0),
                            getattr(dt, "second", 0)).getLunar()


def day_ganzhi_at(dt: datetime) -> str:
    """该日之日干支（连续六十甲子，节气历）。返回如「丁亥」。"""
    try:
        return _lunar_of(dt).getDayInGanZhi()
    except Exception:
        # 退路：以 ganzhi 模块权威锚点（1900-01-01=甲戌, idx10）连续推日干支
        from core.calendar.ganzhi import ganzhi_from_index, _REF_DATE, _REF_DAY_IDX  # type: ignore
        delta = (dt.date() - _REF_DATE).days
        g, z = ganzhi_from_index((_REF_DAY_IDX + delta) % 60)
        return f"{g}{z}"


def month_ganzhi_at(dt: datetime) -> str:
    """该时刻之月柱干支；交节准确时刻换月，不在交节日零点提前换月。"""
    try:
        return _lunar_of(dt).getMonthInGanZhiExact()
    except Exception as exc:
        raise RuntimeError(f"无法取得 {dt.isoformat()} 的节气月柱；禁止返回残缺月柱") from exc


@lru_cache(maxsize=2048)
def civil_day_jie_months(year: int, month: int, day: int) -> tuple:
    """Partition a civil day by actual month-opening instants (UTC+08, [start, end))."""
    start = datetime(year, month, day)
    end = start + timedelta(days=1)
    points = [start, *(instant for _, instant in get_jie_dates(year) if start < instant < end), end]
    return tuple((a, b, month_ganzhi_at(a)) for a, b in zip(points, points[1:]))


def month_dizhi_at(dt: datetime) -> str:
    """该日之月支（月建，节气定）。get_month_dizhi_at 的别名，统一命名。"""
    return get_month_dizhi_at(dt)


def solar_term_on(dt: datetime) -> Optional[str]:
    """若该日恰为某节气交节日，返回其名；否则 None。"""
    try:
        jq = _lunar_of(dt).getJieQi()
        return jq or None
    except Exception:
        return None


def current_solar_term(dt: datetime) -> Optional[str]:
    """返回最近已经交接的节气；与 solar_term_on 的整日查询有意区分。"""
    try:
        lunar = _lunar_of(dt)
        # lunar_python: getPrevJieQi 含节与气；取最近已过者
        jq = lunar.getPrevJieQi(False)
        return jq.getName() if jq else None
    except Exception:
        # 独立遍历同一底座完整的二十四节气；不可把十二节冒充二十四节气。
        # 年初尚未交小寒时，要回看上一年冬至。
        try:
            for year in (dt.year, dt.year - 1):
                for name in reversed(SOLAR_TERM_NAMES):
                    instant = _get_solarterm_dt(year, name)
                    if instant is None:
                        return None
                    if dt >= instant:
                        return name
        except Exception:
            pass
        return None

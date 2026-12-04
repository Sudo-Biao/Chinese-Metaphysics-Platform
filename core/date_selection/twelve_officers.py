"""
core/date_selection/twelve_officers.py
========================================
十二建除 (Twelve Day Officers) system for professional date selection.

Each day is governed by one of 12 officers based on the relationship
between the month's DiZhi and the day's DiZhi.

Also includes:
  • 二十八宿吉凶分类（《钦定协纪辨方书》）
  • 岁破/月破 (Year/Month Breaker) detection
  • 三煞 (Three Killings) calculation
  • Detailed suitability/avoidance for each purpose × officer
"""
from __future__ import annotations
from datetime import date, timedelta
from typing import Dict, List, Any, Optional

from core.constants import DIZHI_INDEX, TIANGAN_INDEX, TIANGAN_WUXING, DIZHI_WUXING

# ─────────────────────────────────────────────────────────────
# 1. Twelve Officers (十二建除神)
# ─────────────────────────────────────────────────────────────

TWELVE_OFFICERS = ["建", "除", "满", "平", "定", "执", "破", "危", "成", "收", "开", "闭"]

# 展示文案是对连续条文的白话说明；不再另造“大吉/大凶×所有事项”矩阵。
_OFFICER_EXPLANATIONS = {
    "建": "建日条列官用、行幸、赴任等宜事；月建条另列所忌，并按德合、天赦、月恩四相及刑厌分支取舍。须结合本事，不能一概忌出行或断婚嫁。",
    "除": "除日宜解除、沐浴、整容、求医疗病、扫舍；吉期同日另有官用与出行。按语明确删去旧说宜结婚姻，不能再将除日当作婚嫁通用吉日。",
    "满": "满日列进人口、裁制、经络、开市、交易、纳财等；天巫、福德另有宜事。满日忌项须结合月令与德合，申月天狗忌祭祀不可混同其他月份。",
    "平": "平日宜修饰垣墙、平治道涂；其余所忌按月令、同临刑煞与德神分六等。不能因名为平便解释为百事平顺，也不能忽略亥月等分支。",
    "定": "定日原条宜冠带，时阴取计策之义；另依三合同日条支持婚嫁、交易等。不能按“稳定”二字增设开市皆宜，仍须核完整专条及同临。",
    "执": "执日原条宜捕捉；畋猎、取鱼各有节令范围。不能由“执”字推断婚嫁、开市、出行一律忌，仍须核本事及实际同临。",
    "破": "破日宜求医疗病、破屋坏垣；月破条分一般忌事、止不忌事项、灾煞月刑与特定月日。不能将“破”解释成所有事务同一结论。",
    "危": "危日原条宜安抚边境、选将训兵、安床，伐木与渔猎另限季节。不能由“危险”字义扩展为出行婚嫁一律不宜。",
    "成": "成日列入学、安抚、般移、筑堤、开市；同日天喜列婚姻等，天医列求医疗病。仍须合参本事专忌，不能写成万事皆成。",
    "收": "收日宜进人口、纳财、捕捉、纳畜；修仓库与渔猎另有条件。所忌须结合月令、劫煞、大时、月刑及相应德合，不能简单按收藏字义判断。",
    "开": "开日列祭祀、祈福、解除、修造、开市等；按语明确说婚事无合义，不能补成普遍宜婚。伐木、渔猎及破土安葬另须核专条和铺注例。",
    "闭": "闭日原条宜筑堤防、补垣塞穴，并说本不为凶；其余所忌按德合赦愿、天吏或月煞处理。不能由封闭字义推断宜安葬或所有新事皆凶。",
}


def _officer_display_data():
    from .officer_source import officer_condition
    from .purpose_source import HEADINGS
    data = {}
    for officer, detail in _OFFICER_EXPLANATIONS.items():
        conditions = {purpose: officer_condition(officer, purpose) for purpose in HEADINGS}
        data[officer] = {
            "nature": "依用事合参", "general": detail, "detail": detail,
            "suitable": [p for p, c in conditions.items() if c["support_names"]],
            "avoid": [p for p, c in conditions.items() if c["against_names"]],
            "purpose_list_scope": "当前支持用事的专条命中，宜/忌均不是整日最终结论",
            "source_status": "electronic_full_volume_not_scan_collated",
        }
    return data


OFFICER_DATA: Dict[str, Dict[str, Any]] = _officer_display_data()

# ─────────────────────────────────────────────────────────────
# 2. Calculate Day Officer (十二建除神 计算)
# ─────────────────────────────────────────────────────────────

def get_day_officer(day_dizhi: str, month_dizhi: str) -> str:
    """
    Calculate the twelve officer for a day.
    Month DiZhi = 建, day DiZhi offset from that gives the officer.
    Month sequence: 寅卯辰巳午未申酉戌亥子丑
    """
    if day_dizhi not in DIZHI_INDEX or month_dizhi not in DIZHI_INDEX:
        raise ValueError('建除须有效日支和实际月建，不能默认成平日或子月')
    offset = (DIZHI_INDEX[day_dizhi] - DIZHI_INDEX[month_dizhi] + 12) % 12
    return TWELVE_OFFICERS[offset]

# ─────────────────────────────────────────────────────────────
# 3. 岁破 / 月破 Detection
# ─────────────────────────────────────────────────────────────

from core.constants import LIUCHONG

def get_year_breaker(year: int) -> str:
    """Return the DiZhi that is the Year Breaker (岁破) for a year."""
    from core.calendar.ganzhi import ganzhi_from_index
    idx = (year - 1984) % 60
    _, year_zhi = ganzhi_from_index(idx)
    return LIUCHONG.get(year_zhi, "")

def is_year_breaker_day(day_dizhi: str, year: int) -> bool:
    """Check if a day's DiZhi is the Year Breaker."""
    return day_dizhi == get_year_breaker(year)

def is_month_breaker_day(day_dizhi: str, month_dizhi: str) -> bool:
    """Check if a day's DiZhi is the Month Breaker (月破 = 六冲 with month DiZhi)."""
    return day_dizhi == LIUCHONG.get(month_dizhi, "")

# ─────────────────────────────────────────────────────────────
# 4. 三煞 (Three Killings) Calculation
# ─────────────────────────────────────────────────────────────

# Three killings direction based on year DiZhi group:
# 申子辰年 → 三煞在南 (午方)
# 巳酉丑年 → 三煞在东 (卯方)
# 寅午戌年 → 三煞在北 (子方)
# 亥卯未年 → 三煞在西 (酉方)

THREE_KILLINGS: Dict[str, Dict[str, Any]] = {
    "申子辰": {"direction": "南", "dizhi": ["巳", "午", "未"], "desc": "南方三煞（巳午未方）"},
    "巳酉丑": {"direction": "东", "dizhi": ["寅", "卯", "辰"], "desc": "东方三煞（寅卯辰方）"},
    "寅午戌": {"direction": "北", "dizhi": ["亥", "子", "丑"], "desc": "北方三煞（亥子丑方）"},
    "亥卯未": {"direction": "西", "dizhi": ["申", "酉", "戌"], "desc": "西方三煞（申酉戌方）"},
}

def get_three_killings(year: int) -> Dict[str, Any]:
    """Return Three Killings direction for the year."""
    from core.calendar.ganzhi import ganzhi_from_index
    idx = (year - 1984) % 60
    _, year_zhi = ganzhi_from_index(idx)
    for group, info in THREE_KILLINGS.items():
        if year_zhi in group:
            return {"year_zhi": year_zhi, **info}
    return {"year_zhi": year_zhi, "direction": "未知", "desc": ""}

# ─────────────────────────────────────────────────────────────
# 5. 二十八宿 Simplified (Lucky/Unlucky Classification)
# ─────────────────────────────────────────────────────────────

# 兼容用宿名/标签表；不是《协纪》的逐段规则或独立裁决依据。
TWENTY_EIGHT_XIUS = [
    "角", "亢", "氐", "房", "心", "尾", "箕",   # 东方青龙
    "斗", "牛", "女", "虚", "危", "室", "壁",   # 北方玄武
    "奎", "娄", "胃", "昴", "毕", "觜", "参",   # 西方白虎
    "井", "鬼", "柳", "星", "张", "翼", "轸",   # 南方朱雀
]

XIU_NATURE: Dict[str, str] = {
    "角": "吉", "亢": "凶", "氐": "凶", "房": "吉", "心": "凶", "尾": "吉", "箕": "吉",
    "斗": "吉", "牛": "凶", "女": "凶", "虚": "凶", "危": "凶", "室": "吉", "壁": "吉",
    "奎": "凶", "娄": "吉", "胃": "吉", "昴": "凶", "毕": "吉", "觜": "凶", "参": "吉",
    "井": "吉", "鬼": "凶", "柳": "凶", "星": "凶", "张": "吉", "翼": "凶", "轸": "吉",
}

def get_day_xiu(target_date: date) -> str:
    """与当前择日 API 使用相同的 lunar-python 日支×星期表。

    移除无底本依据的 2000-01-07 虚宿锚点；依赖库不是古籍校勘证明。
    https://github.com/6tail/lunar-python/blob/master/lunar_python/Lunar.py
    """
    from lunar_python import Solar
    return Solar.fromYmd(target_date.year, target_date.month, target_date.day).getLunar().getXiu()

# ─────────────────────────────────────────────────────────────
# 6. Purpose × Officer Suitability Matrix
# ─────────────────────────────────────────────────────────────

def get_officer_suitability(officer: str, purpose: str) -> str:
    """兼容显示值；忌用表示专条列忌，须经同临制化，不是无条件否决。"""
    from .officer_source import officer_condition
    return officer_condition(officer, purpose)["suitability"]

# ─────────────────────────────────────────────────────────────
# 7. Annotate a Day with Full Officer Analysis
# ─────────────────────────────────────────────────────────────

def annotate_day(
    d: date,
    day_gan: str,
    day_zhi: str,
    month_zhi: str,
    year: int,
    purpose: str,
) -> Dict[str, Any]:
    """Return full day annotation including officer, xiu, breakers."""
    officer = get_day_officer(day_zhi, month_zhi)
    officer_data = OFFICER_DATA.get(officer, {})
    officer_suit = get_officer_suitability(officer, purpose)
    from .officer_source import officer_condition

    xiu = get_day_xiu(d)
    xiu_nature = XIU_NATURE.get(xiu, "平")

    is_yb = is_year_breaker_day(day_zhi, year)
    is_mb = is_month_breaker_day(day_zhi, month_zhi)

    # Compute day score adjustments from officer
    score_adj = 0
    if officer in ["除", "成", "开", "定"]:
        score_adj = 2
    elif officer in ["破", "执"]:
        score_adj = -2
    elif officer in ["危", "闭"]:
        score_adj = -1
    elif officer in ["满", "收"]:
        score_adj = 0

    # Breakers are always bad
    if is_yb:
        score_adj -= 2
    if is_mb:
        score_adj -= 2

    if xiu_nature == "吉":
        score_adj += 1
    elif xiu_nature == "凶":
        score_adj -= 1

    # Officer suitability adjustment
    if officer_suit == "宜用":
        score_adj += 1
    elif officer_suit == "忌用":
        score_adj -= 1

    return {
        "officer": officer,
        "officer_nature": officer_data.get("nature", "中"),
        "officer_suitable": officer_data.get("suitable", []),
        "officer_avoid": officer_data.get("avoid", []),
        "officer_detail": officer_data.get("detail", ""),
        "officer_suitability_for_purpose": officer_suit,
        "officer_condition": officer_condition(officer, purpose),
        "diagnostic_only": True,
        "scope": "建除注释不是完整择日结果；正式判断统一调用 select_dates 的专条与制化流程",
        "xiu": xiu,
        "xiu_nature": xiu_nature,
        "is_year_breaker": is_yb,
        "is_month_breaker": is_mb,
        "score_adjustment": score_adj,
        "breaker_warning": (
            f"⚠ {'岁破日（冲太岁）' if is_yb else ''}{'月破日' if is_mb else ''}"
            if (is_yb or is_mb) else ""
        ),
    }

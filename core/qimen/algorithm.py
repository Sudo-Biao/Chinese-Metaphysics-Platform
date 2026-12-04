"""
core/qimen/algorithm.py
=======================
QiMen DunJia (奇门遁甲) Sanyuan Jiuju (三元九局) engine.

Implements:
  • Yang/Yin dun determination (阳遁/阴遁) via exact solar terms
  • 《协纪辨方书》定气远近口径：连续三元、超神接气与闰奇
  • 六仪三奇 palace placement (correct classical sequence)
  • 九宫飞布 (Luoshu flying)
  • 格局识别 (7 major patterns)
"""
from __future__ import annotations
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any, Optional

from core.constants import (
    JIUGONG_POSITIONS, JIUXING, BAMEN, BASHEN, BAMEN_AUSPICIOUS,
    TIANGAN, DIZHI, TIANGAN_INDEX, DIZHI_INDEX,
    hour_to_dizhi,
)
from core.calendar.solar_terms import get_jie_dates

# ─────────────────────────────────────────────────────────────
# Layout constants
# ─────────────────────────────────────────────────────────────

# 洛书 flying order
# 阳遁: 1→2→3→4→5→6→7→8→9 (forward)
# 阴遁: 9→8→7→6→5→4→3→2→1 (backward)
YANG_SEQUENCE: List[int] = [1, 2, 3, 4, 5, 6, 7, 8, 9]
YIN_SEQUENCE:  List[int] = [9, 8, 7, 6, 5, 4, 3, 2, 1]

# Eight deities in cycle order
DEITY_ORDER: List[str] = ["值符","腾蛇","太阴","六合","白虎","玄武","九地","九天"]

# South-up Lo Shu positions (row, col), matching the frontend and the outer
# palace ring of the 1925 Tongzong scan, PDF page 105. Not numerical flying order.
PALACE_GRID: Dict[int, Tuple[int,int]] = {
    4:(0,0), 9:(0,1), 2:(0,2),
    3:(1,0), 5:(1,1), 7:(1,2),
    8:(2,0), 1:(2,1), 6:(2,2),
}


# ─────────────────────────────────────────────────────────────
# 1. Yang/Yin dun determination
# ─────────────────────────────────────────────────────────────

def _is_yang_dun(dt: datetime) -> bool:
    """
    冬至→夏至 = 阳遁 (Yang Dun); 夏至→冬至 = 阴遁 (Yin Dun).
    Correctly finds the most recent 冬至/夏至 bracketing dt.
    """
    from core.calendar.solar_terms import _get_solarterm_dt

    # Collect all 冬至 and 夏至 around dt (previous/current/next year)
    boundaries = []
    for yr in (dt.year - 1, dt.year, dt.year + 1):
        dz = _get_solarterm_dt(yr, "冬至")
        xz = _get_solarterm_dt(yr, "夏至")
        if dz: boundaries.append(("冬至", dz))
        if xz: boundaries.append(("夏至", xz))

    if not boundaries:
        return dt.month in (11, 12, 1, 2, 3, 4)

    # Find the most recent boundary ≤ dt
    boundaries.sort(key=lambda x: x[1])
    prev_type = "夏至"  # default: assume yin before all data
    for btype, bdt in boundaries:
        if bdt <= dt:
            prev_type = btype
        else:
            break

    return prev_type == "冬至"  # 冬至后=阳遁, 夏至后=阴遁


# ─────────────────────────────────────────────────────────────
# 2. 局数：主盘采用协纪定气连续置闰；旧近似函数仅供历史模型对照
# ─────────────────────────────────────────────────────────────

def _estimate_ju_number(dt: datetime, yang_dun: bool) -> int:
    """
    依据【三元局数表】定局（《烟波钓叟歌》标准）。

    每个节气统辖 15 日 = 上元 / 中元 / 下元 各 5 日，每元一个定局。
    节气与三元局数对应（拆补法·节气后五日分元近似）：

      阳遁
        冬至惊蛰一七四  小寒二八五  大寒春分三九六  雨水九六三
        清明立夏四一七  谷雨小满五二八  芒种六三九  立春八五二
      阴遁
        夏至白露九三六  小暑八二五  大暑秋分七一四  处暑一四七
        寒露立冬六九三  霜降小雪五八二  立秋二五八  大雪四七一

    （注：严格拆补法以符头甲己日定元起讫，此处用「节气后每 5 日一元」
      近似；不作为主盘定局依据，也不声称与其他软件普遍一致。）
    """
    # 三元局数表：节气 → [上元, 中元, 下元]
    YANG_SANYUAN: Dict[str, list] = {
        "冬至": [1, 7, 4], "小寒": [2, 8, 5], "大寒": [3, 9, 6],
        "立春": [8, 5, 2], "雨水": [9, 6, 3], "惊蛰": [1, 7, 4],
        "春分": [3, 9, 6], "清明": [4, 1, 7], "谷雨": [5, 2, 8],
        "立夏": [4, 1, 7], "小满": [5, 2, 8], "芒种": [6, 3, 9],
    }
    YIN_SANYUAN: Dict[str, list] = {
        "夏至": [9, 3, 6], "小暑": [8, 2, 5], "大暑": [7, 1, 4],
        "立秋": [2, 5, 8], "处暑": [1, 4, 7], "白露": [9, 3, 6],
        "秋分": [7, 1, 4], "寒露": [6, 9, 3], "霜降": [5, 8, 2],
        "立冬": [6, 9, 3], "小雪": [5, 8, 2], "大雪": [4, 7, 1],
    }

    from core.calendar.solar_terms import SOLAR_TERM_NAMES, _get_solarterm_dt

    table = YANG_SANYUAN if yang_dun else YIN_SANYUAN

    # 找出已过的、距 dt 最近的本遁节气
    prev_dt: Optional[datetime] = None
    prev_name: Optional[str] = None
    for yr in (dt.year - 1, dt.year):
        for name in SOLAR_TERM_NAMES:
            if name not in table:
                continue
            st_dt = _get_solarterm_dt(yr, name)
            if not st_dt:
                continue
            if st_dt <= dt and (prev_dt is None or st_dt > prev_dt):
                prev_dt = st_dt
                prev_name = name

    if prev_dt is None or prev_name is None:
        return 1

    # 元序：节气后 0-4 日=上元, 5-9 日=中元, 10+ 日=下元
    day_offset = (dt.date() - prev_dt.date()).days
    yuan_idx = min(max(day_offset // 5, 0), 2)
    return table[prev_name][yuan_idx]


_YUAN_NAMES = ["上元", "中元", "下元"]

_YANG_SANYUAN: Dict[str, List[int]] = {
    "冬至": [1, 7, 4], "小寒": [2, 8, 5], "大寒": [3, 9, 6],
    "立春": [8, 5, 2], "雨水": [9, 6, 3], "惊蛰": [1, 7, 4],
    "春分": [3, 9, 6], "清明": [4, 1, 7], "谷雨": [5, 2, 8],
    "立夏": [4, 1, 7], "小满": [5, 2, 8], "芒种": [6, 3, 9],
}
_YIN_SANYUAN: Dict[str, List[int]] = {
    "夏至": [9, 3, 6], "小暑": [8, 2, 5], "大暑": [7, 1, 4],
    "立秋": [2, 5, 8], "处暑": [1, 4, 7], "白露": [9, 3, 6],
    "秋分": [7, 1, 4], "寒露": [6, 9, 3], "霜降": [5, 8, 2],
    "立冬": [6, 9, 3], "小雪": [5, 8, 2], "大雪": [4, 7, 1],
}
_FUTOU_YUAN_BY_BRANCH = {
    **{branch: 0 for branch in "子午卯酉"},
    **{branch: 1 for branch in "寅申巳亥"},
    **{branch: 2 for branch in "辰戌丑未"},
}


def _recent_futou(dt: datetime) -> Tuple[datetime, str]:
    """Return the most recent 甲/己 day that heads the current five-day unit."""
    from core.calendar.solar_terms import day_ganzhi_at
    for offset in range(5):
        candidate = dt - timedelta(days=offset)
        ganzhi = day_ganzhi_at(candidate)
        if ganzhi and ganzhi[0] in ("甲", "己"):
            return candidate.replace(hour=0, minute=0, second=0, microsecond=0), ganzhi
    raise RuntimeError("无法在连续五日内定位甲己符头")


def _get_futou_ju_context(dt: datetime) -> Dict[str, Any]:
    """Selected Xieji dingqi recurrence; failures never fall back to approximation."""
    from .intercalation import intercalation_context
    context = intercalation_context(dt)
    table = _YANG_SANYUAN if context["yang_dun"] else _YIN_SANYUAN
    context["ju"] = table[context["jieqi"]][context["yuan_idx"]]
    return context


def _get_nearest_term_ju_context_legacy(dt: datetime) -> Dict[str, Any]:
    """符头拆补定元；保留超/接状态，但尚不自动插入闰奇十五日。

    Evidence: 《奇门遁甲统宗》“五日一元，遇甲己日为气交”以及
    “甲子、己卯、甲午、己酉四上元之符头”。关联节气采用上元符头与
    前后节气的最近关系：符头先至为超、节气先至为接。
    """
    from core.calendar.solar_terms import SOLAR_TERM_NAMES, _get_solarterm_dt

    futou_dt, futou_gz = _recent_futou(dt)
    yuan_idx = _FUTOU_YUAN_BY_BRANCH[futou_gz[1]]
    upper_futou_dt = futou_dt - timedelta(days=yuan_idx * 5)

    candidates: List[Tuple[str, datetime]] = []
    for year in (dt.year - 1, dt.year, dt.year + 1):
        for name in SOLAR_TERM_NAMES:
            term_dt = _get_solarterm_dt(year, name)
            if term_dt is not None:
                candidates.append((name, term_dt))
    if not candidates:
        yang_dun = _is_yang_dun(dt)
        fallback = _get_ju_context(dt, yang_dun)
        return {
            **fallback,
            "yang_dun": yang_dun,
            "futou": futou_gz,
            "upper_futou_date": upper_futou_dt.date().isoformat(),
            "chaojie": "历法数据缺失·回退节气分日",
            "method_complete": False,
        }

    term_name, term_dt = min(
        candidates,
        key=lambda item: abs((item[1] - upper_futou_dt).total_seconds()),
    )
    delta_days = (upper_futou_dt.date() - term_dt.date()).days
    chaojie = "正授" if delta_days == 0 else ("超神" if delta_days < 0 else "接气")
    yang_dun = term_name in _YANG_SANYUAN
    table = _YANG_SANYUAN if yang_dun else _YIN_SANYUAN
    return {
        "jieqi": term_name,
        "yuan": _YUAN_NAMES[yuan_idx],
        "yuan_idx": yuan_idx,
        "ju": table[term_name][yuan_idx],
        "yang_dun": yang_dun,
        "futou": futou_gz,
        "futou_date": futou_dt.date().isoformat(),
        "upper_futou_date": upper_futou_dt.date().isoformat(),
        "solar_term_time": term_dt.isoformat(),
        "chaojie": chaojie,
        "futou_term_delta_days": delta_days,
        "method_complete": False,
    }


def _get_ju_context(dt: datetime, yang_dun: bool) -> Dict[str, Any]:
    """返回真实的【节气 + 元 + 局数】上下文。

    元（上/中/下元）由「日在节气内之位序」定（节气后 0-4 日上元、5-9 中元、
    10-14 下元），非由局数反推——故不可用 _get_yuan(ju)（误以局数 1-3/4-6/7-9
    判元）。局数则由（节气, 元）查三元局数表得之。
    """
    YANG_SANYUAN = {
        "冬至": [1, 7, 4], "小寒": [2, 8, 5], "大寒": [3, 9, 6],
        "立春": [8, 5, 2], "雨水": [9, 6, 3], "惊蛰": [1, 7, 4],
        "春分": [3, 9, 6], "清明": [4, 1, 7], "谷雨": [5, 2, 8],
        "立夏": [4, 1, 7], "小满": [5, 2, 8], "芒种": [6, 3, 9],
    }
    YIN_SANYUAN = {
        "夏至": [9, 3, 6], "小暑": [8, 2, 5], "大暑": [7, 1, 4],
        "立秋": [2, 5, 8], "处暑": [1, 4, 7], "白露": [9, 3, 6],
        "秋分": [7, 1, 4], "寒露": [6, 9, 3], "霜降": [5, 8, 2],
        "立冬": [6, 9, 3], "小雪": [5, 8, 2], "大雪": [4, 7, 1],
    }
    from core.calendar.solar_terms import SOLAR_TERM_NAMES, _get_solarterm_dt
    table = YANG_SANYUAN if yang_dun else YIN_SANYUAN
    prev_dt = None
    prev_name = None
    for yr in (dt.year - 1, dt.year):
        for name in SOLAR_TERM_NAMES:
            if name not in table:
                continue
            st_dt = _get_solarterm_dt(yr, name)
            if not st_dt:
                continue
            if st_dt <= dt and (prev_dt is None or st_dt > prev_dt):
                prev_dt = st_dt
                prev_name = name
    if prev_dt is None or prev_name is None:
        return {"jieqi": "", "yuan": "", "ju": _estimate_ju_number(dt, yang_dun), "yuan_idx": 0}
    day_offset = (dt.date() - prev_dt.date()).days
    yuan_idx = min(max(day_offset // 5, 0), 2)
    return {
        "jieqi": prev_name,
        "yuan": _YUAN_NAMES[yuan_idx],
        "yuan_idx": yuan_idx,
        "ju": table[prev_name][yuan_idx],
    }

# ─────────────────────────────────────────────────────────────
# 3. Palace layout — 九宫飞布 + 六仪三奇
# ─────────────────────────────────────────────────────────────

def _fly_layout(ju: int, yang_dun: bool) -> Dict[int, Dict[str, str]]:
    """
    Build the nine-palace layout for a given Ju.
    Stars and doors fly in Luoshu order; deities rotate with them.
    Returns {pos: {star, door, deity}}.
    """
    sequence = YANG_SEQUENCE if yang_dun else YIN_SEQUENCE

    result: Dict[int, Dict[str, str]] = {}
    for i, pos in enumerate(sequence):
        star_idx  = (i + ju - 1) % 9
        star_name = JIUXING[star_idx]
        door_name = BAMEN[star_idx]
        deity_idx = (i + ju - 1) % 8
        deity_name = DEITY_ORDER[deity_idx]
        result[pos] = {"star": star_name, "door": door_name, "deity": deity_name}

    return result


def _get_palace_stem(pos: int, ju: int, yang_dun: bool) -> str:
    """
    Assign a TianGan (天干) to each palace using 六仪三奇 (这是地盘 — 固定不动盘).

    《协纪辨方书》卷三十五：自局之本宫起甲子，阳顺阴逆，
    均以戊己庚辛壬癸丁丙乙为次。阴遁不能把顺序和宫序同时反转。
    本函数只排地盘，不把中五六仪提前移入坤二而丢失独立宫位。
    """
    if pos not in range(1, 10) or ju not in range(1, 10):
        raise ValueError('九宫位置与局数必须在一至九之间')
    return '戊己庚辛壬癸丁丙乙'[((pos - ju) * (1 if yang_dun else -1)) % 9]


# ─────────────────────────────────────────────────────────────
# 3b. 天盘计算 (Heavenly Plate - 动盘)
# ─────────────────────────────────────────────────────────────
# 天盘以时辰所在旬首 (六甲旬首) 对应的六仪所在宫为基础，按时干和六仪关系转动。
#
# 旬首六仪对应表：
#   甲子戊 → 戊
#   甲戌己 → 己
#   甲申庚 → 庚
#   甲午辛 → 辛
#   甲辰壬 → 壬
#   甲寅癸 → 癸
#
# 时干天盘飞布规则：
#   1. 找到时干所在旬首（哪个甲）
#   2. 旬首对应的六仪在地盘的位置 = 值符
#   3. 天盘以值符为起点，按时干的具体落点转动
#
# 正法（《奇门遁甲秘笈大全·天盘飞布章》）：时干旬首的六仪决定值符宫，
# 天盘按值符→时干宫的偏移整体飞布。

# 60 甲子 → 旬首对应六仪
XUNSHOU_LIUYI = {
    # 甲子旬 (甲子 - 癸酉)
    "甲子":"戊", "乙丑":"戊", "丙寅":"戊", "丁卯":"戊", "戊辰":"戊",
    "己巳":"戊", "庚午":"戊", "辛未":"戊", "壬申":"戊", "癸酉":"戊",
    # 甲戌旬 (甲戌 - 癸未)
    "甲戌":"己", "乙亥":"己", "丙子":"己", "丁丑":"己", "戊寅":"己",
    "己卯":"己", "庚辰":"己", "辛巳":"己", "壬午":"己", "癸未":"己",
    # 甲申旬 (甲申 - 癸巳)
    "甲申":"庚", "乙酉":"庚", "丙戌":"庚", "丁亥":"庚", "戊子":"庚",
    "己丑":"庚", "庚寅":"庚", "辛卯":"庚", "壬辰":"庚", "癸巳":"庚",
    # 甲午旬 (甲午 - 癸卯)
    "甲午":"辛", "乙未":"辛", "丙申":"辛", "丁酉":"辛", "戊戌":"辛",
    "己亥":"辛", "庚子":"辛", "辛丑":"辛", "壬寅":"辛", "癸卯":"辛",
    # 甲辰旬 (甲辰 - 癸丑)
    "甲辰":"壬", "乙巳":"壬", "丙午":"壬", "丁未":"壬", "戊申":"壬",
    "己酉":"壬", "庚戌":"壬", "辛亥":"壬", "壬子":"壬", "癸丑":"壬",
    # 甲寅旬 (甲寅 - 癸亥)
    "甲寅":"癸", "乙卯":"癸", "丙辰":"癸", "丁巳":"癸", "戊午":"癸",
    "己未":"癸", "庚申":"癸", "辛酉":"癸", "壬戌":"癸", "癸亥":"癸",
}

_NATURAL_DOOR = {
    1: "休门", 2: "死门", 3: "伤门", 4: "杜门",
    6: "开门", 7: "惊门", 8: "生门", 9: "景门",
}
_DOOR_RING = [1, 8, 3, 4, 9, 2, 7, 6]
_NATURAL_STAR = {1: '天蓬', 2: '天芮', 3: '天冲', 4: '天辅', 5: '天禽',
                 6: '天心', 7: '天柱', 8: '天任', 9: '天英'}
FLYING_PLATE_SOURCE = 'https://www.shidianguji.com/zh/book/SK1619/chapter/1l9lm1lgevsir'


def _hour_index_in_xun(hour_ganzhi: str) -> int:
    """甲时=0 … 癸时=9 within the current ten-hour xun."""
    from core.calendar.ganzhi import ganzhi_index
    if len(hour_ganzhi) < 2:
        return 0
    return ganzhi_index(hour_ganzhi[0], hour_ganzhi[1]) % 10


def _calculate_zhishi_position(
    xunshou_palace: int, hour_ganzhi: str, yang_dun: bool
) -> int:
    """值使加时支：由旬首宫按旬内时序，阳顺阴逆数九宫。

    中五无门，落中按《统宗》甲辰寄坤之例寄坤二。
    """
    step = _hour_index_in_xun(hour_ganzhi)
    direction = 1 if yang_dun else -1
    position = ((xunshou_palace - 1 + direction * step) % 9) + 1
    return 2 if position == 5 else position


def _rotate_door_plate(base_palace: int, target_palace: int) -> Dict[int, str]:
    """Rotate all eight doors so the xun's chief door reaches target_palace."""
    base = 2 if base_palace == 5 else base_palace
    target = 2 if target_palace == 5 else target_palace
    if base not in _DOOR_RING or target not in _DOOR_RING:
        return dict(_NATURAL_DOOR)
    offset = (_DOOR_RING.index(target) - _DOOR_RING.index(base)) % 8
    rotated: Dict[int, str] = {}
    for natural_palace, door in _NATURAL_DOOR.items():
        destination = _DOOR_RING[(_DOOR_RING.index(natural_palace) + offset) % 8]
        rotated[destination] = door
    rotated[5] = "中"
    return rotated


def calculate_heavenly_plate(palaces_with_di_pan: List[Dict],
                                hour_ganzhi: str,
                                yang_dun: bool,
                                ju: int = 1) -> Dict[int, str]:
    """
    计算天盘奇仪 — 《协纪辨方书》卷三十五所列九宫飞布法。

    完整规则：
      1. 找时干 G 所在旬首 → 旬首对应的六仪 X（值符六仪）
      2. 找 X 在地盘上的位置 P_x（这是「值符宫」）
         - 本位九星是本旬值符星，不恒为天蓬
      3. 找时干 G 在地盘上的位置 P_g（这是「时干宫」）
      4. 奇仪与其本位九星同移；八神另按八宫顺逆排，不混作九宫平移。
         本函数仅返回奇仪，build_flying_palaces 同步九星、八门、八神。
    
    返回：{position: 天盘天干}
    """
    if len(hour_ganzhi) < 2:
        return {p["position"]: p["stem"] for p in palaces_with_di_pan}
    
    shi_gan = hour_ganzhi[0]      # 时干（如"丙"）
    xunshou_yi = XUNSHOU_LIUYI.get(hour_ganzhi, "戊")   # 旬首六仪（如"戊"）
    
    # 地盘
    di_pan = {p["position"]: p["stem"] for p in palaces_with_di_pan}
    
    # 1. 找值符宫（X 仪所在地盘位置）
    zhifu_pos = None  # 值符宫位
    shi_pos = None    # 时干本宫位（时干如属六仪/三奇则有，但时干通常是天干 10 中之一）
    for pos, stem in di_pan.items():
        if stem == xunshou_yi:
            zhifu_pos = pos
        if stem == shi_gan:
            shi_pos = pos
    
    # 时干一定能在 9 宫地盘中找到（地盘是六仪+三奇9字），但若时干是"甲"则特殊
    # 「甲」自身不显，遁于六仪之下：甲子戊、甲戌己、甲申庚、甲午辛、甲辰壬、甲寅癸
    # 所以时干为甲时，shi_pos = 旬首六仪在地盘的位置
    if shi_pos is None:
        # 时干为甲：用旬首六仪位
        if shi_gan == "甲":
            shi_pos = zhifu_pos
        else:
            # 数据异常，返回地盘
            return di_pan
    
    if zhifu_pos is None:
        return di_pan
    
    # 2. 如果值符宫 = 时干宫（如时干 = 旬首六仪本身），天盘 = 地盘（伏吟）
    if zhifu_pos == shi_pos:
        return dict(di_pan)
    
    # 3. 计算飞布偏移
    # 阳遁顺飞，阴遁逆飞 — 按洛书数序 1→2→3→4→5→6→7→8→9
    YANG_FORWARD = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    YIN_BACKWARD = [9, 8, 7, 6, 5, 4, 3, 2, 1]
    flow_order = YANG_FORWARD if yang_dun else YIN_BACKWARD
    
    # 本处采用九宫飞布（原书另注九星顺转八卦为一说）。原书阳一乙丑
    # 例天心在中五，故不得把九星的中五一律折入坤二；八门另作寄宫。
    
    try:
        zhifu_idx = flow_order.index(zhifu_pos)
        shi_idx = flow_order.index(shi_pos)
        # 偏移量 = 值符宫 → 时干宫的飞行距离
        offset = (shi_idx - zhifu_idx) % 9
    except ValueError:
        return dict(di_pan)
    
    # 4. 按偏移飞布：原地盘 orig_pos 处的天干 → 天盘 new_pos
    heavenly_plate = {}
    for orig_pos in range(1, 10):
        try:
            orig_idx = flow_order.index(orig_pos)
            new_idx = (orig_idx + offset) % 9
            new_pos = flow_order[new_idx]
            heavenly_plate[new_pos] = di_pan[orig_pos]
        except (ValueError, KeyError):
            heavenly_plate[orig_pos] = di_pan.get(orig_pos, "")
    
    return heavenly_plate


def build_flying_palaces(ju: int, yang_dun: bool, hour_ganzhi: str) -> List[Dict[str, Any]]:
    """Hour-dependent four layers with a pinned nine-palace flying method.

    Exact reference cases: 协纪辨方书卷三十五，阳一乙丑、阴九丙寅。
    This does not calculate the ju or claim to implement intercalation.
    """
    if hour_ganzhi not in XUNSHOU_LIUYI:
        raise ValueError('需要有效时干支，不能默认成甲子时')
    ground = {pos: _get_palace_stem(pos, ju, yang_dun) for pos in range(1, 10)}
    origin = {stem: pos for pos, stem in ground.items()}
    chief_yi = XUNSHOU_LIUYI[hour_ganzhi]
    chief_base = origin[chief_yi]
    heavenly = calculate_heavenly_plate(
        [{'position': pos, 'stem': stem} for pos, stem in ground.items()], hour_ganzhi, yang_dun, ju)
    chief_target = next(pos for pos, stem in heavenly.items() if stem == chief_yi)
    door_target = _calculate_zhishi_position(chief_base, hour_ganzhi, yang_dun)
    doors = _rotate_door_plate(chief_base, door_target)
    # Eight deities belong to the outer eight-palace ring. Middle chief uses
    # 坤二 for this layer only, without relocating the nine-palace star itself.
    deity_origin = _DOOR_RING.index(2 if chief_target == 5 else chief_target)
    direction = 1 if yang_dun else -1
    deities = {_DOOR_RING[(deity_origin + direction * i) % 8]: name for i, name in enumerate(DEITY_ORDER)}
    return [{
        'position': pos, 'palace_name': JIUGONG_POSITIONS[pos], 'grid': PALACE_GRID[pos],
        'stem': ground[pos], 'di_pan': ground[pos], 'tian_pan': heavenly[pos],
        'star': _NATURAL_STAR[origin[heavenly[pos]]], 'door': doors[pos],
        'deity': deities.get(pos, '——'), 'is_auspicious': doors[pos] in BAMEN_AUSPICIOUS,
        'is_zhifu': pos == chief_target, 'is_zhishi': pos == door_target,
    } for pos in range(1, 10)]


# ─────────────────────────────────────────────────────────────
# 4. 格局识别 (Pattern Detection)
# ─────────────────────────────────────────────────────────────

def detect_qimen_patterns(palaces: List[Dict[str, Any]],
                           yang_dun: bool,
                           shi_gan: str = None) -> List[Dict[str, str]]:
    """Detect major QiMen patterns (奇门格局). Returns [{name, desc, severity}]."""
    patterns = []

    from .classical_states import plate_repetition
    from .patterns_complete import detect_all_patterns_complete
    repetition = plate_repetition(palaces)
    for name, flag in (('伏吟', 'is_fuyin'), ('反吟', 'is_fanyin')):
        if repetition[flag]:
            patterns.append({'name': name, 'severity': 'inauspicious', 'desc': repetition['desc'],
                             'states': repetition['states'],
                             'interpretation_scope': repetition['interpretation_scope'],
                             'source': repetition['source'], 'source_url': repetition['source_url']})
    # One source-scoped path: no corner-door / chief-and-door coincidence bypass.
    # A detection error must surface, not silently drop classical conditions.
    patterns.extend(detect_all_patterns_complete(palaces, yang_dun, shi_gan=shi_gan))

    return patterns


# ─────────────────────────────────────────────────────────────
# 5. Public API
# ─────────────────────────────────────────────────────────────

def calculate_qimen(
    year: int, month: int, day: int, hour: int, minute: int = 0,
    yang_dun_override: Optional[bool] = None,
) -> Dict[str, Any]:
    """Calculate a full QiMen DunJia layout for the given datetime."""
    dt = datetime(year, month, day, hour, minute)
    _juctx = _get_futou_ju_context(dt)
    calculated_yang_dun = bool(_juctx["yang_dun"])
    yang_dun = yang_dun_override if yang_dun_override is not None else calculated_yang_dun
    if yang_dun_override is not None and yang_dun_override != calculated_yang_dun:
        raise ValueError("手动阴阳遁与协纪连续超接置闰历序冲突；本方法须按二至上元换遁，请使用自动遁向")
    ju = int(_juctx["ju"])
    hour_dz = hour_to_dizhi(hour)
    from core.calendar.ganzhi import ganzhi_from_index, _REF_DATE, _REF_DAY_IDX
    from core.constants import get_hour_gan
    day_gan, day_zhi = ganzhi_from_index((_REF_DAY_IDX + (dt.date() - _REF_DATE).days) % 60)
    hour_gan = get_hour_gan(day_gan, hour_dz)
    hour_ganzhi = hour_gan + hour_dz
    palaces = build_flying_palaces(ju, yang_dun, hour_ganzhi)
    _xunshou_yi = XUNSHOU_LIUYI[hour_ganzhi]
    _zhifu_dipan = next(p['position'] for p in palaces if p['di_pan'] == _xunshou_yi)
    zhishi_base_door = _NATURAL_DOOR.get(2 if _zhifu_dipan == 5 else _zhifu_dipan, "死门")
    
    # 传 hour_gan 给格局检测（用于飞宫、刑格等需要时干的判断）
    _hour_gan = hour_ganzhi[0] if hour_ganzhi and len(hour_ganzhi) >= 2 else None
    patterns          = detect_qimen_patterns(palaces, yang_dun, shi_gan=_hour_gan)
    auspicious_dirs   = [p["palace_name"] for p in palaces if p["is_auspicious"]]
    inauspicious_dirs = [p["palace_name"] for p in palaces
                         if not p["is_auspicious"] and p["door"] not in ("——",)]

    return {
        "datetime":               dt.isoformat(),
        "ju_type":                "阳遁" if yang_dun else "阴遁",
        "ju_number":              ju,
        "jieqi":                  _juctx.get("jieqi", ""),
        "yuan":                   _juctx.get("yuan") or _get_yuan(ju),
        "futou":                  _juctx.get("futou", ""),
        "futou_date":             _juctx.get("futou_date", ""),
        "upper_futou_date":       _juctx.get("upper_futou_date", ""),
        "solar_term_time":        _juctx.get("solar_term_time", ""),
        "chaojie":                _juctx.get("chaojie", ""),
        "futou_term_delta_days":  _juctx.get("futou_term_delta_days"),
        "is_intercalary":         _juctx["is_intercalary"],
        "calendar_trace":         _juctx["calendar_trace"],
        "hour_dizhi":             hour_dz,
        "day_gan":                day_gan,
        "day_zhi":                day_zhi,
        "hour_gan":               _hour_gan,                  # 时干（所占事/对方·官司用）
        "palaces":                palaces,
        "auspicious_directions":   auspicious_dirs,
        "inauspicious_directions": inauspicious_dirs,
        "patterns":               patterns,
        "zhishi_base_door":       zhishi_base_door,
        "methodology": {
            "school": "时家奇门·协纪定气超接置闰；盘层采用九宫飞布，不混同八宫转盘",
            "plate_method_id": "xieji-35-nine-palace-flying-v1",
            "plate_source": "《协纪辨方书》卷三十五·八门九星定例歌及所附两局",
            "plate_source_url": FLYING_PLATE_SOURCE,
            "star_method": "值符加时干，奇仪随本位九星飞布九宫；中五保留。原书另列九星顺转八卦一说，本盘未采用",
            "deity_method": "八神自天上值符宫起，外八宫阳顺阴逆；值符星在中五时神盘寄坤二，不移动九宫星盘",
            "ju_method": "甲己符头定五日一元；二至各取日期最近的上元符头，连续排十二气三元；相邻二至元序多出十五日时，重复芒种或大雪三元为闰奇。采用《协纪》定气远近法，不混入平气超九日阈值",
            "ju_method_id": _juctx["ju_method_id"],
            "intercalation_implemented": True,
            "zhifu_method": "以时干支溯旬首；地盘旬首所临宫之本位星为值符，值符加时干",
            "zhishi_method": "地盘旬首所临宫之本位门为值使；按旬内时序阳顺阴逆加时支，中五寄坤二",
            "strict_classical": False,
            "layer_rule_basis": "门迫、六甲直符击刑、三奇墓、天地盘加临及九遁按《遁甲演义》卷二分列核对；三奇升殿另列《秘笈大全》依据。保留异说，不将格局匹配当作全部适用条件成立",
            "evidence_rule_ids": [
                "qimen-tongzong-futou-yuan",
                "qimen-tongzong-chao-shen",
                "qimen-tongzong-jie-qi",
                "qimen-tongzong-xunshou-chief-palace",
                "qimen-tongzong-zhifu-add-hour-stem",
                "qimen-tongzong-zhishi-add-hour-branch",
            ],
            "limitations": [
                "连续历序已返回 calendar_trace，可核二至锚点、每元符头与闰奇起讫；这只完成所选定气历序，不代表平气超九日法或所有流派均已实现",
                "二至最近上元作为连续历序锚点，是对《协纪》定气远近段落的程序化解释；天文历算沿用现有来源精度，不能以结构测试代替历史历谱、影印校勘或专业认证",
                "甲己日界暂按民用日界处理，尚未提供子初换日等流派选项",
                "盘层已对照阳一乙丑、阴九丙寅两例；十八局全时辰测试仅核对结构不变量，不等于全部古盘经影印校勘",
                "格局规则按所列加临条件识别；《遁甲演义》转盘命例不可一概用本盘九宫飞布复现，例如阳九辛未须分法比较",
                "九遁异说尚未穷尽；《遁甲演义》人假涉及六合、九天两层，现有单神盘不足以判定。六仪墓库仍为既有五行表口径，非逐干古法完成审定",
            ],
        },
    }


def _get_yuan(ju: int) -> str:
    if ju in (1, 2, 3): return "上元"
    if ju in (4, 5, 6): return "中元"
    return "下元"


# ─────────────────────────────────────────────────────────────
# 时家奇门 (Hour-plate QiMen)
# ─────────────────────────────────────────────────────────────

# 时辰序号: 子=0, 丑=1, 寅=2, ... 亥=11
_HOUR_DZ_ORDER: List[str] = [
    "子","丑","寅","卯","辰","巳",
    "午","未","申","酉","戌","亥",
]


def _get_hour_ju(day_ju: int, yang_dun: bool, hour_dz: str) -> int:
    """
    Calculate the hour-plate Ju number (时家局数).

    Formula (三元时家奇门标准法):
      阳遁时局 = (日局 - 1 + 时辰序号) % 9 + 1
      阴遁时局 = (日局 - 1 - 时辰序号) % 9 + 1

    Args:
        day_ju:    日盘局数 (1-9)
        yang_dun:  True = 阳遁, False = 阴遁
        hour_dz:   时支 (子丑寅卯...)

    Returns:
        时家局数 (1-9)
    """
    hour_idx = _HOUR_DZ_ORDER.index(hour_dz) if hour_dz in _HOUR_DZ_ORDER else 0
    if yang_dun:
        ju = (day_ju - 1 + hour_idx) % 9 + 1
    else:
        ju = (day_ju - 1 - hour_idx) % 9 + 1
    return ju


def calculate_qimen_hour(
    year: int, month: int, day: int, hour: int, minute: int = 0,
    yang_dun_override: Optional[bool] = None,
) -> Dict[str, Any]:
    """
    Calculate the 时家奇门 (hour-plate) layout.

    Returns both the 日盘 (day plate) and 时盘 (hour plate) with:
      - day_plate:   日盘九宫
      - hour_plate:  时盘九宫
      - hour_ju:     时家局数
      - combined:    each palace showing both 日盘 and 时盘 stars/doors

    In 时家奇门:
      • 时盘 是在日盘基础上，以时家局数重新飞布九星八门
      • 九神 (八神) 不随时盘变动，仍用日盘
      • 时盘吉凶以时盘门为主，配合日盘星神综合断
    """
    dt = datetime(year, month, day, hour, minute)

    yang_dun  = yang_dun_override if yang_dun_override is not None else _is_yang_dun(dt)
    day_ju    = _estimate_ju_number(dt, yang_dun)
    hour_dz   = hour_to_dizhi(hour)
    hour_ju   = _get_hour_ju(day_ju, yang_dun, hour_dz)

    # Build 日盘 layout
    day_layout  = _fly_layout(day_ju,  yang_dun)
    # Build 时盘 layout (separate Ju, same yin/yang)
    hour_layout = _fly_layout(hour_ju, yang_dun)

    # Find 值符 (day plate: 天蓬宫) and 值使 (hour plate: door at hour dz position)
    zhifu_pos = next(
        (pos for pos in range(1, 10) if day_layout[pos].get("star") == "天蓬"), 1
    )
    DZ_TO_POS = {
        "子":1,"丑":8,"寅":8,"卯":3,"辰":4,"巳":4,
        "午":9,"未":2,"申":2,"酉":7,"戌":6,"亥":6,
    }
    zhishi_pos = DZ_TO_POS.get(hour_dz, 1)

    # Patterns from hour plate (more immediate significance)
    palaces_hour: List[Dict[str, Any]] = []
    palaces_day:  List[Dict[str, Any]] = []
    combined:     List[Dict[str, Any]] = []

    for pos in range(1, 10):
        day_cell  = day_layout[pos]
        hour_cell = hour_layout[pos]
        day_stem  = _get_palace_stem(pos, day_ju,  yang_dun)
        hour_stem = _get_palace_stem(pos, hour_ju, yang_dun)

        day_door_ok  = day_cell["door"]  in BAMEN_AUSPICIOUS
        hour_door_ok = hour_cell["door"] in BAMEN_AUSPICIOUS

        palace_name = JIUGONG_POSITIONS[pos]

        palaces_day.append({
            "position":    pos,
            "palace_name": palace_name,
            "star":        day_cell["star"],
            "door":        day_cell["door"],
            "deity":       day_cell["deity"],
            "stem":        day_stem,
            "is_auspicious": day_door_ok,
            "grid":        PALACE_GRID[pos],
            "is_zhifu":    pos == zhifu_pos,
            "is_zhishi":   pos == zhishi_pos,
        })

        palaces_hour.append({
            "position":    pos,
            "palace_name": palace_name,
            "star":        hour_cell["star"],
            "door":        hour_cell["door"],
            "deity":       hour_cell["deity"],
            "stem":        hour_stem,
            "is_auspicious": hour_door_ok,
            "grid":        PALACE_GRID[pos],
        })

        # Combined: day plate star + hour plate door — the classical synthesis
        combined.append({
            "position":       pos,
            "palace_name":    palace_name,
            "grid":           PALACE_GRID[pos],
            # 日盘
            "day_star":       day_cell["star"],
            "day_door":       day_cell["door"],
            "day_deity":      day_cell["deity"],
            "day_stem":       day_stem,
            # 时盘
            "hour_star":      hour_cell["star"],
            "hour_door":      hour_cell["door"],
            "hour_stem":      hour_stem,
            # Synthesis
            "is_auspicious":  hour_door_ok,
            "is_zhifu":       pos == zhifu_pos,
            "is_zhishi":      pos == zhishi_pos,
        })

    patterns = detect_qimen_patterns(palaces_hour, yang_dun)

    auspicious_dirs   = [c["palace_name"] for c in combined if c["is_auspicious"]]
    inauspicious_dirs = [c["palace_name"] for c in combined
                         if not c["is_auspicious"] and c["hour_door"] not in ("——",)]

    return {
        "datetime":               dt.isoformat(),
        "ju_type":                "阳遁" if yang_dun else "阴遁",
        "day_ju":                 day_ju,
        "hour_ju":                hour_ju,
        "hour_dizhi":             hour_dz,
        "yuan":                   _get_yuan(day_ju),
        "day_plate":              palaces_day,
        "hour_plate":             palaces_hour,
        "combined":               combined,
        "patterns":               patterns,
        "auspicious_directions":   auspicious_dirs,
        "inauspicious_directions": inauspicious_dirs,
        "note": (
            f"时家奇门：日盘{yang_dun and '阳' or '阴'}遁第{day_ju}局，"
            f"时盘{yang_dun and '阳' or '阴'}遁第{hour_ju}局（{hour_dz}时）。"
            "以时盘八门为断事主体，配合日盘九星神综合论判。"
        ),
        "methodology": {
            "school": "时家奇门·日时双盘实验模型",
            "strict_classical": False,
            "limitations": ["时局公式与值使宫均为项目模型，结果不得标注为严格拆补或置闰盘"],
        },
    }

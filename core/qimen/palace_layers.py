"""
core/qimen/palace_layers.py
===========================
奇门遁甲·九宫多层级综合断（补足排盘后每宫之"层"分析）。

奇门一宫，自上而下叠四盘一星：
    神（八神）· 星（九星）· 门（八门）· 天盘奇仪 · 地盘奇仪，
每层各有吉凶，更须层层论生克旺衰，方成一宫之断。本模块补全原排盘
中留空之三层与五大格态：

  · 宫五行旺衰      gong_wx + 星/门临宫之生克
  · 奇仪生克(天地盘) 天盘奇仪 vs 地盘奇仪；不偷换成九星主客胜负
  · 门迫 / 宫克门   门克宫与宫克门分列，依据《遁甲演义》所列例子
  · 入墓            天盘奇仪入其墓库之宫，气闭事滞
  · 六仪击刑        六仪落其击刑之宫（戊震·己坤·庚艮·辛离·壬巽·癸巽）
  · 旬空            宫之地支逢时旬之空亡，其事虚而待填实/冲空
  · 马星            时支三合之驿马所落之宫，主动、迁移、远行、速

复用 analyzer 之宫/星/门五行表，并以 lunar_python 取时柱定旬空，与排盘同源。

主客须由具体用事辨别。《遁甲演义》利客段同时要求星盘、旺相日时及克应，
不能仅凭天地盘两干五行相克就认定客胜主、求测人获利。
"""
from __future__ import annotations
from typing import Dict, Any, List, Optional
from datetime import datetime

from core.constants import WUXING_SHENG, WUXING_KE
from .classical_states import (PALACE_NAMES, SIX_YI_XING, door_control, six_yi_xing, sanqi_tomb, hour_stem_tomb)

# ── 九宫五行 / 纳支 ──
GONG_WX: Dict[str, str] = {
    "坎宫": "水", "坤宫": "土", "震宫": "木", "巽宫": "木", "中宫": "土",
    "乾宫": "金", "兑宫": "金", "艮宫": "土", "离宫": "火",
}
GONG_DIZHI: Dict[str, List[str]] = {
    "坎宫": ["子"], "艮宫": ["丑", "寅"], "震宫": ["卯"], "巽宫": ["辰", "巳"],
    "离宫": ["午"], "坤宫": ["未", "申"], "兑宫": ["酉"], "乾宫": ["戌", "亥"],
    "中宫": ["未", "申"],   # 中宫寄坤
}

STAR_WX: Dict[str, str] = {
    "天蓬": "水", "天芮": "土", "天冲": "木", "天辅": "木", "天禽": "土",
    "天心": "金", "天柱": "金", "天任": "土", "天英": "火",
}
DOOR_WX: Dict[str, str] = {
    "休门": "水", "生门": "土", "伤门": "木", "杜门": "木",
    "景门": "火", "死门": "土", "惊门": "金", "开门": "金",
}
GAN_WX: Dict[str, str] = {
    "甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
    "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水",
}

# 六仪击刑宫（仪 → 击刑所落宫）
JIXING_GONG: Dict[str, str] = {stem: PALACE_NAMES[pos] for stem, pos in SIX_YI_XING.items()}

# 五行墓库地支
WX_MU: Dict[str, str] = {"木": "未", "火": "戌", "金": "丑", "水": "辰", "土": "辰"}

# 三合驿马（时支 → 马星地支）
SANHE_MA: Dict[str, str] = {
    "申": "寅", "子": "寅", "辰": "寅",
    "寅": "申", "午": "申", "戌": "申",
    "巳": "亥", "酉": "亥", "丑": "亥",
    "亥": "巳", "卯": "巳", "未": "巳",
}

_GAN_ORDER = "甲乙丙丁戊己庚辛壬癸"
_ZHI_ORDER = "子丑寅卯辰巳午未申酉戌亥"


def _wx_relation(a: str, b: str) -> str:
    """a 对 b 之五行关系（a比b / a生b / b生a / a克b / b克a）。"""
    if not a or not b:
        return ""
    if a == b:
        return "比和"
    if WUXING_SHENG.get(a) == b:
        return "我生"      # a 生 b
    if WUXING_SHENG.get(b) == a:
        return "生我"      # b 生 a
    if WUXING_KE.get(a) == b:
        return "我克"      # a 克 b
    if WUXING_KE.get(b) == a:
        return "克我"      # b 克 a
    return ""


def _hour_xunkong(dt: datetime) -> List[str]:
    """以时柱定旬空（两地支）。"""
    try:
        from lunar_python import Solar
        ec = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, 0, 0)\
            .getLunar().getEightChar()
        gz = ec.getTime()
        g = _GAN_ORDER.index(gz[0])
        z = _ZHI_ORDER.index(gz[1])
        xun_start = (z - g) % 12          # 旬首地支（甲所在）
        return [_ZHI_ORDER[(xun_start + 10) % 12], _ZHI_ORDER[(xun_start + 11) % 12]]
    except Exception:
        return []


# 八神吉凶倾向（与 analyzer 同源简表）
_DEITY_JI = {"值符", "太阴", "六合", "九天", "九地"}
_DEITY_XIONG = {"腾蛇", "白虎", "玄武"}


def analyze_palace_layers(palace: Dict[str, Any],
                          xunkong: List[str],
                          ma_zhi: str) -> Dict[str, Any]:
    """单宫多层级断：补宫五行旺衰、奇仪生克、门迫/入墓/击刑/旬空/马星。"""
    pname = palace.get("palace_name", "")
    gong_wx = GONG_WX.get(pname, "")
    tian = palace.get("tian_pan", "")
    di = palace.get("di_pan", palace.get("stem", ""))
    door = palace.get("door", "")
    star = palace.get("star", "")
    deity = palace.get("deity", "")

    tian_wx = GAN_WX.get(tian, "")
    di_wx = GAN_WX.get(di, "")
    star_wx = STAR_WX.get(star, "")
    door_wx = DOOR_WX.get(door, "")

    flags: List[Dict[str, str]] = []

    # ── 1. 奇仪生克（天盘 vs 地盘）──
    sd = _wx_relation(tian_wx, di_wx)
    SD_NOTE = {
        "我克": ("天盘干克地盘干（上克下），先记录作用方向；这不是九星主客胜负条件已齐。", "上克下"),
        "克我": ("地盘干克天盘干（下克上），先记录作用方向；不能自动将求测者设为得利一方。", "下克上"),
        "我生": ("天盘干生地盘干（上生下），生助方向与实际主客身份分别核验。", "上生下"),
        "生我": ("地盘干生天盘干（下生上），仍须核双方旺衰、刑墓及具体用事。", "下生上"),
        "比和": ("天地盘干同属一行；同气不等于合作已成或无其他制约。", "比和"),
    }
    sd_desc, sd_tag = SD_NOTE.get(sd, ("", ""))
    sd_rel = f"{tian}加{di}（{sd}）：{sd_desc}" if sd_desc else ""

    # ── 2. 星临宫 / 门临宫 旺衰 ──
    star_gong = _wx_relation(star_wx, gong_wx)
    door_gong = _wx_relation(door_wx, gong_wx)

    # ── 3. 门迫与宫克门：两条路径共用经核出处的判定 ──
    position = next((pos for pos, name in PALACE_NAMES.items() if name == pname), None)
    control = door_control(door, position)
    men_po = bool(control and control['type'] == '门迫')
    gong_ke_men = bool(control and control['type'] == '宫克门')
    if control:
        flags.append(control)

    # ── 4. 入墓（天盘奇仪入其墓库之宫）──
    tomb = sanqi_tomb(tian, position)
    ru_mu = bool(tomb)
    if tomb:
        flags.append(tomb)
    # The source distinguishes stem polarity and temporal/palace predicates.
    # A generic 土墓辰 lookup is not a valid substitute for six-Yi palace rules.
    if tian not in ('乙', '丙', '丁'):
        ru_mu = None

    # ── 5. 六仪击刑 ──
    xing = six_yi_xing(tian, position, palace.get('is_zhifu'))
    ji_xing = bool(xing and xing['confirmed'])
    if xing:
        flags.append(xing)

    # ── 6. 旬空 ──
    kong = any(z in xunkong for z in GONG_DIZHI.get(pname, []))
    if kong:
        flags.append({"type": "空亡", "nature": "中",
                      "desc": f"{pname}（{'/'.join(GONG_DIZHI.get(pname, []))}）逢旬空——其事虚而不实，吉者减力、凶者亦缓，待填实/冲空之时方应。"})

    # ── 7. 马星 ──
    ma = (ma_zhi in GONG_DIZHI.get(pname, []))
    if ma:
        flags.append({"type": "马星", "nature": "吉",
                      "desc": f"驿马（{ma_zhi}）临{pname}——主动象、迁移、远行、速达，凡求速、求动、出行之事见此宫大利。"})

    # ── 综合层断 ──
    deity_q = "吉" if deity in _DEITY_JI else ("凶" if deity in _DEITY_XIONG else "中")
    _SG_LABEL = {"我生": "星生宫", "生我": "宫生星", "我克": "星克宫",
                 "克我": "宫克星", "比和": "星宫比和"}
    star_gong_label = _SG_LABEL.get(star_gong, "")
    layers = [
        f"神【{deity}·{deity_q}】",
        f"星【{star}·{star_wx}】{('·'+star_gong_label) if star_gong_label else ''}",
        f"门【{door}·{door_wx}】{'（门迫）' if men_po else '（宫克门）' if gong_ke_men else ''}",
        f"天盘【{tian}】地盘【{di}】",
    ]
    flag_txt = "；".join(f["desc"] for f in flags)
    layer_judgment = (
        f"{pname}：" + " · ".join(layers) + "。"
        + (sd_rel if sd_rel else "")
        + (("　" + flag_txt) if flag_txt else "")
    )

    # ── 层级吉凶微调 ──
    xiong_flags = sum(1 for f in flags if f["nature"] == "凶")
    ma_bonus = 1 if ma else 0
    layer_score_adj = -2 * xiong_flags + ma_bonus

    return {
        "gong_wx": gong_wx,
        "stem_info": f"天盘{tian}（{tian_wx}）／地盘{di}（{di_wx}）",
        "sd_rel": sd_rel,
        "sd_tag": sd_tag,
        "star_vs_gong": star_gong,
        "door_vs_gong": door_gong,
        "flags": flags,
        "men_po": men_po, "gong_ke_men": gong_ke_men, "ru_mu": ru_mu, "ji_xing": ji_xing,
        "tomb_scope": "《遁甲演义》王璋三奇落宫表；六仪落宫墓不套通用五行表，时干入墓另列",
        "xing_position_match": bool(xing),
        "kong": kong, "ma": ma,
        "layer_judgment": layer_judgment,
        "layer_score_adj": layer_score_adj,
    }


def star_seasonal_context(star, month_branch):
    """同书两段命名相异，分别计算，不默默混合旺/相/休/废。"""
    month_wx = {"寅": "木", "卯": "木", "辰": "土", "巳": "火", "午": "火", "未": "土",
                "申": "金", "酉": "金", "戌": "土", "亥": "水", "子": "水", "丑": "土"}.get(month_branch)
    relation = _wx_relation(STAR_WX.get(star), month_wx)
    if not relation:
        return {"available": False, "variants": [], "reason": "星曜或节气月支不足，不以宫五行冒充月令"}
    variants = [
        {"method_id": "dunjiayanyi-v1-yanbo-star-season",
         "source": "《遁甲演义》卷一·烟波钓叟赋",
         "state": {"比和": "相", "我生": "旺", "生我": "废", "我克": "休", "克我": "囚"}[relation],
         "basis": "与我同行为相，我生之月为旺，父母为废，妻财为休，官鬼为囚"},
        {"method_id": "dunjiayanyi-v3-jiuxing-prose-season",
         "source": "《遁甲演义》卷三·九星所属（散文说明）",
         "state": {"比和": "旺", "我生": "相", "生我": "休", "我克": "死", "克我": "囚"}[relation],
         "basis": "同类月为旺，我生月为相，生我月为休，官鬼月为囚，妻财月为死"},
    ]
    return {"available": True, "star": star, "star_wuxing": STAR_WX[star],
            "month_branch": month_branch, "month_wuxing": month_wx, "variants": variants,
            "source_url": "https://daizhige.org/易藏/术数/遁甲演义.html",
            "source_status": "electronic_transcription_not_scan_collation",
            "variant_difference": variants[0]["state"] != variants[1]["state"],
            "established": None, "selected_method": None,
            "note": "歌诀与散文的旺相命名有别，表格版式尚待影印复核；此处并列，不以其中一项抵消空墓刑迫，也不代断用事。"}


def enrich_palace_layers(layout: Dict[str, Any]) -> Dict[str, Any]:
    """
    为整盘九宫补全多层级断，并汇总特殊宫（空亡/马星/击刑/入墓/门迫）。
    直接在 layout['palaces'] 各宫填入层级字段，并加 layout['layer_summary']。
    """
    # 优先使用本盘已计算时柱；不得用墙上时钟填补缺失的历史起局时间。
    # 甲子旬的两空支由时柱减干序确定，避免第二次历法计算与原盘换日口径不一。
    hour_gan = layout.get("hour_gan", "")
    hour_zhi = layout.get("hour_dizhi", "")
    xunkong = []
    time_basis = "missing"
    if hour_gan in tuple(_GAN_ORDER) and hour_zhi in tuple(_ZHI_ORDER):
        g, z = _GAN_ORDER.index(hour_gan), _ZHI_ORDER.index(hour_zhi)
        if (z - g) % 2 == 0:
            xun_start = (z - g) % 12
            xunkong = [_ZHI_ORDER[(xun_start + 10) % 12], _ZHI_ORDER[(xun_start + 11) % 12]]
            time_basis = "recorded_hour_pillar"
    if not xunkong and not hour_gan:
        dt_str = layout.get("datetime")
        try:
            dt = datetime.fromisoformat(dt_str) if isinstance(dt_str, str) and dt_str else None
        except ValueError:
            dt = None
        if dt is not None:
            xunkong = _hour_xunkong(dt)
            time_basis = "recorded_datetime" if xunkong else "unavailable"
    ma_zhi = SANHE_MA.get(hour_zhi, "")
    month_branch = ""
    try:
        dt_value = datetime.fromisoformat(layout["datetime"])
        from core.calendar.solar_terms import month_dizhi_at
        month_branch = month_dizhi_at(dt_value)
    except (KeyError, TypeError, ValueError):
        pass

    special = {"空亡宫": [], "马星宫": [], "击刑宫": [], "入墓宫": [], "门迫宫": [], "宫克门宫": []}
    for p in layout.get("palaces", []):
        layer = analyze_palace_layers(p, xunkong, ma_zhi)
        layer["star_season"] = star_seasonal_context(p.get("star"), month_branch)
        layer["time_basis"] = time_basis
        if not xunkong:
            layer["kong"] = None
        if not ma_zhi:
            layer["ma"] = None
        p["gong_wx"] = layer["gong_wx"]
        p["stem_info"] = layer["stem_info"]
        p["sd_rel"] = layer["sd_rel"]
        p["sd_tag"] = layer["sd_tag"]
        p["layers"] = layer
        pn = p.get("palace_name", "")
        if layer["kong"]:
            special["空亡宫"].append(pn)
        if layer["ma"]:
            special["马星宫"].append(pn)
        if layer["ji_xing"]:
            special["击刑宫"].append(pn)
        if layer["ru_mu"]:
            special["入墓宫"].append(pn)
        if layer["men_po"]:
            special["门迫宫"].append(pn)
        if layer['gong_ke_men']:
            special['宫克门宫'].append(pn)

    parts = []
    hour_tomb = hour_stem_tomb(hour_gan, hour_zhi)
    layout['hour_stem_tomb'] = hour_tomb
    if hour_tomb['matched']:
        parts.append(hour_tomb['hour_pillar'] + '：' + hour_tomb['status_label'])
    if ma_zhi:
        parts.append(f"本局时支{hour_zhi}，驿马在{ma_zhi}（{'/'.join(special['马星宫']) or '不入九宫'}）")
    if xunkong:
        parts.append(f"旬空{'/'.join(xunkong)}（空亡宫：{'/'.join(special['空亡宫']) or '无'}）")
    else:
        parts.append("未取得有效时柱或起局时间，旬空未核；未用当前时间代替")
    if not ma_zhi:
        parts.append("时支缺失或无效，驿马未核")
    for k in ("门迫宫", "宫克门宫", "入墓宫", "击刑宫"):
        if special[k]:
            parts.append(f"{k}：{'/'.join(special[k])}")
    layout["layer_summary"] = {
        "xunkong": xunkong, "ma_zhi": ma_zhi, "special": special,
        "hour_stem_tomb": hour_tomb,
        "time_basis": time_basis, "time_conditions_complete": bool(xunkong and ma_zhi),
        "desc": "；".join(parts) + "。" if parts else "本局无显著空亡马星门迫击刑入墓之特宫。",
    }
    return layout

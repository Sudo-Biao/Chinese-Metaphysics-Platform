"""
core/fengshui/xuankong.py
=========================
玄空飞星 (Xuan Kong Flying Stars) 专业版

实现《沈氏玄空学》《地理辨正》《玄空秘旨》核心理论：

1. **三元九运**（Three Yuan Nine Cycles）
   每运 20 年：
     - 上元一运（1864-1883）、二运（1884-1903）、三运（1904-1923）
     - 中元四运（1924-1943）、五运（1944-1963）、六运（1964-1983）
     - 下元七运（1984-2003）、八运（2004-2023）、九运（2024-2043）

2. **运盘** — 当运中宫飞星，顺飞至九宫

3. **山盘 + 向盘**（坐山+朝向各自起飞星）
   - 山星管丁口（人）
   - 向星管财帛（财）
   - 按坐山/朝向地支阴阳决定顺飞 / 逆飞（挨星诀）

4. **二十四山** — 360° 分 24 山，每山 15°
   每山有阴阳属性，决定起飞顺逆

5. **令星到位** — 当令山向星到坐 / 到向的格局判定：
   - 旺山旺向（上吉）：山星到坐 + 向星到向
   - 上山下水（大凶）：山星到向 + 向星到坐
   - 双星到向：山向二星皆到向（财旺丁退）
   - 双星到坐：山向二星皆到坐（丁旺财退）

6. **特殊格局**：
   - 七星打劫
   - 合十（运星 + 山星 / 向星 = 10）
   - 连珠三般卦（123、234、345...）
   - 父母三般卦（147、258、369）

7. **二十四山水法**
"""
from __future__ import annotations
from typing import Dict, List, Any, Tuple, Optional


# ─────────────────────────────────────────────────────────────
# 1. 三元九运
# ─────────────────────────────────────────────────────────────

YUAN_YUN_PERIODS: List[Tuple[int, int, int, str]] = [
    # (运数, 起始年, 终止年, 三元)
    (1, 1864, 1883, "上元"),
    (2, 1884, 1903, "上元"),
    (3, 1904, 1923, "上元"),
    (4, 1924, 1943, "中元"),
    (5, 1944, 1963, "中元"),
    (6, 1964, 1983, "中元"),
    (7, 1984, 2003, "下元"),
    (8, 2004, 2023, "下元"),
    (9, 2024, 2043, "下元"),
]


def get_yun(year: int, reference_year: Optional[int] = None) -> Dict[str, Any]:
    """根据年份返回所在运。"""
    if reference_year is None:
        from datetime import datetime, timezone, timedelta
        reference_year = datetime.now(timezone(timedelta(hours=8))).year
    for yun, start, end, sanyuan in YUAN_YUN_PERIODS:
        if start <= year <= end:
            return {
                "yun": yun,
                "yun_name": ["一白", "二黑", "三碧", "四绿", "五黄", "六白", "七赤", "八白", "九紫"][yun-1],
                "start": start, "end": end,
                "sanyuan": sanyuan,
                "is_current": start <= reference_year <= end,
            }
    # 推算未来运
    if year > 2043:
        offset = (year - 1864) // 20
        yun = (offset % 9) + 1
        start = 1864 + offset * 20
        return {"yun": yun, "yun_name": "推算", "start": start, "end": start + 19, "sanyuan": "推算", "is_current": start <= reference_year <= start + 19}
    return {"yun": 0, "yun_name": "", "start": 0, "end": 0, "sanyuan": "", "is_current": False}


# ─────────────────────────────────────────────────────────────
# 2. 二十四山方位（360° 分 24 等份）
# ─────────────────────────────────────────────────────────────
# 顺序：壬子癸 丑艮寅 甲卯乙 辰巽巳 丙午丁 未坤申 庚酉辛 戌乾亥
# 三个一组对应八卦：坎艮震巽离坤兑乾
# 每山 15°，每卦 45°
# 山有阴阳：阴山逆飞，阳山顺飞
#
# 阳山（顺飞）：壬寅甲辰丙申庚戌 — 各卦地支三山中的第1、3山多为阳
# 阴山（逆飞）：子癸丑卯乙巳午丁未酉辛亥
#
# 严格按《沈氏玄空学·挨星诀》：
TWENTY_FOUR_MOUNTAINS: List[Dict[str, Any]] = [
    # (山名, 起始度数, 结束度数, 阴阳, 所属卦, 卦内序号 1/2/3)
    {"name": "壬", "start": 337.5, "end": 352.5, "yin_yang": "阳", "gua": "坎", "idx": 1},
    {"name": "子", "start": 352.5, "end": 7.5,   "yin_yang": "阴", "gua": "坎", "idx": 2},  # cross 0
    {"name": "癸", "start": 7.5,   "end": 22.5,  "yin_yang": "阴", "gua": "坎", "idx": 3},
    {"name": "丑", "start": 22.5,  "end": 37.5,  "yin_yang": "阴", "gua": "艮", "idx": 1},
    {"name": "艮", "start": 37.5,  "end": 52.5,  "yin_yang": "阳", "gua": "艮", "idx": 2},
    {"name": "寅", "start": 52.5,  "end": 67.5,  "yin_yang": "阳", "gua": "艮", "idx": 3},
    {"name": "甲", "start": 67.5,  "end": 82.5,  "yin_yang": "阳", "gua": "震", "idx": 1},
    {"name": "卯", "start": 82.5,  "end": 97.5,  "yin_yang": "阴", "gua": "震", "idx": 2},
    {"name": "乙", "start": 97.5,  "end": 112.5, "yin_yang": "阴", "gua": "震", "idx": 3},
    {"name": "辰", "start": 112.5, "end": 127.5, "yin_yang": "阴", "gua": "巽", "idx": 1},
    {"name": "巽", "start": 127.5, "end": 142.5, "yin_yang": "阳", "gua": "巽", "idx": 2},
    {"name": "巳", "start": 142.5, "end": 157.5, "yin_yang": "阳", "gua": "巽", "idx": 3},
    {"name": "丙", "start": 157.5, "end": 172.5, "yin_yang": "阳", "gua": "离", "idx": 1},
    {"name": "午", "start": 172.5, "end": 187.5, "yin_yang": "阴", "gua": "离", "idx": 2},
    {"name": "丁", "start": 187.5, "end": 202.5, "yin_yang": "阴", "gua": "离", "idx": 3},
    {"name": "未", "start": 202.5, "end": 217.5, "yin_yang": "阴", "gua": "坤", "idx": 1},
    {"name": "坤", "start": 217.5, "end": 232.5, "yin_yang": "阳", "gua": "坤", "idx": 2},
    {"name": "申", "start": 232.5, "end": 247.5, "yin_yang": "阳", "gua": "坤", "idx": 3},
    {"name": "庚", "start": 247.5, "end": 262.5, "yin_yang": "阳", "gua": "兑", "idx": 1},
    {"name": "酉", "start": 262.5, "end": 277.5, "yin_yang": "阴", "gua": "兑", "idx": 2},
    {"name": "辛", "start": 277.5, "end": 292.5, "yin_yang": "阴", "gua": "兑", "idx": 3},
    {"name": "戌", "start": 292.5, "end": 307.5, "yin_yang": "阴", "gua": "乾", "idx": 1},
    {"name": "乾", "start": 307.5, "end": 322.5, "yin_yang": "阳", "gua": "乾", "idx": 2},
    {"name": "亥", "start": 322.5, "end": 337.5, "yin_yang": "阳", "gua": "乾", "idx": 3},
]


def get_mountain_by_degree(degree: float) -> Dict[str, Any]:
    """根据精确度数（0-360）返回所在的山。"""
    deg = degree % 360
    for m in TWENTY_FOUR_MOUNTAINS:
        if m["start"] <= m["end"]:
            if m["start"] <= deg < m["end"]:
                return m
        else:  # 跨 0 度
            if deg >= m["start"] or deg < m["end"]:
                return m
    return TWENTY_FOUR_MOUNTAINS[0]


def get_mountain_by_name(name: str) -> Optional[Dict[str, Any]]:
    for m in TWENTY_FOUR_MOUNTAINS:
        if m["name"] == name:
            return m
    return None


# 坐山 → 朝向（180° 对应）
MOUNTAIN_OPPOSITE = {
    "壬": "丙", "子": "午", "癸": "丁",
    "丑": "未", "艮": "坤", "寅": "申",
    "甲": "庚", "卯": "酉", "乙": "辛",
    "辰": "戌", "巽": "乾", "巳": "亥",
    "丙": "壬", "午": "子", "丁": "癸",
    "未": "丑", "坤": "艮", "申": "寅",
    "庚": "甲", "酉": "卯", "辛": "乙",
    "戌": "辰", "乾": "巽", "亥": "巳",
}


# ─────────────────────────────────────────────────────────────
# 3. 九宫飞星核心算法
# ─────────────────────────────────────────────────────────────
# 洛书九宫位置（中宫为 5）：
#   4  9  2     东南 南  西南
#   3  5  7     东   中  西
#   8  1  6     东北 北  西北
# 阳顺飞：5→6→7→8→9→1→2→3→4（按洛书自然序）
# 阴逆飞：5→4→3→2→1→9→8→7→6
#
# 飞行的九宫位次（按数字 1-9 在洛书中的固定位置）：
LUOSHU_POS: Dict[int, Tuple[int, int]] = {
    # 数字 → (row, col)，row 0=上 1=中 2=下，col 0=左 1=中 2=右
    1: (2, 1),  # 北
    2: (0, 2),  # 西南（南方位中的右边）—— 但洛书 2 在西南
    3: (1, 0),  # 东
    4: (0, 0),  # 东南
    5: (1, 1),  # 中
    6: (2, 2),  # 西北
    7: (1, 2),  # 西
    8: (2, 0),  # 东北
    9: (0, 1),  # 南
}

LUOSHU_DIRECTION: Dict[int, str] = {
    1: "北", 2: "西南", 3: "东", 4: "东南", 5: "中",
    6: "西北", 7: "西", 8: "东北", 9: "南",
}

# 阳顺：中宫→西北→西→东北→南→北→西南→东→东南
YANG_FLY_SEQ = [5, 6, 7, 8, 9, 1, 2, 3, 4]
# 阴逆：相反
YIN_FLY_SEQ = [5, 4, 3, 2, 1, 9, 8, 7, 6]


def fly_stars(center_star: int, direction: str) -> Dict[int, int]:
    """
    从中宫起飞九宫飞星。
    
    Args:
        center_star: 入中宫的星数
        direction:   'yang' 顺飞 / 'yin' 逆飞
    
    Returns:
        {luoshu_position: star_number} (1-9 -> 1-9)
    """
    if center_star not in range(1, 10) or direction not in ("yang", "yin"):
        raise ValueError("飞星须为一至九，顺逆须明确")
    palace_seq = YANG_FLY_SEQ if direction == "yang" else YIN_FLY_SEQ
    palace_to_star: Dict[int, int] = {}
    for i, palace in enumerate(palace_seq):
        # 第 i 步飞入第 palace 宫
        star = ((center_star - 1 + i) % 9) + 1
        palace_to_star[palace] = star
    return palace_to_star


def star_flight_basis(star: int, mountain: str) -> Dict[str, Any]:
    """《沈氏玄空学》卷四九宫挨星掌诀：入中星取同元龙；五随山向。"""
    original = get_mountain_by_name(mountain)
    if not original or star not in range(1, 10):
        raise ValueError("入中星或山向无效")
    guas = {1: "坎", 2: "坤", 3: "震", 4: "巽", 6: "乾", 7: "兑", 8: "艮", 9: "离"}
    selected = original if star == 5 else next(
        m for m in TWENTY_FOUR_MOUNTAINS if m["gua"] == guas[star] and m["idx"] == original["idx"]
    )
    return {"star": star, "reference_mountain": mountain,
            "yuan": {1: "地", 2: "天", 3: "人"}[original["idx"]],
            "mapped_mountain": selected["name"], "yin_yang": selected["yin_yang"],
            "direction": "yang" if selected["yin_yang"] == "阳" else "yin",
            "five_rule": "五黄随实际山向阴阳" if star == 5 else None,
            "source": "《沈氏玄空学》卷四·九宫挨星掌诀（电子转录对读）"}


def substitute_flight_basis(basis: Dict[str, Any]) -> Dict[str, Any]:
    """卷一《论起星》：先取运到星之同元龙，再寻替；阴阳仍随所寻之龙。"""
    from core.fengshui.xuankong_advanced import get_ti_star
    original = basis["star"]
    replacement = 5 if original == 5 else get_ti_star(basis["mapped_mountain"])
    return {**basis, "original_star": original, "star": replacement,
            "substituted": replacement != original,
            "method": "同元寻替，保留同元龙顺逆",
            "substitution_note": "五黄仍五入中，不作用替论" if original == 5 else
                ("本字无替，不能据此宣称兼向得旺" if replacement == original else "有替可寻"),
            "source": "《沈氏玄空学》卷一·论起星（电子全文对读）",
            "source_url": "https://www.diancangwang.cn/xuanxuewushu/f6f37803664b/fdd5aba0a259.html",
            "site_applicability": None,
            "pending": ["兼向多寡与来去水须实测", "排盘法由使用者明选，不将原文分数擅定为统一角度阈值"]}


# ─────────────────────────────────────────────────────────────
# 4. 玄空飞星完整排盘
# ─────────────────────────────────────────────────────────────

def calculate_xuankong_chart(
    year: int,
    sitting_mountain: str = None,
    sitting_degree: float = None,
    analysis_year: int = None,
    chart_method: str = "lower",
) -> Dict[str, Any]:
    """
    计算玄空飞星完整三盘（运/山/向）。
    
    Args:
        year:              建宅或入伙年份（决定运 —— 本盘静态，定终身不变）
        sitting_mountain:  坐山名（壬/子/癸/丑/艮/寅/...）— 二选一
        sitting_degree:    精确坐山度数 0-360 — 二选一（精确度数会自动判定下卦/起星）
        analysis_year:     分析流年（流年紫白叠加用 —— 动态辅参，宅静时动）。
                           缺省取当前年。建宅年定运为「体」，流年为「用」，二者须分。
    
    Returns:
        含 32+ 个字段，参见之前的文档字符串。
        若精确度数则额外含 chart_type 字段说明下卦/起星/兼线过度。
    """
    from datetime import datetime as _dt_now
    if analysis_year is None:
        analysis_year = _dt_now.now().year
    if chart_method not in ("lower", "substitute"):
        raise ValueError("排盘法须为 lower（下卦）或 substitute（替卦）")
    chart_type_info = None
    
    # 如果只提供度数，自动反查坐山名
    if sitting_mountain is None and sitting_degree is not None:
        mtn_info = get_mountain_by_degree(sitting_degree)
        sitting_mountain = mtn_info["name"]
    
    # 如果提供了度数，判定下卦/起星
    if sitting_degree is not None:
        from core.fengshui.xuankong_advanced import calculate_chart_type
        chart_type_info = calculate_chart_type(sitting_degree, sitting_mountain, chart_method)
    
    if sitting_mountain is None:
        raise ValueError("须提供 sitting_mountain 或 sitting_degree 之一")
    
    yun_info = get_yun(year)
    yun = yun_info["yun"]
    
    # === 运盘 ===
    # 运数入中宫顺飞
    yun_chart = fly_stars(yun, "yang")
    
    # === 山盘 ===
    mtn = get_mountain_by_name(sitting_mountain)
    if not mtn:
        raise ValueError(f"未知坐山：{sitting_mountain}")
    
    sitting_gua = mtn["gua"]
    # 坐山对应卦的洛书数 = 山盘入中之星
    GUA_TO_LUOSHU = {"坎": 1, "坤": 2, "震": 3, "巽": 4, "乾": 6, "兑": 7, "艮": 8, "离": 9}
    sitting_luoshu = GUA_TO_LUOSHU[sitting_gua]
    
    # 找坐山所在宫位的运星，作为山盘中宫星
    sitting_palace_yun_star = yun_chart[sitting_luoshu]
    # 山盘入中星 = 坐山所在宫位的运星
    # 飞行方向：阳山顺飞 / 阴山逆飞
    mountain_flight = star_flight_basis(sitting_palace_yun_star, sitting_mountain)
    if chart_method == "substitute":
        mountain_flight = substitute_flight_basis(mountain_flight)
    mtn_direction = mountain_flight["direction"]
    mountain_chart = fly_stars(mountain_flight["star"], mtn_direction)
    
    # === 向盘 ===
    facing_mtn_name = MOUNTAIN_OPPOSITE[sitting_mountain]
    facing_mtn = get_mountain_by_name(facing_mtn_name)
    facing_gua = facing_mtn["gua"]
    facing_luoshu = GUA_TO_LUOSHU[facing_gua]
    facing_palace_yun_star = yun_chart[facing_luoshu]
    facing_flight = star_flight_basis(facing_palace_yun_star, facing_mtn_name)
    if chart_method == "substitute":
        facing_flight = substitute_flight_basis(facing_flight)
    facing_direction = facing_flight["direction"]
    direction_chart = fly_stars(facing_flight["star"], facing_direction)
    
    # === 合参 ===
    combined: Dict[int, Dict[str, int]] = {}
    for pos in range(1, 10):
        combined[pos] = {
            "yun": yun_chart[pos],
            "mountain": mountain_chart[pos],
            "facing": direction_chart[pos],
            "direction": LUOSHU_DIRECTION[pos],
        }
    
    # === 令星到位判定 ===
    # 当令山星到坐位 = 旺山，当令向星到向位 = 旺向
    current_yun = yun  # 当令星数 = 运数
    
    sitting_mtn_star = combined[sitting_luoshu]["mountain"]
    sitting_dir_star = combined[sitting_luoshu]["facing"]
    facing_mtn_star = combined[facing_luoshu]["mountain"]
    facing_dir_star = combined[facing_luoshu]["facing"]
    
    is_wangshan = (sitting_mtn_star == current_yun)  # 山星到坐
    is_wangxiang = (facing_dir_star == current_yun)  # 向星到向
    is_shangshan = (facing_mtn_star == current_yun)  # 山星到向（错位）
    is_xiashui = (sitting_dir_star == current_yun)   # 向星到坐（错位）
    
    if is_wangshan and is_wangxiang:
        verdict = "旺山旺向"
        verdict_level = "auspicious_great"
        verdict_desc = "当运山星到坐、向星到向；这是星位结构，仍须核对坐方实山、向方水路及用替条件。"
    elif is_shangshan and is_xiashui:
        verdict = "上山下水"
        verdict_level = "inauspicious_great"
        verdict_desc = "当运山星到向、向星到坐；原书另论实地形势、合十与连珠水路，不由星位直接推断损丁破财。"
    elif is_wangshan and is_xiashui:
        verdict = "双星到坐"
        verdict_level = "mixed"
        verdict_desc = "山向当运星同到坐方；须分别核对该方山水，不由双星所在推断个人丁财。"
    elif is_shangshan and is_wangxiang:
        verdict = "双星到向"
        verdict_level = "mixed"
        verdict_desc = "山向当运星同到向方；须分别核对该方山水，不由双星所在推断个人丁财。"
    else:
        verdict = "一般格局"
        verdict_level = "neutral"
        verdict_desc = "未命中上述四类令星结构；逐宫保留山向星与元运，不把未命中解释成平均或平安。"
    
    # === 特殊格局检测 ===
    patterns = detect_special_patterns(combined, yun)
    
    # === 高级理论集成 ===
    from core.fengshui.xuankong_advanced import (
        analyze_zheng_ling_layout, detect_fan_fu_yin,
        overlay_annual_on_base, detect_annual_warnings,
        detect_qixing_dajie_precise, analyze_shoushan_chusha,
        detect_taisui_conflict,
    )
    from core.fengshui.double_star_judgments import (
        get_double_star_judgment, get_wuxing_interaction,
    )
    
    # 1. 零正神分析
    zheng_ling = analyze_zheng_ling_layout(yun, sitting_gua, facing_gua)
    
    # 2. 反伏吟检测
    fan_fu_yin = detect_fan_fu_yin(yun, mountain_flight["star"], facing_flight["star"],
                                 mountain_chart, direction_chart)
    
    # 3. 流年紫白叠加（动态辅参：用分析流年，非建宅年——宅静时动）
    overlaid = overlay_annual_on_base(combined, analysis_year)
    annual_warnings = detect_annual_warnings(overlaid, analysis_year)
    
    # 4. 精确七星打劫
    qixing = detect_qixing_dajie_precise(combined, facing_gua, sitting_mountain)
    
    # 5. 收山出煞
    analysis_yun = get_yun(analysis_year)["yun"]
    shoushan_chusha = analyze_shoushan_chusha(combined, sitting_luoshu, facing_luoshu, analysis_yun)
    
    # 6. 太岁刑冲（流年现象：太岁随年迁，用分析流年而非建宅年）
    taisui = detect_taisui_conflict(analysis_year, sitting_mountain)
    
    # 6b. 金龙四诀（蒋大鸿真传）
    from core.fengshui.xuankong_advanced import analyze_jinlong_juejue
    jinlong = analyze_jinlong_juejue(
        combined, sitting_luoshu, facing_luoshu, yun,
        mtn["yin_yang"], facing_mtn["yin_yang"],
        sitting_gua, facing_gua,
    )
    
    # 7. 每宫双星断（81 种组合）
    palace_judgments = {}
    for pos, stars in combined.items():
        m, f = stars["mountain"], stars["facing"]
        judgment = get_double_star_judgment(
            m, f, current_yun=analysis_yun,
            context={"palace": pos, "direction": stars["direction"], "time_layer": "宅盘"},
        )
        wuxing = get_wuxing_interaction(m, f)
        palace_judgments[pos] = {
            **judgment,
            "mountain_star": m,
            "facing_star": f,
            "direction": stars["direction"],
            "wuxing_interaction": wuxing,
        }
    
    # === 综合 verdict —— 多维度合参（最高专业等级核心）===
    overall = _calculate_overall_verdict(
        wangshan=is_wangshan, wangxiang=is_wangxiang,
        shangshan=is_shangshan, xiashui=is_xiashui,
        zheng_ling=zheng_ling, fan_fu_yin=fan_fu_yin,
        qixing=qixing, taisui=taisui,
        special_patterns=patterns,
    )
    
    return {
        "year": year,                            # 建宅/入伙年（定运·本盘静态）
        "analysis_year": analysis_year,          # 分析流年（流年紫白/太岁叠加·动态辅参）
        "yun": yun_info,
        "sitting_mountain": sitting_mountain,
        "sitting_degree": sitting_degree,
        "chart_method": chart_method,
        "chart_type": chart_type_info,   # 下卦/起星/兼线过度（仅当提供度数时）
        "sitting_gua": sitting_gua,
        "sitting_yin_yang": mtn["yin_yang"],
        "facing_mountain": facing_mtn_name,
        "facing_gua": facing_gua,
        "facing_yin_yang": facing_mtn["yin_yang"],
        "yun_chart": yun_chart,
        "flight_basis": {"mountain": mountain_flight, "facing": facing_flight},
        "mountain_chart": mountain_chart,
        "direction_chart": direction_chart,
        "combined": combined,
        "overlaid_with_annual": overlaid,
        "current_yun_star": current_yun,
        "wangshan": is_wangshan,
        "wangxiang": is_wangxiang,
        "shangshan": is_shangshan,
        "xiashui": is_xiashui,
        "verdict": verdict,
        "verdict_level": verdict_level,
        "verdict_desc": verdict_desc,
        "special_patterns": patterns,
        "remedies": _get_remedies(combined, analysis_yun),
        # ─── 高级专业内容 ───
        "zheng_ling_shen": zheng_ling,            # 零正神
        "fan_fu_yin": fan_fu_yin,                  # 反伏吟
        "annual_warnings": annual_warnings,        # 流年警示
        "qixing_dajie_precise": qixing,            # 精确七星打劫
        "shoushan_chusha": shoushan_chusha,        # 收山出煞
        "taisui": taisui,                          # 太岁刑冲
        "jinlong_juejue": jinlong,                  # 金龙四诀（《青囊奥语》）
        "palace_judgments": palace_judgments,      # 9 宫 81 组合断语
        "overall": overall,                        # 综合多维评级（合参 5 维）
    }


def _calculate_overall_verdict(wangshan, wangxiang, shangshan, xiashui,
                                  zheng_ling, fan_fu_yin, qixing, taisui,
                                  special_patterns):
    """
    综合 5 维评级（玄空最高专业水平的核心判断）：
      维度 1：令星到位（旺山旺向 +2 / 上山下水 -2 / 双星到一边 0）
      维度 2：零正神（perfect +2 / good +1 / bad -1 / very_bad -2）
      维度 3：反伏吟（-2 / -3）
      维度 4：精确七星打劫（真打劫 +3 / 假打劫 +1）
      维度 5：太岁冲坐（-2 / -1）
      额外：父母三般卦/合十 +1，五黄到山到向 -1
    
    总分范围约 -8 ~ +8，归一化为五级：
      ≥ 5：上吉局（极品）
      3-4：吉局
      0-2：平局
      -2 ~ -1：凶局
      ≤ -3：大凶局
    """
    factors = [
        {"dim": "令星排布", "score": None, "note": f"山星到坐：{wangshan}；向星到向：{wangxiang}；山星到向：{shangshan}；向星到坐：{xiashui}"},
        {"dim": "零正神", "score": None, "note": "按元运与实际砂水核对", "condition": zheng_ling},
        {"dim": "反伏吟", "score": None, "note": "结构须逐宫核，不作为加减分", "condition": fan_fu_yin},
        {"dim": "特殊格局", "score": None, "note": "特殊结构与救应是否成立分别判断", "condition": special_patterns},
        {"dim": "岁运叠加", "score": None, "note": "流年层不替代宅盘和现场形势", "condition": taisui},
    ]
    return {"score": None, "grade": "宅盘条件合参", "grade_level": "neutral",
            "diagnostic_only": True,
            "desc": "山向、零正与岁运分层核对；缺少现场砂水时不认定宅运，更不由分数建议搬迁或改造。",
            "factors": factors}


# ─────────────────────────────────────────────────────────────
# 5. 特殊格局检测
# ─────────────────────────────────────────────────────────────

def detect_special_patterns(combined: Dict, current_yun: int) -> List[Dict[str, Any]]:
    """逐宫记录数理关系；全盘结构须九宫皆成，不以六宫阈值冒充格局。"""
    patterns = []
    rows = {int(p):stars for p,stars in combined.items()}
    for key,label in (("mountain","山盘"),("facing","向盘")):
        matched = [p for p,s in rows.items() if s["yun"] + s[key] == 10]
        if matched:
            full = len(matched) == 9 and set(rows) == set(range(1,10))
            patterns.append({"name":("全盘合十" if full else "局部合十数理")+"（"+label+"）",
                "level":"neutral","palaces":matched,"full_pattern":full,
                "desc":f"{len(matched)}/9宫运星与{label}星数合十；逐方山水与应期另核，不由星数推断丁财。",
                "source":"沈氏玄空学·论四十八局与合十相关章；当前仅核星数条件"})
    triads = ({1,4,7},{2,5,8},{3,6,9})
    consecutive = [{(start + j - 1) % 9 + 1 for j in range(3)} for start in range(1,10)]
    for name,sets in (("父母三般数理",triads),("连珠三般数理",consecutive)):
        matched = [p for p,s in rows.items() if {s["yun"],s["mountain"],s["facing"]} in sets]
        if matched:
            full = len(matched) == 9 and set(rows) == set(range(1,10))
            patterns.append({"name":("全盘" if full else "局部")+name,"level":"neutral",
                "palaces":matched,"full_pattern":full,
                "desc":f"逐宫核运、山、向三盘，{len(matched)}/9宫符合此数序；局部命中不视为全盘成格。",
                "source":"数序计算层；不能替代经文中的形势、城门、收水条件"})
    # 七星打劫只在专用函数按离乾震/坎巽兑核验，删除横贯中宫的重复错误判法。
    five_positions = {key:[p for p,s in rows.items() if s[key]==5] for key in ("mountain","facing")}
    patterns.append({"name":"五黄山向位置","level":"neutral","positions":five_positions,
        "desc":"逐盘记录五黄所在；五运五黄当令，其他时运须另核，不按星名一概判灾害。",
        "source":"九宫星位计算；旺衰和现场条件另层"})
    return patterns


def _get_remedies(combined: Dict, current_yun: int, observations=None) -> List[Dict[str, Any]]:
    """兼容旧字段名，内容为有计算依据的逐方核对，非售卖物件或医学建议。"""
    from core.fengshui.xuankong_luantou import analyze_palace_luantou
    sites = {r["direction"]:r for r in (observations or [])}
    rows = []
    for pos,stars in combined.items():
        direction = LUOSHU_DIRECTION[int(pos)]
        if direction == "中":
            continue
        analysis = analyze_palace_luantou({**stars,"direction":direction},current_yun,sites.get(direction))
        rows.append({"direction":direction,"issue":f"{direction}方山向、时位与现场核对",
            "remedy":" ".join(analysis["advice"]),"color_suggestion":"",
            "is_auspicious":None,"site_conditions":analysis["site_conditions"],
            "missing_inputs":analysis["missing_inputs"],"kind":"现场核对建议"})
    return rows


# ─────────────────────────────────────────────────────────────
# 6. 城门诀（特殊水法）
# ─────────────────────────────────────────────────────────────

def get_chengmen_jue(sitting_mountain: str, yun: int | None = None) -> Dict[str, Any]:
    """向旁二卦同元取候选；逐运飞吊，不把候选方当作已核现场水口。"""
    mtn = get_mountain_by_name(sitting_mountain)
    if not mtn:
        raise ValueError("未知坐山")
    facing = MOUNTAIN_OPPOSITE[sitting_mountain]
    idx = next(i for i, m in enumerate(TWENTY_FOUR_MOUNTAINS) if m["name"] == facing)
    candidates = [TWENTY_FOUR_MOUNTAINS[(idx - 3) % 24], TWENTY_FOUR_MOUNTAINS[(idx + 3) % 24]]
    gua_num = {"坎": 1, "坤": 2, "震": 3, "巽": 4, "乾": 6, "兑": 7, "艮": 8, "离": 9}
    rows = []
    if yun is not None and yun not in range(1, 10):
        raise ValueError("城门飞吊须指定一至九运")
    for candidate in candidates:
        row = {"mountain": candidate["name"], "gua": candidate["gua"],
               "palace": gua_num[candidate["gua"]], "established": False,
               "site_confirmed": False}
        if yun is not None:
            center = fly_stars(yun, "yang")[row["palace"]]
            # 城门的五黄随运：原书九运子方五黄「五本午阴」。
            mapped_star = yun if center == 5 and yun != 5 else center
            basis = star_flight_basis(mapped_star, candidate["name"])
            chart = fly_stars(center, basis["direction"])
            row.update({"center_star": center, "flight_basis": basis, "chart": chart,
                        "arrival_star": chart[row["palace"]],
                        "period_condition": chart[row["palace"]] == yun})
            row["status"] = "飞吊令星到候选宫·待核水口" if row["period_condition"] else "本运飞吊未得令星"
        else:
            row.update({"period_condition": None, "status": "仅有方位·待提供元运"})
        row["pending"] = ["实测缺口或三叉水与候选方重合", "砂水形态、山向盘和生克合参", "与实际门口分别核实，不能直接据此改门"]
        rows.append(row)
    return {"sitting": sitting_mountain, "facing": facing, "yun": yun,
            "left_chengmen": candidates[0]["name"], "right_chengmen": candidates[1]["name"],
            "candidates": rows, "diagnostic_only": True,
            "source": {"work": "沈氏玄空学", "chapter": "卷一·论城门", "pdf_pages": [57, 58, 59, 60, 61],
                       "printed_pages": "115—122", "verification": "影印章页对读，非全书校勘",
                       "url": "https://vr-d.com/pdf-file/%E9%A3%8E%E6%B0%B4%2F%E6%B2%89%E6%B0%8F%E7%8E%84%E7%A9%BA_%E4%B8%8A.pdf"},
            "desc": f"坐{sitting_mountain}向{facing}，向旁二卦同元候选为{candidates[0]['name']}、{candidates[1]['name']}。"
                    "逐运飞吊结果列于下方；尚未核实现场水口，不等于城门可用，也不直接建议开门、放水。"}

"""
core/fengshui/xuankong_advanced.py
===================================
玄空飞星高级理论模块

包含：
1. **零神 / 正神**（每运的正神方位 + 零神方位）— 玄空挨星的核心原则
2. **反吟 / 伏吟**（运盘与山盘/向盘同数 = 反伏吟，凶煞）
3. **流年紫白与本盘叠加**（实战流年应期）
4. **正确的七星打劫**（区分真打劫离宫 vs 假打劫坎宫）
5. **收山出煞**（坐山见山、向方见水的形理判定）
6. **替卦 / 起星**（兼向 ≥ 3° 用替卦法）
7. **太岁刑冲坐山**（年支与坐山的关系）
"""
from __future__ import annotations
from typing import Dict, List, Any, Tuple, Optional


# ─────────────────────────────────────────────────────────────
# 1. 零神 / 正神
# ─────────────────────────────────────────────────────────────
# 玄空挨星法核心原则之一：
#   - **正神**：当令之运的洛书数所在方位，宜实（见山、建筑、靠山）
#   - **零神**：与正神相对（运数 + 零神数 = 10）的方位，宜虚（见水、空地、开门）
#   - **照神**：正神之左右辅佐（一卦三山中其他两山）
#
# 「正神百步始成龙，水短便遭凶」——《青囊奥语》
# 「正神正位装，拨水入零堂」——《天玉经》
#
# 即：正神方宜见山实方旺丁，零神方宜见水开门旺财。
# 反之（正神见水、零神见山）则为「上山下水」之凶象。

ZHENG_LING_SHEN: Dict[int, Dict[str, Any]] = {
    1: {  # 一运
        "zhengshen_num": 1, "zhengshen_dir": "北", "zhengshen_gua": "坎",
        "lingshen_num": 9, "lingshen_dir": "南", "lingshen_gua": "离",
        "desc": "一运坐北朝南或坐南朝北最为合理，北方实（山）南方虚（水）则丁财两旺。",
    },
    2: {
        "zhengshen_num": 2, "zhengshen_dir": "西南", "zhengshen_gua": "坤",
        "lingshen_num": 8, "lingshen_dir": "东北", "lingshen_gua": "艮",
        "desc": "二运西南宜见山，东北宜见水。",
    },
    3: {
        "zhengshen_num": 3, "zhengshen_dir": "东", "zhengshen_gua": "震",
        "lingshen_num": 7, "lingshen_dir": "西", "lingshen_gua": "兑",
        "desc": "三运东方宜见山，西方宜见水。",
    },
    4: {
        "zhengshen_num": 4, "zhengshen_dir": "东南", "zhengshen_gua": "巽",
        "lingshen_num": 6, "lingshen_dir": "西北", "lingshen_gua": "乾",
        "desc": "四运东南宜见山，西北宜见水。",
    },
    5: {  # 五黄无方位，前十年寄艮（8），后十年寄坤（2）
        "zhengshen_num": 5, "zhengshen_dir": "中（前十年寄艮，后十年寄坤）",
        "zhengshen_gua": "中宫",
        "lingshen_num": 5, "lingshen_dir": "中",
        "lingshen_gua": "中宫",
        "desc": "五运中宫无定位，前十年视同二运（坐西南），后十年视同八运（坐东北）。",
    },
    6: {
        "zhengshen_num": 6, "zhengshen_dir": "西北", "zhengshen_gua": "乾",
        "lingshen_num": 4, "lingshen_dir": "东南", "lingshen_gua": "巽",
        "desc": "六运西北宜见山，东南宜见水。",
    },
    7: {
        "zhengshen_num": 7, "zhengshen_dir": "西", "zhengshen_gua": "兑",
        "lingshen_num": 3, "lingshen_dir": "东", "lingshen_gua": "震",
        "desc": "七运西方宜见山，东方宜见水。",
    },
    8: {
        "zhengshen_num": 8, "zhengshen_dir": "东北", "zhengshen_gua": "艮",
        "lingshen_num": 2, "lingshen_dir": "西南", "lingshen_gua": "坤",
        "desc": "八运东北宜见山，西南宜见水（拨水入零堂）。",
    },
    9: {  # 当前九运 2024-2043
        "zhengshen_num": 9, "zhengshen_dir": "南", "zhengshen_gua": "离",
        "lingshen_num": 1, "lingshen_dir": "北", "lingshen_gua": "坎",
        "desc": "九运（2024-2043）南方为正神宜见山，北方为零神宜见水（拨水入零堂主大旺财）。",
    },
}


def get_zheng_ling_shen(yun: int) -> Dict[str, Any]:
    """返回某运的正神零神方位。"""
    return ZHENG_LING_SHEN.get(yun, {})


def analyze_zheng_ling_layout(yun: int, sitting_gua: str, facing_gua: str,
                                has_water_at_facing: bool = None,
                                has_mountain_at_sitting: bool = None) -> Dict[str, Any]:
    """将零正方位关系与实地砂水条件分列；未知现场不能当作正神见水。"""
    info = get_zheng_ling_shen(yun)
    if not info:
        return {}
    zs, ls = info["zhengshen_gua"], info["lingshen_gua"]
    rows = [
        {"id": "sitting_zheng", "name": "坐方与正神位", "observed": sitting_gua == zs},
        {"id": "facing_ling", "name": "向方与零神位", "observed": facing_gua == ls},
        {"id": "solid_sitting", "name": "坐方实山", "observed": has_mountain_at_sitting},
        {"id": "water_facing", "name": "向方实水", "observed": has_water_at_facing},
    ]
    known_site = has_water_at_facing is not None and has_mountain_at_sitting is not None
    return {"yun": yun, "zhengshen": info, "verdict": "conditional",
            "is_sitting_zhengshen": sitting_gua == zs, "is_facing_lingshen": facing_gua == ls,
            "site_verified": known_site, "conditions": rows, "established": None,
            "desc": f"坐{sitting_gua}、向{facing_gua}；本运正神{zs}、零神{ls}。方位与山水虚实分别记录，不互相代替。",
            "advice": ["核实现场山、水、道路、来去与动静；没有现场资料，不发出改门、迁居或摆物化解指令。"],
            "source": "《沈氏玄空学》卷一·论向水：先形势，再山向令星、零正、城门与水路。" }


# ─────────────────────────────────────────────────────────────
# 2. 反吟 / 伏吟
# ─────────────────────────────────────────────────────────────
# 玄空大忌之一！
#   - **伏吟**：山盘或向盘的入中星 = 运盘的入中星（即两盘的中宫数相同）
#     主静止不动、家运停滞、丁财两不旺
#   - **反吟**：山盘或向盘的入中星 + 运盘的入中星 = 10（对宫数）
#     主反复无常、家运起伏激烈、易有凶事
# 反伏吟既无生气又无变化，主家败、停滞、丧丁等。

def detect_fan_fu_yin(yun: int, mountain_chart_center: int, facing_chart_center: int,
                      mountain_chart: Optional[Dict[int, int]] = None,
                      facing_chart: Optional[Dict[int, int]] = None) -> Dict[str, Any]:
    """对元旦地盘逐宫核同位/对位，不以入中数等于运数代替反伏吟。"""
    patterns = []
    for label, plate in (("山盘", mountain_chart), ("向盘", facing_chart)):
        if not plate:
            continue
        same, opposite = [], []
        for pos in range(1, 10):
            if pos == 5:
                continue
            value = plate.get(pos, plate.get(str(pos)))
            if value == pos:
                same.append({"palace": pos, "star": value})
            elif value == 10 - pos:
                opposite.append({"palace": pos, "star": value})
        for name, rows in (("伏吟", same), ("反吟", opposite)):
            if rows:
                patterns.append({"type": label + name, "level": "conditional",
                                 "scope": "全局" if len(rows) == 8 else "局部同/对位",
                                 "positions": rows, "established": None,
                                 "desc": label + name + "候选：" + "、".join(f'{r["palace"]}宫{r["star"]}星' for r in rows)
                                         + "；还须核旺星、山水得用与运限，不从名称定灾。",
                                 "source": "《沈氏玄空学》卷二·论反吟伏吟（元旦盘同位及反对关系）"})
    return {"has_fan_fu_yin": bool(patterns), "patterns": patterns, "remedy": None,
            "calculation_available": mountain_chart is not None and facing_chart is not None,
            "method": "完整山向飞星与元旦盘逐宫比较",
            "limitation": "局部星位命中不等于全局成立；不据本项推荐铜钱、水晶等物件"}


# ─────────────────────────────────────────────────────────────
# 3. 流年紫白与本盘叠加
# ─────────────────────────────────────────────────────────────

def get_annual_zibai_center(year: int) -> int:
    """
    流年紫白入中宫星数。
    
    独立时间层（《御定星历考原》卷二·三元年九星、年九星入中宫表）：
      1984 甲子 = 七赤入中
      每年中宫数 - 1，1↔9 循环
    """
    offset = year - 1984
    center = ((7 - offset - 1) % 9) + 1
    return center


def calculate_annual_flying(year: int) -> Dict[int, int]:
    """计算流年紫白九宫飞星（始终阳顺飞）。"""
    center = get_annual_zibai_center(year)
    palace_to_star = {}
    YANG_SEQ = [5, 6, 7, 8, 9, 1, 2, 3, 4]  # 顺飞序
    for i, palace in enumerate(YANG_SEQ):
        star = ((center - 1 + i) % 9) + 1
        palace_to_star[palace] = star
    return palace_to_star


# ─────────────────────────────────────────────────────────────
# 3b. 流月紫白
# ─────────────────────────────────────────────────────────────
# 《御定星历考原》卷二·三元月九星入中宫表（项目摘要，不冒充原书口诀）：
#   子午卯酉年正月起八白
#   寅申巳亥年正月起二黑
#   辰戌丑未年正月起五黄
# 然后每月减一（逆推），1↔9 循环。

def get_monthly_zibai_center(year: int, month: int) -> int:
    """
    流月紫白入中宫星数。
    
    Args:
        year: 已按立春边界确定的节气年（用于确定年地支）
        month: 节月序号，寅月1至丑月12；不是公历月份或朔望月。

    接受公历月份的页面必须先经 monthly_calendar 分段，不能直接传入。
    """
    if type(year) is not int or type(month) is not int or not 1 <= month <= 12:
        raise ValueError('须提供整数节气年及1至12节月序号')
    # 年地支
    zhi_list = ["子","丑","寅","卯","辰","巳","午","未","申","酉","戌","亥"]
    offset = (year - 1984) % 12
    year_zhi = zhi_list[offset]
    
    # 正月起例
    if year_zhi in ("子", "午", "卯", "酉"):
        first_month_center = 8
    elif year_zhi in ("寅", "申", "巳", "亥"):
        first_month_center = 2
    else:  # 辰戌丑未
        first_month_center = 5
    
    # 每月减 1（逆推）
    center = ((first_month_center - (month - 1) - 1) % 9) + 1
    if center == 0:
        center = 9
    return center


def calculate_monthly_flying(year: int, month: int) -> Dict[int, int]:
    """计算流月紫白九宫飞星（始终阳顺飞）。"""
    center = get_monthly_zibai_center(year, month)
    palace_to_star = {}
    YANG_SEQ = [5, 6, 7, 8, 9, 1, 2, 3, 4]
    for i, palace in enumerate(YANG_SEQ):
        star = ((center - 1 + i) % 9) + 1
        palace_to_star[palace] = star
    return palace_to_star


def overlay_monthly_on_annual(year: int, month: int) -> Dict[int, Dict[str, int]]:
    """
    流月与流年叠加，得出某月的双重时间影响。
    
    Returns: {pos: {annual, monthly}}
    """
    annual = calculate_annual_flying(year)
    monthly = calculate_monthly_flying(year, month)
    DIR = {1:"北",2:"西南",3:"东",4:"东南",5:"中",6:"西北",7:"西",8:"东北",9:"南"}
    return {
        pos: {
            "annual": annual[pos],
            "monthly": monthly[pos],
            "direction": DIR[pos],
        }
        for pos in range(1, 10)
    }


_ZIBAI_SOURCE = {
    "work": "沈氏玄空学", "chapter": "卷六·紫白诀下篇（含姚注及沈氏辨说）",
    "url": "https://www.diancangwang.cn/xuanxuewushu/f6f37803664b/62d8e2d8a1ce.html",
    "verification": "电子全篇对读；不同注法分别保留，未称原刻校勘完成",
}
_ZIBAI_PAIRS = {
    frozenset((1, 4)): ("四一同宫", "四一同宫，准发科名之显"),
    frozenset((7, 9)): ("九七合辙", "九七合辙，常招回禄之灾"),
    frozenset((2, 5)): ("二五交加", "二五交加，罹死亡并生疾病"),
    frozenset((3, 7)): ("三七叠至", "三七叠至，被劫盗更见官灾"),
}

def _zibai_pair_conditions(a, b, layers):
    item = _ZIBAI_PAIRS.get(frozenset((a, b)))
    if not item or a == b:
        return []
    return [{"name": item[0], "layer_pair": layers, "stars": [a, b],
             "structural_match": True, "established": None,
             "source": {**_ZIBAI_SOURCE, "quote": item[1]},
             "explanation": "仅核两星在本方同到；须分别核注法、起造元运、山向盘及实际六事。原文的历史判断不作为个人健康、财富或事件事实。"}]

def _star_note(direction, title, stars, conditions, **time):
    facts = "、".join(f"{key}{value}" for key, value in stars.items())
    return {"direction": direction, "level": "neutral", **time, "title": title,
            "desc": f"{direction}方记录{facts}；" + ("、".join(c["name"] for c in conditions) + "为组合位置命中。" if conditions else "单星落点不是完整宅运判断。"),
            "stars": stars, "conditions": conditions, "established": None, "source": _ZIBAI_SOURCE,
            "unresolved_conditions": ["起造元运与本盘山向", "实际内外六事和动静", "不同注法与本项适用范围"],
            "remedy": "不由星位直接开列物件或拆改方案；现场安全、健康问题分别采用工程与医学依据。",
            "modern_safety_note": "传统关联不构成疾病诊断、收益保证或安全评估。"}


def detect_monthly_warnings(year: int, month: int) -> List[Dict[str, Any]]:
    """保留实际年月星叠临与跨星组合，不由二黑/五黄名称直接定疾病。"""
    rows = []
    for pos, stars in overlay_monthly_on_annual(year, month).items():
        a, m, direction = stars["annual"], stars["monthly"], stars["direction"]
        conditions = _zibai_pair_conditions(a, m, ["annual", "monthly"])
        if m in (2, 5) or conditions:
            label = "双五黄叠临" if a == m == 5 else "双二黑叠临" if a == m == 2 else f"年{a}月{m}叠临"
            rows.append(_star_note(direction, f"{year}-{month}月 {label}到{direction}",
                                   {"annual": a, "monthly": m}, conditions, year=year, month=month))
    return rows


def overlay_annual_on_base(base_combined: Dict[int, Dict[str, int]], year: int) -> Dict[int, Dict[str, int]]:
    """
    将流年紫白叠加到本盘飞星上。
    
    Args:
        base_combined: 本盘 {luoshu_pos: {yun, mountain, facing}}
        year: 流年
    
    Returns:
        {luoshu_pos: {yun, mountain, facing, annual, ...}}
    """
    annual_chart = calculate_annual_flying(year)
    overlaid = {}
    for pos, stars in base_combined.items():
        overlaid[pos] = {
            **stars,
            "annual": annual_chart[pos],
        }
    return overlaid


def detect_annual_warnings(overlaid: Dict[int, Dict[str, int]], year: int) -> List[Dict[str, Any]]:
    """按年星分别对山星、向星核对；不把所有八白固定成财星或用铜物化病。"""
    directions = {1: "北", 2: "西南", 3: "东", 4: "东南", 5: "中", 6: "西北", 7: "西", 8: "东北", 9: "南"}
    rows = []
    for pos, stars in overlaid.items():
        a = stars["annual"]
        conditions = []
        for layer in ("mountain", "facing"):
            conditions.extend(_zibai_pair_conditions(a, stars[layer], ["annual", layer]))
        if a in (2, 3, 5, 8, 9) or conditions:
            rows.append(_star_note(directions[int(pos)], f"{year}年{a}星与原盘对读",
                                   {k: stars[k] for k in ("mountain", "facing", "annual")}, conditions, year=year))
    return rows


# ─────────────────────────────────────────────────────────────
# 4. 七星打劫：沈氏卷一·北斗七星打劫（江志伊案、曹鸣岐问答）
# 离乾震 / 坎巽兑，分别核山盘和向盘，绝非“南中北”直线。
_QIXING_SOURCE = {
    "work": "沈氏玄空学", "chapter": "卷一·北斗七星打劫",
    "locator": "江志伊案；曹鸣岐问答第十一至十三问",
    "url": "https://www.diancangwang.cn/xuanxuewushu/f6f37803664b/fdd5aba0a259.html",
    "verification": "章文对读；尚非全书原刻逐字校勘",
    "original": "凡旺星到向者，乾上飞星，与离宫相合，为真打劫。若旺星到向，巽上飞星，与坎宫相合，为假打劫。",
    "explanation": "按沈氏此支方法，先看宅运旺星到向，再分别核离乾震或坎巽兑的三般组合；还须看反伏吟及乾、巽实际形势。",
}

def detect_qixing_dajie_precise(combined: Dict[int, Dict[str, int]], facing_gua: str,
                                sitting_mountain=None, observations=None) -> Dict[str, Any]:
    """逐条件算盘内候选，不以候选代替形势成立或发福预测。"""
    plate = {int(p): row for p,row in combined.items()}
    gua_pos = {"坎":1,"坤":2,"震":3,"巽":4,"乾":6,"兑":7,"艮":8,"离":9}
    if set(plate) != set(range(1,10)) or facing_gua not in gua_pos:
        raise ValueError("七星打劫须完整九宫与有效向卦")
    yun = plate[5]["yun"]
    if yun not in range(1,10):
        raise ValueError("宅运必须为一至九")
    pos = gua_pos[facing_gua]
    wang_to_facing = plate[pos]["facing"] == yun
    triples = ({1,4,7},{2,5,8},{3,6,9})
    sites = {r["direction"]:r for r in (observations or [])}
    candidates = []
    # 原文一、九运丙壬、壬丙另受反伏吟限制，不能看到三般就收入。
    explicit_exception = yun in (1,9) and sitting_mountain in ("丙","壬")
    for name, positions, gate, traditional in (
            ("离宫打劫", (9,6,3), "西北", "沈氏称真打劫"),
            ("坎宫打劫", (1,4,7), "东南", "沈氏称假打劫")):
        layers = {key:[plate[p][key] for p in positions] for key in ("mountain","facing")}
        matches = {key:set(values) in triples for key,values in layers.items()}
        same_family = set(layers["mountain"]) == set(layers["facing"])
        numerical = wang_to_facing and all(matches.values()) and same_family and yun != 5
        candidate = numerical and not explicit_exception
        candidates.append({
            "name":name, "tradition_label":traditional, "positions":list(positions),
            "layers":layers,"layer_matches":matches,"same_family":same_family,"wang_to_facing":wang_to_facing,
            "five_period_excluded":yun == 5,"explicit_fanfu_exception":explicit_exception,
            "numerical_match":numerical,"candidate":candidate,
            "site_direction":gate,"site_observation":sites.get(gate,{}),
            "established":None if candidate else False,
            "missing_conditions":(["乾、巽形势优劣与向首实际来水","反伏吟及山水救应的现场合参"]
                                  if candidate else []),
        })
    found = [row for row in candidates if row["candidate"]]
    excluded = any(row["numerical_match"] and row["explicit_fanfu_exception"] for row in candidates)
    desc = ("盘内符合" + "、".join(row["name"] for row in found)
            + "的星数与旺星到向条件；已列实际星位，现场形势及救应另核，不由此预测丁财。"
            if found else "虽见三般组合，但命中原文一、九运丙壬反伏吟例外，不作打劫成立。"
            if excluded else "本盘未同时满足所选沈氏支法的三宫、分盘三般与旺星到向条件。")
    return {"type":"、".join(row["name"]+"（盘内候选）" for row in found) or "无",
            "is_real":None if found else False,"level":"neutral","desc":desc,
            "source":_QIXING_SOURCE,"candidates":candidates,"site_verified":False,
            "method":"沈氏卷一·离乾震与坎巽兑；不混入其他流派打劫法"}

# ─────────────────────────────────────────────────────────────
# 5. 收山出煞：先分星位与实地，再交由逐宫形理合参
# ─────────────────────────────────────────────────────────────
def analyze_shoushan_chusha(combined: Dict, sitting_luoshu: int, facing_luoshu: int,
                            current_yun: int, observations=None) -> Dict[str, Any]:
    from core.fengshui.xuankong_luantou import analyze_palace_luantou
    directions = {1:"北",2:"西南",3:"东",4:"东南",5:"中",6:"西北",7:"西",8:"东北",9:"南"}
    sites = {r["direction"]:r for r in (observations or [])}
    plate = {int(p):row for p,row in combined.items()}
    items = []
    for role,pos in (("坐方",sitting_luoshu),("向方",facing_luoshu)):
        direction = directions[pos]
        row = analyze_palace_luantou({**plate[pos],"direction":direction},
                                     current_yun,sites.get(direction))
        items.append({"type":role+"形理合参","level":"neutral",
            "direction":direction,"stars":plate[pos],"site_conditions":row["site_conditions"],
            "site_observation":row["site_observation"],"missing_inputs":row["missing_inputs"],
            "desc":row["summary"],"advice":"分别核实实山、实水及水口开口，不能以家具或鱼缸代替山水判断。"})
    return {"items":items,"analysis_period":current_yun,"site_verified":False,
            "summary":"坐向逐方星位与现场条件对读",
            "scope":"此处计算坐向两方，不冒充已完成全部收山出煞形势裁断。"}

# ─────────────────────────────────────────────────────────────
# 6. 替卦（兼向起星法）
# ─────────────────────────────────────────────────────────────
# 当坐向偏离正中线 ≥ 3° 但 < 6° 时，用替卦法（起星）排盘。
# 即山星 / 向星的入中星不取运星，改取「替星」。

# 替星表（兼向用，《沈氏玄空学》卷一·论起星）
# 替星口诀（沈氏正传）：
#   子癸并甲申，贪狼一路行。     → 子癸甲申 替贪狼 1
#   壬卯乙未坤，五位为巨门。     → 壬卯乙未坤 替巨门 2
#   乾亥辰巽巳，连戌武曲名。     → 乾亥辰巽巳戌 替武曲 6
#   酉辛丑艮丙，天上是破军。     → 酉辛丑艮丙 替破军 7
#   寅午庚丁上，右弼四星临。     → 寅午庚丁 替右弼 9
#   （未出现于上述口诀者，本宫不替）
TI_STAR_TABLE: Dict[str, int] = {
    # 贪狼 1：子、癸、甲、申
    "子": 1, "癸": 1, "甲": 1, "申": 1,
    # 巨门 2：壬、卯、乙、未、坤
    "壬": 2, "卯": 2, "乙": 2, "未": 2, "坤": 2,
    # 武曲 6：乾、亥、辰、巽、巳、戌
    "乾": 6, "亥": 6, "辰": 6, "巽": 6, "巳": 6, "戌": 6,
    # 破军 7：酉、辛、丑、艮、丙
    "酉": 7, "辛": 7, "丑": 7, "艮": 7, "丙": 7,
    # 右弼 9：寅、午、庚、丁
    "寅": 9, "午": 9, "庚": 9, "丁": 9,
}


def get_ti_star(mountain_name: str) -> int:
    """获取某山的替星（兼向用）。"""
    if mountain_name not in TI_STAR_TABLE:
        raise ValueError("未知替星山名")
    return TI_STAR_TABLE[mountain_name]


def calculate_chart_type(degree: float, mountain_name: str, chart_method: str = "lower") -> Dict[str, Any]:
    """记录实测偏角与明选方法；不把原书“一二分/三四分”伪换算为3°/6°。"""
    from math import isfinite
    from core.fengshui.xuankong import get_mountain_by_name, get_mountain_by_degree
    if not isfinite(degree) or not 0 <= degree <= 360:
        raise ValueError("坐山度数须在0至360之间")
    mtn = get_mountain_by_name(mountain_name)
    if not mtn or get_mountain_by_degree(degree)["name"] != mountain_name:
        raise ValueError("坐山名与实测度数不一致，请核实")
    if chart_method not in ("lower", "substitute"):
        raise ValueError("须明确下卦或替卦")
    center = (mtn["start"] + 7.5) % 360
    diff = abs((degree - center + 180) % 360 - 180)
    return {"type": "下卦" if chart_method == "lower" else "起星（替卦）",
            "valid": True, "diff": diff, "method": chart_method,
            "selection_basis": "用户明选", "site_applicability": None,
            "desc": "按明选方法排盘。原书还要求核兼向多寡、有水无水与正兼水路；不因偏角自动宣称本宅适用。"}


# ─────────────────────────────────────────────────────────────
# 7. 太岁刑冲坐山
# ─────────────────────────────────────────────────────────────

# 12 地支冲表
ZHI_CHONG = {"子":"午","丑":"未","寅":"申","卯":"酉","辰":"戌","巳":"亥",
             "午":"子","未":"丑","申":"寅","酉":"卯","戌":"辰","亥":"巳"}
# 三刑
ZHI_XING = {"寅":"巳", "巳":"申", "申":"寅",  # 无恩之刑
            "丑":"戌", "戌":"未", "未":"丑",  # 持势之刑
            "子":"卯", "卯":"子",  # 无礼之刑
            "辰":"辰", "午":"午", "酉":"酉", "亥":"亥"}  # 自刑

# 年份 → 干支（简易表，每 12 年循环）
def year_to_zhi(year: int) -> str:
    """年份转地支"""
    zhi_list = ["子","丑","寅","卯","辰","巳","午","未","申","酉","戌","亥"]
    # 1984 = 甲子年
    offset = (year - 1984) % 12
    return zhi_list[offset]


def detect_taisui_conflict(year: int, sitting_mountain: str) -> Dict[str, Any]:
    """记录年支与坐山同支、冲、刑，不由未命中推平安，也不售卖化解物。"""
    taisui = year_to_zhi(year)
    typ = ("占太岁" if sitting_mountain == taisui else "冲太岁" if ZHI_CHONG.get(sitting_mountain) == taisui
           else "刑太岁" if ZHI_XING.get(sitting_mountain) == taisui else "")
    return {"has_conflict": bool(typ), "taisui": taisui, "type": typ, "level": "neutral",
            "desc": f"{year}年支{taisui}与坐山{sitting_mountain}：" + (typ + "位置关系。" if typ else "未命中本表同支刑冲，不等于平安保证。"),
            "established": None, "method_scope": "仅地支山关系，非完整太岁方用事禁忌与制化",
            "remedy": "须另核所问用事、坐向实测和时限；不由本项推荐符物或作为健康、法律结论。"}


# ─────────────────────────────────────────────────────────────
# 8. 金龙四诀（《青囊奥语》「先看金龙动不动」）
# ─────────────────────────────────────────────────────────────
# 金龙四诀（蒋大鸿《地理辨正注》核心秘传之一）：
#   1. 看金龙——金龙者，当令之水。看水从何来何去，是否合元运
#   2. 一卦三山——24 山每三山一组（同卦），坐立同卦为「同元一气」
#   3. 阴阳交媾——坐山与朝向阴阳须互补（一阴一阳为正）
#   4. 父母三般卦——天父地母交媾，最贵之局
#
# 金龙诀的核心问：是否合「龙水交汇」？
# 龙 = 山势（高处/坐山方）
# 水 = 朝向（低处/明堂方）
# 当令山星到坐方有山实为「龙真」
# 当令向星到向方有水开阔为「水的」
# 两者皆备 = 龙真水的，富贵长久

def analyze_jinlong_juejue(combined: Dict[int, Dict[str, int]], sitting_luoshu: int,
                         facing_luoshu: int, current_yun: int, sitting_yin_yang: str,
                         facing_yin_yang: str, sitting_gua: str, facing_gua: str) -> Dict[str, Any]:
    """保留令星实际落点；不再以坐向阴阳是否不同伪判“金龙四诀全合”。"""
    m = combined[sitting_luoshu]["mountain"]
    f = combined[facing_luoshu]["facing"]
    items = [
        {"name": "坐方山星", "status": "conditional", "observed": m == current_yun,
         "desc": f"坐方{sitting_gua}山星{m}，当运星{current_yun}；另需实山条件。"},
        {"name": "向方向星", "status": "conditional", "observed": f == current_yun,
         "desc": f"向方{facing_gua}向星{f}；另需来去水路与动静条件。"},
        {"name": "山向阴阳记录", "status": "conditional",
         "desc": f"原山向分别为{sitting_yin_yang}/{facing_yin_yang}；不能以一阴一阳的布尔判断代替阴阳交媾。"},
    ]
    return {"verdict": "令星与形势逐项核对", "verdict_level": "neutral", "items": items,
            "jin_long_dong": None, "yin_yang_jiao_gou": None, "established": None,
            "source": "项目条件记录；不冒称蒋氏真传完整裁决",
            "method_basis": "《沈氏玄空学》卷一·论向水：形势、令星、零正、城门、收山出煞须分别核对"}


# ─────────────────────────────────────────────────────────────
# 流年方位辅参（文昌/病符/五黄/财位/是非/太岁/三煞）
#   用于阳宅三要等静态盘之「宅静时动」动态方位提示。
# ─────────────────────────────────────────────────────────────
_PALACE_DIR = {1: "正北", 2: "西南", 3: "正东", 4: "东南",
               5: "中宫", 6: "西北", 7: "正西", 8: "东北", 9: "正南"}
_ZHI_DIR = {"子": "正北", "丑": "东北", "寅": "东北", "卯": "正东",
            "辰": "东南", "巳": "东南", "午": "正南", "未": "西南",
            "申": "西南", "酉": "正西", "戌": "西北", "亥": "西北"}
_ZHI = "子丑寅卯辰巳午未申酉戌亥"


def get_annual_directions(year: int) -> dict:
    """流年方位辅参：据年紫白飞星 + 年支，定文昌/病符/五黄/财位/是非/喜庆/太岁/三煞之方。

    宅之门主灶为静（终身不易），然流年九星加临各方，吉凶之气一年一换，
    择吉用事（如安文昌助学、避五黄病符）须合此流年方位——是为静盘之动态辅参。
    """
    p2s = calculate_annual_flying(year)        # {宫:星}
    s2p = {star: pal for pal, star in p2s.items()}

    def _dir(star):
        return _PALACE_DIR.get(s2p.get(star), "")

    # 年支与三煞
    zhi = _ZHI[(year - 4) % 12]
    taisui = _ZHI_DIR.get(zhi, "")
    # 岁破 = 对冲（年支 +6）
    suipo = _ZHI_DIR.get(_ZHI[(_ZHI.index(zhi) + 6) % 12], "")
    # 三煞（三合局对冲方）
    if zhi in "申子辰":
        sansha = "正南"
    elif zhi in "寅午戌":
        sansha = "正北"
    elif zhi in "巳酉丑":
        sansha = "正东"
    else:                      # 亥卯未
        sansha = "正西"

    return {
        "year": year,
        "wenchang":  {"star": "四绿文昌", "dir": _dir(4), "use": "记录四绿方，须合原盘与元运，不据此保证考试结果"},
        "caiwei":    {"star": "八白财星", "dir": _dir(8), "use": "记录八白方；八白是否当令随元运变化，不固定作催财方"},
        "xiqing":    {"star": "九紫喜庆", "dir": _dir(9), "use": "记录九紫方，另核原盘与实际用事"},
        "bingfu":    {"star": "二黑病符", "dir": _dir(2), "use": "记录二黑方及叠星；传统病符称谓不是疾病诊断"},
        "wuhuang":   {"star": "五黄廉贞", "dir": _dir(5), "use": "记录五黄方及叠星，另核元运、六事与现场，不直接开列化解物"},
        "shifei":    {"star": "三碧是非", "dir": _dir(3), "use": "记录三碧方；不凭此断现实争讼"},
        "taisui":    {"dir": taisui, "use": f"{zhi}年太岁方；用事禁忌和制化须分事项另核"},
        "suipo":     {"dir": suipo, "use": "岁破方（年支对冲），仅记方位关系"},
        "sansha":    {"dir": sansha, "use": "三煞方位记录；未代替具体用事与制化"},
    }


def get_monthly_directions(year: int, month: int) -> dict:
    """按已确定的节气年与节月序号返回方位；同星叠临不等于吉凶已定。"""
    m_fly = calculate_monthly_flying(year, month)      # {宫:星}
    a_fly = calculate_annual_flying(year)
    m_s2p = {s: p for p, s in m_fly.items()}
    a_s2p = {s: p for p, s in a_fly.items()}

    def _mdir(star):
        return _PALACE_DIR.get(m_s2p.get(star), "")

    # 叠加：流月凶星方 == 流年同凶星方 → 双星叠临
    def _overlap(star):
        return m_s2p.get(star) == a_s2p.get(star)

    overlaps = []
    if _overlap(5):
        overlaps.append(f"{_mdir(5)}（双五黄叠临·须合原盘与现场）")
    if _overlap(2):
        overlaps.append(f"{_mdir(2)}（双二黑叠临·不据此诊断疾病）")
    if _overlap(3):
        overlaps.append(f"{_mdir(3)}（双三碧叠临·记录年月同星）")

    return {
        "year": year, "month": month,
        "wenchang": {"star": "四绿文昌", "dir": _mdir(4), "use": "流月四绿实际方位，合原盘另核"},
        "caiwei":   {"star": "八白财星", "dir": _mdir(8), "use": "流月八白实际方位，不固定论财"},
        "xiqing":   {"star": "九紫喜庆", "dir": _mdir(9), "use": "流月九紫实际方位，合本事另核"},
        "bingfu":   {"star": "二黑病符", "dir": _mdir(2), "use": "流月二黑实际方位，不作健康判断"},
        "wuhuang":  {"star": "五黄廉贞", "dir": _mdir(5), "use": "流月五黄实际方位，合年月原盘与现场"},
        "shifei":   {"star": "三碧是非", "dir": _mdir(3), "use": "流月三碧实际方位，合原盘另核"},
        "overlaps": overlaps,                 # 流月叠流年凶星之方（最凶）
    }


# ─────────────────────────────────────────────────────────────
# 流时紫白（时家紫白·时白）——《沈氏玄空学·时白诀》
#   阳遁（冬至后→夏至前）顺行、阴遁（夏至后→冬至前）逆行；
#   日支三元定子时入中：子午卯酉日子时一白(阳)/九紫(阴)、
#   辰戌丑未日四绿/六白、寅申巳亥日七赤/三碧；逐时顺/逆推。
# ─────────────────────────────────────────────────────────────
_YANG_DUN_TERMS = {"冬至", "小寒", "大寒", "立春", "雨水", "惊蛰",
                   "春分", "清明", "谷雨", "立夏", "小满", "芒种"}
_ZHI_ORDER = "子丑寅卯辰巳午未申酉戌亥"


def _is_yang_dun_zibai(dt) -> bool:
    """紫白阳遁/阴遁：冬至→夏至前为阳遁(顺)，夏至→冬至前为阴遁(逆)。"""
    from core.calendar.solar_terms import current_solar_term
    term = current_solar_term(dt) or ""
    return term in _YANG_DUN_TERMS


def get_hourly_zibai_center(dt) -> int:
    """流时紫白入中星。dt 须含时刻（hour）。"""
    from core.calendar.solar_terms import day_ganzhi_at
    yang = _is_yang_dun_zibai(dt)
    day_gz = day_ganzhi_at(dt)
    day_zhi = day_gz[1] if len(day_gz) >= 2 else "子"
    # 日支三元 → 子时入中
    if day_zhi in "子午卯酉":
        zi_center = 1 if yang else 9
    elif day_zhi in "辰戌丑未":
        zi_center = 4 if yang else 6
    else:                       # 寅申巳亥
        zi_center = 7 if yang else 3
    # 时辰 index（子=0…亥=11）
    from core.constants import hour_to_dizhi
    hour_zhi = hour_to_dizhi(dt.hour)
    h_idx = _ZHI_ORDER.index(hour_zhi)
    if yang:
        center = ((zi_center - 1 + h_idx) % 9) + 1
    else:
        center = ((zi_center - 1 - h_idx) % 9) + 1
    return center


def calculate_hourly_flying(dt) -> dict:
    """流时紫白九宫飞星（阳顺飞布，与年月同例）。返回 {宫:星}。"""
    center = get_hourly_zibai_center(dt)
    YANG_SEQ = [5, 6, 7, 8, 9, 1, 2, 3, 4]
    return {pal: ((center - 1 + i) % 9) + 1 for i, pal in enumerate(YANG_SEQ)}


def get_hourly_directions(dt) -> dict:
    """流时方位辅参：流时紫白定此时辰文昌/财位/五黄/病符方，精确择时择方。"""
    h_fly = calculate_hourly_flying(dt)
    s2p = {s: p for p, s in h_fly.items()}

    def _d(star):
        return _PALACE_DIR.get(s2p.get(star), "")

    from core.constants import hour_to_dizhi
    return {
        "hour_zhi": hour_to_dizhi(dt.hour),
        "center": get_hourly_zibai_center(dt),
        "wenchang": {"star": "四绿文昌", "dir": _d(4)},
        "caiwei":   {"star": "八白财星", "dir": _d(8)},
        "wuhuang":  {"star": "五黄廉贞", "dir": _d(5)},
        "bingfu":   {"star": "二黑病符", "dir": _d(2)},
    }


# ─────────────────────────────────────────────────────────────
# 流日紫白（日家紫白·三元日白）——《协纪辨方书·卷十一》
#   阳遁(冬至→夏至)顺行、阴遁(夏至→冬至)逆行；三元各以甲子日(符头)起锚星：
#   冬至一白·雨水七赤·谷雨四绿（阳三元）；夏至九紫·处暑三碧·霜降六白（阴三元）。
#   符头取离锚点节气最近之甲子日，自符头逐日顺/逆推。
# ─────────────────────────────────────────────────────────────
# (节气, 锚星, 是否阳遁)
_DAY_ANCHORS = [
    ("冬至", 1, True), ("雨水", 7, True), ("谷雨", 4, True),
    ("夏至", 9, False), ("处暑", 3, False), ("霜降", 6, False),
]


def _ganzhi_index_of(dt) -> int:
    """该日干支在六十甲子中的序号（甲子=0）。"""
    from core.calendar.ganzhi import _REF_DATE, _REF_DAY_IDX
    from datetime import date as _date
    d = dt.date() if hasattr(dt, "date") else dt
    return (_REF_DAY_IDX + (d - _REF_DATE).days) % 60


def _nearest_jiazi(anchor_dt):
    """离 anchor_dt 最近之甲子日（符头）。"""
    from datetime import timedelta
    idx = _ganzhi_index_of(anchor_dt)
    # 前一个甲子在 idx 天前，后一个在 (60-idx) 天后；取近者
    back = idx
    fwd = (60 - idx) % 60
    if fwd == 0:
        return anchor_dt
    if back <= fwd:
        return anchor_dt - timedelta(days=back)
    return anchor_dt + timedelta(days=fwd)


def get_daily_zibai_center(dt) -> int:
    """流日紫白入中星（三元日白法）。dt 为日期/时刻。"""
    from core.calendar.solar_terms import _get_solarterm_dt
    from datetime import timedelta
    d = dt
    # 收集本年及前后一年之六锚点 (符头日, 锚星, 阳遁)，取符头≤d 且最近者
    cands = []
    for yy in (d.year - 1, d.year, d.year + 1):
        for term, star, yang in _DAY_ANCHORS:
            try:
                tdt = _get_solarterm_dt(yy, term)
            except Exception:
                tdt = None
            if not tdt:
                continue
            futou = _nearest_jiazi(tdt)
            cands.append((futou, star, yang))
    # 符头日期 ≤ d 之最近者为当前元
    valid = [c for c in cands if (c[0].date() if hasattr(c[0], "date") else c[0]) <= (d.date() if hasattr(d, "date") else d)]
    if not valid:
        valid = cands
    futou, star, yang = max(valid, key=lambda c: (c[0].date() if hasattr(c[0], "date") else c[0]))
    days = ((d.date() if hasattr(d, "date") else d) - (futou.date() if hasattr(futou, "date") else futou)).days
    if yang:
        center = ((star - 1 + days) % 9) + 1
    else:
        center = ((star - 1 - days) % 9) + 1
    return center


def calculate_daily_flying(dt) -> dict:
    """流日紫白九宫飞星（阳顺飞布）。返回 {宫:星}。"""
    center = get_daily_zibai_center(dt)
    YANG_SEQ = [5, 6, 7, 8, 9, 1, 2, 3, 4]
    return {pal: ((center - 1 + i) % 9) + 1 for i, pal in enumerate(YANG_SEQ)}


def get_daily_directions(dt) -> dict:
    """流日方位辅参：流日紫白定某日文昌/财位/五黄/病符方。"""
    fly = calculate_daily_flying(dt)
    s2p = {s: p for p, s in fly.items()}

    def _d(star):
        return _PALACE_DIR.get(s2p.get(star), "")
    return {
        "center": get_daily_zibai_center(dt),
        "wenchang": {"star": "四绿文昌", "dir": _d(4)},
        "caiwei":   {"star": "八白财星", "dir": _d(8)},
        "wuhuang":  {"star": "五黄廉贞", "dir": _d(5)},
        "bingfu":   {"star": "二黑病符", "dir": _d(2)},
    }

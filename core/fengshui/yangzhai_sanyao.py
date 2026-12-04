"""
core/fengshui/yangzhai_sanyao.py
================================
《阳宅三要》（清·赵九峰）门、主、灶三要断法。

原书纲领："看阳宅之法，先看大门，次看主房，后看灶。"
  · 门 —— 一宅纳气之口，为君、为主导。宅之东西四，以门分。
  · 主 —— 主房（原书无定位，以高大者为主；不是默认主卧），为一宅之尊。
  · 灶 —— 灶位（火门），主一家饮食祸福、妇人疾病。

断法（大游年翻卦）：
  1. 以【门】起伏位，翻卦数到【主】，得游年星 —— 论"门主"之吉凶。
  2. 以【主】起伏位，翻卦数到【灶】，得游年星 —— 论"主灶"之吉凶。
  3. 门、主、灶三者宜同属东四卦（坎离震巽）或同属西四卦（乾坤艮兑）；
     纯者吉，驳杂者凶。

游年八星（与九星对应）：
  生气-贪狼木(上吉)  天医-巨门土(中吉)  延年-武曲金(中吉)  伏位-辅弼木(小吉/平)
  绝命-破军金(大凶)  五鬼-廉贞火(大凶)  六煞-文曲水(次凶)  祸害-禄存土(次凶)

本模块复用 calculator.py 的 EIGHT_MANSION 游年表与 SECTOR_QUALITY，
保证与八宅明镜/玄空模块同源一致。
"""
from __future__ import annotations
from typing import Dict, Any, List, Optional

from core.fengshui.calculator import (
    EIGHT_MANSION, SECTOR_QUALITY,
    EAST_FOUR_HOUSE, WEST_FOUR_HOUSE,
    SITTING_GUA, FACING_TO_SITTING,
)

# ─────────────────────────────────────────────────────────────
# 卦 / 方位 / 洛书数 / 五行 / 人物 对照
# ─────────────────────────────────────────────────────────────

# 卦号（洛书数）→ 卦名
GUA_NUM_NAME: Dict[int, str] = {
    1: "坎", 2: "坤", 3: "震", 4: "巽",
    6: "乾", 7: "兑", 8: "艮", 9: "离",
}
GUA_NAME_NUM: Dict[str, int] = {v: k for k, v in GUA_NUM_NAME.items()}

# 卦号 → 八方位
GUA_NUM_DIR: Dict[int, str] = {
    1: "北", 2: "西南", 3: "东", 4: "东南",
    6: "西北", 7: "西", 8: "东北", 9: "南",
}
DIR_GUA_NUM: Dict[str, int] = {v: k for k, v in GUA_NUM_DIR.items()}

# 卦五行
GUA_WUXING: Dict[str, str] = {
    "坎": "水", "离": "火", "震": "木", "巽": "木",
    "乾": "金", "兑": "金", "坤": "土", "艮": "土",
}
# 卦象人物（用于断应何人）
GUA_PERSON: Dict[str, str] = {
    "乾": "父/老男/家主", "坤": "母/老妇/女主",
    "震": "长男", "巽": "长女", "坎": "中男", "离": "中女",
    "艮": "少男", "兑": "少女",
}

# 游年星 → 九星 / 五行 / 简断
YOUNIAN_STAR: Dict[str, Dict[str, str]] = {
    "生气": {"jiuxing": "贪狼", "wuxing": "木", "level": "上吉",
             "duan": "主旺丁、发福最快，利事业婚姻子嗣"},
    "天医": {"jiuxing": "巨门", "wuxing": "土", "level": "中吉",
             "duan": "主健康、得贵人、财帛丰盈，病人遇之即愈"},
    "延年": {"jiuxing": "武曲", "wuxing": "金", "level": "中吉",
             "duan": "主长寿、夫妻和合、家道兴隆"},
    "伏位": {"jiuxing": "辅弼", "wuxing": "木", "level": "小吉",
             "duan": "主平稳守成、小财、安宁，力较缓"},
    "祸害": {"jiuxing": "禄存", "wuxing": "土", "level": "次凶",
             "duan": "主口舌是非、官讼、退气、慢性疾病"},
    "六煞": {"jiuxing": "文曲", "wuxing": "水", "level": "次凶",
             "duan": "主桃花酒色、破财、是非、损丁"},
    "五鬼": {"jiuxing": "廉贞", "wuxing": "火", "level": "大凶",
             "duan": "主火灾、官非、横祸、失财、怪异"},
    "绝命": {"jiuxing": "破军", "wuxing": "金", "level": "大凶",
             "duan": "最凶，主重病、绝嗣、损丁、败绝"},
}
JI_STARS = {"生气", "天医", "延年", "伏位"}
XIONG_STARS = {"祸害", "六煞", "五鬼", "绝命"}


# ─────────────────────────────────────────────────────────────
# 输入归一化
# ─────────────────────────────────────────────────────────────

# 接受的别名 → 标准卦名
_ALIAS_TO_GUA: Dict[str, str] = {}
for _n in GUA_NAME_NUM:
    _ALIAS_TO_GUA[_n] = _n
for _num, _n in GUA_NUM_NAME.items():
    _ALIAS_TO_GUA[str(_num)] = _n
for _dir, _num in DIR_GUA_NUM.items():
    _ALIAS_TO_GUA[_dir] = GUA_NUM_NAME[_num]
# 方位别名
_ALIAS_TO_GUA.update({
    "正北": "坎", "正南": "离", "正东": "震", "正西": "兑",
    "东北方": "艮", "西北方": "乾", "西南方": "坤", "东南方": "巽",
})


def _to_gua_name(value: str) -> Optional[str]:
    """把卦名/方位/洛书数等输入归一化为标准卦名（坎坤震巽乾兑艮离）。"""
    if value is None:
        return None
    v = str(value).strip()
    return _ALIAS_TO_GUA.get(v)


# ── 二十四山 → 卦 + 三元龙（地/天/人元）──
# 顺序：壬子癸 丑艮寅 甲卯乙 辰巽巳 丙午丁 未坤申 庚酉辛 戌乾亥
TWENTY_FOUR_SHAN: Dict[str, Dict[str, str]] = {}
_SHAN_SEQ = [
    ("壬", "坎", "地"), ("子", "坎", "天"), ("癸", "坎", "人"),
    ("丑", "艮", "地"), ("艮", "艮", "天"), ("寅", "艮", "人"),
    ("甲", "震", "地"), ("卯", "震", "天"), ("乙", "震", "人"),
    ("辰", "巽", "地"), ("巽", "巽", "天"), ("巳", "巽", "人"),
    ("丙", "离", "地"), ("午", "离", "天"), ("丁", "离", "人"),
    ("未", "坤", "地"), ("坤", "坤", "天"), ("申", "坤", "人"),
    ("庚", "兑", "地"), ("酉", "兑", "天"), ("辛", "兑", "人"),
    ("戌", "乾", "地"), ("乾", "乾", "天"), ("亥", "乾", "人"),
]
for _i, (_shan, _gua, _yuan) in enumerate(_SHAN_SEQ):
    TWENTY_FOUR_SHAN[_shan] = {"gua": _gua, "yuan": _yuan, "idx": _i}


def parse_door(value: str) -> Dict[str, Any]:
    """
    解析门向输入：支持八卦名、八方位、二十四山名、洛书数。
    返回 {gua, shan?, yuan?}。二十四山可辨三元龙、供兼向判断。
    """
    v = str(value).strip()
    if v in TWENTY_FOUR_SHAN:
        info = TWENTY_FOUR_SHAN[v]
        return {"gua": info["gua"], "shan": v, "yuan": info["yuan"]}
    g = _to_gua_name(v)
    return {"gua": g, "shan": None, "yuan": None} if g else {"gua": None}


def _younian_between(from_gua: str, to_gua: str) -> str:
    """以 from_gua 起伏位，翻卦数到 to_gua，返回游年星。"""
    from_num = GUA_NAME_NUM[from_gua]
    to_dir = GUA_NUM_DIR[GUA_NAME_NUM[to_gua]]
    return EIGHT_MANSION[from_num][to_dir]


def _group(gua: str) -> str:
    return "东四" if GUA_NAME_NUM[gua] in EAST_FOUR_HOUSE else "西四"


def _gua_brief(gua: str) -> Dict[str, str]:
    return {
        "gua": gua,
        "direction": GUA_NUM_DIR[GUA_NAME_NUM[gua]],
        "wuxing": GUA_WUXING[gua],
        "group": _group(gua) + "卦",
        "person": GUA_PERSON[gua],
    }


def _relation(from_gua: str, to_gua: str, label: str) -> Dict[str, Any]:
    """构造一对关系（门→主 / 主→灶 / 门→灶）的完整断语。"""
    star = _younian_between(from_gua, to_gua)
    info = YOUNIAN_STAR[star]
    is_ji = star in JI_STARS
    from core.constants import WUXING_SHENG, WUXING_KE
    a, b = GUA_WUXING[from_gua], GUA_WUXING[to_gua]
    relation = ("比和" if a == b else "前者生后者" if WUXING_SHENG[a] == b
                else "后者生前者" if WUXING_SHENG[b] == a
                else "前者克后者" if WUXING_KE[a] == b else "后者克前者")
    return {
        "wuxing_relation": relation, "from_wuxing": a, "to_wuxing": b,
        "has_control": "克" in relation,
        "condition_scope": "卦位生克与游年分类；尚不代表建筑实体或人事结果",
        "label": label,
        "from": from_gua,
        "to": to_gua,
        "younian": star,
        "jiuxing": info["jiuxing"],
        "star_wuxing": info["wuxing"],
        "level": info["level"],
        "quality": "吉" if is_ji else "凶",
        "is_auspicious": is_ji,
        "judgment": f"{from_gua}{('门' if label.startswith('门') else '主')}配{to_gua}"
                    f"{('主' if '主' in label.split('→')[1] else '灶')}"
                    f"得【{star}·{info['jiuxing']}】，卦五行{a}与{b}为{relation}；游年传统分类{info['level']}。",
    }


# ─────────────────────────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────────────────────────

def analyze_yangzhai_sanyao(
    men: str,
    zhu: str,
    zao: str,
    zao_facing: Optional[str] = None,
) -> Dict[str, Any]:
    """
    《阳宅三要》门主灶三要综合断。

    参数
    ----
    men        : 大门所在卦/方位（坎坤震巽乾兑艮离 或 北南东西…）
    zhu        : 主房所在卦/方位
    zao        : 灶位所在卦/方位
    zao_facing : 灶口所向卦/方位（可选，吉者灶口宜向本命/本宅之吉方）

    返回
    ----
    完整三要分析：宅型、门主/主灶/门灶三关系、东西四纯杂、总断、调整建议。
    """
    # ── 门向精解：二十四山 + 三元龙 + 兼向（门支持24山名）──
    door_info = parse_door(men)
    men_g = door_info.get("gua")
    zhu_g = _to_gua_name(zhu)
    zao_g = _to_gua_name(zao)
    if not (men_g and zhu_g and zao_g):
        bad = [n for n, ok in [("门", men_g), ("主", zhu_g), ("灶", zao_g)]
               if not ok]
        return {"success": False,
                "error": f"无法识别{'/'.join(bad)}的卦位（请输入八卦、八方位或二十四山名）"}

    if zao_facing and not _to_gua_name(zao_facing):
        return {"success": False, "error": "灶口朝向无法识别"}
    door_shan = door_info.get("shan")
    door_yuan = door_info.get("yuan")
    jian_note = ""
    if door_shan:
        jian_note = f"门位标记{door_shan}（{door_yuan}元）。没有实测度数，不能由元龙类别推定兼向或出卦。"

    # ── 宅型：阳宅三要以【门】分东西四宅 ──
    house_group = _group(men_g)
    house_type = f"{men_g}门·{house_group}宅"
    if door_shan:
        house_type = f"{door_shan}山{men_g}门·{house_group}宅"

    # ── 八宅宅型总论 ──
    from core.fengshui.yangzhai_data import (
        get_menzhu_ju, get_house_overview, get_zao_full, get_star_full,
    )
    house_overview = get_house_overview(men_g)

    # ── 三组关系 ──
    men_zhu = _relation(men_g, zhu_g, "门→主")
    zhu_zao = _relation(zhu_g, zao_g, "主→灶")
    men_zao = _relation(men_g, zao_g, "门→灶")

    # ── 门主局详断（《阳宅三要》64 局断语库）──
    menzhu_detail = get_menzhu_ju(men_g, zhu_g)

    # ── 灶完整断（512 局之灶环）：灶座(主灶+门灶) + 灶口向 ──
    zao_mouth_star = ""
    zao_facing_g = _to_gua_name(zao_facing) if zao_facing else None
    if zao_facing_g:
        zao_mouth_star = _younian_between(men_g, zao_facing_g)  # 门→灶口向 游年
    zao_detail = get_zao_full(men_zao["younian"], zhu_zao["younian"], zao_mouth_star)

    # ── 东西四纯杂 ──
    groups = {_group(men_g), _group(zhu_g), _group(zao_g)}
    is_pure = (len(groups) == 1)
    purity = {
        "pure": is_pure,
        "men_group": _group(men_g) + "卦",
        "zhu_group": _group(zhu_g) + "卦",
        "zao_group": _group(zao_g) + "卦",
        "desc": ("门主灶同属" + _group(men_g) + "卦，仍须分别核生克。"
                 if is_pure else "门主灶分属不同卦组，分别列出相生、比和及相克，不用平均分抵消。"),
    }
    relations = [men_zhu, men_zao, zhu_zao]
    controls = [r["label"] for r in relations if r["has_control"]]
    all_support = not controls
    grade = "三要生克相容·待核实宅" if all_support else "三要存在相克·逐项合参"
    verdict = "；".join(f"{r['label']}：{r['from']}{r['to']}，{r['wuxing_relation']}，游年{r['younian']}" for r in relations)
    verdict += "。门主先核，灶再同时参门、主；命卦、建筑形势与房屋高大主次另列，不以总分替代。"
    from .yangzhai_classical_cases import reviewed_layout_case
    classical_case = reviewed_layout_case(men_g, zhu_g, zao_g)
    if classical_case:
        # A pairwise control remains a recorded relation, not a veto over the
        # book's exact three-position branch. Never turn this into a score.
        grade = classical_case['label'] + '·待核实宅'
        verdict += '\n\n对应完整专条：' + classical_case['reason'] + classical_case['source_limit']
    decision = {"status": "三关系无克" if all_support else "三关系有克",
                "label": grade, "reason": verdict, "established": False,
                "conflicts": controls, "relations": relations,
                "pending": ["主是否确为宅内高大主体而非任意卧室", "立极及门、主、灶的实际方位和空间结构", "宅主生命福元另参，不替代门主灶"],
                "source": {"work": "阳宅三要", "chapter": "阳宅三要论",
                           "scan_id": "yangzhai-sanyao-qianlong", "file_id": "volume-1",
                           "pdf_pages": [27, 28], "verification": "影印纲领章对读"}}
    if classical_case:
        decision.update(status='专条与三关系合参', classical_case=classical_case,
                        pairwise_controls=controls,
                        conflicts=[] if classical_case['source_favorable'] else controls,
                        source=classical_case['source'])
        decision['pending'].append('已命中专局不代表实地条件齐备；原门主总论与具体灶位条件仍须分层说明')
    score = None
    advice = [f"先核{r['label']}实际定位：{r['from']}（{r['from_wuxing']}）与{r['to']}（{r['to_wuxing']}）{r['wuxing_relation']}；不能仅更改一个标签就认定已经调整。" for r in relations]
    advice.append("建筑改造须另核结构、消防、通风、燃气与实际使用；本盘不提供拆改或健康结果保证。")
    if zao_facing_g:
        advice.append(f"灶口另记向{zao_facing_g}，门起游年为{zao_mouth_star}；灶座与灶口不是同一方位，须实测后合参，不以标签直接建议改燃气设备。")

    return {
        "success": True,
        "method": "《阳宅三要》门主灶大游年断法（含二十四山门向 · 64门主局 · 灶座灶口）",
        "house_type": house_type,
        "house_group": house_group + "卦宅",
        "house_overview": house_overview,
        "door_detail": {
            "shan": door_shan, "yuan": door_yuan, "jian_note": jian_note,
        },
        "men": _gua_brief(men_g),
        "zhu": _gua_brief(zhu_g),
        "zao": _gua_brief(zao_g),
        "relations": {
            "men_zhu": men_zhu,
            "zhu_zao": zhu_zao,
            "men_zao": men_zao,
        },
        "menzhu_ju": menzhu_detail,
        "zao_ju": zao_detail,
        "purity": purity,
        "score": score,
        "decision": decision,
        "diagnostic_only": True,
        "grade": grade,
        "verdict": verdict,
        "advice": advice,
        "star_reference": YOUNIAN_STAR,
    }


def get_best_layout(men: str) -> Dict[str, Any]:
    """给定门卦，列出该门的八方游年（供布主、布灶择吉）。"""
    men_g = _to_gua_name(men)
    if not men_g:
        return {"success": False, "error": "无法识别门卦"}
    rows = []
    for g in GUA_NAME_NUM:
        star = _younian_between(men_g, g)
        info = YOUNIAN_STAR[star]
        rows.append({
            "gua": g,
            "direction": GUA_NUM_DIR[GUA_NAME_NUM[g]],
            "group": _group(g) + "卦",
            "younian": star,
            "jiuxing": info["jiuxing"],
            "level": info["level"],
            "is_auspicious": star in JI_STARS,
            "use": SECTOR_QUALITY.get(star, {}).get("advice", ""),
        })
    rows.sort(key=lambda r: {"上吉": 0, "中吉": 1, "小吉": 2,
                             "次凶": 3, "大凶": 4}.get(r["level"], 9))
    return {"success": True, "men": men_g,
            "men_group": _group(men_g) + "卦宅", "layout": rows}


def synthesize_full_judgment(men: str, zhu: str, zao: str,
                             zao_facing: Optional[str] = None,
                             floor: Optional[int] = None,
                             jin: Optional[int] = None,
                             liushi: Optional[Dict[str, str]] = None,
                             first_star: Optional[str] = None) -> Dict[str, Any]:
    """
    512 门主灶局·整局成文断（可选附楼层五行、穿宫九星、六事安置）。
    将门主局、灶座、灶口、东西四纯杂熔为一段连贯断语，并给整局定名、定级。

    liushi : 可选六事安置 {"井":"巽","厕":"艮",...}，附《阳宅十书·论六事》断。
    """
    base = analyze_yangzhai_sanyao(men, zhu, zao, zao_facing=zao_facing)
    if not base.get("success"):
        return base

    mz = base["menzhu_ju"]
    zao_ju = base["zao_ju"]
    men_g, zhu_g, zao_g = base["men"]["gua"], base["zhu"]["gua"], base["zao"]["gua"]
    zhu_zao_star = base["relations"]["zhu_zao"]["younian"]
    men_zao_star = base["relations"]["men_zao"]["younian"]

    # 整局定名：门X主Y灶Z
    ju_name = f"{men_g}门{zhu_g}主{zao_g}灶局"

    base["full_ju"] = {
        "ju_name": ju_name, "ju_grade": base["grade"],
        "full_text": f"此{ju_name}。{base['verdict']}",
        "decision": base["decision"],
    }

    # ── 可选：楼层五行 + 穿宫九星 ──
    if floor is not None or jin is not None:
        from core.fengshui.yangzhai_floors import (
            analyze_floor, best_floors, chuangong_jiuxing,
        )
        if floor is not None:
            base["floor"] = analyze_floor(men_g, int(floor))
        base["floor_guide"] = best_floors(men_g)
        if jin is not None:
            base["chuangong"] = chuangong_jiuxing(men_g, int(jin), first_star=first_star)

    # ── 可选：六事安置（《阳宅十书·论六事》）──
    from core.fengshui.yangzhai_liushi import liushi_best_positions, analyze_liushi
    base["liushi_guide"] = liushi_best_positions(men_g)
    if liushi:
        base["liushi"] = analyze_liushi(men_g, liushi)
    return base


def ZAO_SEAT_DESC(star: str) -> str:
    from core.fengshui.yangzhai_data import ZAO_SEAT
    return ZAO_SEAT.get(star, {}).get("d", "")

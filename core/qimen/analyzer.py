"""
core/qimen/analyzer.py
======================
奇门遁甲断事核心引擎 — 结构化传统规则实现（定局方法见 methodology）
整合四盘体系：天（九星）× 地（九宫）× 人（八门）× 神（八神）
核心断法：值符值使体系、用神取法、格局检测、应期推算
"""
from __future__ import annotations
from typing import Dict, List, Any, Optional, Tuple

from core.constants import BAMEN_AUSPICIOUS

# ─────────────────────────────────────────────────────────────
# 五行生克常量
# ─────────────────────────────────────────────────────────────
_WX_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
_WX_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}

_GONG_WX = {
    "坎一宫": "水", "坤二宫": "土", "震三宫": "木", "巽四宫": "木",
    "中五宫": "土", "乾六宫": "金", "兑七宫": "金", "艮八宫": "土", "离九宫": "火",
}

_TIANGAN_WX = {
    "甲": "木", "乙": "木", "丙": "火", "丁": "火",
    "戊": "土", "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水",
}

_MEN_WX = {
    "开门": "金", "惊门": "金",
    "休门": "水",
    "生门": "土", "死门": "土",
    "伤门": "木", "杜门": "木",
    "景门": "火",
}

_XING_WX = {
    "天蓬": "水", "天芮": "土", "天冲": "木", "天辅": "木", "天禽": "土",
    "天心": "金", "天柱": "金", "天任": "土", "天英": "火",
}

_SHEN_WX = {
    "值符": "土", "腾蛇": "火", "太阴": "金", "六合": "木",
    "白虎": "金", "玄武": "水", "九地": "土", "九天": "金",
}

def _wx_rel(a: str, b: str) -> str:
    """Return relationship: 生/克/同/无"""
    if not a or not b: return "无"
    if a == b: return "同"
    if _WX_SHENG.get(a) == b: return "生"
    if _WX_KE.get(a) == b: return "克"
    if _WX_SHENG.get(b) == a: return "被生"
    if _WX_KE.get(b) == a: return "被克"
    return "无"


# ─────────────────────────────────────────────────────────────
# Load classical knowledge (lazy, with fallback)
# ─────────────────────────────────────────────────────────────
def _load_classical():
    try:
        from knowledge.qimen_classical import (
            BA_MEN_DETAIL, JIU_XING_DETAIL, BA_SHEN, QIMEN_GEJV,
            SAN_QI_LIU_YI, YANBO_JIJUE, ZHIFU_ZHISHI, YONG_SHEN_QIFA,
            YINGQI_TUISUAN, JIU_GONG_DETAIL, SIBAO_XITONG,
        )
        return {
            "bamen": BA_MEN_DETAIL, "jiuxing": JIU_XING_DETAIL,
            "bashen": BA_SHEN,       "gejv": QIMEN_GEJV,
            "sanqi": SAN_QI_LIU_YI, "yanbo": YANBO_JIJUE,
            "zhifushi": ZHIFU_ZHISHI, "yongshen": YONG_SHEN_QIFA,
            "yingqi": YINGQI_TUISUAN, "jiugong": JIU_GONG_DETAIL,
            "sibao": SIBAO_XITONG,
        }, True
    except Exception:
        return {k: {} for k in ["bamen","jiuxing","bashen","gejv","sanqi",
                                 "yanbo","zhifushi","yongshen","yingqi","jiugong","sibao"]}, False


# ─────────────────────────────────────────────────────────────
# Palace quality scoring (四维综合评分)
# ─────────────────────────────────────────────────────────────
def _score_palace(star_nature: str, door_nature: str, deity_nature: str,
                  stem: str, gong_wx: str) -> Tuple[str, int]:
    """
    Score palace on 5-point scale using classical 四盘 logic.
    Returns (quality_label, score_0_to_10)
    """
    # Base score from three layers
    scores = {
        "大吉": 3, "吉": 2, "次吉": 1, "小吉": 1,
        "中平": 0, "平": 0,
        "小凶": -1, "凶": -2, "大凶": -3,
    }
    total = (scores.get(star_nature, 0)
           + scores.get(door_nature, 0)
           + scores.get(deity_nature, 0))

    # Stem modifier: 三奇 big boost, 庚/己 penalty
    if stem in ("乙", "丙", "丁"):
        total += 2
    elif stem == "庚":
        total -= 2
    elif stem == "己":
        total -= 1
    elif stem in ("戊", "壬"):
        total += 1

    # Map to label
    if total >= 5:   quality = "大吉"
    elif total >= 3: quality = "吉"
    elif total >= 1: quality = "小吉"
    elif total == 0: quality = "平"
    elif total >= -2: quality = "凶"
    else:            quality = "大凶"

    return quality, max(0, total + 5)


# ─────────────────────────────────────────────────────────────
# Detect special patterns (格局检测)
# ─────────────────────────────────────────────────────────────
def _detect_patterns(layout: Dict, palaces: List[Dict], ck: Dict) -> List[Dict]:
    """Detect classical QiMen patterns from layout data."""
    gejv_db = ck.get("gejv", {})
    patterns = []

    # A ju number alone does not determine repetition; inspect actual layers.
    try:
        from core.qimen.purpose_analysis import detect_fuyin_fanyin
        _ff = detect_fuyin_fanyin({'palaces': palaces})
    except Exception:
        _ff = {}
    if _ff.get("is_fuyin"):
        patterns.append({
            "name": "伏吟",
            "states": _ff.get('states', []), "interpretation_scope": _ff.get('interpretation_scope', ''),
            "level": "大凶",
            "desc": _ff['desc'], "source": _ff['source'], "source_url": _ff['source_url'],
        })
    if _ff.get("is_fanyin"):
        patterns.append({
            "name": "反吟",
            "states": _ff.get('states', []), "interpretation_scope": _ff.get('interpretation_scope', ''),
            "level": "大凶",
            "desc": _ff['desc'], "source": _ff['source'], "source_url": _ff['source_url'],
        })

    # Check star/door relationship (星克门吉，门克星凶)
    for p in palaces:
        star_wx = _XING_WX.get(p.get("star", ""), "")
        door_wx = _MEN_WX.get(p.get("door", ""), "")
        if star_wx and door_wx:
            if _WX_KE.get(star_wx) == door_wx:
                patterns.append({
                    "name": f"星克门·{p['palace_name']}",
                    "level": "吉",
                    "desc": f"{p['palace_name']}宫：{p['star']}（{star_wx}）克{p['door']}（{door_wx}），星克门主吉，天时助人和",
                    "kou": "星克门吉天助人，谋事顺遂吉自来",
                })
            elif _WX_KE.get(door_wx) == star_wx:
                patterns.append({
                    "name": f"门克星·{p['palace_name']}",
                    "level": "凶",
                    "desc": f"{p['palace_name']}宫：{p['door']}（{door_wx}）克{p['star']}（{star_wx}），门克星主凶，人和逆天时有阻",
                    "kou": "门克星凶人胜天，虽成有损要防险",
                })

    # 三奇得使 is supplied by the shared source-scoped detector below.
    # A ground-plate 三奇 at the chief door is not an equivalent predicate.

    return patterns  # Return ALL detected patterns (no truncation, frontend handles display)


# ─────────────────────────────────────────────────────────────
# Zhifu/Zhishi analysis (值符值使核心断法)
# ─────────────────────────────────────────────────────────────
def _analyze_zhifu_zhishi(palaces: List[Dict], ck: Dict) -> Dict[str, Any]:
    """
    Core analysis: 值符（全局领袖）× 值使门（执行关键）
    This is the heart of QiMen divination.
    """
    zhifu  = next((p for p in palaces if p.get("is_zhifu")), None)
    zhishi = next((p for p in palaces if p.get("is_zhishi")), None)
    if not zhifu or not zhishi:
        return {}

    fu_star_wx  = _XING_WX.get(zhifu.get("star", ""), "")
    shi_door_wx = _MEN_WX.get(zhishi.get("door", ""), "")
    fu_gong_wx  = _GONG_WX.get(zhifu.get("palace_name", ""), "")
    shi_gong_wx = _GONG_WX.get(zhishi.get("palace_name", ""), "")

    # Relationship between 值符 and 值使
    rel = _wx_rel(fu_star_wx, shi_door_wx)
    rel_desc_map = {
        "生":   ("符生使", "大吉", "值符星生值使门，贵人全力支持执行，事情顺遂"),
        "被生": ("使生符", "次吉", "值使门生值符星，费力可成，需耗费更多精力"),
        "克":   ("符克使", "吉",   "值符克值使，虽有阻力但正常前进，可成"),
        "被克": ("使克符", "大凶", "值使克值符，执行阻碍长远，事情极难成功"),
        "同":   ("符使同气", "吉",  "符使五行相同，方向一致，事情稳定可成"),
    }
    rel_info = rel_desc_map.get(rel, ("无明显关系", "平", "符使关系平和，需结合用神判断"))
    rel_name, rel_level, rel_detail = rel_info

    # 值符 strength (旺衰)
    fu_wangshuai = _wx_rel(fu_gong_wx, fu_star_wx)
    fu_strong = fu_wangshuai in ("生", "同")

    # 值使 strength
    shi_door = zhishi.get("door", "")
    shi_door_auspicious = shi_door in ("开门", "休门", "生门")

    return {
        "zhifu": {
            "star":      zhifu.get("star", ""),
            "palace":    zhifu.get("palace_name", ""),
            "stem":      zhifu.get("stem", ""),
            "deity":     zhifu.get("deity", ""),
            "wangshuai": "旺" if fu_strong else "衰",
            "role":      "全局领袖，代表长远前景",
            "desc":      ck.get("jiuxing", {}).get(zhifu.get("star", ""), {}).get("断法", ""),
        },
        "zhishi": {
            "door":      shi_door,
            "palace":    zhishi.get("palace_name", ""),
            "stem":      zhishi.get("stem", ""),
            "star":      zhishi.get("star", ""),
            "auspicious": shi_door_auspicious,
            "role":      "当下执行，代表近期事务结果",
            "yanbo":     ck.get("bamen", {}).get(shi_door, {}).get("烟波", ""),
            "desc":      ck.get("bamen", {}).get(shi_door, {}).get("详解", ""),
        },
        "relationship": {
            "name":   rel_name,
            "level":  rel_level,
            "detail": rel_detail,
        },
        "verdict":      _build_verdict(zhifu, zhishi, rel_name, rel_level, fu_strong, shi_door_auspicious),
        "priority":     "值使为第一要素（近期），值符为第二要素（长远）。先看值使，再参值符。",
        "classical_ref": "《奇门统宗》：静则只查值符、值使、时干，看其生克衰旺如何",
    }


def _build_verdict(zhifu: Dict, zhishi: Dict, rel: str, level: str,
                   fu_strong: bool, shi_auspicious: bool) -> str:
    """Build human-readable verdict from zhifu/zhishi analysis."""
    shi_door = zhishi.get("door", "")
    fu_star  = zhifu.get("star", "")

    if level == "大凶":
        return f"值使门（{shi_door}）克制值符星（{fu_star}），执行力逆转长远方向，事情极难成功，慎重行事。"
    elif level in ("大吉", "吉"):
        return (f"值符（{fu_star}）{'旺相有力' if fu_strong else '虽偏弱'}，"
                f"{'值使门（' + shi_door + '）为吉门，' if shi_auspicious else ''}"
                f"二者关系为{rel}，长远前景{'乐观' if fu_strong else '一般'}，"
                f"{'当下执行顺利' if shi_auspicious else '执行有所阻力'}。")
    else:
        return f"值符（{fu_star}）与值使门（{shi_door}）关系平和，需结合用神与宫位综合判断。"


# ─────────────────────────────────────────────────────────────
# Purpose-based yong shen analysis (用神取法)
# ─────────────────────────────────────────────────────────────
def _analyze_yong_shen(palaces: List[Dict], question: str, ck: Dict,
                       purpose: str = "", day_gan: str = "", hour_gan: str = "", day_zhi: str = "", hour_zhi: str = "") -> Dict[str, Any]:
    """据用事（purpose 优先，question 关键词回退）取用神及其落宫。

    用神取法以《奇门法穷》《烟波钓叟赋》用事门为据：求财生门、事业开门、
    婚姻休门（六合）、疾病天芮、失物玄武……由 PURPOSE_LOGIC 统一管理；
    官司另法：日干为我、时干为彼，比二宫强弱定胜负（见 _analyze_guansi）。
    """
    from core.qimen.purpose_analysis import PURPOSE_LOGIC

    question = question or ""
    purpose = (purpose or "").strip()

    # ① 由 question 关键词推定用事类别（映射到 PURPOSE_LOGIC 之中文键）
    _Q2P = [
        (["求财", "财运", "投资", "经商", "生意", "赚钱", "买卖"], "求财"),
        (["感情", "恋爱", "桃花", "对象"],                       "感情"),
        (["婚姻", "婚嫁", "结婚", "嫁娶"],                       "婚姻"),
        (["事业", "升职", "求官", "职位", "工作", "仕途", "升迁"], "事业"),
        (["出行", "旅游", "出国", "远行", "行程", "搬家"],        "出行"),
        (["疾病", "看病", "求医", "手术", "病情", "可治", "治病", "得病", "生病"], "疾病"),
        (["健康", "养生", "身体"],                              "健康"),
        (["考试", "学习", "求学", "考研", "学业"],               "学业"),
        (["官司", "诉讼", "打官司", "纠纷"],                     "官司"),
        (["失物", "丢失", "寻物"],                              "失物"),
        (["寻人", "找人"],                                     "寻人"),
        (["胜负", "比赛", "竞争", "输赢"],                       "胜负"),
        (["谋事", "计划", "能否成"],                            "谋事"),
    ]
    topic = ""
    if purpose in PURPOSE_LOGIC:
        topic = purpose          # 明确指定用事，优先
    # purpose 为非规范键（如"诉讼/求职求官/考试/求医"）时，亦以关键词归并到规范用事，
    # 杜绝静默回退求财致用神错配（曾："求职求官"→生门"求财谋利用神"）。
    if not topic and purpose:
        for keywords, t in _Q2P:
            if any(k in purpose for k in keywords):
                topic = t
                break
    if not topic:
        for keywords, t in _Q2P:
            if any(k in question for k in keywords):
                topic = t
                break
    if not topic:
        topic = "谋事"           # 无可归并者一律按通用「谋事干求」，不再误默认求财

    logic = PURPOSE_LOGIC.get(topic, PURPOSE_LOGIC.get("谋事", {}))

    # 官司/胜负另法：日干为我、时干为彼，比二宫强弱定胜负（《奇门法穷·词讼/竞斗章》）
    if topic in ("官司", "胜负") and day_gan and hour_gan:
        return _analyze_guansi(palaces, day_gan, hour_gan, logic, topic=topic, day_zhi=day_zhi, hour_zhi=hour_zhi)

    # 寻人另法：以时干为所寻之人，观其落宫门星断远近归否（《奇门法穷·寻人章》）
    if topic == "寻人" and hour_gan:
        return _analyze_xunren(palaces, hour_gan, logic, hour_zhi=hour_zhi)

    best_doors = logic.get("best_doors", ["生门"]) or ["生门"]
    best_stars = logic.get("best_stars", []) or []
    worst_doors = logic.get("worst_doors", []) or []
    worst_stars = logic.get("worst_stars", []) or []
    primary_door = best_doors[0]

    # ② 定位用神所在之宫
    #   古法用神类神有别：求财/事业/婚姻/出行以「门」为用，
    #   学业以天辅（文昌）、疾病以天芮（病符）、失物以玄武（盗神）——以「星/神」为用。
    #   故 PURPOSE_LOGIC 可显式标 yong_shen{type,marker,label}；缺省回退门。
    ys_spec = logic.get("yong_shen")
    yong_palace = None
    used_marker = primary_door
    explicit_name = ""
    if ys_spec:
        _field = {"star": "star", "door": "door", "deity": "deity", "stem": "di_pan"}.get(
            ys_spec.get("type", "door"), "door")
        _marker = ys_spec.get("marker", "")
        yong_palace = next((p for p in palaces if _marker and _marker in str(p.get(_field, ""))), None)
        if yong_palace:
            used_marker = _marker
            explicit_name = f"{_marker}（{ys_spec.get('label', logic.get('title','') + '用神')}）"
    # 显式指定的星、神、干不得被另一个门偷偷替换。
    if yong_palace is None and not ys_spec:
        yong_palace = next((p for p in palaces if primary_door in p.get("door", "")), None)
        used_marker = primary_door
        # 主用神门不上盘则取次门
        if yong_palace is None and len(best_doors) > 1:
            for d in best_doors[1:]:
                yong_palace = next((p for p in palaces if d in p.get("door", "")), None)
                if yong_palace:
                    used_marker = d
                    break

    # ③ 据落宫星门神与吉凶门星，评用神品质
    quality = "平"
    _polarity = (ys_spec.get("polarity", "auspicious") if ys_spec and yong_palace and explicit_name
                else "auspicious")
    if yong_palace:
        q0 = yong_palace.get("quality", "平")
        star = yong_palace.get("star", "")
        door = yong_palace.get("door", "")
        if _polarity == "adverse":
            # 逆向用神（病符天芮 / 盗神玄武）：以五行论病符/盗神是否受制——
            #   宫克用神(木克土)、用神生宫泄气(土生金) → 受制/泄 → 吉（病退/物可寻）；
            #   宫生用神(火生土)、比和(土土) → 得生/得地 → 凶（病重/难寻）；
            #   用神克宫(土克水) → 耗力 → 平。
            _KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
            _POS_WX = {1: "水", 2: "土", 3: "木", 4: "木", 5: "土", 6: "金", 7: "金", 8: "土", 9: "火"}
            _yong_wx = _XING_WX.get(used_marker) or _SHEN_WX.get(used_marker) or ""
            _gong_wx = _POS_WX.get(yong_palace.get("position"), "")
            if not _yong_wx or not _gong_wx:
                quality = "平"
            elif _KE.get(_gong_wx) == _yong_wx or _WX_SHENG.get(_yong_wx) == _gong_wx:
                quality = "吉"      # 受制 / 泄气 → 病退、物可寻
            elif _WX_SHENG.get(_gong_wx) == _yong_wx or _gong_wx == _yong_wx:
                quality = "凶"      # 得生 / 得地 → 病重、难寻
            else:
                quality = "平"      # 用神克宫，耗力
        else:
            # 顺向用神：落宫本身吉凶 + 是否逢忌门忌星 微调
            bad_hit = (any(w in door for w in worst_doors) or any(w in star for w in worst_stars))
            good_hit = (any(g in star for g in best_stars))
            if bad_hit:
                quality = "凶" if "吉" in q0 else ("大凶" if "凶" in q0 else "平")
            elif good_hit and "吉" in q0:
                quality = "大吉"
            else:
                quality = q0

    if ys_spec and not explicit_name:
        explicit_name = f"{ys_spec.get('marker', '')}（{ys_spec.get('label', '指定用神')}）"
    if explicit_name:
        name = explicit_name
    else:
        name = f"{primary_door}（{logic.get('title','')}用神）"
        if used_marker != primary_door:
            name = f"{used_marker}（{primary_door}不上盘，取次用）"

    return {
        "topic":   topic,
        "type": (ys_spec or {}).get("type", "door"),
        "marker": (ys_spec or {}).get("marker", used_marker),
        "polarity": (ys_spec or {}).get("polarity", "auspicious"),
        "selection_status": "located" if yong_palace else "not_located",
        "name":    name,
        "palace":  yong_palace.get("palace_name", "未上盘") if yong_palace else "未上盘",
        "quality": quality,
        "rules":   logic.get("principle", ""),
        "best":    logic.get("advanced", ""),
    }


def _stem_participant(palaces, stem, branch, role):
    """六甲以本干支旬首遁仪定位；缺支时不得假设甲子戊。"""
    from .algorithm import XUNSHOU_LIUYI
    from .yongshen_judgment import synthesize_yongshen_judgment
    marker = XUNSHOU_LIUYI.get(stem + branch, "") if stem == "甲" else stem
    palace = next((p for p in palaces if marker and p.get("di_pan") == marker), None)
    selection = {"type": "stem", "marker": marker, "element_stem": stem,
                 "selection_status": "located" if palace else "not_located"}
    checked = synthesize_yongshen_judgment(selection, palace, role)
    return {"role": role, "stem": stem, "branch": branch, "marker": marker,
            "palace": palace.get("palace_name", "未定位") if palace else "未定位",
            "position": palace.get("position") if palace else None,
            "plate": "地盘定位（本程序既有方法；主客取法须另按专章核定）",
            "conditions": checked, "selection": selection}


def _analyze_guansi(palaces, day_gan, hour_gan, logic, topic="官司", day_zhi="", hour_zhi=""):
    me = _stem_participant(palaces, day_gan, day_zhi, "日干候选")
    other = _stem_participant(palaces, hour_gan, hour_zhi, "时干候选")
    from .yongshen_judgment import _wx_relation
    relation = _wx_relation(_TIANGAN_WX.get(day_gan, ""), _TIANGAN_WX.get(hour_gan, ""))
    dimensions = [{"dim": person["role"] + "·" + d["dim"], "text": d["text"]}
                  for person in (me, other) for d in person["conditions"].get("dimensions", [])]
    role_note = "竞赛双方、先后行动与主客尚须明确" if topic == "胜负" else "原被告、先后动静与主客并非同一概念"
    reason = (f"日干{day_gan}{day_zhi}取{me['marker'] or '待核遁仪'}落{me['palace']}，"
              f"时干{hour_gan}{hour_zhi}取{other['marker'] or '待核遁仪'}落{other['palace']}；两方宫层条件分别列出。"
              f"{role_note}；角色未核定，不能把日时干直接当固定双方，更不能按宫分差断输赢。")
    decision = {"type": "conditional_rule_graph", "status": "role_conditions_pending",
                "status_label": "双方条件已分列·主客尚须核定", "reason": reason,
                "established": False, "score_decides": False,
                "unresolved_conditions": ["明确所问主体及原被告/先后行动角色", "据所选专章核主客取法", "分别核空墓刑迫的作用与解救"],
                "source_scope": "六甲遁仪见《遁甲演义》卷一；原代码所署《奇门法穷·词讼章》尚无核定全文，不沿用其归属断言"}
    return {"topic": topic, "type": "paired_stems", "name": f"日干{day_gan}（{me['palace']}）·时干{hour_gan}（{other['palace']}）",
            "palace": me["palace"], "other_palace": other["palace"], "participants": [me, other],
            "quality": "条件合参", "verdict": reason, "ke_relation": relation,
            "me_score": None, "other_score": None, "rules": decision["source_scope"], "best": "",
            "diagnostic_only": True, "judgment_dimensions": dimensions, "decision_model": decision}


def _analyze_xunren(palaces, hour_gan, logic, hour_zhi=""):
    person = _stem_participant(palaces, hour_gan, hour_zhi, "寻人候选")
    reason = (f"按既有时干候选定位：{hour_gan}{hour_zhi}取{person['marker'] or '遁仪待核'}落{person['palace']}。"
              "关系身份与年命尚未给出，时干不能冒充所有所寻之人的定用。门星不证明其安全、距离或归期；涉及失联请按实际情况及时联系有关机构。")
    return {"topic": "寻人", "name": f"时干{hour_gan}（寻人候选·{person['palace']}）",
            "palace": person["palace"], "participants": [person], "quality": "条件合参", "verdict": reason,
            "rules": "保留时干候选及实际宫层；未核专章的近归/遇险断语不作为事实。", "best": "",
            "diagnostic_only": True, "judgment_dimensions": person["conditions"].get("dimensions", []),
            "decision_model": {"type": "conditional_rule_graph", "status": "identity_pending",
                 "status_label": "关系身份与取用待核", "reason": reason, "established": False, "score_decides": False,
                 "unresolved_conditions": ["所寻人与求问者关系及已知年命", "按所选专章确定用神，不由同宫吉门替代"]}}


# ─────────────────────────────────────────────────────────────
# Timing analysis (应期推算)
# ─────────────────────────────────────────────────────────────
def _analyze_timing(zhifu_palace: Optional[Dict], zhishi_palace: Optional[Dict],
                    ck: Dict, layout: Optional[Dict] = None) -> Dict[str, Any]:
    """Reuse the same conditional timing engine as the detailed result."""
    from .yingqi import analyze_yingqi, SOURCE
    context = dict(layout or {})
    result = analyze_yingqi(context) if layout else {"rows": [], "summary": "完整盘层尚未提供"}
    rows = result.get("rows", [])
    fu = next((r for r in rows if r.get("role") == "值符宫"), {})
    shi = next((r for r in rows if r.get("role") == "值使宫"), {})
    return {
        "speed": "应期时限未定",
        "speed_reason": "需合事情远近、星门奇仪衰旺及配干，门名的吉凶不等同时间快慢。",
        "fu_method": fu.get("yingqi", "值符所带六仪及实际宫支不足，不能泛取宫支之冲。"),
        "shi_method": shi.get("yingqi", "值使应期须结合完整用事与盘层，不能用吉门直接定近日。"),
        "general": SOURCE["quote"],
        "three_methods": {"条件支例": "冲刑取合、合取冲", "实际空墓": "空支出旬与三奇冲墓分别核验", "配干时限": "未决，不借门名定日期"},
        "fu_shi_order": result.get("summary", "符使分先后，不等于日期已经落定。"),
        "rows": rows, "source": SOURCE, "established": False,
        "decision_status": "timing_conditions_pending",
    }


# ─────────────────────────────────────────────────────────────
# Main analyze function
# ─────────────────────────────────────────────────────────────
def analyze_qimen(layout: Dict[str, Any]) -> Dict[str, Any]:
    """
    奇门遁甲完整断事分析
    四盘体系 × 值符值使断法 × 用神取法 × 格局检测 × 应期推算
    """
    # 用神裁决与应期必须读取同一盘的宫层，不得在形成判断后才补门迫、空墓刑。
    # enrich_palace_layers 对缺失时柱保留未知，不用当前系统时间冒充起局时间。
    from .palace_layers import enrich_palace_layers
    enrich_palace_layers(layout)
    palaces = layout["palaces"]
    question = layout.get("question", "")
    purpose = layout.get("purpose", "")
    ck, has_classical = _load_classical()

    bamen_db  = ck["bamen"]
    jiuxing_db = ck["jiuxing"]
    bashen_db  = ck["bashen"]
    yanbo_db   = ck["yanbo"]

    enriched = []

    for p in palaces:
        star   = p.get("star", "")
        door   = p.get("door", "")
        deity  = p.get("deity", "")
        stem   = p.get("stem", "")
        palace_name = p.get("palace_name", "")
        gong_wx = _GONG_WX.get(palace_name, "")

        # Get classical data
        c_door  = bamen_db.get(door, {})
        c_star  = jiuxing_db.get(star, {})
        c_deity = bashen_db.get(deity, {})

        star_nature  = c_star.get("吉凶")  or ("吉" if star in ("天心","天辅","天任","天禽") else
                                                "次吉" if star == "天冲" else
                                                "凶" if star in ("天蓬","天芮","天柱") else "中")
        door_nature  = c_door.get("吉凶")  or ("大吉" if door in ("开门","休门","生门") else
                                                "大凶" if door == "死门" else
                                                "小凶" if door in ("伤门","惊门","杜门") else "中")
        deity_nature = c_deity.get("属性") or ("吉" if deity in ("值符","太阴","六合","九天","九地") else "凶")

        quality, score = _score_palace(star_nature, door_nature, deity_nature, stem, gong_wx)

        # Detailed classical notes (四盘三才合参)
        star_desc  = c_star.get("主象", star + "星")
        door_desc  = c_door.get("主象", door)
        deity_desc = c_deity.get("主象", deity + "神")
        star_kou   = c_star.get("临宫口诀", "")
        door_yanbo = c_door.get("烟波", "")

        # Star-door WX relationship (星克门/门克星)
        star_wx  = _XING_WX.get(star, "")
        door_wx  = _MEN_WX.get(door, "")
        sd_rel   = _wx_rel(star_wx, door_wx)
        sd_note  = ""
        if sd_rel == "克":
            sd_note = f"星克门（{star_wx}克{door_wx}）；仅列生克方向，未据此断用事吉凶"
        elif sd_rel == "被克":
            sd_note = f"门克星（{door_wx}克{star_wx}）；须分星门旺衰与所问用事"

        # Stem (奇仪) info
        stem_info = p.get("stem_info", "")
        if stem in ("乙", "丙", "丁"):
            qi_name = {"乙": "日奇", "丙": "月奇", "丁": "星奇"}
            stem_info += f"；地盘{stem}属三奇·{qi_name[stem]}，得使、门宫及刑墓另核"

        # Gong-door WX relationship
        gong_door_rel = _wx_rel(gong_wx, door_wx)

        # Full classical notes
        notes = f"【{star}】{star_desc} | 【{door}】{door_desc} | 【{deity}】{deity_desc}"
        if stem_info: notes += f" | {stem_info}"
        if sd_note:   notes += f"\n{sd_note}"
        if door_yanbo: notes += f"\n《烟波》：{door_yanbo}"
        if star_kou:   notes += f"\n口诀：{star_kou}"

        enriched.append({
            **p,
            "quality":       quality,
            "score":         score,
            "star_nature":   star_nature,
            "door_nature":   door_nature,
            "deity_nature":  deity_nature,
            "star_meaning":  star_desc,
            "door_meaning":  door_desc,
            "deity_meaning": deity_desc,
            "door_yanbo":    door_yanbo,
            "star_kou":      star_kou,
            "stem_info":     stem_info,
            "sd_rel":        (p.get("layers") or {}).get("sd_rel", ""),
            "star_door_relation": sd_note,
            "gong_wx":       gong_wx,
            "notes":         notes,
            "is_auspicious": quality in ("大吉", "吉", "小吉"),
            # Classical detail fields
            "star_detail":   c_star.get("断法", ""),
            "door_detail":   c_door.get("详解", ""),
            "door_yi":       c_door.get("宜", []),
            "door_ji":       c_door.get("忌", []),
            "deity_detail":  c_deity.get("断法", ""),
            "deity_renwu":   c_deity.get("人事", ""),
        })

    best  = [p for p in enriched if p["quality"] in ("大吉", "吉", "小吉")]
    worst = [p for p in enriched if p["quality"] in ("大凶", "凶")]

    # 合并原有星门关系与来源分列的格局；不冒称全套古法已经审定。
    patterns = _detect_patterns(layout, enriched, ck)
    
    # ─── 加入 calculate_qimen 的同源格局、位置及异说 ───
    layout_patterns = layout.get("patterns", []) or []
    def pattern_key(p):
        return (p.get('name'), p.get('position'), p.get('direction', ''), p.get('rule_variant', ''))
    existing_names = {pattern_key(p) for p in patterns}
    for ep in layout_patterns:
        if ep.get("name") and pattern_key(ep) not in existing_names:
            # 转换 severity → level 兼容前端
            sev = ep.get("severity", "")
            lv_map = {
                "auspicious_great": "大吉",
                "auspicious": "吉",
                "mixed": "吉凶参半",
                "inauspicious": "凶",
                "inauspicious_great": "大凶",
            }
            ep_norm = {
                "name": ep["name"],
                "level": lv_map.get(sev, ep.get("level", "平")),
                "severity": sev,
                "desc": ep.get("desc", ""),
                "kou": ep.get("kou", ep.get("source", "")),
                "source": ep.get("source", ""),
                **{key: ep[key] for key in ('source_url', 'source_note', 'rule_id', 'position', 'rule_variant', 'application_status') if key in ep},
                "direction": ep.get("direction", ""),
            }
            patterns.append(ep_norm)
            existing_names.add(pattern_key(ep))

    # 值符值使断法 (mark zhifu/zhishi)
    zhifu_palace  = next((p for p in enriched if p.get("is_zhifu")), None)
    zhishi_palace = next((p for p in enriched if p.get("is_zhishi")), None)
    zhifu_analysis = _analyze_zhifu_zhishi(enriched, ck)

    # 用神分析
    yong_shen = _analyze_yong_shen(enriched, question, ck, purpose,
                                   day_gan=layout.get("day_gan", "") or "",
                                   hour_gan=layout.get("hour_gan", "") or "",
                                   day_zhi=layout.get("day_zhi", "") or "", hour_zhi=layout.get("hour_dizhi", "") or "")

    # 用神落宫多维断语（门×星×神×旺衰×神煞），深化用神之断
    # 官司/胜负/寻人自有专断（日干vs时干/时干远近），故仅对门星神类用神合成。
    if yong_shen.get("topic") not in ("官司", "胜负", "寻人"):
        try:
            from core.qimen.yongshen_judgment import synthesize_yongshen_judgment
            _yp = next((p for p in enriched
                        if p.get("palace_name") == yong_shen.get("palace")), None)
            _yj = synthesize_yongshen_judgment(yong_shen, _yp, yong_shen.get("topic", ""))
            if _yj.get("paragraph"):
                yong_shen["judgment_dimensions"] = _yj["dimensions"]
                yong_shen["judgment"] = _yj["paragraph"]
                yong_shen["decision_model"] = _yj["decision_model"]
                yong_shen["diagnostic_quality"] = yong_shen.get("quality")
                yong_shen["quality"] = "条件合参"
                yong_shen["diagnostic_only"] = True
        except Exception:
            pass

    # 应期推算
    timing = _analyze_timing(zhifu_palace, zhishi_palace, ck, {**layout, "palaces": enriched})

    # Summary and advice
    summary = _build_summary_full(layout, best, worst, zhifu_analysis, patterns)
    advice  = _build_advice_full(layout, best, worst, patterns, zhifu_analysis, yong_shen)

    # Top 3 yanbo quotes relevant to current layout
    yanbo_notes = [x["口诀"] for x in ck.get("yanbo", [{}])[:3]] if ck.get("yanbo") else []

    return {
        **layout,
        "palaces":      enriched,
        "summary":      summary,
        "advice":       advice,
        "best_palaces": [p["palace_name"] for p in best],
        "worst_palaces":[p["palace_name"] for p in worst],
        "patterns":     patterns,
        "zhifu_analysis": zhifu_analysis,
        "yong_shen":    yong_shen,
        "timing":       timing,
        "yanbo_notes":  yanbo_notes,
        "has_classical": has_classical,
        "sibao_desc":   "天盘九星（天时）× 人盘八门（人和）× 地盘九宫（地利）× 神盘八神（神助）",
    }


def _build_summary_full(layout: Dict, best: List, worst: List,
                        zf: Dict, patterns: List) -> str:
    base = (f"当前为{layout.get('ju_type', '')}第{layout.get('ju_number', '')}局"
            f"（{layout.get('yuan', '')}）；盘层、取用与用事条件分别分析。")
    if patterns:
        base += " 检出结构：" + "、".join(f"【{p['name']}】" for p in patterns) + "。"
    return base + "结构名称和宫位诊断标签不直接决定全事成败。"


def _build_advice_full(layout: Dict, best: List, worst: List, patterns: List,
                        zf: Dict, ys: Dict) -> str:
    parts = []
    if ys.get("topic"):
        parts.append(f"所问{ys['topic']}：{ys.get('name', '取用待核')}，落{ys.get('palace') or '待定位'}。")
    decision = ys.get("decision_model") or {}
    if decision.get("reason"):
        parts.append(decision["reason"])
    for item in ys.get("judgment_dimensions", []):
        if item.get("text"):
            parts.append(f"{item.get('dim', '条件')}：{item['text']}")
    if decision.get("unresolved_conditions"):
        parts.append("继续核验：" + "；".join(decision["unresolved_conditions"]))
    parts.append("各宫按具体用事、主客、空墓刑迫及制化逐项合参；不把列表第一宫称为最佳，也不以伏吟、反吟一名概断万事。")
    return " ".join(parts)

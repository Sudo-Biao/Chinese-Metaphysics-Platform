"""奇门用神落宫断语合成器
————————————————————————————————————————————————————————————
将用神所落之宫的「门 × 星 × 神 × 旺衰 × 神煞」断料，按所测之事(topic)
合成多维具体断语（得地/门应/星助/神应/神煞/综合），使用神之断由泛论
（仅principle）深化到阳宅三要级之多维断语。

数据全部取自排盘已富集之宫层字段（door_yi/door_ji/door_detail/star_detail/
deity_detail/door_nature/star_nature/deity_nature/gong_wx/sd_rel），
不另造数据，只作组合与对口判断。
"""
from typing import Dict, Any, List, Optional

# 用神五行（门/星/神）——与 analyzer 同源
_MEN_WX = {"开门": "金", "惊门": "金", "休门": "水", "生门": "土",
           "死门": "土", "伤门": "木", "杜门": "木", "景门": "火"}
_XING_WX = {"天蓬": "水", "天芮": "土", "天冲": "木", "天辅": "木", "天禽": "土",
            "天心": "金", "天柱": "金", "天任": "土", "天英": "火"}
_WX_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
_WX_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

# 各用事所喜之门（对口则吉、相左则力减）
_TOPIC_FIT_DOOR = {
    "求财": ("生门", "开门"), "事业": ("开门", "生门"), "出行": ("开门", "生门", "休门"),
    "婚姻": ("休门", "生门"), "感情": ("休门", "生门"), "谋事": ("开门", "生门", "休门"),
    "学业": ("景门", "开门"), "健康": ("生门", "休门", "开门"),
}
# 各用事最忌之门
_TOPIC_BAD_DOOR = {
    "求财": ("死门", "伤门"), "事业": ("死门", "伤门"), "出行": ("死门", "惊门"),
    "婚姻": ("死门", "伤门", "绝"), "感情": ("死门", "伤门"), "谋事": ("死门",),
    "学业": ("死门", "伤门"), "健康": ("死门", "伤门", "惊门"),
}


def _wx_relation(a: str, b: str) -> str:
    """a 对 b 之五行关系（a 为用神、b 为宫）。"""
    if not a or not b:
        return ""
    if a == b:
        return "比和"
    if _WX_KE.get(b) == a:
        return "宫克用神"       # 用神受制
    if _WX_SHENG.get(b) == a:
        return "宫生用神"       # 用神得生
    if _WX_KE.get(a) == b:
        return "用神克宫"       # 用神耗力制宫
    if _WX_SHENG.get(a) == b:
        return "用神生宫"       # 用神泄气
    return ""


def synthesize_yongshen_judgment(yong_shen, yong_palace, topic):
    """用神身份先于五行；宫内各层保留相反条件，不平均为事件结果。"""
    from .purpose_analysis import PURPOSE_LOGIC
    from core.constants import TIANGAN_WUXING
    if not yong_palace:
        return {"dimensions": [], "paragraph": "", "decision_model": {
            "type": "conditional_rule_graph", "status": "not_located", "status_label": "取用对象尚未定位",
            "established": False, "unresolved_conditions": ["核取用对象是否入盘，不能自动改取吉门"]}}
    spec = PURPOSE_LOGIC.get(topic, {}).get("yong_shen") or {}
    typ = yong_shen.get("type") or spec.get("type") or "door"
    marker = yong_shen.get("marker") or spec.get("marker") or yong_palace.get("door", "")
    field = {"star": "star", "door": "door", "deity": "deity", "stem": "di_pan"}.get(typ)
    matched = bool(field and marker and marker in str(yong_palace.get(field, "")))
    tables = {"door": _MEN_WX, "star": _XING_WX, "stem": TIANGAN_WUXING}
    use_wx = tables.get(typ, {}).get(marker, "") if matched else ""
    if typ == "stem" and matched and yong_shen.get("element_stem"):
        use_wx = TIANGAN_WUXING.get(yong_shen["element_stem"], "")
    # 八神五行归属有异法：未指定版本的神不借同宫门/星的五行顶替。
    gong_wx = yong_palace.get("gong_wx") or {1:"水", 2:"土", 3:"木", 4:"木", 5:"土", 6:"金", 7:"金", 8:"土", 9:"火"}.get(yong_palace.get("position"), "")
    relation = _wx_relation(use_wx, gong_wx)
    palace = yong_palace.get("palace_name", "")
    door, star, deity = (yong_palace.get(k, "") for k in ("door", "star", "deity"))
    layers = yong_palace.get("layers") or {}
    dims = []
    if relation:
        dims.append({"dim": "得地旺衰", "text": f"取用{marker}（{use_wx}）落{palace}（{gong_wx}）：{relation}。此为宫用生克，未代替月令旺衰或断成败。"})
    fit = door in _TOPIC_FIT_DOOR.get(topic, ())
    bad = door in _TOPIC_BAD_DOOR.get(topic, ())
    dims.append({"dim": "门户对口", "text": f"同宫{door}：" + ("在本事支持门类中" if fit else "在本事制约门类中" if bad else "须按所问事项辨其作用") + "；不是取用星神本身。"})
    dims.append({"dim": "星辰助应", "text": f"同宫九星{star}；星宫关系{layers.get('star_vs_gong', '未核')}。九星得时另核，不因本性吉凶推定旺衰。"})
    season = layers.get("star_season") or {}
    if season.get("available"):
        comparison = "；".join(f"{r['source']}为{r['state']}" for r in season["variants"])
        dims.append({"dim": "九星得时分法", "text": f"{star}属{season['star_wuxing']}，实际节气月支{season['month_branch']}属{season['month_wuxing']}：{comparison}。{season['note']}"})
    dims.append({"dim": "八神临应", "text": f"同宫八神{deity}，与取用对象及主客位置合参，不按标签累计成败分。"})
    opposing = []
    missing = []
    for key, label in (("men_po", "门迫"), ("gong_ke_men", "宫克门"), ("ru_mu", "入墓"),
                       ("ji_xing", "击刑"), ("kong", "旬空")):
        if key not in layers:
            missing.append(label + "尚无宫层数据")
        elif layers[key] is None:
            missing.append(label + "本法尚未核定：" + (layers.get('tomb_scope', '') if key == 'ru_mu' else '须补足所用时柱或版本条件，不以未知当作未发生'))
        elif layers[key]:
            opposing.append(label)
    for flag in layers.get("flags", []):
        dims.append({"dim": "奇仪神煞", "text": str(flag.get("type", "")) + "：" + str(flag.get("desc", ""))})
    if bad:
        opposing.append("门户与本事相左")
    if not matched:
        missing.insert(0, "指定取用对象与所给宫位不符")
    if typ == "deity" and not use_wx:
        missing.append("八神五行所属版本未指定，不借门五行代替")
    status = "identity_mismatch" if not matched else "constrained" if opposing else "conditions_pending"
    label = "取用对象须重核" if not matched else "取用受制·逐项核制化" if opposing else "取用已定位·合参时位条件"
    verdict = label + "。" + (f"牵制为{'、'.join(opposing)}；" if opposing else "") + f"用{marker}落{palace}，不以同宫吉门吉星抵消未解条件。"
    if topic in ("健康", "疾病"):
        verdict += "此为传统取象记录，不能据盘面确定病情、诊疗方案或就医方向。"
    decision = {"type": "conditional_rule_graph", "status": status, "status_label": label,
                "reason": verdict, "established": False, "score_decides": False,
                "identity": {"type": typ, "marker": marker, "matched": matched, "wuxing": use_wx},
                "supporting_conditions": [f"{marker}落{palace}", relation] if relation else [f"{marker}落{palace}"],
                "opposing_conditions": opposing, "unresolved_conditions": missing,
                "limitations": ["宫用五行不等于当令；主客、用事与全局动静仍分别核验"]}
    return {"dimensions": dims, "paragraph": "综断：" + verdict + " " + "；".join(d["text"] for d in dims),
            "decision_model": decision}

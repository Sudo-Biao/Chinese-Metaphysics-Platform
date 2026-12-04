"""
core/qimen/synthesis.py
=======================
奇门遁甲·用神力量综合推理链（子模块互助集成层）。

仿八字/紫微 synthesis：奇门诸子模块（用神落宫吉凶、星门神三盘、干仪关系、
门宫生克旺衰、值符值使关系、格局）原各自成断，本引擎汇于一条可见推理链——
以用神落宫立基，叠加星门神之吉凶、干仪之利主利客、门宫生克之旺衰、值符值使
之生克、格局之成破，每因子标【来源模块·利/害/中·权重】，合成「用神力量评定」。
"""
from __future__ import annotations
from typing import Dict, Any, List

# 八门五行
_DOOR_WX = {
    "休门": "水", "生门": "土", "伤门": "木", "杜门": "木",
    "景门": "火", "死门": "土", "惊门": "金", "开门": "金",
}
_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
_KE = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}


def _men_wangshuai(door_wx, gong_wx):
    """门五行于宫五行之旺衰。返回 (label, polarity, weight)。"""
    if not door_wx or not gong_wx:
        return "平", "中", 0
    if door_wx == gong_wx:
        return "比和得地·旺", "利", 1
    if _SHENG.get(gong_wx) == door_wx:        # 宫生门
        return "宫生门·相", "利", 1
    if _SHENG.get(door_wx) == gong_wx:        # 门生宫（泄）
        return "门泄于宫·休", "害", -1
    if _KE.get(gong_wx) == door_wx:           # 宫克门
        return "宫克门·囚", "害", -1
    if _KE.get(door_wx) == gong_wx:           # 门克宫
        return "门克宫·有力", "中", 0
    return "平", "中", 0


def _nature_pol(nature):
    if not nature:
        return "中", 0
    if "大吉" in nature:
        return "利", 2
    if "吉" in nature:
        return "利", 1
    if "大凶" in nature:
        return "害", -2
    if "凶" in nature:
        return "害", -1
    return "中", 0


def synthesize_yongshen_force(chart):
    from .yongshen_judgment import synthesize_yongshen_judgment
    ys = chart.get("yong_shen") or {}
    if not ys:
        return {"available": False}
    palace = next((p for p in chart.get("palaces", []) if p.get("palace_name") == ys.get("palace")), None)
    if not palace:
        return {"available": False}
    judgment = synthesize_yongshen_judgment(ys, palace, ys.get("topic", ""))
    decision = judgment["decision_model"]
    factors = [{"module": d["dim"], "factor": d["dim"], "polarity": "中", "weight": 0, "note": d["text"]}
               for d in judgment["dimensions"]]
    return {"available": True, "topic": ys.get("topic", ""), "yongshen_palace": ys.get("palace", ""),
            "factors": factors, "composite_score": None, "composite_label": decision["status_label"],
            "composite_desc": decision["reason"], "chain_text": judgment["paragraph"],
            "diagnostic_only": True, "decision_model": decision}

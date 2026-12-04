"""择日多视角复用同一条件记录，不在展示层重新计算吉凶。"""
from typing import Dict, Any


def build_perspectives(result: Dict[str, Any]) -> Dict[str, Any]:
    best = result.get("best_days") or []
    if not best:
        return {"available": False}
    top = best[0]
    purpose = result.get("purpose", "")
    decision = top.get("selection_decision") or {}
    def lens(id_, title, icon, modules, text):
        return {"id": id_, "title": title, "icon": icon, "modules": modules, "text": text}
    lenses = [lens("topday", "优先候选", "日", ["建除黄道宜忌", "条件推理链"],
        top.get("date", "") + "（" + top.get("ganzhi", "") + "）：" +
        decision.get("reason", "缺少条件裁决，不能由分数确定可用。"))]
    shas = "历表吉神：" + "、".join(top.get("ji_shen") or []) + "；凶煞：" + "、".join(top.get("xiong_sha") or [])
    peng = "；".join(str(top[k]) for k in ("peng_zu_gan", "peng_zu_zhi") if top.get(k))
    lenses.append(lens("shensha", "神煞值日", "煞", ["吉神", "凶煞", "彭祖百忌"],
        shas + "。彭祖百忌录文：" + peng + "。保留历表原文；单个神名或数量不是制化完成的证据。"))
    positions = "、".join(label + str(top[key]) for key, label in
        (("xi_shen", "喜神"), ("cai_shen", "财神"), ("fu_shen", "福神"), ("yang_gui", "阳贵")) if top.get(key))
    lenses.append(lens("fangwei", "方位资料", "方", ["三煞", "喜财福神方", "胎神"],
        "年三煞山方：" + str(result.get("three_killings", "未提供")) + "；历表方位：" + positions +
        "；胎神录文：" + str(top.get("tai_shen", "未提供")) +
        "。山方另按实际用事核验，不将这些记录直接变成婚嫁坐向要求、孕期禁令或医疗建议。"))
    month_rule = decision.get("month_break_condition") or {}
    lenses.append(lens("chong", "冲合与旬空记录", "冲", ["日支冲", "旬空", "岁破月破"],
        "历表日冲：" + str(top.get("chong", "未提供")) + "；旬空：" + str(top.get("xun_kong", "未提供")) +
        "。" + month_rule.get("note", "月破具体分支未提供。") +
        " 日支冲太岁为本项目保守过滤，不能用山方段落冒充全部用事的日法。"))
    lenses.append(lens("month", "全月筛选", "月", ["吉日分布", "忌避之日"],
        f"候选 {len(result.get('auspicious_days') or [])} 日，剔除或忌用 {len(result.get('inauspicious_days') or [])} 日。"
        "其余按待复核或条件相杂保留；数量不代表本月吉凶。"))
    pz = result.get("personalization") or {}
    if pz.get("available"):
        profile = pz.get("profile") or {}
        text = "本命日支" + profile.get("day_zhi", "") + "；取用各分路单列，不把未决用神写成空白答案。"
        text += "个人过滤后候选：" + ("、".join(d.get("date", "") for d in pz.get("personal_best", [])) or "暂无") + "。"
        text += "本命关系只增加需核条件，不用加减分把原否决日期重新推荐。"
    else:
        text = "本次未提供个人完整条件；先呈现本事筛选，不凭生肖或单个日冲直接断个人可用。"
    lenses.append(lens("personal", "个人配合", "人", ["本命用神冲克", "择时建议"], text))
    return {"available": True, "purpose": purpose, "lenses": lenses,
            "coverage": {m: row["title"] for row in lenses for m in row["modules"]}}

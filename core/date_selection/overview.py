"""择日总览消费 selector 的条件裁决，不另按分数或日期数量定吉凶。"""
from typing import Dict, Any


def synthesize_overview(result: Dict[str, Any]) -> Dict[str, Any]:
    best = result.get("best_days") or []
    ausp = result.get("auspicious_days") or []
    purpose = result.get("purpose", "所择之事")
    top = best[0] if best else None
    decision = (top or {}).get("selection_decision") or {}
    paras = [{"title": "月令节气", "text":
        "本月节气：" + "、".join(result.get("month_jieqi") or []) +
        "。日表逐日取 UTC+8 零点的节气月支；月中代表月支" + result.get("month_zhi", "") +
        "不能概括整个月，交节当天须分时核对。"}]
    if top:
        paras.append({"title": "首选吉日", "text":
            f"引擎优先候选：{top.get('date', '')}（{top.get('ganzhi', '')}），"
            f"{top.get('officer', '')}日、{top.get('star', '')}宿。"
            + decision.get("reason", "条件记录未提供，不能由排序推定可用。")})
        supports = [x.get("factor", "") for x in decision.get("supports", [])]
        opposes = [x.get("factor", "") for x in decision.get("opposes", [])]
        paras.append({"title": "成立与制约", "text":
            "已记录支持：" + ("、".join(supports) or "未列") +
            "；已记录制约：" + ("、".join(opposes) or "未列") +
            "。是否已制化须核具体规则，未列不等于没有。"})
    else:
        paras.append({"title": "首选吉日", "text": "当前条件下没有进入候选池的日期；不自动放宽否决条件，也不据此断整个月凶。"})
    others = [d for d in ausp if not top or d.get("date") != top.get("date")]
    if others:
        paras.append({"title": "次吉可选", "text": "其余候选：" +
            "、".join(d.get("date", "") for d in others) + "。这些是规则筛选结果，不是成功概率排序。"})
    rejected = result.get("inauspicious_days") or []
    if rejected:
        paras.append({"title": "忌避之日", "text": "未进入候选的日期及理由：" + "；".join(
            d.get("date", "") + "：" + (d.get("selection_decision") or {}).get("reason", "原因待核")
            for d in rejected) + "。",
            "intro": "未进入候选的日期及理由，逐日列示；不自动放宽否决条件。",
            "items": [{"title": d.get("date", ""),
                       "text": (d.get("selection_decision") or {}).get("reason", "原因待核")}
                      for d in rejected]})
    if result.get("three_killings"):
        paras.append({"title": "三煞方位", "text": "年三煞山方记录：" + str(result["three_killings"]) +
            "。这是另层空间资料，修造、动土、造葬等相应事项才进一步核山方，不能直接变成婚嫁等全部用事的坐向门槛。"})
    pz = result.get("personalization") or {}
    if pz.get("available"):
        profile = pz.get("profile") or {}
        dates = "、".join(d.get("date", "") for d in pz.get("personal_best", []))
        paras.append({"title": "个人配合", "text":
            "本命日支" + profile.get("day_zhi", "") + "；取用按调候、月令格局、扶抑分别核验。"
            + ("个人关系过滤后候选：" + dates if dates else "本次没有通过个人关系过滤的候选")
            + "。未决取用不补成某一五行；日支相合也不保证本事成立。"})
    tone = f"本期有 {len(ausp)} 个引擎候选；须核本事条件、实际用时与未解决分支。" if ausp else "当前无合资格候选；先核输入和具体否决原因，不把空集解释为整月吉凶。"
    paras.append({"title": "选期总评", "text": tone})
    return {"available": True, "headline": f"{purpose}·本期候选{len(ausp)}天",
            "quality": "中", "diagnostic_only": True, "selection_decision": decision,
            "purpose": purpose, "good_count": len(ausp),
            "top_date": (top or {}).get("date", ""), "top_ganzhi": (top or {}).get("ganzhi", ""),
            "top_score": (top or {}).get("diagnostic_score", (top or {}).get("score", "")),
            "verdict_line": tone, "paragraphs": paras}

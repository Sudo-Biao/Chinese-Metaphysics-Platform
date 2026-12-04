"""择日综合说明：已算日期、具体筛选条件、个人关系与山方分层。"""
from collections import Counter
from typing import Dict, Any
from core.answer_contract import finalize_master_synthesis


def build_date_master_synthesis(result: Dict[str, Any]) -> Dict[str, Any]:
    days = result.get("all_days") or []
    if not days:
        return {"available": False}
    purpose = result.get("purpose", "")
    best = result.get("best_days") or []
    counts = Counter((d.get("selection_decision") or {}).get("eligibility", "unknown") for d in days)
    candidate_count = counts["preferred"] + counts["candidate"]
    labels = {"preferred": "优先候选", "candidate": "候选", "reject": "剔除",
              "avoid": "本事忌项", "review": "待复核", "mixed": "条件相杂", "unknown": "未提供"}
    dims = [{"dim": "月令丰歉", "quality": "中", "verdict":
             "本期筛选分布：" + "、".join(f"{labels.get(k, '未分类')}{n}日" for k, n in counts.items()) +
             "。数量仅表示筛选分布，不用比例判本月吉凶。"}]
    dims.append({"dim": "当下", "quality": "中", "verdict":
        "当下用时：本次查看 " + str(days[0].get("date", "")) + " 至 " + str(days[-1].get("date", ""))
        + " 的逐日记录，不以查询机器的当前时辰替代所选日期。交节日须以实际办事时刻复核。"})
    annotated = [d for d in days if (d.get("shensha_purpose") or {}).get("available")]
    if annotated:
        rows = [d["shensha_purpose"] for d in annotated]
        supported = [d["date"] for d in annotated if d["shensha_purpose"].get("support")]
        opposed = [d["date"] for d in annotated if d["shensha_purpose"].get("against")]
        positive = list(dict.fromkeys(t for r in rows for t in r.get("positive_terms", [])))
        negative = list(dict.fromkeys(t for r in rows for t in r.get("negative_terms", [])))
        text = f"「{purpose}」按《协纪》卷十一对应专条核对。原条宜列：" + "、".join(positive)
        text += "；原条忌列：" + "、".join(negative) + "。"
        text += "宜项命中日期：" + ("、".join(supported) or "无") + "。忌项命中日期：" + ("、".join(opposed) or "无") + "。"
        text += "同日可同时命中宜忌，尚须同临情力制化；这些日期不是最终最宜或最凶日，不由净分二次排名。"
        dims.append({"dim": "神煞总论", "quality": "中", "verdict": text,
                     "support_dates": supported, "against_dates": opposed,
                     "positive_terms": positive, "negative_terms": negative, "diagnostic_only": True})
    if best:
        dims.append({"dim": "通用首选", "quality": "中", "verdict": "引擎候选：" + "；".join(
            d.get("date", "") + "（" + d.get("ganzhi", "") + "）：" +
            (d.get("selection_decision") or {}).get("reason", "规则未提供") for d in best) + "。"})
    pz = result.get("personalization") or {}
    if pz.get("available"):
        profile = pz.get("profile") or {}
        pb = pz.get("personal_best") or []
        dims.append({"dim": "个人首选", "quality": "中", "verdict":
            "日支" + profile.get("day_zhi", "") + "参与关系核查；调候、格局与扶抑取用分别保留。"
            + ("过滤后候选：" + "、".join(d.get("date", "") for d in pb) if pb else "当前没有通过个人过滤的候选")
            + "。个人合冲不覆盖原筛选否决，未决取用不补成固定五行。"})
    month_rows = [(d.get("date", ""), (d.get("selection_decision") or {}).get("month_break_condition") or {})
                  for d in days if d.get("is_month_breaker")]
    if month_rows:
        dims.append({"dim": "月破分支", "quality": "中", "verdict": "；".join(
            date + "：" + rule.get("note", "具体条件未提供") for date, rule in month_rows)})
    scope = (result.get("methodology") or {}).get("purpose_scope") or {}
    if result.get("three_killings"):
        dims.append({"dim": "山方另核", "quality": "中", "verdict":
            "年三煞方位：" + str(result["three_killings"]) + "。" + scope.get("note",
            "山方规则不自动作为全部用事的坐向要求；缺实测资料不作空间裁决。")})
    heading = f"为「{purpose}」筛出 {candidate_count} 个引擎候选；逐日说明成立、否决与未决条件。"
    advice = "先核所问用事及实际用时，再核各候选具体条件；个人与空间资料只在相应方法需要时补充。"
    return finalize_master_synthesis({
        "available": True, "headline": heading, "overall_quality": "中",
        "diagnostic_only": True, "decision_model": {"status_label": "按用事条件筛选，候选不等于最终可用",
            "established": False, "candidate_count": candidate_count, "score_decides": False},
        "purpose": purpose, "dimension_verdicts": dims, "methodology": result.get("methodology") or {},
        "integrated_paragraphs": [heading] + [d["verdict"] for d in dims],
        "master_advice": advice,
    }, "date", purpose)

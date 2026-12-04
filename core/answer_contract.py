"""统一的结构化解答协议。

排盘事实与用户答案必须分层：算法先给出确定性事实，本模块只把已经存在的
``master_synthesis`` 结论整理成直接、可执行、可追溯的答案，不重新起盘，也不
创造新的吉凶。这样既避免“只有推理、没有回答”，也避免 AI 越权改写结论。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


_MODULE_LABEL = {
    "bazi": "八字",
    "ziwei": "紫微斗数",
    "liuyao": "六爻",
    "qimen": "奇门遁甲",
    "xuankong": "玄空飞星",
    "yangzhai": "阳宅三要",
    "date": "择日",
}

_DECISION_LABELS = {
    "event": {"吉": "可以推进", "中": "有条件推进", "平": "有条件推进", "凶": "暂不建议推进"},
    "profile": {"吉": "整体优势较明显", "中": "优势与风险并存", "平": "整体较平衡", "凶": "当前风险项较突出"},
    "house": {"吉": "整体可用", "中": "调整后可用", "平": "调整后可用", "凶": "不宜直接采用当前方案"},
    "date": {"吉": "本期有可用日期", "中": "可用日期有限，须按条件筛选", "平": "须按条件筛选", "凶": "本期不宜勉强择用"},
}

_MODE = {
    "bazi": "profile", "ziwei": "profile", "liuyao": "event", "qimen": "event",
    "xuankong": "house", "yangzhai": "house", "date": "date",
}

_LIMITATIONS = {
    "bazi": ["结果依赖出生日期、时辰、历法及真太阳时输入；时辰不确定时不宜作细节断定。"],
    "ziwei": ["结果依赖出生时辰、历法转换与所采用的紫微流派；跨流派结论不应混为唯一标准。"],
    "liuyao": ["一卦只回答一次明确问题；问题、起卦时刻或起卦方式改变时，应重新起卦。"],
    "qimen": ["定局、盘层和断法按本次方法声明分别核对；所选方法的实现不等于全部流派或历史历法均已完成。"],
    "xuankong": ["理气结果必须结合实际坐向度数、建宅/入伙时间和现场峦头；未勘察现场时不能作工程决策。"],
    "yangzhai": ["门、主、灶方位必须以实际测量为准；本结果不能替代建筑、消防和结构安全评估。"],
    "date": ["择日评分是本项目对多套传统规则的合成权重，并非所有流派共同认可的唯一排序。"],
}

_SAFETY = "本解答用于传统文化研究与娱乐参考，不构成医疗、法律、财务、投资或其他专业建议。"


def _clean(text: Any, limit: Optional[int] = 180) -> str:
    value = " ".join(str(text or "").split())
    return value[:limit] if limit is not None else value


def _dimensions(ms: Dict[str, Any]) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    for raw in ms.get("dimension_verdicts", []) or []:
        if not isinstance(raw, dict):
            continue
        name = _clean(raw.get("domain") or raw.get("dim"), 24)
        # A late condition/exception must not disappear from the evidence card.
        fact = _clean(raw.get("verdict"), None)
        if name and fact:
            out.append({"dimension": name, "quality": raw.get("quality", "中"), "fact": fact})
    return out


def _confidence(module: str, evidence: List[Dict[str, str]]) -> Dict[str, Any]:
    # More engine paragraphs do not establish evidence completeness. There is
    # no calibrated denominator or expert rating; preserve the API key without
    # inventing a score from the number of dimensions.
    return {
        "level": "未评定",
        "score": None,
        "evidence_count": len(evidence),
        "method": "structural_inventory_not_scored",
        "meaning": "表示结构化证据项数量；未据此评定完整度、专业正确性或预测概率。",
    }


def build_structured_answer(ms: Dict[str, Any], module: str,
                            question: Optional[str] = None) -> Dict[str, Any]:
    """从 master_synthesis 构造统一答案，不改变其中任何吉凶判断。"""
    evidence = _dimensions(ms)
    quality = ms.get("overall_quality", "中")
    mode = _MODE.get(module, "event")
    decision = _DECISION_LABELS[mode].get(quality, _DECISION_LABELS[mode]["中"])
    conditional_profile = ms.get("diagnostic_only") is True
    if conditional_profile:
        decision = (ms.get("decision_model") or {}).get("status_label") or "按本盘条件分别合参，尚不作最终定格"
    headline = _clean(ms.get("headline"), 220)
    qtext = _clean(question or ms.get("question") or ms.get("purpose"), 100)

    if qtext and mode == "event":
        direct = f"关于“{qtext}”：{decision}。{headline}"
    elif qtext and mode == "date":
        direct = f"针对“{qtext}”：{decision}。{headline}"
    else:
        direct = f"{decision}。{headline}"

    positives = [e for e in evidence if e["quality"] == "吉"]
    risks = [e for e in evidence if e["quality"] == "凶"]
    timing = [e["fact"] for e in evidence if any(k in e["dimension"] for k in ("应期", "运程", "行运", "流年", "流月", "当下"))]

    # 各模块的“答案焦点”不同：择日必须报日期、奇门必须报方位、六爻必须报成败
    # 与应期，命理盘则应指出最强项和首要风险。仍只摘录既有维度，不另造判断。
    if module == "date":
        pick = next((e for e in evidence if e["dimension"] in ("个人首选", "通用首选")), None)
        if pick:
            direct = f"针对“{qtext or '所择之事'}”：{decision}。{pick['fact']}"
    elif module == "qimen":
        direction = next((e for e in evidence if "方位" in e["dimension"]), None)
        if direction:
            direct += f" 方位取舍：{direction['fact']}"
    elif module == "liuyao" and timing:
        direct += f" 时机判断：{timing[0]}"
    elif module in ("bazi", "ziwei") and not conditional_profile:
        best = positives[0] if positives else None
        risk = risks[0] if risks else None
        if best:
            direct += f" 支持条件包括{best['dimension']}；"
        if risk:
            direct += f"制约条件包括{risk['dimension']}。"
    elif module in ("xuankong", "yangzhai") and risks:
        direct += f" 使用前应先处理{risks[0]['dimension']}。"

    actions: List[Dict[str, str]] = []
    advice = _clean(ms.get("master_advice"), 220)
    if advice:
        actions.append({"priority": "首要", "action": advice, "reason": "来自综合论断的总建议"})
    for e in ([] if conditional_profile else positives[:2]):
        actions.append({"priority": "利用", "action": f"优先利用“{e['dimension']}”所示有利条件。", "reason": e["fact"]})
    if not actions:
        actions.append({"priority": "首要", "action": "先补充关键输入，再作决定。", "reason": "当前结构化证据不足"})

    avoid = [{"risk": e["dimension"], "action": "核对本模块的成立、制约与作用条件，不能据单项标签下事件结论。" if conditional_profile else "在该风险解除或降低前，不作不可逆决定。", "reason": e["fact"]}
             for e in risks[:3]]
    if not avoid and quality == "凶":
        avoid.append({"risk": "整体风险", "action": "暂缓重大或不可逆行动。", "reason": headline})

    methodology = ms.get('methodology') or {}
    method_limits = methodology.get('limitations', []) if isinstance(methodology, dict) else []
    limitations = list(dict.fromkeys(_LIMITATIONS.get(module, []) +
                                    [value for value in method_limits if isinstance(value, str)] + [_SAFETY]))
    return {
        "schema_version": "1.0",
        "available": True,
        "module": module,
        "module_label": _MODULE_LABEL.get(module, module),
        "question": qtext,
        "verdict": decision,
        "quality": quality,
        "direct_answer": direct,
        "confidence": _confidence(module, evidence),
        "evidence": evidence,
        "actions": actions[:4],
        "avoid": avoid,
        "timing": timing[:4],
        "limitations": limitations,
        "methodology": methodology,
        "answer_source": "deterministic_engine",
    }


def finalize_master_synthesis(ms: Dict[str, Any], module: str,
                               question: Optional[str] = None) -> Dict[str, Any]:
    """补齐通用标签并挂载结构化答案。"""
    if not isinstance(ms, dict) or not ms.get("available"):
        return ms
    for dv in ms.get("dimension_verdicts", []) or []:
        if isinstance(dv, dict):
            label = dv.get("domain") or dv.get("dim")
            if label:
                dv.setdefault("domain", label)
                dv.setdefault("dim", label)
    ms["answer"] = build_structured_answer(ms, module, question)
    return ms


def validate_structured_answer(answer: Dict[str, Any]) -> List[str]:
    """供契约测试和 CI 使用。"""
    errors: List[str] = []
    if not isinstance(answer, dict) or not answer.get("available"):
        return ["answer 不可用"]
    for key in ("direct_answer", "verdict", "confidence", "evidence", "actions", "limitations"):
        if key not in answer:
            errors.append(f"answer 缺字段 {key}")
    if not _clean(answer.get("direct_answer")):
        errors.append("answer.direct_answer 为空")
    if not isinstance(answer.get("evidence"), list) or not answer.get("evidence"):
        errors.append("answer.evidence 须为非空 list")
    if not isinstance(answer.get("actions"), list) or not answer.get("actions"):
        errors.append("answer.actions 须为非空 list")
    return errors

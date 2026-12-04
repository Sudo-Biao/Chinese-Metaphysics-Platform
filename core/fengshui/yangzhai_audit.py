"""审核门主灶、命起游年和实际输入，不将某方凶名转换为疾病或迁居结论。"""
def audit_consistency(result):
    if not result or not result.get("decision"):
        return {"available": False}
    findings = []
    decision = result["decision"]
    classical_case = decision.get('classical_case')
    if result.get("score") is not None:
        findings.append({"id": "weighted_grade", "severity": "矛盾", "title": "三要条件残留加权等级",
                         "modules": ["三要"], "detail": "门主灶三关系应逐项保留。", "suggestion": "不能用总分补偿相反条件。"})
    mm = result.get("mingua_match") or {}
    if mm.get("available"):
        findings.append({"id": "person_layer_separate", "severity": "提示", "title": "命起游年独立参照",
                         "modules": ["三要", "命卦"], "detail": mm.get("summary", ""),
                         "suggestion": "不同起卦基点不互相覆盖；核年界与实测位置，不能只数吉方。"})
    for item in decision.get("relations", []):
        if item.get("has_control"):
            findings.append({"id": "relation_control_" + item["label"], "severity": "提示",
                             "title": item["label"] + "有相克关系", "modules": ["三要"],
                             "detail": item["judgment"], "suggestion": classical_case['reason'] if classical_case
                             else "具体门主灶专局另核，不以同组或某星数目抵消。"})
    if classical_case:
        findings.append({'id': 'complete_case_matched', 'severity': '提示', 'title': '完整专局已对应输入',
                         'modules': ['三要', '原典专条'], 'detail': classical_case['reason'],
                         'suggestion': classical_case['source_limit'], 'source': classical_case['source']})
    findings.append({"id": "site_scope", "severity": "提示", "title": "主与层进需实测",
                     "modules": ["输入定位"], "detail": "主为宅内高大主体；院落层进不等于现代住宅楼层。",
                     "suggestion": "结合实测立极及高低前后核验；不能只凭输入标签作施工建议。"})
    counts = {s: sum(f["severity"] == s for f in findings) for s in ("矛盾", "注意", "提示")}
    return {"available": True, "summary": counts, "findings": findings, "clean": counts["矛盾"] == 0,
            "verdict": "字段一致性已核对；实地定位、专局制化与全书校勘另行核验。"}

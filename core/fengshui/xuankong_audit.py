"""审核条件与输出是否一致；不在审核层重新宣判丁财或建议风水施工。"""
def audit_consistency(chart):
    if not chart or not chart.get("verdict"):
        return {"available": False}
    findings = []
    syn = chart.get("zhaiyun_synthesis") or {}
    decision = syn.get("decision") or {}
    if decision.get("established") and not (chart.get("luantou_summary") or {}).get("site_verified"):
        findings.append({"id": "site_evidence_missing", "severity": "矛盾", "title": "缺少现场证据却定宅运",
                         "modules": ["形理合参"], "detail": "没有实测砂水，却将宅盘条件标为成立。", "suggestion": "恢复排布事实与现场判断的边界，补充实测资料。"})
    if syn.get("diagnostic_only") and syn.get("composite_score") is not None:
        findings.append({"id": "score_still_decides", "severity": "矛盾", "title": "条件模型残留总分",
                         "modules": ["宅运合参"], "detail": "条件汇总与总分同时作为结论。", "suggestion": "核对是否存在旧分数覆盖。"})
    patterns = chart.get("special_patterns") or []
    for p in patterns:
        if "五黄" in p.get("name", ""):
            findings.append({"id": "wuhuang", "severity": "提示", "title": p["name"], "modules": ["星盘结构"],
                             "detail": "保留五黄实际落点及元运；不据标签本身定灾。",
                             "suggestion": "逐宫核原盘与年、月叠星及现场动静，不能由同名吉格抵消。"})
    findings.append({"id": "structure_not_remedy", "severity": "提示", "title": "盘内结构不等于救应成立",
                     "modules": ["特殊结构", "峦头"], "detail": "三般卦、合十等结构与成局、得用及救应分别核验。",
                     "suggestion": "保存入中星、同元龙、顺逆和实地砂水证据；未核定时不升级为宜居。"})
    count = {severity: sum(f["severity"] == severity for f in findings) for severity in ("矛盾", "注意", "提示")}
    return {"available": True, "findings": findings, "summary": count, "clean": count["矛盾"] == 0,
            "verdict": "仅完成跨字段一致性核对；不代表传统方法与实际宅运已获专业认证。"}

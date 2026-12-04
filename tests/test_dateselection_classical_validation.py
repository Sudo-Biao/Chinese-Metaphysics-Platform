"""择日参验 — 建除十二神（含节气重复）对古法独立校验"""
import os, sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _select(purpose, year, month):
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    return TestClient(app).post("/api/v1/date-selection/select",
        json={"purpose": purpose, "year": year, "month": month}).json()["data"]


def test_jian_day_matches_month_branch():
    """建日：日支 == 当日节气月建。"""
    from core.calendar.solar_terms import month_dizhi_at
    z = _select("结婚", 2026, 7)
    jian_days = [d for d in z.get("all_days", []) if d.get("officer") == "建"]
    assert jian_days, "无建日"
    for d in jian_days:
        dt = datetime.fromisoformat(d["date"])
        assert d["ganzhi"][-1] == month_dizhi_at(dt), f"{d['date']} 建日"


def test_jianchu_repeats_at_jie():
    """建除遇节重复：节气交节日建除值与前日相同（致序列出现连重）。"""
    from core.calendar.solar_terms import solar_term_on
    z = _select("结婚", 2026, 7)
    days = z.get("all_days", [])
    # 小暑(07-07)处应有建除重复
    found_repeat = False
    for i in range(1, len(days)):
        if days[i].get("officer") == days[i - 1].get("officer"):
            dt = datetime.fromisoformat(days[i]["date"])
            if solar_term_on(dt) or solar_term_on(datetime.fromisoformat(days[i - 1]["date"])):
                found_repeat = True
    assert found_repeat, "节气处应有建除重复"


def test_rule_graph_distinguishes_year_break_from_month_break():
    from core.date_selection.selector import _selection_decision
    common = dict(
        officer_suit="可用", in_yi=False, in_ji=False,
        is_huangdao=True, xiu_luck="平", has_tiande=True, has_yuede=False,
    )
    year_break = _selection_decision(
        **common, is_year_breaker=True, is_month_breaker=False,
    )
    month_break = _selection_decision(
        **common, is_year_breaker=False, is_month_breaker=True,
    )
    assert year_break["eligibility"] == "reject"
    assert "保守剔除" in year_break["reason"] and "山方" in year_break["reason"]
    assert year_break["year_break_filter_is_project_policy"]
    assert month_break["eligibility"] == "review"
    assert "不足以等同岁破" in month_break["reason"]


def test_purpose_alias_uses_same_specific_rules():
    marriage = _select("结婚", 2026, 7)
    canonical = _select("婚嫁", 2026, 7)
    m = [(d["date"], d["selection_decision"]["eligibility"])
         for d in marriage["all_days"]]
    c = [(d["date"], d["selection_decision"]["eligibility"])
         for d in canonical["all_days"]]
    assert m == c
    assert marriage["best_days"]


def test_date_output_exposes_rule_provenance_and_diagnostic_score_boundary():
    result = _select("结婚", 2026, 7)
    assert result["methodology"]["evidence_rule_ids"]
    assert "同级" in result["methodology"]["ranking"]
    day = result["all_days"][0]
    assert day["diagnostic_score"] == day["score"]
    assert day["selection_decision"]["model"] == "precedence_rule_graph"


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

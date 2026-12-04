"""用事原条命中与逐日记录一致，不把命中或自动回归当专业裁决。"""
import os, sys, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _data(purpose, m=3):
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    return TestClient(app).post("/api/v1/date-selection/select",
        json={"purpose": purpose, "year": 2026, "month": m}).json()["data"]


def _ss_dim(d):
    return next((x for x in d["master_synthesis"]["dimension_verdicts"] if x["dim"] == "神煞总论"), None)


def test_shensha_summary_present():
    d = _data("结婚")
    ss = _ss_dim(d)
    assert ss and "结婚" in ss["verdict"]
    assert "原条宜列" in ss["verdict"] and "原条忌列" in ss["verdict"]
    assert ss["diagnostic_only"] and "不是最终" in ss["verdict"]


def test_summary_best_days_match_per_day():
    """宜项命中日期须完整等于逐日记录，不冒称最宜。"""
    d = _data("结婚")
    ss = _ss_dim(d)
    yi = {x["date"] for x in d["all_days"] if (x.get("shensha_purpose") or {}).get("support")}
    assert yi and set(ss["support_dates"]) == yi


def test_summary_worst_days_match_per_day():
    d = _data("结婚")
    ss = _ss_dim(d)
    ji = {x["date"] for x in d["all_days"] if (x.get("shensha_purpose") or {}).get("against")}
    assert ji and set(ss["against_dates"]) == ji


def test_summary_varies_by_purpose():
    """异事聚合之常助吉神不同：结婚见不将、安葬见鸣吠、开业见五富。"""
    v_wed = _ss_dim(_data("结婚"))["verdict"]
    v_fun = _ss_dim(_data("安葬"))["verdict"]
    v_biz = _ss_dim(_data("开业"))["verdict"]
    assert "不将" in v_wed
    assert "鸣吠" in v_fun
    assert ("五富" in v_biz or "五合" in v_biz)
    assert v_wed != v_fun != v_biz


def test_summary_in_integrated_paragraphs():
    d = _data("结婚")
    paras = " ".join(d["master_synthesis"]["integrated_paragraphs"])
    assert "神煞" in paras or "正利" in paras or "正忌" in paras


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

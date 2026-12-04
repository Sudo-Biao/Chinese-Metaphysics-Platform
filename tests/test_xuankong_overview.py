"""玄空 — 宅运总论合成（综合总论层 + hero）+ 坐山差异验证"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.fengshui.xuankong_overview import synthesize_overview


def _chart(sm="子", year=2026):
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    c = TestClient(app)
    return c.post("/api/v1/fengshui/xuankong", json={"sitting_mountain": sm, "year": year}).json()["data"]


def test_overview_weaves():
    ov = synthesize_overview(_chart("子"))
    assert ov["available"]
    titles = [p["title"] for p in ov["paragraphs"]]
    assert "山向格局" in titles and "宅运总评" in titles
    assert ov["quality"] in ("吉", "中", "凶")


def test_primary_second_period_examples_preserve_site_boundary():
    """《沈氏玄空学》卷二二运乾巽与戌辰例，盘式不同不等于现场已核。"""
    qian = synthesize_overview(_chart("乾", 1884))
    xu = synthesize_overview(_chart("戌", 1884))
    assert qian["verdict"] == "旺山旺向"
    assert xu["verdict"] == "上山下水"
    assert qian["quality"] == xu["quality"] == "中"


def test_in_api():
    d = _chart("子")
    assert "overview" in d and d["overview"]["available"]


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

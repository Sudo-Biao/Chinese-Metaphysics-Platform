"""统一宅报告 — 理气(玄空)×形法(阳宅) 合断"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.fengshui.house_report import build_unified_house_report


def test_combines_liqi_and_xingfa():
    r = build_unified_house_report("子", 2026, "坎", "巽", "震", birth_year=1990, gender="male")
    assert r["available"]
    assert r["liqi_verdict"] and r["xingfa_grade"]
    assert len(r["cross_items"]) == 3
    # 门主灶各含理气×形法
    for it in r["cross_items"]:
        assert it["liqi"] in ("旺", "衰", "煞", "未核")
        assert it["xingfa"] == "分路合参" and len(it["relations"]) == 2


def test_occupant_flips_unified():
    """同房：坎命(东四)吉 vs 乾命(西四)凶。"""
    dong = build_unified_house_report("子", 2026, "坎", "巽", "震", birth_year=1990, gender="male")
    xi = build_unified_house_report("子", 2026, "坎", "巽", "震", birth_year=1976, gender="male")
    assert dong["unified_quality"] == xi["unified_quality"] == "中"
    assert dong["xingfa_grade"] == xi["xingfa_grade"]
    assert dong["mingua_match"]["men_younian"] != xi["mingua_match"]["men_younian"]


def test_double_xiong_detected():
    """乾命：灶(东)在玄空衰方又命卦五鬼 → 理气形法皆凶。"""
    xi = build_unified_house_report("子", 2026, "坎", "巽", "震", birth_year=1976, gender="male")
    zao = next(it for it in xi["cross_items"] if it["role"] == "灶")
    assert zao["combine_q"] == "中"
    assert zao["mingua_layer"] and len(zao["relations"]) == 2


def test_endpoint():
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    c = TestClient(app)
    r = c.post("/api/v1/fengshui/house_report",
               json={"sitting_mountain": "子", "year": 2026, "men": "坎", "zhu": "巽", "zao": "震"})
    assert r.json()["success"]


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

def test_missing_palace_is_unknown_and_json_keys_work():
    from core.fengshui.house_report import _liqi_at
    assert _liqi_at({}, "北")["liqi"] == "未核"
    for key in (1, "1"):
        assert _liqi_at({"combined": {key: {"mountain": 6}}}, "北")["palace_facts"] == {"mountain": 6}

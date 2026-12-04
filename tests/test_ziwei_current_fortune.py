"""紫微 — 大限流年并入主读盘（时间维度）"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.ziwei.current_fortune import build_ziwei_current_fortune


def _chart(year=1990):
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    c = TestClient(app)
    return c.post("/api/v1/ziwei/chart",
                  json={"year": year, "month": 5, "day": 22, "hour": 8,
                        "gender": "male", "is_lunar": False}).json()["data"]


def test_daxian_varies_by_age():
    cf90 = build_ziwei_current_fortune(_chart(1990), 1990)
    cf76 = build_ziwei_current_fortune(_chart(1976), 1976)
    assert cf90["available"] and cf76["available"]
    # 不同年龄当前大限宫不同
    assert cf90["daxian"]["range"] != cf76["daxian"]["range"]


def test_daxian_covers_age():
    cf = build_ziwei_current_fortune(_chart(1990), 1990)
    rng = cf["daxian"]["range"]
    assert rng[0] <= cf["age"] <= rng[1]


def test_in_chart_and_overview():
    d = _chart(1990)
    assert d["current_fortune"]["available"]
    titles = [p["title"] for p in d["overview"]["paragraphs"]]
    assert "当前运限" in titles


def test_synthesis_separates_temporal():
    d = _chart(1990)
    assert "后天" in d["mingge_synthesis"]["chain_text"]
    assert d["mingge_synthesis"]["composite_label"].startswith("命格")


def test_perspectives_temporal_lens():
    d = _chart(1990)
    assert "yunxian" in {l["id"] for l in d["perspectives"]["lenses"]}
    assert "大限" in d["perspectives"]["coverage"]


def test_decade_sihua_is_really_calculated_not_swallowed():
    cf = build_ziwei_current_fortune(_chart(1990), 1990, current_year=2026)
    # 旧实现把 calculate_decade_feihua 的参数顺序和数量传错，随后吞掉异常。
    assert len(cf["decade_sihua"]) == 4
    assert {item["hua_type"] for item in cf["decade_sihua"]} == {
        "化禄", "化权", "化科", "化忌"
    }
    assert cf["daxian"]["stem"] in "甲乙丙丁戊己庚辛壬癸"


def test_liunian_taisui_and_xiaoxian_are_not_conflated():
    cf = build_ziwei_current_fortune(_chart(1990), 1990, current_year=2026)
    assert cf["liunian"]["branch"] == "午"  # 2026 丙午，按太岁年支定位
    assert cf["liunian"]["method"] == "当年年支太岁入宫"
    assert cf["xiaoxian"]["method_id"] == "iztro_palace_ages"
    assert "虚岁" in cf["xiaoxian"]["method"] and "ages" not in cf["xiaoxian"]["method"]


def test_current_fortune_exposes_conditional_rule_graph():
    cf = build_ziwei_current_fortune(_chart(1990), 1990, current_year=2026)
    decision = cf["daxian_decision"]
    assert decision["status"] in {
        "mixed_requires_resolution", "conditional_support",
        "conditional_caution", "insufficient_evidence",
    }
    assert "ziwei-quanshu-sanfang-grade" in decision["rule_ids"]
    assert "ziwei-quanshu-star-palace-control" in decision["rule_ids"]
    assert len(decision["scope_indices"]) == 4
    assert "运势向上" not in cf["daxian_tone"]
    assert cf["liunian_decision"]["layer"] == "流年"
    assert "ziwei-quanshu-liunian-sanfang" in cf["liunian_decision"]["rule_ids"]


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

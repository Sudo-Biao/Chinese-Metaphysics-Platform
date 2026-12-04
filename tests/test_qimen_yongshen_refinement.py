"""奇门用神取法精化参验 — 类神分门/星/神，逆向用神(病符/盗神)五行受制反判。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_POS_WX = {"坎宫": "水", "坤宫": "土", "震宫": "木", "巽宫": "木", "中宫": "土",
           "乾宫": "金", "兑宫": "金", "艮宫": "土", "离宫": "火"}


def _layout(purpose, y=2026, m=1, d=15, h=14):
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    return TestClient(app).post("/api/v1/qimen/layout",
        json={"year": y, "month": m, "day": d, "hour": h, "minute": 0, "purpose": purpose}).json()["data"]


def test_star_deity_yongshen_located_correctly():
    """学业=天辅(星)、疾病=天芮(星)、失物=玄武(神)，用神宫该字段确含此 marker。"""
    for purpose, marker, field in [("学业", "天辅", "star"), ("疾病", "天芮", "star"), ("失物", "玄武", "deity")]:
        r = _layout(purpose)
        ys = r["yong_shen"]
        assert marker in ys["name"], f"{purpose} name"
        pal = next(p for p in r["palaces"] if p["palace_name"] == ys["palace"])
        assert marker in str(pal.get(field, "")), f"{purpose} 落宫{field}"


def test_door_yongshen_unaffected():
    """门类用神不受精化影响：求财生门、事业开门、出行生门。"""
    assert "生门" in _layout("求财")["yong_shen"]["name"]
    assert "开门" in _layout("事业")["yong_shen"]["name"]
    assert "生门" in _layout("出行")["yong_shen"]["name"]


def test_adverse_marker_keeps_conditions_not_disease_prediction():
    seen = set()
    for month, day in ((1, 15), (3, 20), (5, 10), (7, 7), (9, 12), (11, 3)):
        r = _layout("疾病", m=month, d=day)
        ys = r["yong_shen"]
        seen.add(ys["palace"])
        assert "天芮" in ys["name"] and ys["quality"] == "条件合参"
        assert "病重" not in ys.get("advice", "") and "病轻" not in ys.get("advice", "")
        assert ys["decision_model"]["score_decides"] is False
    assert len(seen) >= 2


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))


def test_deity_star_yongshen_refined():
    """感情/婚姻=六合(神)、健康=天心(星)，按类神定位非门。"""
    for purpose, marker, field in [("感情", "六合", "deity"), ("婚姻", "六合", "deity"), ("健康", "天心", "star")]:
        r = _layout(purpose)
        ys = r["yong_shen"]
        assert marker in ys["name"], f"{purpose} name={ys['name']}"
        pal = next(p for p in r["palaces"] if p["palace_name"] == ys["palace"])
        assert marker in str(pal.get(field, "")), f"{purpose} 落宫{field}"


def test_xunren_keeps_hour_marker_without_return_date_guarantees():
    seen = set()
    for month, day in ((1, 15), (3, 20), (5, 10), (7, 7), (9, 12), (11, 3)):
        ys = _layout("寻人", m=month, d=day)["yong_shen"]
        assert ys["topic"] == "寻人" and "时干" in ys["name"]
        seen.add(ys.get("palace"))
        assert ys["quality"] == "条件合参"
        assert "安好近归" not in str(ys)
    assert len(seen) >= 2

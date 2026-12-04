"""奇门官司用神参验 — 日干为我、时干为彼，比二宫强弱 + 干五行生克定胜负。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _gs(y=2026, m=3, d=20, h=14, purpose="官司"):
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    return TestClient(app).post("/api/v1/qimen/layout",
        json={"year": y, "month": m, "day": d, "hour": h, "minute": 0, "purpose": purpose}).json()["data"]["yong_shen"]


def test_guansi_uses_day_vs_hour_stem():
    """官司用神=日干(我)vs时干(彼)，非简化为门；含双方落宫。"""
    ys = _gs()
    assert ys["topic"] == "官司"
    assert "日干" in ys["name"] and "时干" in ys["name"]
    assert "palace" in ys and "other_palace" in ys
    assert "门" not in ys["name"]                       # 不再是门用神


def test_guansi_keeps_both_participants_without_score_verdict():
    for m, d in [(1, 15), (3, 20), (5, 10), (7, 7), (9, 12), (11, 3), (2, 8), (6, 18)]:
        ys = _gs(m=m, d=d)
        assert ys["me_score"] is ys["other_score"] is None
        assert len(ys["participants"]) == 2
        assert all(p["conditions"]["dimensions"] for p in ys["participants"])
        assert not ys["decision_model"]["established"]
        assert not ys["decision_model"]["score_decides"]


def test_guansi_varies():
    """不同日期的角色干支、位置和条件必须有实际差别，而非要求吉凶标签变化。"""
    rows = [_gs(m=m, d=d) for m, d in [(1, 15), (9, 12), (6, 18), (3, 20)]]
    assert len({r["name"] for r in rows}) >= 2
    assert len({str(r["participants"]) for r in rows}) >= 2


def test_shengfu_uses_day_vs_hour_stem():
    """胜负/比赛同官司法：日干(我)vs时干(彼)，措辞为竞斗（避其锋/主动进取/抢占吉时）。"""
    for purpose in ["胜负", "比赛", "竞争"]:
        ys = _gs(purpose=purpose)
        assert ys["topic"] == "胜负"
        assert "日干" in ys["name"] and "时干" in ys["name"]
        assert "门" not in ys["name"]
    # 胜负措辞与官司不同
    sf = _gs(m=9, d=12, purpose="胜负")
    assert "竞赛双方" in sf["verdict"]
    assert "原被告" not in sf["verdict"]
    assert "主客" in sf["verdict"]


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

"""六爻 — 用神判定三路一致（full_reading / topic_analysis / yingqi 同源）"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TOPICS = ["求财能成否", "婚姻", "功名考试", "疾病", "求子", "失物", "官司", "出行"]


def test_yongshen_consistent_across_paths():
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    c = TestClient(app)
    bad = []
    for q in TOPICS:
        d = c.post("/api/v1/liuyao/divine",
                   json={"question": q, "method": "time",
                         "query_time": "2026-06-24T14:00:00"}).json()["data"]
        ta = d.get("topic_analysis", {})
        t = (ta.get("timing", {}) or {}).get("yong_shen_name") or ta.get("yong_shen_name")
        y = d.get("yingqi", {}).get("yong_shen_name")
        f = d.get("full_reading", {}).get("yong_shen_name")
        if not (t == y == f):
            bad.append((q, t, y, f))
    assert not bad, f"用神不一致：{bad}"


def test_self_divined_topics_use_world():
    """自占类（疾病/官司/出行）用神应为世爻。"""
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    c = TestClient(app)
    for q in ["疾病", "官司", "出行"]:
        d = c.post("/api/v1/liuyao/divine",
                   json={"question": q, "method": "time",
                         "query_time": "2026-06-24T14:00:00"}).json()["data"]
        assert d["full_reading"]["yong_shen_name"] == "世爻", f"{q} 应以世爻为用"


def test_final_hidden_resolution_is_shared_by_all_summary_panels():
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    d = TestClient(app).post('/api/v1/liuyao/divine', json={
        'method':'manual','yao_values':[8,7,7,7,7,7], 'topic':'求财',
        'query_time':'2026-09-10T10:00:00'}).json()['data']
    z = d['zonghe_duan']
    assert z['fu_shen'] is True and z['hidden_location_pending'] is False
    assert z['roles']['用神']['hidden'] is True
    assert d['yongshen_judgment']['present_state'] == '伏'
    assert d['duan_overview']['conclusion'] == z['conclusion'] == '待核出伏'
    assert z['verdict'] in d['duan_overview']['overview']
    assert z['verdict'] in d['topic_verdict']['verdict']
    assert d['topic_analysis']['verdict'] == d['topic_verdict']['verdict']
    assert d['yongshen_strength']['decision_model'] == z['decision_model']
    emergence = d['fu_shen']['conditional_emergence']
    assert emergence['requires_void_timing'] is False
    assert not any('旬空' in x or '出空' in x for x in z['decision_model']['waiting_conditions'])
    motion = next(x['text'] for x in d['yongshen_judgment']['dimensions'] if x['dim']=='动静化象')
    assert '伏神不沿用' in motion and '静爻' not in motion
    blocked = next(x for x in emergence['adverse_conditions'] if x['rule_id']=='fu-block-3')
    assert blocked['matched'] is False
    assert blocked['evidence'][0] == '飞亥生伏寅'


def test_unresolved_conditions_do_not_fall_back_to_middle_fortune_template():
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    d = TestClient(app).post('/api/v1/liuyao/divine', json={
        'method':'manual','yao_values':[7,9,8,7,8,6], 'topic':'综合',
        'query_time':'2026-11-08T10:00:00'}).json()['data']
    z = d['zonghe_duan']
    assert d['duan_overview']['conclusion'] == z['decision_model']['conclusion']
    assert z['decision_model']['verdict'] in d['topic_verdict']['verdict']
    assert '吉凶相参' not in d['topic_verdict']['verdict']
    assert '见分晓' not in d['duan_overview']['yingqi_text']


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

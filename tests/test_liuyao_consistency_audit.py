"""六爻 — 断卦一致性审核（确定性矛盾检测）"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.liuyao.consistency_audit import audit_consistency, _polarity_dir


def _divine(vals, q="求测"):
    from chart_test_client import ChartTestClient as TestClient
    from main import app
    c = TestClient(app)
    # 固定 query_time —— 入墓检测依赖日辰，不可用 wall-clock（否则随真实时间漂移成 flaky）
    return c.post("/api/v1/liuyao/divine", json={
        "method": "manual", "yao_values": vals, "question": q, "gender": "male",
        "query_time": "2026-01-02T10:00:00"}).json()["data"]


def test_corrected_calendar_does_not_require_the_old_false_self_tomb():
    """原用例曾依赖用神自临辰土即自墓的错误；修正后不应制造矛盾。"""
    d = _divine([9, 8, 7, 8, 9, 6], "升职")
    a = audit_consistency(d)
    assert a["available"]
    ids = {f["id"] for f in a["findings"]}
    assert "mu_conflict" not in ids
    assert "yong_duplication" in ids     # 用神两现


def test_detects_explicit_cross_module_tomb_contradiction():
    # Exercise the audit itself without requiring a live engine bug to persist.
    d = {'zonghe_duan': {'roles': {'用神': {'entombed': False, 'liu_qin': '官鬼'}}},
         'duan_overview': {'yingqi_text': '用神入墓，须核冲墓条件。'}}
    a = audit_consistency(d)
    assert 'mu_conflict' in {f['id'] for f in a['findings']}
    assert a['summary']['矛盾'] >= 1


def test_findings_have_attribution():
    d = _divine([9, 8, 7, 8, 9, 6], "升职")
    a = audit_consistency(d)
    for f in a["findings"]:
        assert f["severity"] in ("矛盾", "注意", "提示")
        assert f["modules"] and f["detail"] and f["suggestion"]


def test_severity_sorted():
    d = _divine([9, 8, 7, 8, 9, 6], "升职")
    a = audit_consistency(d)
    rank = {"矛盾": 3, "注意": 2, "提示": 1}
    sevs = [rank[f["severity"]] for f in a["findings"]]
    assert sevs == sorted(sevs, reverse=True)   # 矛盾在前


def test_clean_case_reports_coherent():
    d = _divine([7, 7, 7, 7, 7, 7], "财运")    # 乾求财
    a = audit_consistency(d)
    assert a["summary"]["矛盾"] == 0


def test_polarity_dir():
    assert _polarity_dir("吉") == "吉向"
    assert _polarity_dir("偏吉") == "吉向"
    assert _polarity_dir("凶") == "凶向"
    assert _polarity_dir("难成") == "凶向"


def test_same_relation_does_not_change_positional_selection():
    for selected in ('世爻','应爻'):
        data={'zonghe_duan':{'yong_shen':selected,'roles':{'用神':{'liu_qin':'父母'}}},
              'yaos':[{'position':3,'liu_qin':'父母','is_world':True},
                      {'position':6,'liu_qin':'父母','is_application':True,'is_changing':True}]}
        ids={f['id'] for f in audit_consistency(data)['findings']}
        assert not ids & {'yong_duplication','world_app_both_yong'}


def test_many_moving_lines_do_not_imply_volatility_or_new_selection():
    data={'yaos':[{'position':i,'is_changing':i<=4} for i in range(1,7)]}
    row=next(f for f in audit_consistency(data)['findings'] if f['id']=='high_volatility')
    assert '1、2、3、4' in row['detail']
    assert '变数丛生' not in row['detail'] and '主取独静' not in row['suggestion']
    assert '不得舍用神' in row['suggestion']


def test_in_api():
    d = _divine([9, 8, 7, 8, 9, 6], "升职")
    assert "consistency_audit" in d


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))

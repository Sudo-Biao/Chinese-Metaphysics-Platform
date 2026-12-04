"""用神综合卡与七维卡共用一个条件裁决，取消第二套加权总断。"""
from .yongshen_judgment import synthesize_yongshen_judgment


def synthesize_yongshen_strength(result):
    judgment = result.get("yongshen_judgment") or synthesize_yongshen_judgment(result)
    if not judgment.get("available"):
        return {"available": False}
    decision = judgment["decision_model"]
    state = ((result.get("zonghe_duan") or {}).get("roles") or {}).get("用神") or {}
    factors = [{"module": d["dim"], "source": d["dim"], "factor": d["dim"], "label": d["dim"],
                "polarity": d["polarity"], "weight": 0, "note": d["text"]} for d in judgment["dimensions"]]
    return {"available": True, "yong_shen": judgment["yong_shen_name"],
            "yong_liuqin": state.get("liu_qin", ""), "yong_branch": state.get("branch", ""),
            "yong_wx": state.get("wuxing", ""), "yong_position": state.get("position"),
            "factors": factors, "base_force": None, "composite_force": None,
            "composite_score": None, "composite_label": decision["status_label"],
            "composite_desc": decision["verdict"], "chain_text": judgment["paragraph"],
            "diagnostic_only": True, "decision_model": decision}

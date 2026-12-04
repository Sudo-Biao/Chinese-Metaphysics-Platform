"""玄空条件合参：实际飞星、特殊结构与现场证据分层，不以标签总数判宅运。"""
from typing import Any, Dict

def synthesize_zhaiyun(chart: Dict[str, Any]) -> Dict[str, Any]:
    if not chart or not chart.get("verdict"):
        return {"available": False}
    factors = [{"module": "山向格局", "factor": chart["verdict"], "polarity": "中", "weight": 0,
                "note": "这是令星排布名称；得用与否须逐宫对照实地砂水，不直接代表丁财结果。",
                "condition": chart.get("flight_basis", {})}]
    for pattern in chart.get("special_patterns") or []:
        factors.append({"module": "特殊结构", "factor": pattern.get("name", ""), "polarity": "中", "weight": 0,
                        "note": "记录盘内结构；未据同名格局自动认定救应、消除山向问题。",
                        "condition": pattern})
    cm = chart.get("chengmen") or {}
    mr = chart.get("mingua_renpan") or {}
    if mr.get("available"):
        factors.append({"module": "命卦宜居", "factor": "命卦另层参照", "polarity": "中", "weight": 0,
                        "note": f"主人{mr.get('ming_gua', '')}命。命卦与宅星盘分别记录，不能由吉方数量定宜居或抵消宅盘条件。",
                        "condition": mr})
    for row in cm.get("candidates") or []:
        factors.append({"module": "城门逐运飞吊", "factor": row["mountain"], "polarity": "中", "weight": 0,
                        "note": row["status"], "condition": row})
    sites = chart.get('site_observations') or []
    factors.append({"module": "形势核验", "factor": f"已记录{len(sites)}方现场观察" if sites else "现场砂水尚未采集", "polarity": "中", "weight": 0,
                    "note": "用户观察逐方与山向时运条件核对；记录距离、高低、开口、用途，建筑道路的类比保留未定。不把用户填报冒充专业勘测。",
                    "condition": chart.get('luantou',{})})
    pending = ["实测坐向与下卦／替卦取法", "立运根据及建筑改动历史", "砂水、道路、开口与宫位的对应",
               "特殊格局的成立、失效和救应条件"]
    decision = {"label": "宅盘结构已排·形理待合", "status": "分层核验", "established": False,
                "reason": f"{chart['sitting_mountain']}山{chart['facing_mountain']}向，盘内{chart['verdict']}。城门按宅盘元运另排；{len(sites)}方用户观察已进入形理核对，仍不可定现实宅运或将特殊格局自动当作救应。",
                "pending": pending}
    return {"available": True, "diagnostic_only": True, "decision": decision,
            "verdict": chart["verdict"], "factors": factors, "composite_score": None,
            "composite_label": decision["label"], "composite_desc": decision["reason"],
            "chain_text": " → ".join(f["factor"] for f in factors)}

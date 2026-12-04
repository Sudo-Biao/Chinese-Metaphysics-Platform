"""给概念导航附接已登记的条件规则；不把一条图谱边当成已成立的推论。"""
from pathlib import Path
import json

ROOT = Path(__file__).parent / "corpus"


def attach_graph_evidence(nodes, edges):
    rules = {}
    for filename in ("bazi_rules.json", "ziwei_rules.json", "qimen_rules.json", "liuyao_rules.json", "date_rules.json"):
        for row in json.loads((ROOT / filename).read_text(encoding="utf-8"))["rules"]:
            rules[row["id"]] = {key: row.get(key) for key in
                ("id", "domain", "school", "name", "premises", "conclusion", "exceptions", "implementation_status", "sources")}
    for node in nodes:
        category = node.get("category", "")
        domain = ("ziwei" if category.startswith("ziwei") else "qimen" if category.startswith("qimen")
                  else "liuyao" if category.startswith("liuyao") else "bazi" if category in
                  ("tiangan", "dizhi", "shishen", "gejv", "changsheng", "shensha", "nayin")
                  else "date" if category in ("jianchu", "huangdao", "jieqi") else "")
        label = node.get("label", "")
        node["rule_ids"] = [r["id"] for r in rules.values() if r["domain"] == domain
                            and len(label) >= 2 and label in json.dumps(r, ensure_ascii=False)]
        node["evidence_scope"] = "概念与规则导航；未附原典证据的属性不能作为已核定判断"
    for edge in edges:
        relation = edge.get("relation", "")
        edge.update({"kind": "concept_navigation", "established": None,
                     "premises": [], "source_refs": [], "source_status": "not_collated"})
        if relation == "成格":
            edge["relation"] = "格局候选"
            edge["premises"] = ["月令取格", "透藏根气", "成败救应", "位置与制化"]
        elif relation.startswith("合化"):
            edge["relation"] = "五合候选"
            edge["candidate_transformation"] = relation[2:]
            edge["premises"] = ["月令化神条件", "天干位置与争合", "制约及破化"]
        elif relation == "三合":
            edge["relation"] = "同属三合组"
            edge["premises"] = ["三支齐备与位置", "月令及化神", "冲破与动静；两支连线不代表成局"]
    return {"rules": rules, "evidence_contract": {"schema_version": 1,
        "scope": "概念关系与条件规则分层；点击规则读取已绑定证据及全卷对读位置",
        "source_scope": "规则有引文与实现状态，不等于全书逐页校勘或当前个案成立",
        "unbound_edges_are_rules": False}}

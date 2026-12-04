"""紫微宫干四化有向图：完整保留不同化象的路径、闭环及层次。
这里只计算所选映射的图结构，不把图的连通性或边数当成古法制化与事件结论。
"""
from __future__ import annotations
from typing import Dict, Any, List, Optional, Tuple

_SCOPE = {"structural_only": True, "established": None,
          "method": "项目所选宫干四化映射", "source_status": "完整飞星传承底本未完成校勘"}


def _build_graph(feihua: List[Dict[str, Any]]) -> Dict[int, Dict[str, Any]]:
    g = {}
    for e in feihua:
        idx = e.get("palace_idx")
        if not isinstance(idx, int) or not 0 <= idx < 12:
            continue
        edges, selfs = {}, set()
        for t in e.get("transformations", []):
            target, hua = t.get("target_palace_idx"), t.get("hua_type", "")
            if not isinstance(target, int) or not 0 <= target < 12:
                continue
            edges[hua] = {"idx": target, "name": t.get("target_palace_name", ""), "star": t.get("target_star", "")}
            if target == idx:
                selfs.add(hua)
        g[idx] = {"name": e.get("palace_name", ""), "stem": e.get("stem", ""), "edges": edges, "self": selfs}
    return g


def _name(g, idx):
    return g.get(idx, {}).get("name", f"宫{idx}")


def _detect_mutual(g: Dict[int, Dict]) -> List[Dict[str, Any]]:
    out, seen = [], set()
    for a, data in g.items():
        for ha, edge in data["edges"].items():
            b = edge["idx"]
            if a == b or b not in g:
                continue
            for hb, back in g[b]["edges"].items():
                if back["idx"] != a:
                    continue
                # 同一对宫位可同时有双禄、禄忌、双忌等多组；不能只按宫对去重。
                key = tuple(sorted(((a, ha, b), (b, hb, a))))
                if key in seen:
                    continue
                seen.add(key)
                na, nb = _name(g, a), _name(g, b)
                label = "双禄互化" if ha == hb == "化禄" else "双忌互化" if ha == hb == "化忌" else "异化互通"
                out.append({"type": "互化", "palaces": [na, nb], "indices": [a, b],
                            "hua": [ha, hb], "nature": "条件合参", "decision_scope": _SCOPE,
                            "desc": f"{na}{ha}→{nb}，{nb}{hb}→{na}（{label}）。两条实际路径均保留；未据此认定得失或救应。"})
    return out


def _trace_chain(g: Dict[int, Dict], start: int, hua: str, max_len: Optional[int] = None) -> List[int]:
    limit = max_len if max_len is not None else len(g) + 1
    chain, visited, cur = [start], {start}, start
    while len(chain) < limit:
        edge = g.get(cur, {}).get("edges", {}).get(hua)
        if not edge or edge["idx"] not in g:
            break
        nxt = edge["idx"]
        chain.append(nxt)
        if nxt in visited:
            break
        visited.add(nxt)
        cur = nxt
    return chain


def _detect_hua_chains(g: Dict[int, Dict], hua: str) -> List[Dict[str, Any]]:
    # 保留每个起点的完整链。相同宫集合但次序不同不是同一条路径。
    out = []
    for start in sorted(g):
        ch = _trace_chain(g, start, hua)
        if len(ch) < 3:
            continue
        out.append({"idx_chain": ch, "names": [_name(g, i) for i in ch],
                    "is_cycle": ch[-1] in ch[:-1], "start_idx": start, "truncated": False})
    return out


def _detect_focus(g: Dict[int, Dict]) -> List[Dict[str, Any]]:
    incoming = {}
    for a, data in g.items():
        for hua, edge in data["edges"].items():
            if edge["idx"] != a and edge["idx"] in g:
                incoming.setdefault(edge["idx"], []).append((hua[-1], a))
    out = []
    for target, sources in incoming.items():
        if len(sources) < 3:
            continue
        huas = [h for h, _ in sources]
        distinct = sorted({a for _, a in sources})
        tag = "禄忌同见" if "禄" in huas and "忌" in huas else "多路飞化"
        out.append({"palace": _name(g, target), "count": len(sources), "source_palace_count": len(distinct),
                    "source_indices": distinct, "huas": huas, "tag": tag, "decision_scope": _SCOPE,
                    "desc": f"{_name(g, target)}收到 {len(distinct)} 个宫的 {len(sources)} 条飞化（{tag}）；条数与起宫数分开统计，不等于力量大小。"})
    return sorted(out, key=lambda x: (-x["count"], x["palace"]))


def _detect_birth_chain(g: Dict[int, Dict], birth_sihua: Dict[str, Any]) -> List[Dict[str, Any]]:
    out = []
    for hua, label in (("化禄", "生年禄"), ("化忌", "生年忌")):
        info = (birth_sihua or {}).get("sihua", {}).get(hua)
        if not info:
            continue
        start = info.get("palace_idx")
        if start not in g:
            start = next((i for i, p in g.items() if p["name"] == info["palace"]), None)
        edge = g.get(start, {}).get("edges", {}).get("化忌")
        if edge and edge["idx"] in g and edge["idx"] != start:
            out.append({"type": "禄随忌走" if hua == "化禄" else "忌上加忌",
                        "nature": "条件合参", "from_idx": start, "to_idx": edge["idx"], "decision_scope": _SCOPE,
                        "desc": f"{label}在【{info['palace']}】，该宫干化忌{edge.get('star', '')}入【{_name(g, edge['idx'])}】；生年层与宫干层是两次不同映射，不由串联直接认定损失。"})
    return out


def analyze_feihua_chains(chart: Dict[str, Any], birth_sihua: Optional[Dict[str, Any]] = None,
                          feihua_list: Optional[List[Dict[str, Any]]] = None, layer: str = "本命") -> Dict[str, Any]:
    feihua = feihua_list if feihua_list is not None else chart.get("feihua", [])
    if not feihua:
        return {"available": False}
    g = _build_graph(feihua)
    def chains(hua):
        result = _detect_hua_chains(g, hua)
        for row in result:
            row["text"] = f"{hua}路径：" + "→".join(row["names"]) + ("（回到已访宫位，停止遍历）" if row["is_cycle"] else "（无后续已知边）")
            row["decision_scope"] = _SCOPE
        return result
    return {"available": bool(g), "layer": layer, "mutual": _detect_mutual(g),
            "ji_chains": chains("化忌"), "lu_chains": chains("化禄"),
            "focus": _detect_focus(g), "birth_chain": _detect_birth_chain(g, birth_sihua or {}),
            "decision_scope": _SCOPE,
            "summary": f"{layer}层共 {len(g)} 个已提供宫位。互化按宫位与化象双重去重，每个起点追到闭环或缺边；结构统计不等于作用强弱或现实吉凶。"}

# ─────────────────────────────────────────────────────────────
# 运限盘飞化链路（大限 / 流年）
# ─────────────────────────────────────────────────────────────

# 五虎遁：年干 → 寅宫起遁之天干
_WUHU = {"甲": "丙", "己": "丙", "乙": "戊", "庚": "戊", "丙": "庚",
         "辛": "庚", "丁": "壬", "壬": "壬", "戊": "甲", "癸": "甲"}
_GAN = "甲乙丙丁戊己庚辛壬癸"
_ZHI = "子丑寅卯辰巳午未申酉戌亥"


def _wuhu_branch_stems(year_stem: str) -> Dict[str, str]:
    """五虎遁：由年干定十二宫（按地支）之宫干。寅宫起遁，顺布。"""
    start = _WUHU.get(year_stem)
    if not start:
        return {}
    gi = _GAN.index(start)
    out = {}
    order = ["寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]
    for k, br in enumerate(order):
        out[br] = _GAN[(gi + k) % 10]
    return out


def _build_layer_feihua(palaces: List[Dict[str, Any]],
                        branch_to_stem: Dict[str, str]) -> List[Dict[str, Any]]:
    """据 宫支→宫干 映射，构运限盘飞化列表（格式同本命 feihua）。"""
    from core.ziwei.feihua_advanced import ZHONGZHOU_SIHUA, _build_star_to_palace_idx
    # iztro 原始天干键 → 中文
    raw2cn = {"jiaHeavenly": "甲", "yiHeavenly": "乙", "bingHeavenly": "丙",
              "dingHeavenly": "丁", "wuHeavenly": "戊", "jiHeavenly": "己",
              "gengHeavenly": "庚", "xinHeavenly": "辛", "renHeavenly": "壬",
              "guiHeavenly": "癸"}
    star_to_idx = _build_star_to_palace_idx(palaces)
    idx_to_name = {p.get("index"): p.get("name", "") for p in palaces}
    out = []
    for p in palaces:
        br = p.get("earthly_branch", "")
        stem = branch_to_stem.get(br, "")
        stem = raw2cn.get(stem, stem)   # 译原始键
        if stem not in ZHONGZHOU_SIHUA:
            continue
        sihua = ZHONGZHOU_SIHUA.get(stem, {})
        transforms = []
        for hua_type, star in sihua.items():
            tgt = star_to_idx.get(star)
            transforms.append({
                "hua_type": hua_type, "target_star": star,
                "target_palace_idx": tgt,
                "target_palace_name": idx_to_name.get(tgt, ""),
                "is_self_transform": (tgt == p.get("index")),
            })
        out.append({
            "palace_idx": p.get("index"), "palace_name": p.get("name", ""),
            "stem": stem, "transformations": transforms,
        })
    return out


def analyze_layer_feihua_chains(chart: Dict[str, Any], layer: str,
                                year_stem: Optional[str] = None,
                                birth_sihua: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    运限盘飞化链路：
      layer='大限' —— 用各宫 decadal_stem（大限宫干）。
      layer='流年' —— 用 year_stem 经五虎遁定各宫流年宫干。
    """
    palaces = chart.get("palaces", [])
    if not palaces:
        return {"available": False}

    if layer == "大限":
        branch_to_stem = {p.get("earthly_branch", ""): p.get("decadal_stem", "")
                          for p in palaces if p.get("decadal_stem")}
    elif layer == "流年" and year_stem:
        branch_to_stem = _wuhu_branch_stems(year_stem)
    else:
        return {"available": False}

    fh = _build_layer_feihua(palaces, branch_to_stem)
    if not fh:
        return {"available": False}
    return analyze_feihua_chains(chart, birth_sihua, feihua_list=fh, layer=layer)

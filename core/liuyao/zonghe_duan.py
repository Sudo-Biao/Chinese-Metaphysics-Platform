"""
core/liuyao/zonghe_duan.py
==========================
六爻·综合断卦（用神—原神—忌神—仇神 四位生克总断）。

六爻之断，全在用神一字：先定用神，次推原神（生用神者）、忌神（克用神者）、
仇神（生忌神者），合月建日辰之旺衰、动静、空破墓绝，方成吉凶之总断。

原 deep_relations 之 yong_yuan_ji_chou 与 summary 在用神为世/应（非六亲名）时
落空，本模块补足之，并据《增删卜易》《卜筮正宗》断卦法则，产出：
  · 四位定位与状态（爻位·六亲·五行·旺衰·动静·空破墓）
  · 断语链（用神有力否、原神生扶否、忌神克否、动化吉凶、世应生克）
  · 吉凶总断 + 信心度

复用 najia 已标之每爻（branch/element/liu_qin/is_world/is_changing/kong_wang/
changed_branch）与 relations 之四位五行判定，与排卦同源。
"""
from __future__ import annotations
from typing import Dict, Any, List, Optional

from core.constants import DIZHI_WUXING, WUXING_SHENG, WUXING_KE
from core.liuyao.relations import identify_yuanshen_jishen_choushen

# 六冲
_CHONG = {
    "子": "午", "午": "子", "丑": "未", "未": "丑", "寅": "申", "申": "寅",
    "卯": "酉", "酉": "卯", "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳",
}
# 五行墓库（地支）
_MU = {"木": "未", "火": "戌", "金": "丑", "水": "辰", "土": "辰"}


def _wx(branch: str) -> str:
    return DIZHI_WUXING.get(branch, "")


def _wangshuai(branch: str, month_zhi: str, day_zhi: str) -> Dict[str, Any]:
    """以月建日辰断某爻地支之旺衰，返回 force 与 label 及状态标记。"""
    wx = _wx(branch)
    force = 0
    notes: List[str] = []
    for src, label in ((month_zhi, "月建"), (day_zhi, "日辰")):
        if not src:
            continue
        swx = _wx(src)
        if branch == src:
            force += 2; notes.append(f"临{label}")
        elif swx == wx:
            force += 1; notes.append(f"{label}比扶")
        elif WUXING_SHENG.get(swx) == wx:
            force += 1; notes.append(f"{label}生")
        elif WUXING_KE.get(swx) == wx:
            force -= 2; notes.append(f"{label}克")
        elif WUXING_SHENG.get(wx) == swx:
            force -= 1; notes.append(f"泄于{label}")
        elif WUXING_KE.get(wx) == swx:
            force -= 1; notes.append(f"耗于{label}")
    # 月破
    yuepo = (month_zhi and _CHONG.get(branch) == month_zhi)
    ripo = (day_zhi and _CHONG.get(branch) == day_zhi)
    if yuepo:
        force -= 2; notes.append("月破")
    if force >= 2:
        label = "旺相"
    elif force >= 0:
        label = "中和"
    elif force > -3:
        label = "休囚"
    else:
        label = "无气"
    return {"force": force, "label": label, "notes": notes,
            "yuepo": bool(yuepo), "ripo": bool(ripo)}


def _entombed(branch: str, month_zhi: str, day_zhi: str) -> bool:
    """用神入墓于日（或自身坐墓）——简判：用神五行墓库 == 日辰。"""
    wx = _wx(branch)
    return bool(day_zhi and _MU.get(wx) == day_zhi)


def _locate_yong(yaos: List[Dict], spec: List[str],
                 month_zhi: str = "", day_zhi: str = "",
                 kong: Optional[List[str]] = None) -> Dict[str, Any]:
    """定位用神并保留“两现”分歧，不把古法与反例压成单一权重。

    《增删卜易·两现章》先列旺相、发动、不破、不空、不伤的传统取舍，
    随即又记反取旬空、月破而验的占例。因此这里可以给工程主候选，但必须
    同时返回全部候选及冲突状态，供最终裁决降低确定性。
    """
    spec = spec or ["世爻"]
    primary = spec[0]

    if primary == "世爻":
        y = next((x for x in yaos if x.get("is_world")), None)
        return {"yao": y, "name": "世爻", "liu_qin": y.get("liu_qin", "") if y else "",
                "fu": False, "candidates": [y] if y else [], "selection_status": "single",
                "selection_policy": "本次按世爻定位；世爻所临六亲不是将该六亲全部改选为用神，另见同六亲不自动成为用神两现。"}
    if primary == "应爻":
        y = next((x for x in yaos if x.get("is_application")), None)
        return {"yao": y, "name": "应爻", "liu_qin": y.get("liu_qin", "") if y else "",
                "fu": False, "candidates": [y] if y else [], "selection_status": "single",
                "selection_policy": "本次按应爻定位；应爻所临六亲不是将该六亲全部改选为用神。"}

    # 六亲用神：可能多现，取持世 > 发动 > 临爻首现
    cand = [x for x in yaos if x.get("liu_qin") == primary]
    if not cand:
        return {"yao": None, "name": primary, "liu_qin": primary, "fu": True,
                "candidates": [], "selection_status": "absent"}  # 伏神/不上卦

    kong = kong or []
    ranked = []
    for yao in cand:
        state = _role_state(yao, month_zhi, day_zhi, kong)
        # This is the received-rule ordering, not a universal truth.  Position
        # is only a deterministic tie breaker and carries no classical weight.
        traditional_rank = (
            1 if state.get("force", 0) >= 1 else 0,
            1 if state.get("is_dong") else 0,
            0 if state.get("yuepo") else 1,
            0 if state.get("is_kong") else 1,
            0 if state.get("entombed") else 1,
            -int(state.get("position", 0)),
        )
        ranked.append((traditional_rank, yao, state))
    ranked.sort(key=lambda item: item[0], reverse=True)
    chosen = ranked[0][1]
    return {
        "yao": chosen, "name": primary, "liu_qin": primary, "fu": False,
        "candidates": cand,
        "candidate_states": [item[2] for item in ranked],
        "selection_status": "single" if len(cand) == 1 else "multiple_with_classical_counterexample",
        "selection_policy": (
            "工程主候选依《增删卜易》所述古法次序；原书紧接反取空破验例，"
            "故不得把主候选当成唯一确定用神。"
        ),
    }


def _role_state(yao: Optional[Dict], month_zhi: str, day_zhi: str,
                kong: List[str]) -> Dict[str, Any]:
    """评一爻（用神/原神/忌神）之完整状态。"""
    if not yao:
        return {"present": False, "desc": "本卦未现；伏神与日月作用另核，不能据此断定已经伏藏"}
    branch = yao.get("branch") or yao.get("dizhi", "")
    ws = _wangshuai(branch, month_zhi, day_zhi)
    raw_kong = bool(yao.get("kong_wang") or (branch in (kong or [])))
    is_dong = bool(yao.get("is_changing"))
    entomb = _entombed(branch, month_zhi, day_zhi)
    # 《增删卜易》不把空、破、日冲作无条件标签：旺/动/得扶可不为空，
    # 日冲旺静为暗动、冲衰静才为日破；临日可救月破。保留 raw 状态
    # 便于审计，同时给出本轮裁决使用的 effective 状态。
    day_clash_status = ""
    if ws["ripo"] and not is_dong:
        seasonally_supported = any(
            note in ("临月建", "月建生", "月建比扶") for note in ws["notes"]
        )
        day_clash_status = "暗动" if (seasonally_supported or ws["force"] >= 1) else "日破"
    effectively_active = is_dong or day_clash_status == "暗动"
    kong_rescued_by = []
    if raw_kong and is_dong:
        kong_rescued_by.append("动不为空")
    if raw_kong and ws["force"] >= 1:
        kong_rescued_by.append("旺不为空")
    if raw_kong and ws["ripo"]:
        kong_rescued_by.append("冲空则实")
    effective_kong = raw_kong and not kong_rescued_by
    month_break_rescued_by = []
    if ws["yuepo"] and branch == day_zhi:
        month_break_rescued_by.append("临日辰扶起")
    effective_yuepo = ws["yuepo"] and not month_break_rescued_by
    # 动而化回头生克 / 进退
    hua = ""
    if is_dong and yao.get("changed_branch"):
        cb = yao["changed_branch"]
        ow, cw = _wx(branch), _wx(cb)
        if WUXING_SHENG.get(cw) == ow:
            hua = "化回头生"
        elif WUXING_KE.get(cw) == ow:
            hua = "化回头克"
        elif cb == branch:
            hua = "化伏吟"
        elif _CHONG.get(cb) == branch:
            hua = "化反吟（冲）"
        elif ow == cw:
            advances = {("寅", "卯"), ("巳", "午"), ("申", "酉"), ("亥", "子"),
                        ("丑", "辰"), ("辰", "未"), ("未", "戌")}
            if (branch, cb) in advances:
                hua = "化进神"
            elif (cb, branch) in advances:
                hua = "化退神"
            else:
                hua = "同五行动变，非所选进退神表"
    return {
        "present": True, "branch": branch, "wuxing": _wx(branch),
        "liu_qin": yao.get("liu_qin", ""),
        "position": yao.get("position", 0),
        "wangshuai": ws["label"], "force": ws["force"], "ws_notes": ws["notes"],
        "is_kong": bool(effective_kong), "is_kong_raw": raw_kong,
        "void_status": ("有效空亡" if effective_kong else
                        ("有空象但本层被扶起" if raw_kong else "不空")),
        "void_rescued_by": kong_rescued_by,
        "is_dong": is_dong, "is_effectively_active": effectively_active,
        "yuepo": bool(effective_yuepo), "yuepo_raw": ws["yuepo"],
        "month_break_rescued_by": month_break_rescued_by,
        "ripo": day_clash_status == "日破", "day_clash_raw": ws["ripo"],
        "day_clash_status": day_clash_status, "entombed": entomb,
        "hua": hua, "changed_branch": yao.get("changed_branch", ""),
        "day_branch": day_zhi, "month_branch": month_zhi,
        "liu_shen": yao.get("liu_shen", ""),
    }


def _strong(state: Dict[str, Any]) -> bool:
    """该爻是否有力（旺相且不空不破不墓）。"""
    if not state.get("present"):
        return False
    if (state.get("is_kong") or state.get("yuepo") or state.get("ripo")
            or state.get("entombed")):
        return False
    return state.get("force", 0) >= 1


def analyze_zonghe_duan(yaos: List[Dict], yong_shen_spec: List[str],
                        month_zhi: str, day_zhi: str,
                        kong: Optional[List[str]] = None,
                        topic: str = "") -> Dict[str, Any]:
    """六爻综合断卦总入口。"""
    kong = kong or []
    loc = _locate_yong(yaos, yong_shen_spec, month_zhi, day_zhi, kong)
    yong_yao = loc["yao"]

    if not yong_yao:
        return {
            "available": True, "yong_shen": loc["name"], "fu_shen": None,
            "selection_status": "absent", "hidden_location_pending": True,
            "verdict": f"用神（{loc['name']}）在本卦未现；须依本宫纳甲定位伏神，"
                       "取得飞伏位置及日月动爻条件后才能分析，不由未现推成已经伏藏。",
            "conclusion": "待定位", "confidence": "未评定",
            "roles": {}, "reasoning": ["本卦未现，飞伏位置待核；不推断现实事项隐伏或必待某时。"],
            "decision_model": {
                "type": "conditional_rule_graph", "canonical_single_standard": False,
                "evidence_rule_ids": ["liuyao-void-conditional"],
                "limitations": ["未完成伏神飞伏生克与出伏应期的全卦例回归"],
            },
        }

    yong_wx = yong_yao.get("element") or _wx(yong_yao.get("branch", ""))
    yyjc = identify_yuanshen_jishen_choushen(yong_wx)
    yuan_wx = yyjc.get("原神_wx", "")
    ji_wx = yyjc.get("忌神_wx", "")
    chou_wx = yyjc.get("仇神_wx", "")

    def _first_by_wx(wx: str) -> Optional[Dict]:
        cand = [y for y in yaos if (y.get("element") or _wx(y.get("branch", ""))) == wx]
        if not cand:
            return None
        return next((y for y in cand if y.get("is_changing")), None) or cand[0]

    yong_state = _role_state(yong_yao, month_zhi, day_zhi, kong)
    yuan_state = _role_state(_first_by_wx(yuan_wx), month_zhi, day_zhi, kong)
    ji_state = _role_state(_first_by_wx(ji_wx), month_zhi, day_zhi, kong)
    chou_state = _role_state(_first_by_wx(chou_wx), month_zhi, day_zhi, kong)
    role_candidates = {"用神": loc.get("candidate_states") or [yong_state]}
    for role, wx in (("原神", yuan_wx), ("忌神", ji_wx), ("仇神", chou_wx)):
        role_candidates[role] = [_role_state(y, month_zhi, day_zhi, kong) for y in yaos
                                if (y.get("element") or _wx(y.get("branch") or y.get("dizhi", ""))) == wx]

    from .conditional_decision import decide_roles, role_effect
    from .hidden_tomb_conditions import enrich_role_tombs
    moving_states = [_role_state(y, month_zhi, day_zhi, kong) for y in yaos]
    enrich_role_tombs(role_candidates, moving_states)
    roles = {"用神": yong_state, "原神": yuan_state, "忌神": ji_state, "仇神": chou_state}
    enrich_role_tombs({k:[v] for k,v in roles.items() if v.get('present')}, moving_states)
    candidate_branches = []
    for state in role_candidates["用神"]:
        effect = role_effect(state, "用神")
        candidate_branches.append({
            "position": state.get("position"), "branch": state.get("branch"),
            "wangshuai": state.get("wangshuai"), "is_dong": state.get("is_dong"),
            "day_clash_status": state.get("day_clash_status", ""),
            "adverse": [label for key, label in (("is_kong", "旬空"), ("yuepo", "月破"),
                        ("entombed", "入墓"), ("ripo", "日破")) if state.get(key)],
            "effective": effect["effective"], "effect": effect})
    decision = decide_roles(roles, role_candidates=role_candidates, yong_candidates=candidate_branches)
    world = next((y for y in yaos if y.get("is_world")), None)
    appl = next((y for y in yaos if y.get("is_application")), None)
    shiying = ""
    if world and appl:
        wwx = _wx(world.get("branch") or world.get("dizhi", ""))
        awx = _wx(appl.get("branch") or appl.get("dizhi", ""))
        relation = ("世克应" if WUXING_KE.get(wwx) == awx else
                    "应克世" if WUXING_KE.get(awx) == wwx else
                    "应生世" if WUXING_SHENG.get(awx) == wwx else
                    "世生应" if WUXING_SHENG.get(wwx) == awx else "世应比和")
        shiying = relation + "；这里只确认五行方向，实际作用须合各爻动静、空破与所占事项。"
    return {
        "available": True, "yong_shen": loc["name"], "yong_liuqin": yong_state.get("liu_qin", ""),
        "yong_wx": yong_wx, "fu_shen": False, "roles": roles,
        "role_candidates": role_candidates,
        "role_wx": {"原神": yuan_wx, "忌神": ji_wx, "仇神": chou_wx},
        "reasoning": decision["conditions"] + decision["unresolved_conditions"],
        "shiying": shiying, "score": None, "diagnostic_score": None, "diagnostic_only": True,
        "yong_candidates": candidate_branches, "selection_status": loc.get("selection_status", "single"),
        "selection_policy": loc.get("selection_policy", "单一用神直接定位"),
        "conclusion": decision["conclusion"], "confidence": "未评定",
        "verdict": decision["verdict"], "decision_model": decision,
    }

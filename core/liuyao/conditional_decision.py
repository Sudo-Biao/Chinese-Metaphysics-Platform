"""六爻用元忌的条件裁决；不把互相矛盾的规则相加。

依据：《增删卜易》元神忌神衰旺章、暗动章。采用原引擎的排爻与空破
原始/有效状态；动空的待填实、元忌同动的通关、用神有根分开处理。
电子正文存在异字，规则只使用上下文可明确核对的分支，版本复核另列。
"""
SOURCE_URLS = [
    "https://zh.wikisource.org/w/index.php?title=增刪卜易/10&oldid=2100301",
    "https://zh.wikisource.org/w/index.php?title=增刪卜易/22&oldid=2100453",
]


def role_effect(state, role):
    if not state.get("present"):
        return {"role": role, "status": "absent", "status_label": "本卦未现",
                "effective": None, "reasons": ["本卦未现不等于日月及伏神均无此作用"],
                "waiting": [], "position": state.get("position")}
    active = bool(state.get("is_effectively_active", state.get("is_dong")))
    notes = state.get("ws_notes") or []
    supported = any(n in ("临月建", "月建生", "月建比扶", "临日辰", "日辰生", "日辰比扶") for n in notes)
    # For legacy results, an explicit 旺相 label is evidence, not a summed force.
    supported = supported or (not notes and state.get("wangshuai") in ("旺", "相", "旺相"))
    calendar_supported = supported
    interactions = state.get('moving_relations') or {}
    links = interactions.get('relations', [])
    moving_support = [r for r in links if r['relation'] == '生' and r['effective'] is True]
    moving_controls = [r for r in links if r['relation'] == '克' and r['effective'] is not False]
    supported = supported or bool(moving_support)
    hua = state.get("hua", "")
    blockers = []
    waiting = []
    current_conditions = []
    for row in links:
        if row.get('resolution') == 'generation_bridge':
            current_conditions.append(f"第{row['source_position']}爻{row['source_branch']}对本位的直接克已由实际相生路径转接；用神根气另核")
        elif row['effective'] is not True:
            waiting.append(f"第{row['source_position']}爻{row['source_branch']}{row['relation']}本位：{row['status_label']}；"
                           + '、'.join(row['conditions']))
    change = interactions.get('own_change') or {}
    waiting.extend(change.get('pending', []))
    progression = interactions.get('progression') or {}
    waiting.extend(progression.get('waiting', []))
    # 1925年本PDF51页：午动化未，午未合，元忌同动亦须丑日冲未方生用。
    combines = {"子": "丑", "丑": "子", "寅": "亥", "亥": "寅", "卯": "戌", "戌": "卯",
                "辰": "酉", "酉": "辰", "巳": "申", "申": "巳", "午": "未", "未": "午"}
    clashes = {"子": "午", "午": "子", "丑": "未", "未": "丑", "寅": "申", "申": "寅",
               "卯": "酉", "酉": "卯", "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳"}
    changed = state.get("changed_branch")
    bound_by_change = bool(state.get("is_dong") and changed and combines.get(state.get("branch")) == changed)
    released = bound_by_change and state.get("day_branch") == clashes.get(changed)
    if bound_by_change and not released:
        blockers.append("动化六合，须核贪合不生克，不能按发动径断作用有效")
        waiting.append(f"核{clashes.get(changed, '')}冲开化爻{changed}之时能否解合，兼核日月生克")
    if state.get("hidden"):
        waiting.append("伏神有气仍须合飞神生克、空破及提拔出伏；不能与明爻直接等效")
    if state.get("is_kong_raw") or state.get("is_kong"):
        waiting.append("旬空的填实、冲空或出旬时点须与应期核对")
    tombs = state.get('tomb_conditions')
    if tombs and tombs.get('conditions'):
        for row in tombs['conditions']:
            if row['effective_block']:
                blockers.append(row['type'] + '：' + row['status_label'])
            else:
                current_conditions.append(row['type'] + '：已见' + '、'.join(row.get('opened_by', []) + row.get('support', []))
                                          + '；本层未成立墓阻，不另设必须等冲墓的条件')
    elif state.get("entombed"):
        if supported:
            waiting.append("日墓而有扶，不按无救真墓径断；须核冲墓及动化救应")
        else:
            blockers.append("日墓而未见扶助，须核冲墓及动化救应")
    if "回头克" in hua or "化绝" in hua or "化破" in hua:
        blockers.append("动化回头克、绝或破，不能只因发动计为有效")
    if not supported and (state.get("yuepo") or state.get("ripo") or state.get("is_kong")):
        blockers.append("休囚且逢空破，当前生克效力受限")
    if not supported and "退神" in hua:
        blockers.append("衰而化退")
    returned_support = ("回头生" in hua or ("进神" in hua and "退" not in hua)) and not change.get('pending')
    if blockers:
        effective, label, status = False, "作用受阻", "blocked"
    elif active and (supported or returned_support):
        effective, label, status = True, "已具动而生克条件", "effective"
    elif supported and (role in ("用神", "原神", "仇神") or
                        (interactions.get('whole_chart_static') and state.get('wangshuai') in ('旺', '相', '旺相'))):
        monthly = any(n in ('临月建','月建生','月建比扶') for n in notes)
        daily = any(n in ('临日辰','日辰生','日辰比扶') for n in notes)
        label = '得日月扶助' if monthly and daily else '得月建扶助' if monthly else '得日辰扶助' if daily else '得动爻生扶' if moving_support else '有旺相记录'
        effective, status = True, "supported"
    elif not active and role == "忌神":
        effective, label, status = False, "静爻未具动克条件", "inactive"
    else:
        effective, label, status = None, ("他爻生克已展开，传递条件待解" if links else
            "本层未见可确认的生扶" if interactions.get('checked') else "须核其他生扶制化"), "unresolved"
    if effective is True and moving_controls:
        effective, label, status = None, '扶克并见，按具体作用链合参', 'competing_influences'
    reasons = list(notes) + ([hua] if hua else []) + blockers
    reasons.extend(current_conditions)
    reasons.extend(f"第{r['source_position']}爻{r['source_branch']}{r['relation']}本位：{r['status_label']}" for r in links)
    if released:
        reasons.append("日辰冲开化爻之合，已具解合结构")
    return {"role": role, "position": state.get("position"), "branch": state.get("branch", ""),
            "liu_qin": state.get("liu_qin", ""), "hidden": bool(state.get("hidden")),
            "status": status, "status_label": label, "effective": effective,
            "active": active, "calendar_supported": calendar_supported, "moving_supported": bool(moving_support),
            "moving_relations_checked": bool(interactions.get('checked')), "reasons": reasons,
            "current_conditions": current_conditions,
            # Exact projections, not a second calculation or a prose-derived edge.
            # Keep target identity and unresolved conditions when a reading binds
            # this aggregate rather than the separately emitted line detail.
            "relation_evidence": [{key: r.get(key) for key in (
                "source_position", "source_branch", "target_position", "target_branch",
                "target_hidden", "relation", "effective", "status_label", "waiting",
                "conditions", "resolution")} for r in links],
            "waiting": list(dict.fromkeys(waiting))}


def use_root_condition(state):
    """Do not infer roots from the very bridge whose benefit is being judged.

Only an explicit 月破兼日克 without independent rescue is classified here as
root-constrained (the whole chapter's counterexample). Missing support is not
silently promoted to a proof of rootlessness. This is not a universal strength
formula, and having roots does not cancel other harmful conditions.
"""
    from copy import deepcopy
    independent = deepcopy(state)
    interactions = independent.pop('moving_relations', {})
    # Keep the changed branch's real pending conditions, but no incoming bridge.
    if interactions.get('own_change'):
        independent['moving_relations'] = {'own_change': interactions['own_change']}
    base = role_effect(independent, '用神')
    notes = state.get('ws_notes') or []
    calendar = [n for n in notes if n in ('临月建', '月建生', '月建比扶', '临日辰', '日辰生', '日辰比扶')]
    own_change = interactions.get('own_change') or {}
    own_return = ('回头生' in state.get('hua', '') and not own_change.get('pending')
                  and base.get('effective') is True)
    legacy_support = not notes and state.get('wangshuai') in ('旺', '相', '旺相')
    supported = True if calendar or own_return or legacy_support else None
    basis = calendar + (['本位动化回头生的条件未见受阻'] if own_return else [])
    if legacy_support:
        basis.append('旧结果仅有旺相记录，仍需结合完整月日条件')
    if supported is not True and state.get('yuepo') and '日辰克' in notes:
        supported = False
        basis.append('用神月破兼受日克，未见独立扶救；不能用通关本身反证有根')
    if not basis:
        basis.append('本层未取得可独立确认的根气依据；不等于已证无根')
    return {'supported': supported, 'status_label': '有独立扶助依据' if supported is True else
            '根气受月破日克制约' if supported is False else '独立根气条件待核',
            'basis': basis, 'scope': '与通关效力分开核对；有扶不等于无制，更不等于事情成功'}


def decide_roles(roles, *, role_candidates=None, yong_candidates=None):
    candidates = role_candidates or {k: [v] for k, v in roles.items() if v.get("present")}
    effects = {role: [role_effect(s, role) for s in candidates.get(role, [])]
               for role in ("用神", "原神", "忌神", "仇神")}
    yong = role_effect(roles.get("用神", {}), "用神")
    yuan = effects["原神"]
    ji = effects["忌神"]
    active_yuan = [e for e in yuan if e["effective"] is True and e.get("active")]
    active_ji = [e for e in ji if e["effective"] is True and e.get("active")]
    # 忌生元、元生用。元神必须确实具作用条件；不能见两个动字就判通关。
    use_state = roles.get('用神', {})
    interactions = use_state.get('moving_relations') or {}
    bridge_paths = [p for row in interactions.get('relations', []) for p in row.get('bridge_paths', [])]
    bridge = (any(p['resolved'] for p in bridge_paths) if interactions.get('checked')
              else bool(active_yuan and active_ji))
    observed = []
    if bridge:
        observed.append("忌元同动且元神具生扶条件：按忌生元、元生用合参，不能把忌动与元动分别加减")
    root_condition = use_root_condition(use_state)
    rooted = root_condition['supported']
    conflict = len({(c.get("effective"), tuple(c.get("adverse", []))) for c in (yong_candidates or [])}) > 1
    blocked_yong = yong["status"] == "blocked"
    waiting = list(dict.fromkeys(w for group in effects.values() for e in group for w in e["waiting"]))
    unresolved = [f"{e['role']}第{e['position']}爻：{e['status_label']}"
                  for group in effects.values() for e in group if e["effective"] is None]
    if conflict:
        status, label = "candidate_conflict", "用神两现·须分支判断"
        conclusion = "分歧待验"
    elif blocked_yong:
        status, label, conclusion = "use_blocked", "用神受阻·先核解病条件", "条件受阻"
    elif active_ji and not bridge:
        status, label, conclusion = "active_control", "忌神动克·制化未解", "条件受制"
    elif bridge and rooted is not True:
        status, label, conclusion = "bridge_without_root", "有通关结构·" + root_condition['status_label'], "待核根气"
    elif yong['effective'] is True and not unresolved:
        status, label, conclusion = "supported_conditional", "用神得扶·仍核动变应期", "有扶助条件"
    else:
        status, label, conclusion = "unresolved", "用元忌条件尚须合参", "条件待核"
    if bridge:
        observed.append("用神已具根气条件" if rooted else "不能因通关结构直接断吉，尚须核用神根气")
    observed.append(f"用神：{yong['status_label']}")
    if not yuan:
        observed.append("元神本卦未现；日月扶助与伏藏必须另核，不能断无源")
    if not ji:
        observed.append("忌神本卦未现；不据此断全局无克")
    verdict = label + "。" + "；".join(observed) + "。"
    return {"type": "conditional_rule_graph", "status": status, "status_label": label,
            "conclusion": conclusion, "verdict": verdict, "established": False,
            "score_decides": False, "effects": effects, "bridge": bridge,
            "bridge_paths": bridge_paths, "bridge_transmission_checked": bool(interactions.get('checked')),
            "use_root_condition": root_condition,
            "current_conditions": list(dict.fromkeys(c for group in effects.values() for e in group
                                                      for c in e.get('current_conditions', []))),
            "use_root_supported": rooted, "conditions": observed, "waiting_conditions": waiting,
            "unresolved_conditions": unresolved, "source_urls": SOURCE_URLS.copy(),
            "source_scan_refs": [{"source_id": "zengshan-buyi-1925", "file_key": "complete-file", "pdf_pages": [51,52,53,54,116,117]}],
            "limitations": ["用元忌日月、动静、空破、贪合与通关分支已分开计算；飞伏及三墓细分另层合参，不等于全书占验已校勘"]}

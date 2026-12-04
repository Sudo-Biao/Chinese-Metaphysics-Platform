"""六爻七层条件合参；与总断共用裁决，不另设一套加权分数。"""
from .conditional_decision import decide_roles
from .zonghe_duan import _role_state
from .hidden_tomb_conditions import hidden_emergence, enrich_role_tombs
from .moving_relations import enrich_moving_relations

_LQ_SHENG = {"父母": "兄弟", "兄弟": "子孙", "子孙": "妻财", "妻财": "官鬼", "官鬼": "父母"}
_LQ_KE = {"父母": "子孙", "子孙": "官鬼", "官鬼": "兄弟", "兄弟": "妻财", "妻财": "父母"}


def expected_yuanshen(yong_lq):
    return next((k for k, v in _LQ_SHENG.items() if v == yong_lq), "")


def expected_jishen(yong_lq):
    return next((k for k, v in _LQ_KE.items() if v == yong_lq), "")


def synthesize_yongshen_judgment(result):
    zd = result.get("zonghe_duan") or {}
    roles = zd.get("roles") or {}
    yr = roles.get("用神") or {}
    fu = result.get("fu_shen") or {}
    hidden = bool(yr.get("hidden")) or (not yr.get("present") and bool(fu))
    if not yr.get("present") and not fu:
        return {"available": False}
    yong_lq = yr.get("liu_qin") or fu.get("fu_liuqin", "")
    candidates = zd.get("role_candidates") or {}
    if hidden:
        # 伏藏用神仍有纳支、月日和飞神；原忌仇必须遍历所有明爻，不因roles空而消失。
        month, day = result.get("month_zhi", ""), result.get("day_zhi", "")
        kong = result.get("kong_wang_branches") or []
        yr = _role_state({"branch": fu["fu_branch"], "liu_qin": yong_lq,
                          "position": fu["position"]}, month, day, kong)
        yr["hidden"] = True
        candidates = {"用神": [yr]}
        for role, kin in (("原神", expected_yuanshen(yong_lq)), ("忌神", expected_jishen(yong_lq)),
                          ("仇神", expected_yuanshen(expected_jishen(yong_lq)))):
            candidates[role] = [_role_state(y, month, day, kong) for y in result.get("yaos", [])
                                if y.get("liu_qin") == kin]
        roles = {k: (v[0] if v else {"present": False}) for k, v in candidates.items()}
    moving_states = [_role_state(y, result.get('month_zhi',''), result.get('day_zhi',''),
                                result.get('kong_wang_branches') or []) for y in result.get('yaos', [])]
    enrich_role_tombs(candidates, moving_states)
    line_interactions = enrich_moving_relations(candidates, moving_states, result.get('kong_wang_branches') or [])
    for role, state in roles.items():
        if state.get('present'):
            matching = next((s for s in candidates.get(role, []) if s.get('position') == state.get('position')
                             and s.get('branch') == state.get('branch')), None)
            if matching:
                state.update(matching)
    decision = decide_roles(roles, role_candidates=candidates, yong_candidates=zd.get("yong_candidates"))
    if hidden:
        flying = next((s for s in moving_states if s.get('position') == fu['position']), {})
        emergence = hidden_emergence(yr, flying, moving_states)
        fu['conditional_emergence'] = emergence
        fu['emerge_type'] = emergence['status_label']
        fu['desc'] = f"第{fu['position']}爻飞{fu.get('fei_branch','')}伏{fu['fu_branch']}：" + emergence['status_label'] + '。' + emergence['note']
        decision['hidden_emergence'] = emergence
        decision["status"] = "hidden_use_requires_emergence"
        decision["status_label"] = emergence['status_label']
        decision["conclusion"] = "待核出伏"
        decision["conditions"].append(f"伏{yong_lq}{fu['fu_branch']}在第{fu['position']}爻；飞神{fu.get('fei_liuqin','')}{fu.get('fei_branch','')}")
        for r in emergence['positive_conditions'] + emergence['adverse_conditions']:
            if r['matched']:
                decision['conditions'].append(r['label'] + '：' + '、'.join(r['evidence']))
        if emergence['requires_void_timing']:
            decision["waiting_conditions"].append("伏神有旬空原始标记，须核旺衰、填实、冲空与出旬时点，不能提前判为已经出伏")
        if emergence['status'] == 'mixed':
            decision["waiting_conditions"].append("六用与五不用均有实际条件命中，须逐条核制约与救应，不以数量相抵")
        decision["verdict"] = decision["status_label"] + "。" + "；".join(decision["conditions"]) + "。"
    # 盘面、综合卡和Agent拿同一份事实及同一条裁决，避免各自重新挑用神。
    zd.update(roles=roles, role_candidates=candidates, decision_model=decision,
              diagnostic_only=True, score=None, conclusion=decision["conclusion"],
              verdict=decision["verdict"], fu_shen=hidden, hidden_location_pending=False)
    result["zonghe_duan"] = zd
    # One record per actual target; shared by the frontend and AI fact encoder.
    result['line_interactions'] = line_interactions
    # Hidden-use resolution above can replace all four candidate groups. The
    # change panel must consume that final group, not the pre-resolution copy.
    # A concealed use at the same position is NOT the moving flying line.
    from .advanced_features import analyze_hua_he_chong
    result['hua_he_chong'] = analyze_hua_he_chong(result.get('yaos', []), role_states=candidates)
    effects = decision["effects"]

    def role_text(role):
        rows = effects.get(role, [])
        if not rows:
            return role + "本卦未现；须连同日月与伏神核验，不能据此断无生扶或无克制。"
        return "；".join(f"第{e['position']}爻{e.get('liu_qin','')}{e['branch']}：{e['status_label']}（"
                       + "、".join(e["reasons"] + e["waiting"]) + "）" for e in rows)

    def dim(name, text):
        return {"dim": name, "text": text, "polarity": "中"}

    adverse = [label for key, label in (("is_kong_raw","旬空原始标记"), ("yuepo_raw","月冲原始标记"),
                 ("ripo","日破"), ("entombed","日墓")) if yr.get(key)]
    dims = [
        dim("用神现伏", ("伏神" if hidden else "明爻") + f"{yong_lq}{yr.get('branch','')}，第{yr.get('position')}爻；"
            + ("飞伏待提拔" if hidden else zd.get("selection_policy", "按所占事项定位"))),
        dim("旺衰得令", "、".join(yr.get("ws_notes", [])) or "未提供足够月日状态"),
        dim("动静化象", "伏神不沿用同位飞爻的动静和变爻；另核飞神、日月及动爻对伏神的作用" if hidden else
            ("明动" if yr.get("is_dong") else yr.get("day_clash_status") or "静爻")
            + "；" + (yr.get("hua") or "本爻无动化关系，仍须核他爻发动作用")),
        dim("空破墓绝", "、".join(adverse + yr.get("void_rescued_by", []) + yr.get("month_break_rescued_by", []))
            or "本层未见空、破、日墓；不代表其他层无制约"),
        dim("元神生扶", role_text("原神")),
        dim("忌神克制", role_text("忌神")),
        dim("世应关系", zd.get("shiying") or "世应须依所占身份、各爻生克条件辨，不单凭关系断成败"),
        dim("仇神与通关", role_text("仇神") + "；" + decision["verdict"]),
    ]
    # 保留动化、合局结构，不以“凑齐三支”或吉凶数目抵消用神的破败条件。
    for line in (result.get("hua_bian") or {}).get("moving_lines", []):
        dims.append(dim("逐爻动化", f"第{line.get('position')}爻{line.get('orig_branch')}→{line.get('changed_branch')}："
                        + "、".join(f.get("type", "") for f in line.get("facets", []))
                        + "；各化象须依该爻为用元忌仇及日月作用解释，不累计成事分。"))
    combinations = result.get("sanhe_sanhui") or {}
    for kind in ("sanhe", "sanhui", "ban_sanhe"):
        for group in combinations.get(kind, []):
            dims.append(dim("合会结构", str(group.get("name", "")) + "，支：" + "、".join(group.get("branches", []))
                            + "；目前仅确认组合支齐，成局须另核动爻、日月和空破，不能自动加力。"))
    for item in decision["waiting_conditions"]:
        dims.append(dim("应期待核", item))
    yuan, ji = roles.get("原神") or {}, roles.get("忌神") or {}
    return {
        "available": True, "yong_shen_name": zd.get("yong_shen") or yong_lq,
        "present_state": "伏" if hidden or yr.get("hidden") else "现",
        "dimensions": dims, "verdict": decision["verdict"],
        "verdict_level": "neutral", "net_score": None, "diagnostic_only": True,
        "paragraph": " ⟹ ".join(f"〔{d['dim']}〕{d['text']}" for d in dims),
        "decision_model": decision,
        "role_check": {
            "yuanshen_ok": not yuan.get("present") or yuan.get("liu_qin") == expected_yuanshen(yong_lq),
            "jishen_ok": not ji.get("present") or ji.get("liu_qin") == expected_jishen(yong_lq),
            "expected_yuanshen": expected_yuanshen(yong_lq), "expected_jishen": expected_jishen(yong_lq),
        },
    }

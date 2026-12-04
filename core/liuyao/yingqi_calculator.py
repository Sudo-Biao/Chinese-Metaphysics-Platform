"""
core/liuyao/yingqi_calculator.py
================================
六爻应期候选与历法映射。日干支采用连续六十甲子，月候选以交节起月。

参考《增删卜易·各门类应期总注章》《进神退神章》：静爻值冲、动爻合值，
还要区分用忌、大象吉凶、空破墓与事情远近。此处输出待核查候选，
项目优先级不表示古籍排序或预测概率，历法日期也不表示该日事件必然发生。
回头生克不能简化成“冲化神即成败”；三合缺字须有实际动爻条件。
未覆盖条件列在 methodology，不宣称已实现上述各书全部断法。
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, date, timedelta
from typing import Dict, Any, List, Optional, Tuple

from core.constants import (
    DIZHI, DIZHI_WUXING, WUXING_SHENG, WUXING_KE,
    LIUHE, LIUCHONG, SANHE_MAP,
)

# ─────────────────────────────────────────────────────────────
# 基础常量
# ─────────────────────────────────────────────────────────────

# 五行墓库（古法：木墓于未、火墓于戌、金墓于丑、水土墓于辰）
TOMB_OF_WUXING: Dict[str, str] = {
    "木": "未", "火": "戌", "金": "丑", "水": "辰", "土": "辰",
}

# 应期类型展示颜色（与前端图例统一）
TYPE_COLOR: Dict[str, str] = {
    "逢冲应期": "#3498db",
    "逢合应期": "#27ae60",
    "三合应期": "#9b59b6",
    "出空填实": "#e67e22",
    "冲空起爻": "#e67e22",
    "冲墓开库": "#c0392b",
    "值用本气": "#16a085",
    "化进神日": "#2980b9",
    "化退神日": "#8e44ad",
    "生扶之日": "#16a085",
    "变爻逢值": "#8e44ad",
}

_STRONG = ("旺", "相")
_WEAK = ("休", "囚", "死")
TIMING_SOURCE = '《增删卜易·各门类应期总注章第又二十六》'


# ─────────────────────────────────────────────────────────────
# 干支历法工具（基于 lunar_python，回退到纯 60 甲子循环）
# ─────────────────────────────────────────────────────────────

def _day_ganzhi(d: date) -> str:
    """返回某公历日的日干支，如 '己巳'。统一走历法底座。"""
    from datetime import datetime as _dtm
    from core.calendar.solar_terms import day_ganzhi_at
    return day_ganzhi_at(_dtm(d.year, d.month, d.day))


def _day_zhi(d: date) -> str:
    return _day_ganzhi(d)[-1]


def _month_ganzhi(d: date) -> str:
    from datetime import datetime as _dtm
    from core.calendar.solar_terms import month_ganzhi_at
    gz = month_ganzhi_at(_dtm(d.year, d.month, d.day))
    return gz if gz and not gz.startswith("?") else ""


def _roll_future_dates(
    start: date, target_branch: str, count: int = 2, max_days: int = 120
) -> List[Dict[str, Any]]:
    """
    自占卦日次日起，向后扫描 max_days 天，找出日支 == target_branch 的
    最近 count 个公历日。返回 [{date, ganzhi, day_zhi, days_ahead, scope}]。
    """
    if not target_branch:
        return []
    hits: List[Dict[str, Any]] = []
    for i in range(1, max_days + 1):
        d = start + timedelta(days=i)
        gz = _day_ganzhi(d)
        if gz[-1] == target_branch:
            hits.append({
                "date": d.isoformat(),
                "ganzhi": gz,
                "day_zhi": gz[-1],
                "days_ahead": i,
                "scope": "日",
            })
            if len(hits) >= count:
                break
    return hits


def _roll_future_months(
    start: date, target_branch: str, count: int = 1, max_months: int = 14
) -> List[Dict[str, Any]]:
    """Find future Jie-started month intervals, never a fabricated month-first date."""
    if not target_branch:
        return []
    hits: List[Dict[str, Any]] = []
    from core.calendar.solar_terms import get_jie_dates, month_ganzhi_at
    boundaries = sorted(stamp for year in range(start.year, start.year + 3)
                        for _, stamp in get_jie_dates(year))
    future = [stamp for stamp in boundaries if stamp.date() > start][:max_months]
    for stamp in future:
        mgz = month_ganzhi_at(stamp + timedelta(seconds=1))
        if mgz[-1] == target_branch:
            index = boundaries.index(stamp)
            hits.append({
                "date": stamp.date().isoformat(),
                "ganzhi": mgz,
                "day_zhi": mgz[-1],
                "days_ahead": (stamp.date() - start).days,
                "scope": "月",
                "starts_at": stamp.isoformat(),
                "ends_at": boundaries[index + 1].isoformat(),
                "time_basis": "UTC+08:00；以交节时刻起月，不以公历一日或中气换月",
            })
            if len(hits) >= count:
                break
    return hits


# ─────────────────────────────────────────────────────────────
# 五行 / 地支关系小工具
# ─────────────────────────────────────────────────────────────

def _wx(branch: str) -> str:
    return DIZHI_WUXING.get(branch, "")


def _sheng_me(wx: str) -> str:
    """生我之五行（母）。"""
    for k, v in WUXING_SHENG.items():
        if v == wx:
            return k
    return ""


def _branches_of_wuxing(wx: str) -> List[str]:
    return [b for b, w in DIZHI_WUXING.items() if w == wx]


def _sanhe_partners(branch: str) -> List[str]:
    pair = SANHE_MAP.get(branch)
    if not pair:
        return []
    return [pair[0], pair[1]]


# ─────────────────────────────────────────────────────────────
# 用神状态判定
# ─────────────────────────────────────────────────────────────

def _find_yong_yao(yaos: List[Dict], yong_shen_name: str) -> Optional[Dict]:
    """按用神名（六亲名 / 世爻 / 应爻）定位用神爻。多现时取动爻优先。"""
    if not yong_shen_name:
        return None
    cands: List[Dict] = []
    if yong_shen_name == "世爻":
        cands = [y for y in yaos if y.get("is_world")]
    elif yong_shen_name == "应爻":
        cands = [y for y in yaos if y.get("is_application")]
    else:
        cands = [y for y in yaos if y.get("liu_qin") == yong_shen_name]
    if not cands:
        return None
    # 动爻优先；其次世/应；否则取第一个
    moving = [y for y in cands if y.get("is_changing")]
    if moving:
        return moving[0]
    return cands[0]


def _strength_label(yao: Dict) -> str:
    st = yao.get("strength", {})
    if isinstance(st, dict):
        return st.get("label", "")
    return str(st or "")


def _is_entombed(yong_branch: str, day_zhi: str, changed_branch: str) -> Tuple[bool, str]:
    """
    用神是否入墓。返回 (是否入墓, 墓库支)。
    入日墓：日支为用神五行之墓库；
    化入墓：动爻所化之支为用神五行墓库；
    自临墓库支不是入墓条件；此函数未覆盖入他爻动墓与墓之冲、生等例外。
    """
    wx = _wx(yong_branch)
    tomb = TOMB_OF_WUXING.get(wx, "")
    if not tomb:
        return False, ""
    if day_zhi == tomb:
        return True, tomb
    if changed_branch and changed_branch == tomb:
        return True, tomb
    return False, ""


def _jin_tui(yong_branch: str, changed_branch: str) -> str:
    from core.liuyao.progression import classify_progression
    return classify_progression(yong_branch, changed_branch)


def _hui_tou(yong_branch: str, changed_branch: str) -> str:
    """化回头生 / 化回头克。返回 '生' | '克' | ''。"""
    if not changed_branch or yong_branch == changed_branch:
        return ""
    yb_wx = _wx(yong_branch)
    cb_wx = _wx(changed_branch)
    if not yb_wx or not cb_wx:
        return ""
    if WUXING_SHENG.get(cb_wx) == yb_wx:
        return "生"
    if WUXING_KE.get(cb_wx) == yb_wx:
        return "克"
    return ""


# ─────────────────────────────────────────────────────────────
# 候选应期生成（古法规则引擎）
# ─────────────────────────────────────────────────────────────

def _make_candidate(branch: str, ctype: str, principle: str, classic: str,
                    priority: int) -> Dict[str, Any]:
    return {
        "branch": branch,
        "type": ctype,
        "principle": principle,
        "classic": classic,
        "priority": priority,
        "color": TYPE_COLOR.get(ctype, "#888"),
    }


def _progression_candidates(yong_yao, resolved_state):
    """Chapter-based checkpoints, not a one-branch progress/retreat verdict.

    The intact 应期总注 gives 申→酉: 申/巳, 酉→申: 申/寅.
    进神退神 additionally requires original/changed strength, void/break and
    near/far scope; its cases also use the changed branch's filling date.
    Preserve the same-line resolved record instead of recalculating a verdict.
    """
    original, changed = yong_yao.get('branch'), yong_yao.get('changed_branch')
    direction = _jin_tui(original, changed)
    if not direction:
        return []
    resolved = resolved_state or {}
    relations = resolved.get('moving_relations') or {}
    record = deepcopy(relations.get('progression'))
    waiting = list((record or {}).get('waiting', []))
    if not record:
        waiting.append('尚无同爻进退条件记录，须核动变双方日月旺衰、空破及生扶')
    if direction == '进':
        branches = [(original, '本爻逢值'), (LIUHE.get(original), '本爻逢合'),
                    (changed, '变爻逢值；若变爻空破，还须核填实条件')]
    else:
        branches = [(changed, '退神逢值'), (LIUCHONG.get(changed), '退神逢冲')]
        waiting.append('须分别判断近事得时不退与久事待休囚而退，不以退神二字断立即退败')
    return [{**_make_candidate(branch, f'化{direction}神日',
                f'{original}动化{changed}为化{direction}，逢{branch}列作{basis}的核查候选；'
                + '；'.join(dict.fromkeys(waiting + ['须合喜忌、整体生克及所问远近，不保证此日成败'])),
                TIMING_SOURCE + '；《增删卜易·进神退神章第二十九》', 3),
             'condition_status': 'conditional_progression_checkpoint',
             'condition_record': {'position': yong_yao.get('position'), 'direction': direction,
                 'original_branch': original, 'changed_branch': changed, 'basis': basis,
                 'progression': record, 'outcome_established': False}}
            for branch, basis in branches if branch]


def _generate_candidates(
    yong_yao: Dict, day_zhi: str, kong_wang: List[str], yaos=None, resolved_state=None,
) -> List[Dict[str, Any]]:
    """根据用神状态产出候选应期地支（含古籍依据、优先级）。"""
    yb = yong_yao.get("branch", "")
    if not yb:
        return []
    strength = _strength_label(yong_yao)
    if resolved_state:
        # Do not let a seasonal 死 overwrite the same line's 日月合参中和.
        # These are existing engine conditions, not a newly certified judgement.
        strength = resolved_state.get('wangshuai', '')
    strong = strength in (*_STRONG, '旺相')
    weak = strength in (*_WEAK, '休囚', '无气')
    is_kong = bool(yong_yao.get("kong_wang"))
    is_changing = bool(yong_yao.get("is_changing"))
    changed_branch = (yong_yao.get("changed_branch", "") or "") if is_changing else ""

    chong = LIUCHONG.get(yb, "")
    he = LIUHE.get(yb, "")
    cands: List[Dict[str, Any]] = []

    # ── A. 用神旬空：出空填实 / 冲空起爻（最优先，空则事悬而未决）──
    if is_kong:
        # 出空填实：用神本支日（空支之日必在出旬之后，自然填实）
        cands.append(_make_candidate(
            yb, "出空填实",
            f"用神{yong_yao.get('liu_qin','')}爻临{yb}旬空，待出旬逢{yb}日填实而应",
            TIMING_SOURCE + '；《增删卜易·旬空章》', 1,
        ))
        if chong:
            cands.append(_make_candidate(
                chong, "冲空起爻",
                f"旬空逢{chong}日冲空，空而被冲则起，亦为应期",
                "《增删卜易·旬空章》", 2,
            ))
        # 旺空可填实速、衰空真空迟，仅调整优先级文字，不改候选

    # ── B. 用神入墓：冲开墓库 / 值用神之日 ──
    entombed, tomb = _is_entombed(yb, day_zhi, changed_branch)
    if resolved_state and isinstance(resolved_state.get('tomb_conditions'), dict):
        entombed = bool(resolved_state['tomb_conditions'].get('blocked'))
        # Three-tomb conditions and releases are attached by calculate_yingqi;
        # do not generate an unconditional two-tomb fallback before that step.
        tomb = ''
    if entombed and tomb:
        tomb_chong = LIUCHONG.get(tomb, "")
        if tomb_chong:
            cands.append(_make_candidate(
                tomb_chong, "冲墓开库",
                f"用神{yb}入{tomb}墓，待{tomb_chong}日冲开墓库，用神出墓而应",
                "《增删卜易·墓库章》", 1,
            ))
        # 入三墓喜冲开 does not establish that merely valuing the use-line
        # releases a tomb. Do not invent that rule under a generic book name.

    # ── C. 用神发动：动者待合 + 进退/回头生克 ──
    if is_changing:
        # Empty/broken progressions still have filling conditions in the
        # complete chapter; don't discard them just because the use is void.
        cands.extend(_progression_candidates(yong_yao, resolved_state))
    if is_changing and not is_kong:
        ht = _hui_tou(yb, changed_branch)

        if ht:
            # 应期总注 distinguishes 大象吉而受克/大象凶而受克. Neither
            # 回头生 nor 回头克 alone proves "冲化神即成/即凶".
            cands.append(_make_candidate(
                changed_branch, "变爻逢值",
                f"{yb}动化{changed_branch}，存在回头{ht}关系；变爻逢值列作时间线索，须合大象、用神及生克条件定取舍，不能单凭此关系断成败",
                "《增删卜易·各门类应期总注章》", 3,
            ))

        # 一般动爻：逢合之日应（动者待合）+ 值日
        if he:
            cands.append(_make_candidate(
                he, "逢合应期",
                f"用神发动，动者待合，逢{he}日合住用神之日应验",
                TIMING_SOURCE, 2,
            ))
        cands.append(_make_candidate(
            yb, "值用本气",
            f"用神动而逢值，{yb}日临用神本气亦可应",
            TIMING_SOURCE, 4,
        ))

    # ── D. 用神安静（不动、不空、不墓）：静者待冲 ──
    if (not is_changing) and (not is_kong) and (not entombed):
        if chong:
            if strong:
                cands.append(_make_candidate(
                    chong, "逢冲应期",
                    f"用神{yb}{strength or '有气'}而静，静者待冲，逢{chong}日冲动（暗动）即应",
                    TIMING_SOURCE, 1,
                ))
            elif weak:
                # 衰静：先生扶、后逢冲
                mother = _sheng_me(_wx(yb))
                for mb in _branches_of_wuxing(mother):
                    cands.append(_make_candidate(
                        mb, "生扶之日",
                        f"用神{yb}{strength or '无气'}而静，衰逢冲则散，须先于{mb}日得生扶",
                        TIMING_SOURCE, 2,
                    ))
                cands.append(_make_candidate(
                    chong, "逢冲应期",
                    f"用神得生扶后，再逢{chong}日冲动方应",
                    TIMING_SOURCE, 3,
                ))
            else:
                cands.append(_make_candidate(
                    chong, '逢冲应期',
                    f'用神{yb}安静，综合记录为{strength or "未定"}；逢{chong}列作冲动核查点，'
                    '须分别复核日月扶克及空破墓，不把季节状态单独裁为旺静受冲或衰静冲散，也不保证此日成事。',
                    '《增删卜易·各门类应期总注章》', 3))
        # 旺相静爻亦可值本气日应
        if strong:
            cands.append(_make_candidate(
                yb, "值用本气",
                f"用神{strength}而静，逢{yb}日列作静爻逢值候选；仍须合全卦条件，不由此承诺旬日内成事",
                TIMING_SOURCE, 3,
            ))

    # 虚三待用 needs two distinct participating moving branches. A single
    # use-line plus one calendar branch never makes all three present.
    triple = {yb, *_sanhe_partners(yb)}
    moving = {y.get('branch') for y in (yaos or []) if y.get('is_changing')}
    present = triple & moving
    if len(triple) == 3 and yb in present and len(present) == 2:
        missing = next(iter(triple - present))
        candidate = _make_candidate(
            missing, "三合应期",
            f"卦中两支动而缺{missing}，逢{missing}日列为虚三待用的补支候选；仍须核局中空破墓、用神与世应关系，不因补齐字面就断吉或认定已经成局",
            "《增删卜易·六合章》三合部分", 4)
        candidate['condition_status'] = 'two_moving_branches_waiting_for_third'
        cands.append(candidate)

    # 去重（同 branch+type 合并），保留最高优先级
    dedup: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for c in cands:
        key = (c["branch"], c["type"])
        if key not in dedup or c["priority"] < dedup[key]["priority"]:
            dedup[key] = c
    return list(dedup.values())


# ─────────────────────────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────────────────────────

def calculate_yingqi(
    yaos: List[Dict[str, Any]],
    yong_shen_name: str,
    day_zhi: str = "",
    month_zhi: str = "",
    kong_wang: Optional[List[str]] = None,
    divine_date: Optional[datetime] = None,
    *, selected_position: Optional[int] = None, resolved_state: Optional[Dict] = None,
) -> Dict[str, Any]:
    """
    应期精算主入口。

    参数
    ----
    yaos            : najia 标注后的六爻列表（含 branch / liu_qin / strength /
                      kong_wang / is_changing / changed_branch / is_world ...）
    yong_shen_name  : 用神名（六亲名 / 世爻 / 应爻）
    day_zhi         : 占卦日日支
    month_zhi       : 占卦月令地支
    kong_wang       : 旬空地支列表
    divine_date     : 占卦时刻（缺省为 now）

    返回
    ----
    {
      "available": bool,
      "yong_shen": {...},
      "state_summary": "...",
      "candidates": [ {branch,type,principle,classic,priority,color,dates:[...]} ],
      "calendar_hits": [ {date,ganzhi,day_zhi,days_ahead,scope,type,color,...} ],
      "primary": {...},          # 项目排序下优先核查，不是发生概率
      "verdict": "...",
    }
    """
    kong_wang = kong_wang or []
    if divine_date is None:
        divine_date = datetime.now()
    base_date = divine_date.date() if isinstance(divine_date, datetime) else divine_date

    yong_yao = (_find_yong_yao(yaos, yong_shen_name) if selected_position is None else
                next((y for y in yaos if y.get('position') == selected_position), None))
    if yong_yao and selected_position is not None:
        matching = (yong_yao.get('is_world') if yong_shen_name == '世爻' else
                    yong_yao.get('is_application') if yong_shen_name == '应爻' else
                    yong_yao.get('liu_qin') == yong_shen_name)
        if not matching:
            raise ValueError('应期目标爻与本次取用对象不一致')
    if yong_yao and resolved_state:
        if resolved_state.get('position') != yong_yao.get('position') or resolved_state.get('branch') != yong_yao.get('branch'):
            raise ValueError('应期不得借用另一爻的空破墓状态')
        # Keep raw seasonal strength distinct from the final combined state.
        # Effective void status, however, must be the same resolved condition.
        yong_yao = {**yong_yao, 'kong_wang': bool(resolved_state.get('is_kong'))}
    if not yong_yao or not yong_yao.get("branch"):
        return {
            "available": False,
            "reason": "未能定位用神爻或用神无纳甲地支，无法推算应期",
            "yong_shen_name": yong_shen_name,
        }

    yb = yong_yao.get("branch", "")
    strength = _strength_label(yong_yao)
    is_kong = bool(yong_yao.get("kong_wang"))
    is_changing = bool(yong_yao.get("is_changing"))
    entombed, tomb = _is_entombed(yb, day_zhi, (yong_yao.get("changed_branch", "") or "") if is_changing else "")

    # ── 生成候选并落到具体日期 ──
    candidates = _generate_candidates(yong_yao, day_zhi, kong_wang, yaos, resolved_state)
    if resolved_state and isinstance(resolved_state.get('tomb_conditions'), dict):
        tombs = resolved_state['tomb_conditions']
        candidates = [c for c in candidates if c['type'] != '冲墓开库']
        entombed = bool(tombs.get('blocked'))
        for condition in tombs.get('conditions', []):
            release = condition.get('release_branch')
            if not isinstance(release, str) or release not in DIZHI:
                continue
            candidate = _make_candidate(release, '冲墓开库',
                f"第{selected_position}爻{yb}的{condition.get('type', '墓象')}在{condition.get('branch', '')}，"
                f"当前{condition.get('status_label', '待核')}；逢{release}只列冲墓核查点，"
                '须保留既有生扶救应及用神条件，不以墓象存在认定已被阻断，不保证此日成事。',
                '《增删卜易·生旺墓绝章》；沿用本次综合断的三墓条件', 3)
            candidate['condition_record'] = dict(condition)
            candidates.append(candidate)
        tomb = '、'.join(dict.fromkeys(c.get('branch', '') for c in tombs.get('conditions', []) if c.get('effective_block')))
    calendar_hits: List[Dict[str, Any]] = []
    for c in candidates:
        dates = _roll_future_dates(base_date, c["branch"], count=2, max_days=120)
        # 衰弱/大事亦给「应月」参考（仅生扶/逢冲类，取一个月）
        timing_strength = resolved_state.get('wangshuai', '') if resolved_state else strength
        if timing_strength in (*_WEAK, '休囚', '无气') and c["type"] in ("生扶之日", "逢冲应期"):
            dates = dates + _roll_future_months(base_date, c["branch"], count=1)
        c["dates"] = dates
        for d in dates:
            calendar_hits.append({
                **d,
                "branch": c["branch"],
                "type": c["type"],
                "color": c["color"],
                "principle": c["principle"],
                "classic": c["classic"],
                "priority": c["priority"],
            })

    # ── 排序：优先级升序，其次最近 ──
    candidates.sort(key=lambda c: (c["priority"],
                                   c["dates"][0]["days_ahead"] if c.get("dates") else 9999))
    calendar_hits.sort(key=lambda h: (h["priority"], h["days_ahead"]))

    # ── 状态摘要 ──
    flags = []
    if is_changing:
        flags.append("发动")
    else:
        flags.append("安静")
    flags.append(strength or "—")
    if resolved_state:
        flags[-1] = f'季节{strength or "未定"}；综合候选{resolved_state.get("wangshuai", "未定")}'
    if is_kong:
        flags.append("旬空")
    if entombed:
        flags.append(f"入{tomb}墓")
    state_summary = (
        f"用神{yong_yao.get('liu_qin','')}爻 {yb}"
        f"（{_wx(yb)}），{ '、'.join(flags) }"
    )

    # ── 项目排序下优先核查的候选（不是概率排名）──
    primary = None
    for c in candidates:
        if c.get("dates"):
            d0 = c["dates"][0]
            primary = {
                "date": d0["date"],
                "ganzhi": d0["ganzhi"],
                "days_ahead": d0["days_ahead"],
                "scope": d0["scope"],
                "branch": c["branch"],
                "type": c["type"],
                "principle": c["principle"],
                "classic": c["classic"],
                "color": c["color"],
            }
            break

    # ── 结论 ──
    if primary:
        verdict = (
            f"优先核查的应期候选：{primary['date']}（{primary['ganzhi']}{primary['scope']}，"
            f"第{primary['days_ahead']}日），{primary['type']}——{primary['principle']}"
        )
    else:
        verdict = "当前规则未得到未来候选落点；这不表示事情必然拖延或不会发生。"

    tempo = ('缓急须依同一爻的日月、动变、空破墓与事项远近合参；'
             '此处不因季节旺相休囚死就定十日内见验或迟速。')

    # The UI displays this exact server schedule, not another simplified
    # divination model. Offset 1 is tomorrow, never today's branch labelled 1.
    calendar = []
    for offset in range(1, 61):
        stamp = base_date + timedelta(days=offset)
        gz = _day_ganzhi(stamp)
        calendar.append({'date': stamp.isoformat(), 'ganzhi': gz, 'days_ahead': offset,
                         'candidates': [{k: c[k] for k in ('type', 'color', 'principle', 'classic')}
                                        for c in candidates if c['branch'] == gz[-1]]})
    return {
        "available": True,
        "yong_shen_name": yong_shen_name,
        "yong_shen": {
            "liu_qin": yong_yao.get("liu_qin", ""),
            "branch": yb,
            "element": _wx(yb),
            "strength": strength,
            "combined_strength": resolved_state.get('wangshuai') if resolved_state else None,
            "is_kong": is_kong,
            "is_changing": is_changing,
            "entombed": entombed,
            "tomb": tomb,
            "position": yong_yao.get("position", 0),
        },
        "state_summary": state_summary,
        "resolved_conditions": deepcopy(resolved_state),
        "state_scope": "状态摘要中的旺相休囚死是纳甲层季节状态；综合层的日月动变、有效空破墓见resolved_conditions，不互相冒充。",
        "tempo": tempo,
        "candidates": candidates,
        "calendar_hits": calendar_hits,
        "primary": primary,
        "verdict": verdict,
        "divine_date": base_date.isoformat(),
        "calendar": calendar,
        "methodology": {
            "ranking": "项目候选优先级，不是经验证的发生概率",
            "calendar": "未来60个公历日按公共历法层逐日计算；日/月候选分开",
            "limitations": ["候选日期不能代替全卦用神、旺衰、空破墓、生克制化与事项远近的判断",
                            "三合这里只核两动支待补，未覆盖全部动变成局与暗动分支",
                            ("三墓与救应沿用同一目标爻的综合断记录；候选冲墓日并不证明当日救应成立" if resolved_state else
                             "入墓这里只核日墓与动化墓；他爻动墓、墓之生冲及用神旺衰例外仍须合全卦复核"),
                            "进退关系采用1925本卷二所列七组；其他版本须分别对读"],
        },
    }


def resolved_yingqi(result: Dict[str, Any]) -> Dict[str, Any]:
    """Use every final, located 用神 candidate, never reselect a first line.

    《增删卜易·两现章》contains both the common preference and counterexamples
    that use the empty/broken line. Keep the cases separate, not a new score or
    an invented single winner. The underlying timing/calendar rules stay local.
    """
    zonghe = result.get('zonghe_duan') or {}
    name = zonghe.get('yong_shen') or (result.get('topic_analysis') or {}).get('yong_shen_name')
    states = (zonghe.get('role_candidates') or {}).get('用神') or [(zonghe.get('roles') or {}).get('用神', {})]
    states = [s for s in states if s.get('present') and not s.get('hidden') and s.get('position') in range(1, 7)]
    if len({s['position'] for s in states}) != len(states):
        raise ValueError('综合断用神候选位置重复，不能合并应期')
    if not states:
        return {'available': False, 'yong_shen_name': name,
                'reason': '尚无明确现爻用神候选；伏神不可借同位飞神的状态冒算应期。'}
    stamp = datetime.fromisoformat(result['divine_date'])  # no current-time substitution on bad input
    readings = [calculate_yingqi(result.get('yaos', []), name, result.get('day_zhi', ''),
                result.get('month_zhi', ''), result.get('kong_wang_branches', []), stamp,
                selected_position=s['position'], resolved_state=s) for s in states]
    if any(not r['available'] for r in readings):
        raise ValueError('综合断与应期未能定位同一组用神，停止合并')
    if len(readings) == 1:
        return {**readings[0], 'selection_pending': False, 'candidate_count': 1}
    return {'available': True, 'yong_shen_name': name, 'selection_pending': True, 'candidate_count': len(readings),
            'divine_date': stamp.date().isoformat(), 'candidate_readings': readings,
            'primary': None, 'candidates': [], 'calendar_hits': [], 'calendar': [],
            'state_summary': '、'.join(f"第{r['yong_shen']['position']}爻{r['yong_shen']['branch']}" for r in readings) + '分列，取舍尚未裁定。',
            'verdict': '用神多现：各候选的空破墓、救应及日期分别列出，不把其中一爻的应期移给另一爻，也不预定唯一成事日期。',
            'methodology': {'selection': '沿用综合断全部已定位的用神候选；不按动爻优先或数组首项另取。',
                'source_scope': '增删卜易两现章的通则与反例合读；分列不是已完成取舍。'}}

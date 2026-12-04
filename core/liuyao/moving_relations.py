"""Same-chart directed relations, with separate structure and transmission.

Zengshan: 动静生克 / 动变生克冲合 / 元神忌神衰旺 / 进神退神.
No changed line acts on another position; no votes/weights decide an outcome.
Dependencies remain explicit when opposed. A circular chain never proves itself.
"""
from copy import deepcopy

from core.constants import WUXING_SHENG as SHENG, WUXING_KE as KE, DIZHI_WUXING as WX
from .hidden_tomb_conditions import calendar_support, three_tombs, CHONG

COMBINES = dict(zip('子丑寅卯辰巳午未申酉戌亥', '丑子亥戌酉申未午巳辰卯寅'))
SOURCE = {
    'edition_id': 'zengshan-buyi-wikisource-2572918',
    'source_url': 'https://zh.wikisource.org/w/index.php?oldid=2572918&title=增刪卜易',
    'chapters': ['元神忌神衰旺章第十', '動靜生克章第十四', '動變生克沖合章第十五', '進神退神章第二十九'],
    'scope': '固定四卷电子传本的完整篇章；未冒充1925影印校本，未宣称占验准确率。',
}


def identity(state):
    return (state.get('position'), bool(state.get('hidden')))


def name(state):
    return f"{'伏于' if state.get('hidden') else ''}第{state.get('position')}爻{state.get('branch', '')}"


def relation(source, target):
    sw, tw = WX.get(source.get('branch')), WX.get(target.get('branch'))
    if not sw or not tw:
        return None
    if SHENG.get(sw) == tw:
        return '生'
    if KE.get(sw) == tw:
        return '克'
    return None


def change_record(state, kong):
    """Calendar acts on a changed line; another line must not be substituted."""
    if state.get('hidden') or not state.get('is_dong') or state.get('changed_branch') not in WX:
        return None
    from .zonghe_duan import _role_state
    changed = _role_state({'position': state['position'], 'branch': state['changed_branch']},
                          state.get('month_branch', ''), state.get('day_branch', ''), kong)
    # A changed line is not a new static natal line eligible for 暗动/日破.
    record = {'branch': changed['branch'], 'calendar_notes': changed['ws_notes'],
              'void_raw': changed['is_kong_raw'], 'month_break': changed['yuepo'],
              'day_clash_raw': changed['day_clash_raw'],
              'calendar_supported': bool(calendar_support(changed)),
              'scope': '只回头作用于本位；此处日月记录不将变爻另算暗动',
              'return_relation': relation(changed, state), 'pending': []}
    if record['void_raw']:
        record['pending'].append('变爻旬空，须核填实或冲空时点，不能把本爻动不为空移给变爻')
    if record['month_break']:
        record['pending'].append('变爻月破，须核实破、出月及日月救应')
    return record


def progression_record(state, change, incoming):
    hua = state.get('hua', '')
    direction = '退' if '退神' in hua else '进' if '进神' in hua else None
    if not direction or not change:
        return None
    original_supported = bool(calendar_support(state))
    moving_supported = [r['source_position'] for r in incoming if r['relation'] == '生' and r['effective'] is True]
    waiting = []
    if state.get('is_kong_raw') or state.get('yuepo') or change['void_raw'] or change['month_break']:
        waiting.append('动爻或变爻有空破，进退须核填实时点，不把空破写成永不进退')
    if direction == '退':
        if original_supported or change['calendar_supported'] or moving_supported:
            label = '化退但有扶，近事不径断已退'
            waiting.append('原章区分近事得时不退与久事待休囚而退；未明确所问远近时不能断力量立即消退')
        else:
            label = '化退且未见本层扶助'
            waiting.append('动变俱休囚才可按及时而退；仍须合其他动爻制化，不能仅见退字断事败')
    else:
        label = '动变有扶，核乘势而进' if original_supported and change['calendar_supported'] else '化进仍须核得时条件'
        if not (original_supported and change['calendar_supported']):
            waiting.append('原章区分乘势而进、休囚待时、一衰待旺与空破待填实，不以化进二字直接判有效')
    return {'direction': direction, 'status_label': label, 'original_calendar_supported': original_supported,
            'changed_calendar_supported': change['calendar_supported'], 'moving_support_positions': moving_supported,
            'waiting': waiting, 'outcome_established': False}


def enrich_moving_relations(candidates, all_states, kong):
    """Attach independent records to every final role candidate, including hidden use.

    Transmission starts with each source's actual calendar/change/tomb conditions.
    Opposing dependencies are propagated as unresolved, not counted away. We do
    not recursively promote a source just because another uncertain source helps it.
    """
    from .conditional_decision import role_effect
    states = {identity(s): deepcopy(s) for s in all_states}
    if len(states) != len(all_states):
        raise ValueError('同一明爻位置重复，不能构建生克关系')
    for group in candidates.values():
        for state in group:
            if state.get('present'):
                states[identity(state)] = deepcopy(state)
    states = {key: states[key] for key in sorted(states)}
    for state in states.values():
        state.pop('moving_relations', None)  # repeat synthesis is deterministic
    originals = [s for s in states.values() if not s.get('hidden')]
    quiet = not any(s.get('is_effectively_active') for s in originals)
    for state in states.values():
        state['tomb_conditions'] = three_tombs(state, originals)
    providers, capacities, changes = {}, {}, {}
    for key, state in states.items():
        changes[key] = change_record(state, kong)
        if state.get('hidden'):
            continue  # 出伏 is separately required before a hidden line acts outwards.
        active = bool(state.get('is_effectively_active', state.get('is_dong')))
        static_supported = quiet and state.get('wangshuai') in ('旺', '相', '旺相')
        if not (active or static_supported):
            continue
        providers[key] = state
        base = role_effect(state, '用神')
        pending = list(base.get('waiting', []))
        change = changes[key]
        effective = base['effective']
        # 回头生 is not an unconditional rescue when its changed branch is pending.
        if change and change['return_relation'] and change['pending']:
            pending.extend(change['pending'])
            if effective is True:
                effective = None
        progression = progression_record(state, change, [])
        if progression:
            pending.extend(progression['waiting'])
            if effective is True and (progression['direction'] == '退' or change['pending']):
                effective = None
        capacities[key] = {'effective': effective, 'reasons': base['reasons'], 'pending': pending,
                           'source_mode': '明动' if state.get('is_dong') else '暗动' if active else '全静卦旺相爻',
                           'dependent_on': []}
    edges = []
    for skey, source in providers.items():
        for tkey, target in states.items():
            if skey == tkey:
                continue
            kind = relation(source, target)
            if not kind:
                continue
            edges.append((skey, tkey, kind))
    # A provider under an independently possible control is not certified by
    # its calendar alone. Its outgoing edges retain that dependency.
    for skey, tkey, kind in edges:
        if tkey in capacities and kind == '克' and capacities[skey]['effective'] is not False:
            capacities[tkey]['dependent_on'].append(skey)
            if capacities[tkey]['effective'] is True:
                capacities[tkey]['effective'] = None
    selected_keys = {identity(s) for group in candidates.values() for s in group if s.get('present')}
    target_groups = [*candidates.values(), [s for key, s in states.items() if key not in selected_keys]]
    records = {}
    for role_states in target_groups:
        for target in role_states:
            if not target.get('present'):
                continue
            key = identity(target)
            target['tomb_conditions'] = deepcopy(states[key]['tomb_conditions'])
            rows = []
            for skey, tkey, kind in edges:
                if tkey != key:
                    continue
                source, capacity = providers[skey], capacities[skey]
                dependency = [name(providers[d]) + '动克该作用爻' for d in capacity['dependent_on']]
                row = {'source_position': source['position'], 'source_branch': source['branch'],
                       'source_changed_branch': source.get('changed_branch') if source.get('is_dong') else None,
                       'target_position': target['position'], 'target_branch': target['branch'],
                       'target_hidden': bool(target.get('hidden')), 'source_layer': '本卦',
                       'relation': kind, 'effective': capacity['effective'],
                       'source_mode': capacity['source_mode'],
                       'waiting': list(dict.fromkeys(capacity['pending'] + dependency)),
                       'status_label': '本层具作用条件' if capacity['effective'] is True else
                           '作用爻本身受阻' if capacity['effective'] is False else '作用须合制约与时点',
                       'conditions': list(dict.fromkeys(capacity['reasons'] + capacity['pending'] + dependency)),
                       'also_combines': COMBINES.get(source['branch']) == target['branch'],
                       'also_clashes': CHONG.get(source['branch']) == target['branch']}
                if row['also_combines']:
                    row['conditions'].append('同见六合结构；动静、合起合绊和用神有气须分辨，不将生克与合重复计分')
                    row['waiting'].append('生克兼合的作用方式尚须分辨')
                    row['effective'] = None
                    row['status_label'] = '生克兼合，须按动静分辨作用'
                rows.append(row)
            change = changes.get(key)
            target['moving_relations'] = {
                'checked': True, 'target_position': target['position'], 'target_branch': target['branch'],
                'target_hidden': bool(target.get('hidden')), 'whole_chart_static': quiet,
                'relations': rows, 'own_change': change,
                'progression': progression_record(target, change, rows),
                'scope': '本卦动爻逐一对本位核生克；全静卦另列旺相爻。变爻仅回头，不向其他爻连边。',
                'note': '作用条件不是事情成败；扶克并见不以条数抵消，依赖受制的传递链不当作已通关。',
                'source': SOURCE.copy(),
            }
            records[key] = target['moving_relations']
    ordered = [records[key] for key in sorted(records)]
    from .generation_bridges import resolve_generation_bridges
    resolve_generation_bridges(ordered)
    return ordered

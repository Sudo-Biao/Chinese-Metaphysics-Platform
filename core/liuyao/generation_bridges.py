"""Resolve the specific 忌生元、元生用 path, not generic score cancellation.

《增删卜易·元神忌神衰旺章》 includes both the same-moving rule and
the rootless 大过之鼎 counterexample. A bridge only resolves that source's
direct control of that target. It cannot supply the target's independent root,
cancel another controller, or make a blocked/empty intermediary effective.
"""
from copy import deepcopy


def resolve_generation_bridges(records):
    # Read a frozen snapshot; processing order and an earlier resolved bridge
    # must not manufacture capacity for a later bridge or a circular chain.
    original = deepcopy(records)
    by_target = {(r['target_position'], r['target_hidden']): r for r in original}
    modes = {'明动', '暗动'}
    for record in records:
        target = (record['target_position'], record['target_hidden'])
        for control in record['relations']:
            control['structural_relation'] = control['relation']
            if control['relation'] != '克':
                continue
            paths = []
            for onward in by_target[target]['relations']:
                via = (onward['source_position'], False)
                if onward['relation'] != '生' or via == target or via[0] == control['source_position']:
                    continue
                intermediate = by_target.get(via)
                if not intermediate:
                    continue
                incoming = next((r for r in intermediate['relations']
                                 if r['source_position'] == control['source_position']
                                 and r['source_branch'] == control['source_branch']
                                 and r['relation'] == '生'), None)
                if not incoming:
                    continue
                moving = all(r['source_mode'] in modes for r in (incoming, onward))
                pending = list(dict.fromkeys(w for r in (incoming, onward) for w in r.get('waiting', [])))
                capable = all(r['effective'] is True for r in (incoming, onward))
                resolved = moving and capable and not pending and control['effective'] is True
                reasons = [] if resolved else [
                    *(r['status_label'] for r in (incoming, onward, control) if r['effective'] is not True),
                    *pending,
                    *([] if moving else ['同动条件未具；静爻生扶不能直接套用元忌同动']),
                ]
                paths.append({
                    'source_position': control['source_position'], 'source_branch': control['source_branch'],
                    'via_position': via[0], 'via_branch': onward['source_branch'],
                    'target_position': target[0], 'target_branch': record['target_branch'],
                    'target_hidden': target[1], 'resolved': resolved,
                    'status_label': '本层通关路径已具' if resolved else '通关路径有待满足的条件',
                    'conditions': list(dict.fromkeys(reasons)),
                    'rule': '忌生元、元生用；元忌须同动且两段能传递，用神根气另核',
                    'outcome_established': False,
                })
            control['bridge_paths'] = paths
            if any(p['resolved'] for p in paths):
                control['unmediated_effective'] = control['effective']
                control['effective'] = False
                control['resolution'] = 'generation_bridge'
                control['status_label'] = '经元神接续相生，不重复计为直接克用'
                control['conditions'].append('只化解此来源对本位的直接克，不替代用神根气、其他制约与应期')


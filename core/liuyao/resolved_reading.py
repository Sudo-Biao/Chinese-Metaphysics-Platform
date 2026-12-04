"""Read-only projections of the final conditional decision, never a second oracle."""


def timing_panel(result):
    resolved = result.get('yingqi') or {}
    name = (result.get('zonghe_duan') or {}).get('yong_shen') or resolved.get('yong_shen_name', '')
    if not resolved.get('available'):
        return {'available': False, 'yong_shen_name': name, 'rules_applied': [],
                'summary': resolved.get('reason') or '最终取用应期未完成，未沿用旧模板。',
                'source': 'final_resolved_yingqi'}
    cases = resolved.get('candidate_readings') or [resolved]
    rules = []
    for case in cases:
        target = case.get('yong_shen') or {}
        label = f"第{target.get('position')}爻{target.get('branch', '')}"
        for candidate in case.get('candidates', []):
            # The engine owns this principle and the corresponding date list.
            # Never recast release of one condition as overall success/failure.
            principle = candidate.get('principle') or candidate.get('condition')
            if principle:
                rules.append(f"【{label}·{candidate.get('type', '条件')}】{principle}。条件日期见该爻应期表，不代表事情已经成功或失败。")
    return {'available': True, 'yong_shen_name': name,
            'summary': '用神两现尚未裁定，各爻分别核条件与日期，不选唯一应期。' if resolved.get('selection_pending') else
                '应期只表示对应条件的候选时点，须合用神、动变和救应，不能单凭一个日期断成败。',
            'selection_pending': bool(resolved.get('selection_pending')), 'rules_applied': list(dict.fromkeys(rules)),
            'source': 'final_resolved_yingqi'}


def full_reading(result):
    from .full_reading import _gua_he_chong, _yao_tag
    zd = result.get('zonghe_duan') or {}
    decision = zd.get('decision_model') or {}
    if not result.get('yaos') or not decision or not (result.get('yongshen_judgment') or {}).get('available'):
        return {'available': False, 'reason': '完整条件合参尚未完成，不能用旧的吉凶模板代替。'}
    question, topic = result.get('question', ''), result.get('topic', '') or '综合'
    roles = zd.get('roles') or {}
    use = roles.get('用神') or {}
    name = zd.get('yong_shen') or (result.get('yingqi') or {}).get('yong_shen_name') or use.get('liu_qin', '')
    paragraphs = []

    def add(title, parts):
        text = '\n\n'.join(str(part) for part in parts if part)
        if text:
            paragraphs.append({'title': title, 'text': text})

    displayed_question = str(question or topic).rstrip()
    terminator = '' if displayed_question.endswith(('。', '？', '！', '?', '!', '.')) else '。'
    add('所问与用神', [f"所问：{displayed_question}{terminator}本次以{name}为用。", zd.get('selection_policy'),
        '用神两现的候选须各自分析，不将工程主候选改成唯一正确用神。' if len((zd.get('role_candidates') or {}).get('用神', [])) > 1 else ''])
    for role, effects in (decision.get('effects') or {}).items():
        parts = []
        for effect in effects:
            line = next((line for line in result['yaos'] if line.get('position') == effect.get('position')), {})
            tag = '' if effect.get('hidden') else _yao_tag(line)
            parts.append(f"{'伏于第' if effect.get('hidden') else '第'}{effect.get('position')}爻{effect.get('branch', '')}"
                         + (f"（{tag}）" if tag else '') + '：' + effect['status_label'] + '。'
                         + '；'.join(effect.get('reasons', [])))
        add('用神态势' if role == '用神' else role + '作用', parts or [role + '本卦未现，日月和伏藏另核，不据此断绝有无。'])
    moving = []
    for row in result.get('line_interactions', []):
        if row.get('own_change'):
            change = row['own_change']
            moving.append(f"第{row['target_position']}爻{row['target_branch']}发动，变{change['branch']}，只回头作用本位。"
                          + '；'.join(change['calendar_notes'] + change['pending']))
        if row.get('progression'):
            moving.append(row['progression']['status_label'] + '。' + '；'.join(row['progression']['waiting']))
    add('卦中动象', moving)
    group = _gua_he_chong([line.get('branch') or line.get('dizhi') for line in result['yaos']])
    if group:
        add('卦体合冲', [f"本卦为{group}结构。聚散取象须合所问、用神有气与具体生克，不能仅以卦名决定成败。"])
    combinations = result.get('sanhe_sanhui') or {}
    combination_rows = []
    for kind in ('sanhe', 'sanhui', 'ban_sanhe'):
        for item in combinations.get(kind, []):
            positions = '、'.join(str(position) for position in item.get('positions', []))
            location = f'（第{positions}爻）' if positions else '（原记录未列爻位）'
            combination_rows.append(str(item.get('name', '')) + location + '：' + '、'.join(item.get('branches', [])))
    if combination_rows:
        # Equal branch names can belong to distinct line pairs. Preserve every
        # pair with its locations rather than deleting apparently repeated data.
        add('合会结构', [*combination_rows,
            '本层保留组合记录；须另核动静、日月、空破及成局条件，不由齐支推出力量倍增。'])
    if decision.get('hidden_emergence'):
        emergence = decision['hidden_emergence']
        add('用神伏藏', [emergence['status_label'], *[
            row['label'] + '：' + '、'.join(row.get('evidence', []))
            for group in ('positive_conditions', 'adverse_conditions') for row in emergence.get(group, []) if row.get('matched')]])
    panel = timing_panel(result)
    add('应期', [panel['summary'], (result.get('duan_overview') or {}).get('yingqi_text')])
    add('待满足条件', decision.get('waiting_conditions', []))
    add('尚待合参', decision.get('unresolved_conditions', []))
    add('结论', [decision['verdict'], '这是对传统规则前提与盘面记录的合参，不是已发生的现实事实；单项救应不替代全局判断。'])
    return {'available': True, 'question': question, 'topic': topic,
            'yong_liuqin': use.get('liu_qin', ''), 'yong_shen_name': name,
            'yong_position': name if name in ('世爻', '应爻') else '',
            'polarity': '中', 'conclusion': decision['conclusion'],
            'headline': f"{topic} · 用{name} · {decision['status_label']}",
            'paragraphs': paragraphs, 'source': 'final_conditional_decision',
            'diagnostic_only': True}

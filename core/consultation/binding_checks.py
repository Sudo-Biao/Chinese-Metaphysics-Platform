"""Evidence navigation and narrow safeguards; never attach citations automatically."""
import re


def result_binding_guide(view):
    if view.get('module') == 'qimen':
        from .record_consistency import decoded_facts
        rows = []
        for path, fact in decoded_facts(view).items():
            if re.fullmatch(r'palaces\.\d+(?:\..+)?', path or ''):
                rows.append({'task': fact.get('label') or path,
                             'candidate_fact_ids': [fact['id']],
                             'note': '具体宫位星门干神、空墓刑迫、九星时令及异说须绑定本宫明细；总览只证明列出了哪些宫，不能替代逐宫条件。模型评估不是古籍证明。'})
            elif re.fullmatch(r'yingqi\.rows\.\d+', path or ''):
                data = fact['decoded']
                if isinstance(data, dict) and data.get('role') and data.get('palace'):
                    rows.append({'task': data['role'] + '定位与应期条件：' + data['palace'],
                                 'candidate_fact_ids':[fact['id']],
                                 'note':'值符、值使、用神角色须与具体宫位明细共同绑定；本记录不证明其他宫或主客现实身份。'})
            elif re.fullmatch(r'patterns\.\d+(?:\..+)?', path or ''):
                from .qimen_pattern_sources import passage_candidates
                data = fact['decoded']
                name = data.get('name') if isinstance(data, dict) else data if path.endswith('.name') else None
                rows.append({'task':fact.get('label') or path, 'candidate_fact_ids':[fact['id']],
                             'source_navigation': passage_candidates(view, name),
                             'note':'格局命中只表示此处明示的结构。解释传统用途须另绑定同派原段；大凶等引擎标签不代替原书推论依据。source_navigation仅定位本次已附完整篇章，须连读相邻段落并主动选取支持该节的passage_ids，不是自动引文或自动证明。不能由真诈、六合等名称补成现代心理或合作结论。'})
        return rows
    if view.get('module') == 'liuyao':
        from .record_consistency import module_record_constraints
        rows = module_record_constraints(view).get('directed_relations', [])
        return [{'task': f"第{r['source_position']}爻{r['source_branch']}{r['relation']}第{r['target_position']}爻{r['target_branch']}",
                 'candidate_fact_ids': [r['fact_id']],
                 'note': '这是已记录结构的定位，不等于效力已成立。按本条effective、waiting解释；未绑定须补核，不得改写为全盘未提供。'} for r in rows]
    if view.get('module') == 'ziwei':
        from .record_consistency import module_record_constraints
        records = module_record_constraints(view)
        rows = [{'task': row['palace'] + '星曜存在与亮度', 'candidate_fact_ids': [row['fact_id']],
                 'note': '逐项按本宫原记录核对；三方会照不等于同宫，存在不等于成格，不能将已列星曜写成未见。'}
                for row in records.get('palace_stars', [])]
        if records.get('birth_hour'):
            rows.insert(0, {'task': '本次实际出生时辰', 'candidate_fact_ids': [records['birth_hour']['fact_id']],
                            'note': '提到按某时排盘，须在该节明确绑定时辰原记录，不自行从其他宫位推算。'})
        return rows
    if view.get('module') != 'bazi':
        return []
    facts = view.get('facts', [])
    specs = (
        ('四柱逐干和藏干十神及其位置', ('pillar_relationships',), '布尔透藏只说明有无，不能证明位于年、月、日、时哪一柱。'),
        ('四时旺相的季节背景', ('strength_info.monthly_basis',), '季节背景的旺相休囚死须绑定本条记录；得令、得气和全局旺衰不能替代，季节背景也不是全局裁决。'),
        ('调候候选的主辅次序', ('tiaohou.primary','tiaohou.secondary','tiaohou.secondary2'), '分支表或透藏位置没有声明主辅排序，须单独绑定候选字段；不能称已经取用。'),
        ('调候各干的实际透藏和根位', ('tiaohou.stem_locations','tiaohou.condition_checks'), '位置、藏透和根的强弱是不同层次；不借有无推定已有效。根位受冲和效力未裁决也是盘面记录，limits或next_steps提及这些状态时仍须绑定实际字段，不能只绑时间口径或B类边界。'),
        ('格局分路实际前提', ('geju_cheng_bai.condition_evaluation.observed_inputs','geju_cheng_bai.condition_evaluation.route_checks','geju_cheng_bai.condition_evaluation.limitations'), '存在食印不等于食印两路都成立，须处理相反前提。'),
        ('本次旺衰是否已经裁决', ('strength_info.assessment_status', 'strength_info.assessment_note'), '谈本盘身健、身强弱或旺衰未定也须绑定实际裁决状态；古文要求身健，只能证明方法前提，不能证明本盘已身健或未定。'),
        ('旺衰的逐项支持与牵制', ('strength_info.root_checks', 'strength_info.support_locations', 'strength_info.drain_control_locations'), '柱位、出现次数与实际强弱不同。文言也不能把几处火支写成火重，或把杀强待核写成杀强食浅。须连同月令、根位及裁决状态解释，不能用计数代替强弱。'),
    )
    def matches(path, paths):
        return any(path == p or path.startswith(p + '.') or path.startswith(p + '[') for p in paths)
    return [{'task':task, 'candidate_fact_ids':[f['id'] for f in facts if matches(f.get('path',''), paths)],
             'note':note + '这些只是定位提示，只有明确写入本节 fact_ids 才构成绑定。'}
            for task, paths, note in specs if any(matches(f.get('path',''), paths) for f in facts)]


def check_bazi_binding(claim, view):
    """Catch reproducible live-test binding errors, not judge the ancient method."""
    if view.get('module') != 'bazi' or claim.get('kind') != 'explanation':
        return
    from .evidence import AnswerRejected
    facts = {f['id']:f for f in view.get('facts', [])}
    available = {f.get('path'):f['id'] for f in facts.values()}
    bound = {facts[i].get('path') for i in claim.get('fact_ids', []) if i in facts}
    text = claim.get('wenyan','') + '。' + claim.get('text','')
    section = claim.get('section', '解释')
    root_path = 'tiaohou.stem_locations'
    root_paths = {p for p in available if p and (p == root_path or p.startswith(root_path + '.'))}
    if root_path not in bound:
        named = set()
        for sentence in re.split(r'[。；\n]', text):
            if re.match(r'\s*(?:若|假如|一般|原文)', sentence):
                continue
            for match in re.finditer(r'([甲乙丙丁戊己庚辛壬癸](?:[、和及与]?[甲乙丙丁戊己庚辛壬癸])*)(?:的)?(?:根气|根位|藏根)', sentence):
                named.update(re.findall('[甲乙丙丁戊己庚辛壬癸]', match[1]))
        missing = [available[root_path + '.' + stem] for stem in sorted(named)
                   if root_path + '.' + stem in available and root_path + '.' + stem not in bound]
        if missing:
            raise AnswerRejected(section + ' 节：点名的各干根气须分别绑定本次记录' + '、'.join(missing)
                                 + '；另一干的根位或其他章节不能代替，存在与有效也不能混为一项')
    if (root_paths and not root_paths.intersection(bound)
            and re.search(r'(?:根气|根位|藏根)[^。；]{0,100}(?:受冲|被冲|未裁决|未决|已有效|不受冲)|'
                          r'[甲乙丙丁戊己庚辛壬癸]藏[子丑寅卯辰巳午未申酉戌亥][^。；]{0,12}(?:受|被)[^。；]{0,5}冲', text)):
        raise AnswerRejected(section + ' 节：根位受冲及根气效力状态须绑定本次透藏根位记录'
                             + '、'.join(available[p] for p in sorted(root_paths))
                             + '中的对应天干；时间口径、一般限制或其他章节不能代替本节依据')
    if '调候' in text and re.search(r'本次|本盘|当前|引擎|排盘', text):
        needed = []
        for word, path in (('主用|主|首用','tiaohou.primary'),('辅用|辅','tiaohou.secondary'),('次辅|次用','tiaohou.secondary2')):
            pattern = r'[甲乙丙丁戊己庚辛壬癸](?:为|是|作)?(?:' + word + r')|(?:' + word + r')(?:候选)?(?:为|是|取|：)?[甲乙丙丁戊己庚辛壬癸]'
            if re.search(pattern,text) and path in available and path not in bound:
                needed.append(available[path])
        if needed:
            raise AnswerRejected(section + ' 节：调候候选的主辅次序须绑定排序字段，不能借透藏或分支表补证；核对' + '、'.join(needed))
    has_flags = 'geju_cheng_bai.condition_evaluation.observed_inputs' in bound
    position_claim = re.search(r'(?:印星|印绶|食神|财星|正财|偏财)[甲乙丙丁戊己庚辛壬癸]?(?:透|藏|在|居|见|出)(?:于)?[年月日时](?:干|支|柱)', text)
    position_evidence = 'pillar_relationships' in bound or 'tiaohou.stem_locations' in bound or any(p and p.startswith(('year_pillar.','month_pillar.','day_pillar.','hour_pillar.')) for p in bound)
    if has_flags and position_claim and not position_evidence and 'pillar_relationships' in available:
        raise AnswerRejected(section + ' 节：本节布尔透藏记录不能证明具体柱位；须核对并绑定逐柱记录' + available['pillar_relationships'])

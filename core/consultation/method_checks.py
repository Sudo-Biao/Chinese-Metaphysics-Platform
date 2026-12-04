"""Check prose against existing engine records, never implement a new method.

These narrow checks supplement fallible AI review. They do not certify all
traditional reasoning. Calculations and candidate order remain engine-owned.
"""
import json
import re
from datetime import date, timedelta

from knowledge.corpus.normalization import normalize_fidelity_text


def qimen_record_relations(facts):
    """Arithmetic on recorded fields only; no calendar or school is recomputed."""
    by_path = {row.get('path'): row for row in facts if row.get('kind') in ('calculation', 'engine_method')}
    relations = {}
    delta = by_path.get('futou_term_delta_days')
    chaojie = by_path.get('chaojie')
    if delta and chaojie:
        try:
            value = int(delta['value'])
        except (ValueError, TypeError, KeyError):
            pass
        else:
            relations['recorded_term_direction'] = {'signed_days': value, 'label': chaojie['value'],
                'fact_ids': [delta['id'], chaojie['id']],
                'note': '负数是上元符头在节气之前，正数在节后；超神与接气是方向不同的分支。'
                        '不能把节前超神的日数套入节后接气的五日上限，不能据此声称本来应该接气。'}
    block = by_path.get('calendar_trace.selected_block')
    if block and re.fullmatch(r'\d{1,2}', str(block.get('value', ''))):
        index = int(block['value'])
        if 0 <= index <= 12:
            relations['selected_block_ordinal'] = {'value': index + 1, 'zero_based_index': index,
                'fact_ids': [block['id']], 'note': '接口索引从0起；自然语言第几块/段从1起。索引9是第10块，不是第9块，也不是立冬块内第9段。'}
            interval = by_path.get(f'calendar_trace.sequence.{index}')
            if interval:
                try:
                    value = json.loads(interval['value'])
                    start = date.fromisoformat(value['start'])
                    end = date.fromisoformat(value['end_exclusive'])
                    if start >= end:
                        raise ValueError('empty interval')
                except (ValueError, TypeError, KeyError):
                    pass
                else:
                    relations['selected_block_interval'] = {'start_inclusive': start.isoformat(),
                        'end_exclusive': end.isoformat(), 'last_inclusive_date': (end - timedelta(days=1)).isoformat(),
                        'jieqi': value.get('jieqi', ''), 'fact_ids': [block['id'], interval['id']],
                        'note': 'end_exclusive是不包含的结束日。白话可写开始日至最后包含日，或明确结束日不含；不得省掉不含而使用户多算一天。只是接口日期区间语义，不改变定局。'}
    method = by_path.get('methodology.ju_method', {})
    declared = normalize_fidelity_text(method.get('value', ''))
    if '连续排十二气三元' in declared:
        relations['declared_half_year_qi_count'] = {'value': 12, 'fact_ids': [method['id']],
            'note': '本次原引擎声明连续排十二气三元，不是把全年二十四气塞入这半岁历序；重复闰奇另计。'}
    if all(path in by_path for path in ('datetime', 'futou_date', 'futou')):
        start, end = by_path['futou_date'], by_path['datetime']
        try:
            days = (date.fromisoformat(end['value'][:10]) - date.fromisoformat(start['value'][:10])).days
        except (ValueError, TypeError, KeyError):
            pass
        else:
            if 0 <= days < 5:
                relations['current_yuan_elapsed_days'] = {'value': days, 'futou': by_path['futou']['value'],
                    'from_date': start['value'][:10], 'to_date': end['value'][:10],
                    'fact_ids': [start['id'], end['id'], by_path['futou']['id']],
                    'note': '按已返回民用日期相减，区分本元已经过几日和一元共五日；不另算符头，不证明古法完成。'}
    return relations


def _small_integer(token):
    if token.isdigit():
        return int(token)
    units = '零一二三四五六七八九'
    if token in units:
        return units.index(token)
    if re.fullmatch(r'[一二三四五六七八九]?十[一二三四五六七八九]?', token):
        left, right = token.split('十')
        return (units.index(left) if left else 1) * 10 + (units.index(right) if right else 0)
    return None


def _negated_before(text, start):
    prefix = re.split(r'[。；，]', text[:start])[-1]
    return bool(re.search(r'(?:不是|并非|不能|不可|不应|不得)(?:说|称|认为|写成)?$', prefix))


def check_qimen_record_relations(text, constraints, section):
    from .evidence import AnswerRejected
    relations = constraints.get('record_relations', {})
    count = relations.get('declared_half_year_qi_count')
    number = r'([零一二三四五六七八九十0-9]+)'
    direction = relations.get('recorded_term_direction', {})
    if direction.get('signed_days', 0) < 0:
        for sentence in re.split(r'[。；]', text):
            if re.search(r'不(?:能|可|应|得)|并非|不是', sentence):
                continue
            if (re.search(r'本次|本盘|甲己符头|上元符头|超神', sentence)
                    and re.search(r'超过接气.{0,6}[五5].{0,3}(?:旧限|上限)|(?:接气旧限|平气接气)[^。；]{0,20}(?:本应|应当|应该)接气', sentence)):
                raise AnswerRejected(section + ' 节：把节前超神与节后接气的条件分支混用；'
                    '本次符头在节前，不能把这个日差套入接气五日上限。核对' + '、'.join(direction['fact_ids']))
    ordinal = relations.get('selected_block_ordinal')
    if ordinal:
        for match in re.finditer(r'第' + number + r'(?:块|段)', text):
            if _negated_before(text, match.start()):
                continue
            prefix = re.split(r'[。；]', text[:match.start()])[-1]
            if re.search(r'本日|本盘|本次|历序|连续三元|立冬块', prefix) and _small_integer(match[1]) != ordinal['value']:
                raise AnswerRejected(section + ' 节：历序索引从零起，当前索引' + str(ordinal['zero_based_index'])
                    + '对应第' + str(ordinal['value']) + '块，不能直接把索引写成序数；核对' + '、'.join(ordinal['fact_ids']))
    interval = relations.get('selected_block_interval')
    if interval:
        end = date.fromisoformat(interval['end_exclusive'])
        date_pattern = (r'(?:\d{4}-)?(\d{1,2})-(\d{1,2})|(?:[零〇一二三四五六七八九0-9]{4}年)?'
                        r'([零一二三四五六七八九十0-9]+)月([零一二三四五六七八九十0-9]+)日')
        for sentence in re.split(r'[。；]', re.sub(r'\s+', '', text)):
            if not re.search(re.escape(interval['jieqi']) + r'(?:历序)?块|本块|本段三元', sentence):
                continue
            for match in re.finditer(r'(?:截至|至|到)(?:' + date_pattern + r')', sentence):
                month, day = (match[1], match[2]) if match[1] else (match[3], match[4])
                if (_small_integer(month), _small_integer(day)) != (end.month, end.day):
                    continue
                if not re.search(r'不含|不包含|不包括|排除|另起|下一块|下块', sentence[match.start():]):
                    raise AnswerRejected(section + ' 节：本块结束日' + end.isoformat() + '不包含在内，不能省略不含；最后包含日为'
                        + interval['last_inclusive_date'] + '。这是现有字段end_exclusive的区间语义，核对' + '、'.join(interval['fact_ids']))
    if count:
        for match in re.finditer(r'连续排(?:列)?' + number + r'(?:个)?(?:节气|气)三元', text):
            prefix = re.split(r'[。；]', text[:match.start()])[-1]
            if _negated_before(text, match.start()) or re.search(r'(?:全年|一年)', prefix):
                continue
            if _small_integer(match[1]) != count['value']:
                raise AnswerRejected(section + ' 节：本次引擎声明为十二气三元，不是二十四气三元；须区分半岁历序、全年节气与闰奇重复，核对' + '、'.join(count['fact_ids']))
    elapsed = relations.get('current_yuan_elapsed_days')
    if elapsed:
        futou = re.escape(elapsed['futou'])
        for match in re.finditer(r'(?:本日|起局日|起局当日)[^。；]{0,18}?前' + number + r'(?:日|天)(?:为|是|的)?' + futou, text):
            if _negated_before(text, match.start()):
                continue
            if _small_integer(match[1]) != elapsed['value']:
                raise AnswerRejected(section + ' 节：本元符头日期到起局日期实际相差' + str(elapsed['value'])
                    + '日，不是' + match[1] + '日；一元共五日不等于本日距符头五日。核对' + '、'.join(elapsed['fact_ids']))


def date_record_relations(facts):
    """Group only consecutive recorded samples; do not invent missing days or solar terms."""
    days = []
    for fact in facts:
        if fact.get('kind') != 'calculation' or not fact.get('path', '').startswith('all_days.'):
            continue
        try:
            row = json.loads(fact.get('value', ''))
        except (ValueError, TypeError):
            continue
        if isinstance(row, dict) and row.get('date') and row.get('month_zhi'):
            try:
                date.fromisoformat(row['date'])
            except (ValueError, TypeError):
                continue
            days.append({**row, 'fact_id': fact['id']})
    days.sort(key=lambda row: row['date'])
    segments, unchanged = [], []
    for index, row in enumerate(days):
        consecutive = index > 0 and date.fromisoformat(row['date']) - date.fromisoformat(days[index - 1]['date']) == timedelta(days=1)
        if not segments or segments[-1]['month_zhi'] != row['month_zhi'] or not consecutive:
            segments.append({'start': row['date'], 'end': row['date'], 'month_zhi': row['month_zhi'],
                             'fact_ids': [row['fact_id']], 'sample_times': [row.get('month_sample_time')]})
        else:
            segments[-1]['end'] = row['date']
            segments[-1]['fact_ids'].append(row['fact_id'])
            segments[-1]['sample_times'].append(row.get('month_sample_time'))
        if (row.get('jie_qi') and consecutive and index < len(days) - 1
                and date.fromisoformat(days[index + 1]['date']) - date.fromisoformat(row['date']) == timedelta(days=1)
                and days[index - 1]['month_zhi'] == row['month_zhi'] == days[index + 1]['month_zhi']):
            unchanged.append({'term': row['jie_qi'], 'date': row['date'], 'month_zhi': row['month_zhi'],
                              'fact_ids': [days[i]['fact_id'] for i in (index - 1, index, index + 1)]})
    return {'month_segments_at_sample_time': segments, 'term_dates_without_recorded_month_change': unchanged}


def date_grade_record_relations(facts):
    """Expose a recorded prerequisite, not another divination calculator."""
    rows = []
    for fact in facts:
        if not fact.get('path', '').startswith('day_decisions.'):
            continue
        try:
            day = json.loads(fact.get('value', '{}'))
        except (ValueError, TypeError):
            continue
        for column in day.get('grade_columns', []):
            if column.get('requires_de_to_follow_yi') is False:
                rows.append({'date':day.get('date'), 'name':column.get('name'),
                    'fact_id':fact['id'], 'mode_label':column.get('mode_label'),
                    'exception_for_purpose':column.get('exception_for_purpose'),
                    'note':'本条当前月令分支不以遇德为必要前提；不是所有月令分支或整日都不需要其他条件。'})
    return rows


def check_date_grade_claim(text, claim, constraints):
    from .evidence import AnswerRejected
    bound = set(claim.get('fact_ids', []))
    rows = [r for r in constraints.get('grade_branches_without_de_prerequisite', []) if r['fact_id'] in bound]
    for row in rows:
        if row['name'] not in text or row['exception_for_purpose']:
            continue
        for sentence in re.split(r'[。；]', text):
            if row['name'] not in sentence and '匹配德神' not in sentence:
                continue
            if re.search(r'不能说|不可说|不能因|不可因|不以[^。；]{0,12}为前提|无需|无须|不待', sentence):
                continue
            if re.search(r'(?:匹配德神为空|未(?:匹配|命中|遇到|见).{0,6}德|没有.{0,8}德神)[^。；]{0,75}'
                         r'(?:没有满足|未满足|不满足|不能说[^。；]{0,12}(?:解|从宜)|不能[^。；]{0,8}(?:解除|从宜|制化))', sentence):
                raise AnswerRejected(claim['section'] + ' 节：把需要遇德的另一分支套入本日；'
                    + str(row['date']) + row['name'] + '记录明确不以遇德为必要前提。须对照实际月令原条及按语，不能因德神为空而说未满足本条。核对' + row['fact_id'])


def check_date_rank_claim(text, claim, view):
    """An enum's priority number is not a date's ordinal in best_days."""
    from .evidence import AnswerRejected
    from .record_consistency import decoded_facts
    facts = decoded_facts(view)
    cited = set(claim.get('fact_ids', []))
    dated = [f['decoded'].get('date') for path,f in facts.items()
             if path and path.startswith('day_decisions.') and f['id'] in cited
             and isinstance(f['decoded'],dict)]
    if len(set(dated)) != 1:
        return
    best = facts.get('best_days', {}).get('decoded')
    if not isinstance(best,list) or dated[0] in {r.get('date') for r in best if isinstance(r,dict)}:
        return
    for match in re.finditer(r'(?:排序|排名|排在)第[一二三四五六七八九十0-9]+', text):
        prefix = re.split(r'[。；，]',text[:match.start()])[-1]
        if not re.search(r'不(?:是|能|可|应)|并非|不可',prefix):
            raise AnswerRejected(claim.get('section','解释')+' 节：该日不在实际首选日期列表；候选等级代码rank不是日期名次，不能写排序第几。保留候选性质，不另造排序')


def result_constraints(view):
    from .record_consistency import module_record_constraints
    methods = [dict(f) for f in view.get('facts', []) if f.get('kind') == 'engine_method']
    if view.get('module') == 'yangzhai':
        from .yangzhai_reading import case_constraints
        return {'origin': 'existing_engine_records_only', 'method_declarations': methods,
                'module_records': case_constraints(view)}
    if view.get('module') in ('bazi', 'liuyao', 'ziwei'):
        records = module_record_constraints(view)
        if not methods and not records:
            return {}
        return {'origin':'existing_engine_records_only', 'method_declarations':methods,
                'module_records':records}
    if view.get('module') == 'qimen':
        return {'origin': 'existing_engine_records_only', 'method_declarations': methods,
                'module_records': module_record_constraints(view),
                'record_relations': qimen_record_relations(view.get('facts', [])),
                'note': '先核本盘实际方法及未实现项；原书的方法是对读对象，不得冒称本引擎已经全部实现。符头不等于值符，甲己符头也不能泛称六甲旬首，局数不等于元序。若未计算连续超接置闰历序，不得只因当前节气不是置闰节点就判定本盘无需置闰核查或不受此前置闰影响。'}
    if view.get('module') != 'date':
        return {'origin': 'existing_engine_records_only', 'method_declarations': methods} if methods else {}
    return {'origin': 'existing_engine_records_only', 'method_declarations': methods,
            **date_record_relations(view.get('facts', [])),
            'grade_branches_without_de_prerequisite': date_grade_record_relations(view.get('facts', [])),
            'citable_sample_summaries': [dict(f) for f in view.get('facts', []) if f.get('path', '').startswith('calendar_samples.')],
            'note': '这是原引擎逐日采样结果的分组，不是另一套换月算法。需要陈述日期分段时，每节独立绑定相应采样汇总事实或全部逐日事实；笼统历法说明不是具体分段的依据。日表零点仍按实际交节时刻求月支；隔日采样才见换月不能反推引擎不按交节换月。交节时刻附近须核原采样时刻，不能把日表扩大为当天所有时刻。'}


def check_method_claims(claims, view):
    from .evidence import AnswerRejected
    from .binding_checks import check_bazi_binding
    from .record_consistency import check_record_claim
    constraints = result_constraints(view)
    for claim in claims:
        if claim.get('kind') != 'explanation':
            continue
        check_bazi_binding(claim, view)
        for field in ('wenyan', 'text'):
            text = normalize_fidelity_text(claim[field])
            check_record_claim(claim, view, text)
            if view.get('module') == 'yangzhai':
                from .yangzhai_reading import check_case_claim
                check_case_claim(text, claim, view)
            if not claim.get('passage_ids'):
                # Engine fields can carry historical excerpts, but they are
                # not checked passages. In a real results-only run the model
                # repeatedly called those excerpts "原文有/原条文说的是".
                attribution = (r'(?:原条文|原条|原文|原典|原书|书中|该书)(?:中|另|还|又|则)?(?:只讲|明确记载|指出|规定|认为|主张|列出|要求|另有|有|说的是|说|为|是)'
                               r'|(?:原文|原典|书中|该书)[^。；，]{0,10}(?:只讲|明确记载|指出|规定|认为|主张|列出)')
                for match in re.finditer(attribution, text):
                    prefix = re.split(r'[。；，\n]', text[:match.start()])[-1]
                    denied = re.search(r'(?:不能|不可|不得|不应|无法|尚不能)(?:说|声称|断言|确认|认为)?$', prefix)
                    engine_report = re.search(r'(?:引擎|程序)(?:记录|字段)?(?:转述|附带|转录|摘录|所附)(?:的)?$', prefix)
                    if not denied and not engine_report:
                        raise AnswerRejected(claim['section'] + ' 节：正在说明原书主张，却没有绑定本节原文；引擎方法、摘录或项目边界不是古籍证据。补选实际支持的原段；仅有引擎记录时明确其转述性质，不据此新增传统判断')
            if any('逐列目视复核' in s.get('text_status_note', '') for s in view.get('sources', [])):
                if re.search(r'(?:所引(?:段落|正文)|本次(?:资料|引文|原文)|全部(?:资料|引文|段落))(?:均|都|全部)?(?:未经|未作|尚未|未完成)(?:逐字|逐页|影印|原刻)', text):
                    raise AnswerRejected(claim['section'] + ' 节：本次资料含已经局部影印目视复核的篇章，不能说所引正文全部未经校核；逐份核对资料状态，也不能扩大成全书已校')
            for fact in view.get('facts', []):
                value = fact.get('value', '')
                if (fact.get('kind') == 'engine_method' and fact.get('path', '').endswith('_id')
                        and isinstance(value, str) and re.fullmatch(r'[a-z0-9]+(?:[-_][a-z0-9]+){2,}', value)
                        and value in text):
                    raise AnswerRejected(claim['section'] + ' 节：正文出现内部方法标识；请用本次已给的中文方法说明，原始ID只留在结构化记录，不修改计算值')
            # A stem is one character; a stem/branch pair is a different
            # recorded field. Reject the known label conflation without
            # rewriting prose or calculating a replacement chart.
            for fact in view.get('facts', []):
                label = {'day_gan': '日干', 'hour_gan': '时干'}.get(fact.get('path'))
                value = fact.get('value', '')
                if not label or value not in tuple('甲乙丙丁戊己庚辛壬癸'):
                    continue
                if re.search(label + r'(?:为|是|记为|[:：])?\s*[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]', text):
                    raise AnswerRejected(claim['section'] + ' 节：' + label + '只能写单个天干；本次记录为' + value
                        + '。如需同时说明天干地支，请使用' + label + '支并绑定对应完整干支字段，不得混用字段名称')
            methods = {f.get('path'): f for f in constraints.get('method_declarations', [])}
            if view.get('module') == 'date':
                check_date_rank_claim(text, claim, view)
                check_date_grade_claim(text, claim, constraints)
                calendar = methods.get('methodology.calendar', {})
                if '实际交节' in calendar.get('value', ''):
                    # Do not consume a second subject or the preceding clause:
                    # “原引擎按实际交节…并非引擎不按交节换月” denies the error.
                    pattern = (r'(?:引擎|算法)(?:(?!引擎|算法)[^。；，]){0,22}?'
                               r'(?:不是|未|不按|没有|不采用)[^。；，]{0,12}交节[^。；，]{0,12}换月')
                    for match in re.finditer(pattern, text):
                        prefix = re.split(r'[。；]', text[:match.start()])[-1]
                        if (re.search(r'(?:并非|不是)$', prefix)
                                or re.search(r'(?:不能|不可|不应|不得)[^。；，]{0,24}(?:反推|认为|说|称|推出)[^。；，]{0,4}$', prefix)):
                            continue
                        raise AnswerRejected(claim['section'] + ' 节：零点逐日采样不是近似换月算法；原引擎仍按实际交节求月支。请区分采样时刻与历法规则，核对' + calendar['id'])
                scope = methods.get('methodology.purpose_scope', {})
                try:
                    purpose = json.loads(scope.get('value', '{}')).get('canonical')
                except (ValueError, TypeError, AttributeError):
                    purpose = None
                if purpose in ('婚嫁', '订婚'):
                    for sentence in re.split(r'[。；]', text):
                        if re.search(r'(?:必须|需要|应再|须|先)(?:要|得)?[^。；]{0,12}(?:坐向|山向)', sentence) and not re.search(r'修造|动土|造葬|不(?:必|能|应|须|转化为|意味着|构成)|无需', sentence):
                            raise AnswerRejected(claim['section'] + ' 节：不能把修造造葬的山方要求泛化为婚嫁必须补坐向；先按本次用事范围解释，核对' + scope['id'])
            if view.get('module') == 'qimen':
                check_qimen_record_relations(text, constraints, claim['section'])
                if re.search(r'符头(?:即|就是|是|等同于|等于)(?:定局用的|定元用的|本局的|一个)?旬首', text):
                    raise AnswerRejected(claim['section'] + ' 节：混同甲己符头与六甲旬首；应区分五日元头与十日旬首，不得用后者概括前者')
            strict = methods.get('methodology.strict_classical', {})
            intercalation = methods.get('methodology.intercalation_implemented', {})
            if view.get('module') == 'qimen' and strict.get('value') == '否':
                if re.search(r'(?:锚点|历序)[^。；]{0,8}(?:闭合|连续)[^。；]{0,6}(?:故|所以|因此)[^。；]{0,8}(?:核验完整|古法已验|全法已验)', text):
                    raise AnswerRejected(claim['section'] + ' 节：历序或锚点闭合只能证明所列结构一致，不足以推出古法已完整核验；请保留原引擎严格古法状态与历史历谱待核边界')
            if view.get('module') == 'qimen' and strict.get('value') == '否' and intercalation.get('value') != '是':
                # Narrow affirmative-promotion check; generic discussion of the
                # classical rule, or explaining its absence, is not prohibited.
                if re.search(r'(?:本盘|本局|本次|引擎)(?:已经|已)?(?:严格|完整|自动)(?:实现|完成|插入)[^。；！？]{0,8}(?:置闰|闰奇)', text):
                    raise AnswerRejected(claim['section'] + ' 节：不得把原引擎未完成的古法步骤说成已经实现，请核对' + strict['id'])
            for record in constraints.get('term_dates_without_recorded_month_change', []):
                term = re.escape(normalize_fidelity_text(record['term']))
                # Specifically catch affirmative month-change claims that conflict
                # with adjacent records; negated descriptions do not match.
                pattern = term + r'(?:后|之后)[^。！？；]{0,26}?(?:月建(?:又|再|已经|已)?(?:变了|改变|转为)|(?:另换|更换)月建|进入新月建)'
                if re.search(pattern, text):
                    raise AnswerRejected(claim['section'] + ' 节：解说与原引擎月建记录冲突；' + record['term']
                        + '前后所附采样仍为' + record['month_zhi'] + '，不能另造换月。请核对' + '、'.join(record['fact_ids']))

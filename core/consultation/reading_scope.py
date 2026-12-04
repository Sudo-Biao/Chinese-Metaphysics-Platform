"""Editorial source boundaries, NOT assertions that a book proves a method.

Requirements identify the project's advertised methods and named works. A
matching window is only a necessary input, never semantic or algorithm approval.
"""
from .modules import profile
from knowledge.corpus.normalization import normalize_search_text


NAMED_WORKS = (
    ('子平真诠', 'ziping-zhenquan'), ('穷通宝鉴', 'qiongtong-baojian'),
    ('滴天髓', 'ditiansui'), ('增删卜易', 'zengshan-buyi'),
    ('卜筮正宗', 'bushi-zhengzong'), ('奇门遁甲统宗', 'qimen-tongzong'),
    ('沈氏玄空', 'shen-shi-xuankong'), ('八宅明镜', 'bazhai-mingjing'),
    ('阳宅三要', 'yangzhai-sanyao'), ('紫微斗数全书', 'ziwei-quanshu'),
)


def reading_profile(module, question, *, has_calculation=False):
    spec = profile(module)
    spec['required_works'] = list(spec['required_works'])
    spec['reading_requirements'], spec['additional_searches'] = [], []
    normalized = normalize_search_text(question)

    if spec['id'] == 'daily':
        # A Zhouyi commentary is legitimate reading material for the daily
        # reading, not a substitute for a calendar or divination algorithm.
        spec['required_works'].append('zhouyi-zhengyi')

    if spec['id'] == 'liuyao' and not any(t in normalized for t in ('卜法详考', '龟卜', '龟兆')):
        # The registered Bufa text is a turtle-divination treatise. Its 官鬼、
        # 旬空 terms alone cannot witness a six-line method.
        spec['required_works'].remove('bufa-xiang-kao')

    def require(label, work):
        if not any(r['works'] == [work] for r in spec['reading_requirements']):
            spec['reading_requirements'].append({'label': label, 'works': [work]})

    if spec['id'] == 'xuankong':
        from core.fengshui.time_chapters import WORK, time_scope
        titles, calendar_only = time_scope(question)
        if titles:
            spec['required_works'] = [WORK] if calendar_only else [*spec['required_works'], WORK]
            spec['reading_requirements'].extend({'label':'紫白时间层原篇：'+t,'works':[WORK],
                                                'chapter_titles':[t]} for t in titles)
            if calendar_only:
                spec['scope'] = '本题只查时间星位：逐年逐月入中与九宫飞布，不裁断宅盘、形势或人事。'
        if not calendar_only and (titles or has_calculation or any(t in normalized for t in
                ('元运','飞星','三元九运','沈氏','山向','山盘','向盘','宅盘','替星','宅断'))):
            require('玄空飞星、元运方法：沈氏玄空学', 'shen-shi-xuankong')
    if spec['id'] == 'bazi':
        if any(t in normalized for t in ('格局', '月令', '成败', '救应', '用神')):
            require('格局、月令用神方法：子平真诠', 'ziping-zhenquan')
        if any(t in normalized for t in ('调候', '寒暖', '燥湿')):
            require('调候分月条件：穷通宝鉴', 'qiongtong-baojian')
    if spec['id'] == 'fengshui' and (has_calculation or any(
            t in normalized for t in ('八宅', '命卦', '宅卦', '出生年'))):
        require('八宅命卦与宅卦方法：八宅明镜', 'bazhai-mingjing')
        if not any(t in normalized for t in ('玄空','天玉','沈氏','三要','门主灶')):
            spec['required_works'] = [w for w in spec['required_works'] if w in ('zhaijing','bazhai-mingjing')]
            spec['scope'] = '此问按八宅命卦、宅卦与坐向对读。《宅经》可作宅形通论，八宅专法另核《八宅明镜》。'
    if spec['id'] == 'fengshui' and any(t in normalized for t in ('大游年歌','八门套九星','游年歌诀')):
        if 'yangzhai-sanyao' not in spec['required_works']:
            spec['required_works'].append('yangzhai-sanyao')
        spec['reading_requirements'].append({'label':'固定起卦后的游年星序对读：阳宅三要原篇',
            'works':['yangzhai-sanyao'],'chapter_titles':['卷一·大游年歌']})
    if spec['id'] == 'yangzhai':
        require('门主灶联合方法：阳宅三要', 'yangzhai-sanyao')
    if spec['id'] == 'ziwei':
        require('紫微斗数专书：紫微斗数全书', 'ziwei-quanshu')
        # A multi-topic question used to exhaust the tokenizer's first twelve
        # terms on 命宫/四化 and never query the explicitly requested 官禄宫.
        # Each named palace gets its own same-witness lookup, not a new method.
        from core.ziwei.palace_reading import ziwei_focus, CHAPTERS
        for palace in ziwei_focus(normalized, default=False):
            word=palace.removesuffix('宫') if palace!='命宫' else palace
            title=CHAPTERS[palace]
            spec['additional_searches'].append({'facet': 'ziwei_palace_' + word,
                'label': palace + '完整专章', 'query': title, 'terms': [title,word],
                'domain': 'ziwei', 'work_ids': ['ziwei-quanshu']})
            spec['reading_requirements'].append({'label': palace + '完整专章（同一电子传本）',
                'works': ['ziwei-quanshu'], 'chapter_titles': [title]})
        if '三方四正' in normalized:
            spec['additional_searches'].append({'facet': 'ziwei_confluence',
                'label': '三方四正原篇定义与制化', 'query': '斗數發微論',
                'terms': ['三方', '四正'], 'domain': 'ziwei', 'work_ids': ['ziwei-quanshu']})
    if spec['id'] == 'liuyao' and (has_calculation or any(t in normalized for t in
            ('用神', '月建', '日辰', '旬空', '动爻', '应期', '反吟', '伏吟'))):
        spec['reading_requirements'].append({'label': '六爻取用与断占：增删卜易或卜筮正宗（须同派核对）',
                                             'works': ['zengshan-buyi', 'bushi-zhengzong']})
    if spec['id'] == 'qimen' and any(t in normalized for t in ('盘', '九星', '六仪', '值符', '飞布', '阴遁', '阳遁')):
        # The registered full volume contains actual Qimen examples. A dated
        # library category must not make the specialist's own text unreachable.
        spec['additional_searches'].append({'facet': 'qimen_flying_plate',
            'label': '九宫飞布原文及阳一乙丑、阴九丙寅盘例',
            'query': '八门九星定例歌 飞布九宫 蓬戊 英戊', 'domain': 'date', 'work_ids': ['xieji-bianfang']})
    for title, work in NAMED_WORKS:
        if title in normalized and work in spec['required_works']:
            require('指定版本体系：' + title, work)

    # Broaden only an explicitly requested foundational topic, not every query
    # and not a specialist engine's scope. Sources retain their own authorship.
    if spec['id'] in ('knowledge', 'agent'):
        if '五行' in normalized:
            spec['required_works'].append('sanming-tonghui')
            spec['additional_searches'].append({'facet': 'foundation_wuxing',
                'label': '五行专章对读（不等同所有流派规则）', 'query': '论五行生克 生克制化',
                'domain': 'bazi', 'work_ids': ['sanming-tonghui']})
        if any(t in normalized for t in ('干支', '河图', '洛书')):
            spec['required_works'].append('xingli-kaoyuan')
            spec['additional_searches'].append({'facet': 'foundation_calendar',
                'label': '图式与历法篇章对读', 'query': ' '.join(t for t in ('干支', '河图', '洛书') if t in normalized),
                'domain': 'date', 'work_ids': ['xingli-kaoyuan']})
    return spec


def scope_coverage(specs, sources):
    result = []
    for spec in specs:
        own = [s for s in sources if s.get('evidence_module') == spec['id']]
        needed = {r['meaning_key'] for r in spec['reading_requirements'] if r.get('meaning_key')}
        specialist = [s for s in own if s.get('work_id') in spec['required_works']
                      and (not s.get('bounded_unit') or any(m['key'] in needed for m in s.get('meaning_marks', [])))]
        requirements = [{**r, 'source_ids': [s['id'] for s in specialist if s.get('work_id') in r['works']
                        and (not s.get('bounded_unit') or bool(r.get('meaning_key')))
                        and (not r.get('meaning_key') or any(m['key']==r['meaning_key'] for m in s.get('meaning_marks',[])))
                        and (not r.get('section_ids') or (s.get('section_complete')
                            and s.get('reviewed_section_id') in r['section_ids']))
                        and (not r.get('chapter_titles') or ((s.get('section_complete') or s.get('context_complete'))
                            and all(title in s.get('section_titles', []) for title in r['chapter_titles'])))
                        and (not r.get('layout') or (s.get('section_complete') and all(
                            value in s.get('layout_scope', {}).get(key, []) for key, value in r['layout'].items())))]}
                        for r in spec['reading_requirements']]
        missing = [r['label'] for r in requirements if not r['source_ids']]
        status = ('no_context' if not own else 'foundation_only' if not specialist
                  else 'method_source_missing' if missing else 'context_found_not_verified')
        result.append({'module': spec['id'], 'name': spec['name'], 'status': status,
                       'source_ids': [s['id'] for s in own], 'specialist_source_ids': [s['id'] for s in specialist],
                       'required_works': spec['required_works'], 'requirements': requirements,
                       'missing_requirements': missing})
    return result

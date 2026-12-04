"""Narrow, falsifiable prose checks against recorded module conditions.

Not a new divination engine or a general semantic proof. Do not rewrite source
text or add citations. These checks cover concrete failures retained in live QA.
"""
import json
import re

from knowledge.corpus.normalization import normalize_fidelity_text


def decoded_facts(view):
    rows = {}
    for fact in view.get('facts', []):
        value = fact.get('value')
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except (TypeError, ValueError):
                pass
        rows[fact.get('path')] = {**fact, 'decoded': value}
    return rows


def _denied(text, start):
    prefix = re.split(r'[。；，]', text[:start])[-1]
    return bool(re.search(r'(?:并非|不是|不能(?:说|认为|反推)|不可(?:说|认为|反推))$', prefix))


def module_record_constraints(view):
    facts = decoded_facts(view)
    if view.get('module') == 'qimen':
        from .qimen_record_checks import repetition_records
        rows = repetition_records(facts)
        return {'plate_repetition': rows,
                'scope': '只读取原引擎 states；八门、九星、直符分别成立。门盘伏吟不代替九星伏吟或甲子加甲子的应用前提。'} if rows else {}
    if view.get('module') == 'ziwei':
        rows = []
        palaces = []
        for path, fact in facts.items():
            value = fact['decoded']
            if not re.fullmatch(r'palaces\.\d+', path or '') or not isinstance(value, dict):
                continue
            names = [star['name'] for group in ('major_stars', 'minor_stars', 'adj_stars')
                     for star in value.get(group, []) if isinstance(star, dict) and star.get('name')]
            if value.get('name') and names:
                palaces.append({'palace': value['name'], 'stars': names, 'fact_id': fact['id']})
            for group in ('major_stars', 'minor_stars', 'adj_stars'):
                for star in value.get(group, []):
                    if isinstance(star, dict) and star.get('name') and star.get('brightness'):
                        rows.append({'star': star['name'], 'palace': value.get('name'),
                                     'branch': value.get('earthly_branch'), 'brightness': star['brightness'],
                                     'fact_id': fact['id']})
        hour = facts.get('metadata.birth_hour_name', {})
        result = {'star_brightness': rows, 'palace_stars': palaces,
                  'scope': '本盘采用七级原记录，庙旺得利平不陷分别读取；不得地不等于落陷。原书异表保留为版本比较，不能替换本盘等级或直接套入该异表的条件断语。列有星曜不能写成未见；存在也不等于成格。'}
        if re.fullmatch(r'[子丑寅卯辰巳午未申酉戌亥]时', str(hour.get('decoded', ''))):
            result['birth_hour'] = {'value': hour['decoded'], 'fact_id': hour['id']}
        return result if rows or palaces or 'birth_hour' in result else {}
    if view.get('module') == 'bazi':
        roots = facts.get('tiaohou.stem_locations', {})
        value = roots.get('decoded')
        rows = [
            {'stem':stem, 'roots':row.get('roots', []), 'fact_id':roots['id']}
            for stem,row in value.items() if isinstance(row, dict) and row.get('roots')
        ] if isinstance(value, dict) else []
        # The fact encoder splits large mappings without losing data. Read
        # those exact per-stem records too; do not silently disable checks as
        # soon as a rich chart exceeds the encoder's 1600-character limit.
        for path, fact in facts.items():
            match = re.fullmatch(r'tiaohou\.stem_locations\.([甲乙丙丁戊己庚辛壬癸])', path or '')
            value = fact['decoded']
            if match and isinstance(value, dict) and value.get('roots'):
                rows.append({'stem':match[1], 'roots':value['roots'], 'fact_id':fact['id']})
        strength = {key: {'value': facts['strength_info.' + key]['decoded'],
                         'fact_id': facts['strength_info.' + key]['id']}
                    for key in ('strength', 'assessment_status', 'monthly_basis')
                    if 'strength_info.' + key in facts}
        if not rows and not strength:
            return {}
        return {'root_conditions':rows, 'strength_assessment': strength,
            'scope':'透藏与根所在只是结构；effective=null 未裁决根气有效性。旺衰裁决状态为conditional_not_numeric时仍在分层合参，不得由得令/得气或季节背景单独定身强弱。缺三合不等于火不旺；时间口径沿用实际输入，不能自行改派。'}
    if view.get('module') != 'liuyao':
        return {}
    roles = {}
    for path, fact in facts.items():
        match = re.fullmatch(r'zonghe_duan\.(?:roles|role_candidates)\.(用神|原神|忌神|仇神)(?:\.\d+)?', path or '')
        if not match:
            continue
        value = fact['decoded']
        for item in value if isinstance(value, list) else [value]:
            if not isinstance(item, dict) or not item.get('present') or item.get('hidden'):
                continue
            pos = item.get('position')
            if type(pos) is int and 1 <= pos <= 6:
                roles.setdefault(match[1], {})[pos] = {'position':pos, 'branch':item.get('branch'), 'fact_id':fact['id']}
    from .liuyao_record_checks import relation_records
    directed_relations = relation_records(facts)
    if not roles and not facts.get('zonghe_duan.yong_shen') and not directed_relations:
        return {}
    return {'role_positions': {role:list(rows.values()) for role,rows in roles.items()},
            'directed_relations': directed_relations,
            'selected_use': facts.get('zonghe_duan.yong_shen', {}).get('decoded'),
            'selection_policy':facts.get('zonghe_duan.selection_policy', {}).get('decoded'),
            'scope':'本卦未现不等于已经定位伏神；世爻取用不是见相同六亲即自动用神两现。位置来自原结果，非另起卦。'}


def check_record_claim(claim, view, text):
    from .evidence import AnswerRejected
    module = view.get('module')
    section = claim.get('section', '解释') + ' 节：'
    facts = decoded_facts(view)
    records = module_record_constraints(view)
    text = normalize_fidelity_text(text)
    if module == 'qimen':
        from .qimen_record_checks import check_repetition_claim
        check_repetition_claim(claim, records, text)
    # This checks a fabricated product boundary, not whether a classical
    # chart can establish a real person's career, character or future.
    topics = r'(?:工作|职业|事业|责任|合作|人际|其他生活层面|其他生活话题)'
    for sentence in re.split(r'[。；\n]', text):
        if re.search(r'不能说|不能声称|不应声称|并非|不等于', sentence):
            continue
        if (re.search(r'不代替其他(?:专门)?模块回答[^。；]{0,24}' + topics, sentence)
                or re.search(topics + r'[^。；]{0,16}(?:不属于本模块|属于其他模块|应由其他模块回答|另由相应模块独立处理)', sentence)):
            raise AnswerRejected(section + '模块边界按传统方法划分，工作、责任、合作等是本模块可解释的应用话题，不得凭空转交其他模块。解释本盘已有结构及同派条件；未知现实资料如实说明，现代建议明确标为建议，不臆断职业性格。')
    if module == 'ziwei':
        from .ziwei_record_checks import check_ziwei_records
        check_ziwei_records(claim, records, text)
        year = facts.get('birth_sihua.year_stem', {})
        if year.get('decoded') in tuple('甲乙丙丁戊己庚辛壬癸'):
            if re.search(r'(?:出生年干|生年干|生年四化所用年干)(?:记录)?(?:尚|仍|还)?(?:未提供|未给出|缺失|缺少)', text):
                raise AnswerRejected(section + f"生年四化所用年干已经提供为{year['decoded']}，不能把已提供的结果说成缺失；请绑定{year['id']}核对原书相应生年分支，不另算另一派年干。")
        levels = {'不得地': {'不'}, '落陷': {'陷'}, '陷地': {'陷'}, '入庙': {'庙'},
                  '得地': {'得'}, '庙旺': {'庙', '旺'}, **{v: {v} for v in '庙旺得利平不陷'}}
        for row in records.get('star_brightness', []):
            location = '|'.join(re.escape(str(v)) for v in (row['branch'], row['palace']) if v)
            pattern = (re.escape(row['star']) + r'(?:星)?(?:在|居|坐|落于)?(?:' + location + r')?(?:宫)?(?:的)?'
                       r'(?:亮度(?:等级)?|等级|状态)?(?:为|是|属|处于|记为|标为)?[“「\"]?'
                       r'(不得地|落陷|陷地|入庙|得地|庙旺|[庙旺得利平不陷])')
            for match in re.finditer(pattern, text):
                prefix = re.split(r'[，。；\n]', text[:match.start()])[-1]
                # “不能套用太阳陷地化禄也凶的断语” rejects the application
                # of a quoted premise. It does NOT assert “本盘太阳陷地”.
                # Bound both ends to this single clause: a following positive
                # placement must still be checked and must cite its palace.
                suffix = re.split(r'[，。；、\n]', text[match.end():], maxsplit=1)[0]
                if (re.search(r'(?:不可|不能|不得|不应|不宜)(?:直接|静默|机械|径自|径行)?(?:套用|照搬|搬用|援引|引用)[“「"]?$', prefix)
                        and re.match(r'[^，。；、\n]{0,20}(?:断语|条文|说法|结论|条件)', suffix)):
                    continue
                if (re.search(r'(?:不能|不可|不宜)(?:直接)?按(?:照)?$', prefix)
                        and re.match(r'(?:的)?(?:规则|条文|断语)(?:直接)?(?:套用|照断|论断)', suffix)):
                    continue
                if re.search(r'(?:不能|不可|不应)(?:在下一处|再|直接)?把(?:本盘|本宫)写成'
                             r'(?:' + re.escape(row['star']) + r'(?:入庙|落陷|陷地|不得地|[庙旺得利平不陷])或)?$', prefix):
                    continue  # “不能把本盘写成太阳陷地或太阳入庙”; only the named alternatives
                # A source's conditional rule is not a claim about this chart.
                # Keep the source intact and check the actual application clause.
                if re.search(r'若|如果|假设|假如|原文|原书|异表|异说|另表|某派', prefix) and '本盘' not in prefix:
                    continue
                if re.search(r'(?:不满足|不符合)[^，。；]{0,24}(?:章|条|原文|原书|条件)', prefix):
                    continue  # explicitly unmet source prerequisite, not current brightness
                if re.search(r'(?:章|条|表)(?:所述|中|以|云|说|论|记|称)[^，。；]{0,12}$', prefix) and '本盘' not in prefix:
                    continue
                if _denied(text, match.start()) or re.search(r'并非|不是|不得称作|不能写成|不能说', prefix):
                    continue
                level = match[1]
                later_branch = re.match(r'(?:在|居|坐)([子丑寅卯辰巳午未申酉戌亥])', text[match.end():])
                if later_branch and later_branch[1] != row['branch']:
                    continue  # an explicit other-palace example is not this placement
                if level == '不' and re.match(r'是|能|宜|可|见|在|等|属|作|代表', text[match.end():]):
                    continue  # grammatical negation is not the 不 brightness level
                if row['brightness'] not in levels[level]:
                    raise AnswerRejected(section + f"{row['star']}在{row['palace']}{row['branch']}的本盘亮度为{row['brightness']}，不能改写成{level}；不同版本亮度表只作对读，不替换当前记录。核对{row['fact_id']}")
                if row['fact_id'] not in claim.get('fact_ids', []):
                    raise AnswerRejected(section + f"本节{row['star']}亮度描述须绑定实际宫位记录{row['fact_id']}，原书通则不能证明本盘已落在该等级。")
    elif module == 'bazi':
        seasonal = facts.get('strength_info.monthly_basis', {})
        seasonal_value = seasonal.get('decoded')
        if isinstance(seasonal_value, dict) and seasonal_value.get('status') in ('旺', '相', '休', '囚', '死'):
            # An available seasonal background is not entailed by 得令=否 or
            # 得气=否. Check the specific record and this section's binding;
            # never derive a replacement strength judgement or add a citation.
            pattern = r'(?:季节(?:背景|状态|评估)|四时旺相(?:概览|背景|状态))[^，。；\n]{0,12}?(?:为|属|是|处于|落在)([旺相休囚死])(?![旺相休囚死])'
            for match in re.finditer(pattern, text):
                prefix = re.split(r'[，。；\n]', text[:match.start()])[-1]
                if re.search(r'(?:若|如果|假如|假设|倘若)[^，。；\n]{0,12}$', prefix) or re.search(r'不是|并非|不属|不为|不能说|不可说', match[0]):
                    continue
                if match[1] != seasonal_value['status']:
                    raise AnswerRejected(section + '季节背景与本次原记录不一致；实际为' + seasonal_value['status'] + '，只能按原记录说明，不得用得令得气另推。核对' + seasonal['id'])
                if seasonal['id'] not in claim.get('fact_ids', []):
                    raise AnswerRejected(section + '季节背景的具体状态须绑定本节的四时旺相记录，得令/得气字段不能替代；这也不是十二长生或全局旺衰。核对' + seasonal['id'])
        if facts.get('strength_info.assessment_status', {}).get('decoded') == 'conditional_not_numeric':
            # A specific observed promotion, not an alternative strength model.
            # General source conditions and explicit hypotheses remain readable.
            patterns = (r'(?:本盘|此盘|本命|日主)(?:已属|已判为|确为|确属|为|是|属|明显|呈)?(?:身(?:偏)?[强弱]|偏[强弱])',
                        r'(?:杀重|杀旺)身弱(?:为特点|已定|成立)')
            for pattern in patterns:
                for match in re.finditer(pattern, text):
                    prefix = re.split(r'[。；，\n]', text[:match.start()])[-1]
                    suffix = text[match.end():].split('。', 1)[0].split('；', 1)[0].split('，', 1)[0]
                    qualified = re.search(r'(?:若|如果|假如|假设|倘若|是否|不能(?:说|认定|断定|判定|认为)?|不可(?:说|认定|断定)?|并非|不是)[^，。；\n]{0,10}$', prefix)
                    unresolved = re.match(r'(?:与否)?(?:尚|仍|还)?(?:未定|待核|未决|不能确定|未获确认)', suffix)
                    if not qualified and not unresolved:
                        raise AnswerRejected(section + '原引擎旺衰仍为分层合参，不能把季节背景或得令得气转成已定身强弱；保留原裁决状态并说明具体支持与牵制。核对' + facts['strength_info.assessment_status']['id'])
        # Bind prose location names to the actual four-pillar records. A stem
        # shown on the month stem cannot be described as exposed on its branch.
        for match in re.finditer(r'([甲乙丙丁戊己庚辛壬癸])[木火土金水]?(?:透于|透在|透出于|透出在)([年月日时])支', text):
            field = {'年': 'year_pillar', '月': 'month_pillar', '日': 'day_pillar', '时': 'hour_pillar'}[match[2]]
            pillar = facts.get(field, {}).get('decoded')
            if isinstance(pillar, str) and len(pillar) == 2 and pillar[0] == match[1]:
                raise AnswerRejected(section + f'本次{match[2]}柱为{pillar}，{match[1]}在{match[2]}干，不能写成透于{match[2]}支；须区分天干透出与地支藏干。')
        # Bound source rules differ by month; this checks only a prohibited
        # logical reversal, not whether fire is actually strong in the chart.
        for match in re.finditer(r'(?:火局|寅午戌|三合)[^。；]{0,35}(?:缺|不齐|未齐|不全)[^。；]{0,30}'
                                 r'(?:不作火旺论|不以火旺论|不得轻作火旺|所以火不旺|因此火不旺)', text):
            if not _denied(text, match.start()):
                raise AnswerRejected(section + '缺少三合支不能推出火不旺；支局齐缺、季节旺衰与制化效力必须分层，不能由不齐反推不旺')
        for row in records.get('root_conditions', []):
            if not any(root.get('clashed_by') for root in row['roots']):
                continue
            pattern = re.escape(row['stem']) + r'[^。；]{0,38}(?:未受克破|不受冲破|根气完好|根气无损)'
            for match in re.finditer(pattern, text):
                if not _denied(text, match.start()) and not re.search(r'不能说|不能直接|未能断|待核', match[0]):
                    raise AnswerRejected(section + row['stem'] + '的根位已有受冲结构，效力仍未裁决，不能写未受克破或根气完好；核对' + row['fact_id'])
        basis = facts.get('time_basis', {}).get('decoded')
        if isinstance(basis, dict) and basis.get('method_id') == 'bazi-jie-instant-day-hour-selected-clock-v2':
            for sentence in re.split(r'[。；]', text):
                if '真太阳时' not in sentence or re.search(r'其他流派|有的流派|他派', sentence):
                    continue
                for change in re.finditer(r'(?:改变|改写|影响)[^。；，]{0,24}(?:交节比较|交节判定|年柱|月柱)', sentence):
                    prefix = re.split(r'[，,]', sentence[:change.start()])[-1]
                    if re.search(r'(?:不|不会|不能|不应|并不|不得|不可)(?:直接)?$', prefix):
                        continue
                    raise AnswerRejected(section + '本次交节比较固定使用原始UTC+08:00钟表时；切换真太阳时只影响所选日时柱时刻，不改变这份实现的年柱、月柱或交节比较口径。核对' + facts['time_basis']['id'])
        chosen_clock = isinstance(basis, dict) and '真太阳' not in basis.get('day_hour_method', '')
        if chosen_clock:
            if re.search(r'必须先做[。；](?:一是|首先)[^。；]{0,55}真太阳时', text):
                raise AnswerRejected(section + '本次按所选钟表时排盘，不能把强制改为真太阳时列为必须先做；保留原口径，另算须由用户选择')
            for sentence in re.split(r'[。；]', text):
                if '真太阳时' not in sentence:
                    continue
                mandatory = re.search(r'必须|务必|一定要|必需|必要前提|当先校|须先校|先校真太阳时', sentence)
                if mandatory and not re.search(r'不(?:是|必|需)|无须|无需|并非|若(?:要|选)|如(?:需|果选择)|选择[^。；]{0,6}真太阳时', sentence):
                    raise AnswerRejected(section + '本次按所选钟表时排盘，不能把强制改为真太阳时写作判断必须前提；可说明不同口径的差别并按用户选择另算，不改变现有输入')
    elif module == 'liuyao':
        from .liuyao_record_checks import check_liuyao_relations
        check_liuyao_relations(claim, records.get('directed_relations', []), text)
        root_fact = facts.get('zonghe_duan.decision_model.use_root_condition', {})
        root = root_fact.get('decoded')
        if isinstance(root, dict):
            # Explicit claims about THIS chart only; whole-chapter quotations,
            # hypotheses and negated claims must remain available for comparison.
            scope = r'(?:本卦|此卦|本盘|本次)(?:的)?用神'
            for pattern, incompatible in (
                (scope + r'(?:已经|已|确为|确属)?(?:无根|根气未具|没有根气)', root.get('supported') is True),
                (scope + r'(?:已具根气|已有根气|根气完备|根气已具)', root.get('supported') is not True),
            ):
                if not incompatible:
                    continue
                for match in re.finditer(pattern, text):
                    prefix = re.split(r'[。；，\n]', text[:match.start()])[-1]
                    suffix = re.split(r'[。；，\n]', text[match.end():])[0]
                    if (_denied(text, match.start()) or re.search(r'(?:若|如果|假如|假设)$', prefix)
                            or re.match(r'(?:与否)?(?:尚|仍)?(?:待核|未定)|[？?]', suffix)):
                        continue
                    raise AnswerRejected(section + '本次用神独立根气记录为“' + root.get('status_label', '待核')
                        + '”；不能以通关、克制标签改写已有扶助或把待核说成无根/已具根气。核对' + root_fact.get('id', ''))
        status = facts.get('zonghe_duan.decision_model.status', {}).get('decoded')
        if status == 'active_control':
            for match in re.finditer(r'忌神[^。；]{0,50}(?:已具动生条件|动而生用|发动生用)', text):
                if not _denied(text, match.start()):
                    raise AnswerRejected(section + '本次记录为忌神动克、制化未解；不能把已具动而生克条件压成动生条件或改成生用。须保留作用对象和生克方向')
        for match in re.finditer(r'用神[^。；]{0,70}得日辰[^。；]{0,12}(?:扶|生)[，,](?:因此|所以|故)[^。；]{0,5}不空[、，,]?不(?:月)?破[、，,]?不(?:入)?墓', text):
            if not _denied(text, match.start()):
                raise AnswerRejected(section + '日辰生扶不能同时证明不空、不月破、不入墓；须分别按旬空原始标记与扶起条件、月冲及救应、三墓与冲墓条件说明，不能把并列结果合成单一因果')
        numeral = {'初':1, '一':1, '二':2, '三':3, '四':4, '五':5, '六':6, '上':6,
                   **{str(i):i for i in range(1,7)}}
        for role, rows in records.get('role_positions', {}).items():
            expected = {row['position'] for row in rows}
            name = r'(?:元神|原神)' if role == '原神' else role
            pattern = name + r'(?:出现于|分别在|分别为|位于|为|在|是|有)?第?([初上一二三四五六1-6](?:[、和及与]第?[初上一二三四五六1-6])*)(?:两|诸|各)?爻'
            for match in re.finditer(pattern, text):
                positions = {numeral[c] for c in match[1] if c in numeral}
                if not positions <= expected and not _denied(text, match.start()):
                    raise AnswerRejected(section + role + '爻位与原结果不一致；实际明爻位置为'
                        + '、'.join(map(str,sorted(expected))) + '，不得在文言压缩时改成' + match[1])
        if records.get('selected_use') in ('世爻', '应爻'):
            for match in re.finditer('用神两现', text):
                if not _denied(text, match.start()) and not re.search(r'(?:不(?:是|属|等于)|不(?:自动)?(?:成为|构成)|不能(?:叫|称|算|当作))$', text[max(0,match.start()-12):match.start()]):
                    raise AnswerRejected(section + '本次按' + records['selected_use'] + '定位，相同六亲另现不等于用神两现；须保留原取用对象，不改成六亲取用')

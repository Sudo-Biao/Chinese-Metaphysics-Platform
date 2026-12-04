"""Bounded reading selection, never a new astrological calculation or verdict.

Keep every result category represented before expanding its details. The old
first-N strategy silently starved later sections such as months/days/hours.
All retained values remain byte-for-byte engine records; omissions are declared.
"""
from collections import Counter, OrderedDict, deque
import json
import re

PERIOD_LABELS = {'dayun': '大运', 'liunian': '流年', 'liuyue': '流月', 'liuri': '流日', 'liushi': '流时'}


def prompt_facts(facts):
    """Remove only mechanically duplicated display text, never evidence values.

    The UI and validators keep the original records. Sending both a JSON value
    and the exact same value prefixed by its label doubled long model prompts.
    Distinct text, including method/coverage qualifications, is always retained.
    """
    rows = []
    for fact in facts:
        row = dict(fact)
        value = row.get('value')
        if isinstance(value, str) and row.get('text') in (value, f"{row.get('label', '')}：{value}"):
            row.pop('text', None)
        rows.append(row)
    return rows


def result_reading_contract(view):
    """Scope and presentation only; no new rules or calculated judgements."""
    calculation = view.get('calculation', {})
    scope = calculation.get('reading_scope')
    if scope not in ('section', 'overall'):
        return {}
    if calculation.get('reading_request') == 'explicit':
        return {'scope':scope, 'section_title':calculation.get('section_title',''), 'required_result_categories':[],
                'instructions':['以用户实际提问决定答什么。总览按钮只代表可用上下文，不要求罗列用户没问的其他结果。问整盘则综合解读，问一项则直接答这一项。']}
    inventory = period_count_constraints(view)
    feature = next((f.get('value') for f in view.get('facts', []) if f.get('path') == 'analysis_type'), '')
    return {
        'scope': scope, 'section_title': calculation.get('section_title', ''), 'feature': feature,
        'required_result_categories': [label for label in PERIOD_LABELS.values() if inventory.get('counts', {}).get(label, 0) > 0] if scope == 'overall' else [],
        'category_binding_guide_not_new_evidence': category_binding_guide(view),
        'instructions': [
            '这是当前功能的结果说明，不是重新命题。分项先回答所选项；总览按本次结果类别逐类说明含义、具体记录和彼此关系，不能只报数量。',
            '若有 required_result_categories，总览的 answer 或 reasoning 必须逐类给出一段解释；本命背景只在解释这些结果时引用，不以整篇格局通论代替运势解读。',
            'category_binding_guide是实际记录编号索引，不是新增判断。提到某年某月的干支，须绑定它所在的period_refs编号；概括整组数量或状态，须绑定summary_fact_ids。不能只引用第一项便说所有条目都如此。',
            '每节短文言约40至80字，白话使用短段落；answer或reasoning约400至600字，conditions/exceptions/limits各约150至300字，避免同一句限制在四节反复出现。篇幅是表达建议，不是删掉关键条件或放宽证据检查。',
            '原文取一至两条最相关的连续段落，释义必须保留所选段落的条件和反例。不要为凑篇幅扩充无关格局、季节或事件推断。',
            '完整输出本次output_example要求的JSON结构和闭合括号；不得在引文释义中途结束。局部修订未要求quotes时，绝不输出quotes或重写引文。引用只绑定本节实际用到的依据，不复制整串无关编号。',
        ],
    }


def category_binding_guide(view):
    """A small navigation map of the already supplied immutable fact records."""
    guide = []
    for key, label in PERIOD_LABELS.items():
        summaries, refs, details = [], [], []
        for fact in view.get('facts', []):
            path = fact.get('path', '')
            if path == 'period_summaries.' + key:
                summaries.append(fact['id'])
            if path.startswith('analysis_result.' + key):
                details.append(fact['id'])
            if not path.startswith('period_inventory.' + key):
                continue
            try:
                value = json.loads(fact['value'])
            except (ValueError, TypeError, KeyError):
                continue
            for row in value if isinstance(value, list) else [value]:
                if isinstance(row, dict):
                    fields = {k: row[k] for k in ('year', 'date', 'month_num', 'day', 'time_range', 'start_year', 'end_year') if k in row}
                    ganzhi = row.get('ganzhi') or str(row.get('tiangan', '')) + str(row.get('dizhi', ''))
                    refs.append({'fact_id': fact['id'], **fields, **({'ganzhi': ganzhi} if ganzhi else {})})
        if summaries or refs:
            guide.append({'category': label, 'summary_fact_ids': summaries, 'period_refs': refs,
                          'detail_fact_ids': details})
    return guide


def period_summaries(analysis):
    """Counts of actual returned labels, not ratings or traditional conclusions."""
    summaries = {}
    for key in PERIOD_LABELS:
        rows = analysis.get(key)
        if not isinstance(rows, list):
            continue
        summaries[key] = {'count': len(rows), 'quality_counts': dict(Counter(
            str(row.get('quality', '未提供')) if isinstance(row, dict) else '未提供' for row in rows)),
            'note': '仅统计引擎原样返回的候选标签；不新增吉凶判断，不证明制化成立。各条具体条件仍须按对应明细核对。'}
    return summaries


def period_inventory(analysis):
    """Lossless index of every calculated period, independent of detail budget."""
    rows = {}
    keys = ('index', 'year', 'month_num', 'month', 'day', 'date', 'start_year', 'end_year',
            'start_age', 'end_age', 'time_range', 'ganzhi', 'tiangan', 'dizhi',
            'shishen_gan', 'shishen_zhi', 'quality', 'summary', 'parent_months')
    for name in PERIOD_LABELS:
        periods = analysis.get(name)
        if isinstance(periods, list):
            rows[name] = [{key: value for key, value in row.items() if key in keys}
                          for row in periods if isinstance(row, dict)]
    return rows


def period_count_constraints(view):
    for record in view.get('facts', []):
        if record.get('path') == 'period_inventory.counts':
            try:
                counts = json.loads(record['value'])
                return {'counts': {key: value for key, value in counts.items()
                                   if key in PERIOD_LABELS.values() and type(value) is int},
                        'fact_id': record['id'],
                        'note': '数量来自完整计算数组；明细的上下文截取不得改变总数。部分已读条目不等于全部周期。'}
            except (ValueError, TypeError, KeyError):
                return {}
    return {}


def check_period_total_claims(claims, view):
    """A narrow arithmetic guard against the observed seven-of-twelve error."""
    from .evidence import AnswerRejected
    from .method_checks import _small_integer, _negated_before
    constraints = period_count_constraints(view)
    counts = constraints.get('counts', {})
    if not counts:
        return
    number = r'([零一二三四五六七八九十0-9]+)'
    for claim in claims:
        if claim.get('kind') != 'explanation':
            continue  # Never rewrite or reinterpret source quotations here.
        for text in (claim.get('wenyan', ''), claim.get('text', '')):
            for match in re.finditer(r'(?:共|总计|合计)(?:有|为)?\s*' + number + r'\s*(?:个|项|段)?\s*(流年|流月|流日|流时|大运)', text):
                prefix = re.split(r'[。；]', text[:match.start()])[-1]
                if _negated_before(text, match.start()) or re.search(r'仅读|已读到|选取|抽取|其中|展示的|读到的部分', prefix):
                    continue
                count, label = _small_integer(match.group(1)), match.group(2)
                if label in counts and count is not None and count != counts[label]:
                    raise AnswerRejected(f"{claim.get('section', 'answer')} 节：完整计算共有 {counts[label]} 个{label}，"
                                         f"不能把当前读到的 {count} 个说成总数。请核对 {constraints['fact_id']} 及完整周期索引。")


def check_result_category_coverage(claims, view):
    """Require an actual explanation per returned period, not just its count.

    This verifies presentation coverage and bindings only. The separate reviewer
    must still decide whether each explanation is supported and useful.
    """
    from .evidence import AnswerRejected
    required = result_reading_contract(view).get('required_result_categories', [])
    if not required:
        return
    paths = {f['id']: f.get('path', '') for f in view.get('facts', [])}
    missing = []
    for key, label in PERIOD_LABELS.items():
        if label not in required:
            continue
        covered = False
        for claim in claims:
            if claim.get('kind') != 'explanation' or claim.get('section') not in ('answer', 'reasoning'):
                continue
            prefixes = ('analysis_result.' + key, 'period_inventory.' + key, 'period_summaries.' + key)
            if not any(paths.get(fid, '').startswith(prefixes) for fid in claim.get('fact_ids', [])):
                continue
            for sentence in re.split(r'[。；\n]', claim.get('text', '')):
                if label in sentence and len(sentence.strip()) >= 32 and sum(term in sentence for term in required) <= 2:
                    covered = True
                    break
        if not covered:
            missing.append(label)
    if missing:
        raise AnswerRejected('answer 节：综合解读尚缺' + '、'.join(missing)
            + '的具体解释。请在直接回答中按各类各写一小段，解释记录的含义与联系，并绑定该类实际结果编号；只罗列数量、共同免责声明或只讲本命格局不算完成。')


BAZI_FOCUS = (
    (('流月',), ('analysis_result.liuyue',)),
    (('流日',), ('analysis_result.liuri',)),
    (('流时', '时辰'), ('analysis_result.liushi',)),
    (('流年',), ('analysis_result.liunian', 'current_fortune')),
    (('大运',), ('analysis_result.dayun', 'current_fortune')),
    (('调候',), ('tiaohou', 'yong_shen')),
    (('用神',), ('yong_shen', 'tiaohou')),
    (('旺衰', '强弱', '根气'), ('strength_info',)),
    (('格局', '条件合参', '成败'), ('pattern_info', 'geju_cheng_bai', 'mingju_synthesis', 'special_patterns')),
    (('特殊',), ('special_patterns',)),
    (('性格', '日主'), ('day_master_profile', 'analysis_result.profile_career')),
    (('关系', '合冲', '刑冲'), ('relations', 'branch_relations', 'combos')),
    (('十神',), ('pillar_relationships', 'shishen_summary')),
    (('神煞',), ('shensha',)),
    (('事业', '职场'), ('life_aspects.career', 'analysis_result')),
    (('婚姻', '配偶'), ('life_aspects.marriage', 'analysis_result')),
    (('财',), ('life_aspects.wealth', 'analysis_result')),
    (('健康', '养生'), ('life_aspects.health', 'analysis_result')),
    (('综合', '总论'), ('master_synthesis', 'overview', 'mingju_synthesis')),
)


def _group(path):
    pieces = path.split('.')
    # Distinguish fortune layers and life aspects, not each boolean of a rule.
    depth = 2 if pieces[0] in ('analysis_result', 'life_aspects') else 1
    return '.'.join(re.sub(r'\[.*', '', item) for item in pieces[:depth])


def select_result_facts(records, origin, *, focus='', preferred_roots=(), limit=240, text_budget=80000):
    groups = OrderedDict()
    for record in records:
        groups.setdefault(_group(record['path']), deque()).append(record)
    selected, selected_ids, used = [], set(), 0

    def keep(record, ceiling=None):
        nonlocal used
        if record['id'] in selected_ids:
            return True
        size = len(record['value'])
        if len(selected) >= limit - 1 or used + size > (ceiling or text_budget):
            return False
        selected.append(record)
        selected_ids.add(record['id'])
        used += size
        return True

    # Every category first: totals cannot consist solely of early source fields.
    for group in groups.values():
        if group:
            keep(group[0])
    # Counts and every period's compact row must survive even when verbose
    # conditions are truncated. They stop partial windows becoming false totals.
    for record in records:
        if record['path'].startswith(('period_inventory.', 'period_summaries.')):
            keep(record)

    roots = set(preferred_roots)
    for words, paths in BAZI_FOCUS:
        if any(word in focus for word in words):
            roots.update(paths)
    if roots:
        # The focus changes context priority only, not the verified input/result.
        # Reserve 20% for surrounding conditions and counter-evidence.
        focused = OrderedDict()
        for record in records:
            if any(record['path'] == p or record['path'].startswith((p + '.', p + '[')) for p in roots):
                focused.setdefault(_group(record['path']), deque()).append(record)
        while any(focused.values()) and len(selected) < int((limit - 1) * .8):
            for group in focused.values():
                if group:
                    keep(group.popleft(), int(text_budget * .8))

    while any(groups.values()) and len(selected) < limit - 1:
        for group in groups.values():
            if group:
                keep(group.popleft())
    omitted = [record for record in records if record['id'] not in selected_ids]
    # Stable original order; only IDs are regenerated because no external claim
    # exists yet. Input record dictionaries must not be mutated.
    chosen = [{**record, 'id': f'F{index + 1}'} for index, record in enumerate(
        sorted(selected, key=lambda record: int(record['id'][1:])))]
    if omitted:
        counts = OrderedDict()
        for record in omitted:
            group = _group(record['path'])
            counts[group] = counts.get(group, 0) + 1
        detail = '、'.join(f'{group}（{count}项）' for group, count in counts.items())
        note = f'本次按结果类别均衡选取，仍有{len(omitted)}项明细未进入上下文：{detail}。'
        note += '这是各类结果的有界解读，不是全盘逐字穷尽分析；未读明细不得声称已经核验。可按具体分项继续解读。'
        chosen.append({'id': f'F{len(chosen)+1}', 'path': 'fact_coverage', 'label': '本次明细读取范围',
                       'value': note, 'text': note, 'origin': origin, 'kind': 'engine_method'})
    return chosen

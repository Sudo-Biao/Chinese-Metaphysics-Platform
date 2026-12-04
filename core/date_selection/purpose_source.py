"""Read activity-specific clauses from the local complete volume, not a keyword dictionary.

This is an auditable clause match, not the complete 情力/制化 adjudication.
The original full volume remains immutable and every excerpt has offsets/hash.
"""
from functools import lru_cache
from pathlib import Path
import hashlib
import re

from knowledge.corpus.import_books import reading_projection
from knowledge.corpus.normalization import normalize_fidelity_text
from .activity_evidence import XIEJI_EDITION, source_span

VOLUME = Path(__file__).resolve().parents[2] / 'knowledge/corpus/data/books/KR3g0051/KR3g0051_011.txt'
SHA256 = 'b81db33eba341b0de0e2cc36b704db8e6d89200fb8182b6cb85e69df619df1be'
HEADINGS = {
    '婚嫁': '嫁娶', '订婚': '纳采问名', '开业': '开市', '动土': '兴造动土',
    '修造': '兴造动土', '搬家': '般移', '入宅': '般移', '出行': '行幸遣使',
    '求医': '求医疗病', '祭祀': '祭祀', '祈福': '祈福', '求嗣': '求嗣',
    '签约': '立劵交易', '交易': '立劵交易', '纳财': '纳财', '安床': '安床',
    '剃胎发': '整容剃头', '破土': '破土', '安葬': '安葬', '上任': '上官赴任',
}


@lru_cache(maxsize=1)
def _volume_sections():
    from knowledge.corpus.public_seed import source_bytes
    raw = source_bytes(VOLUME, SHA256)
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError('卷十一文本版本发生变化，须重新核对后才能使用规则定位')
    text, metadata = reading_projection(raw.decode('utf-8'))
    headings = list(re.finditer(r'(?m)^([^\s\n][^\n]*)\n', text))
    sections = {}
    for i, hit in enumerate(headings):
        end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        body = text[hit.end():end]
        if not re.search(r'(?m)^\s*[宜忌]', body):
            continue
        name = re.split(r'[（(]', normalize_fidelity_text(hit[1]))[0]
        # Last duplicate heading is the actual clause, not the initial inventory.
        sections[name] = {'original': text[hit.start():end], 'body': body,
            **source_span(metadata, VOLUME.name, hit.start(), end)}
    return sections


def activity_clause(purpose):
    if purpose in HEADINGS:
        canonical = purpose
    else:
        from .selector import PURPOSE_ALIASES
        canonical = PURPOSE_ALIASES.get(purpose, purpose)
    heading = HEADINGS.get(canonical)
    section = _volume_sections().get(heading)
    if not section:
        return None
    result = dict(section)
    result.update(purpose=canonical, heading=heading, edition=XIEJI_EDITION,
        chapter='卷十一·用事·' + heading, volume_sha256=SHA256,
        url='https://zh.wikisource.org/zh-hant/欽定協紀辨方書_(四庫全書本)/卷11',
        status='electronic_full_volume_not_scan_collated')
    return result


@lru_cache(maxsize=100)
def activity_terms(purpose):
    """Use full activity clauses and longest tokens, never a hand-written officer grid."""
    from .shensha_meanings import SHENSHA
    clause = activity_clause(purpose)
    if not clause:
        return None, (), ()
    body = ''.join(normalize_fidelity_text(clause['body']).split())
    yi, ji = '', ''
    if body.startswith('宜'):
        yi, _, ji = body[1:].partition('忌')
    elif body.startswith('忌'):
        ji = body[1:]
    terms = set(SHENSHA) | {v + '日' for v in '建除满平定执破危成收开闭甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥'}
    terms |= {'月建', '土王用事后', '复日', '重日'}
    pattern = '|'.join(re.escape(t) for t in sorted(terms, key=lambda t: (-len(t), t)))
    # Longest token consumes 天德合/鸣吠对 once; never substring-match 天德/鸣吠.
    positives = list(dict.fromkeys(re.findall(pattern, yi)))
    negatives = list(dict.fromkeys(re.findall(pattern, re.split('[（(]', ji)[0])))
    return clause, tuple(positives), tuple(negatives)


def match_activity_clause(ji_shen, xiong_sha, purpose, *, day=None):
    clause, positives, negatives = activity_terms(purpose)
    if not clause:
        return {'purpose': purpose, 'available': False, 'support': [], 'against': [],
                'level': '待核', 'net': None, 'diagnostic_only': True,
                'verdict': '此用事尚未与本卷专条建立明确对应，不用相近活动或通用吉神代替。'}
    observed = set(ji_shen or []) | set(xiong_sha or [])
    if day:
        from .grade_conditions import _active, GRADES, ALIASES
        # 历表神煞可用不同月界。已独立复算的十一列改用实际节气月建，
        # 未实现的列仍保留来源及未核状态，不假装整张历表都已验证。
        if day.get('month_zhi') and len(day.get('ganzhi', '')) == 2:
            observed.difference_update(set(GRADES) | set(ALIASES))
            _, active_columns = _active(day['month_zhi'], day['ganzhi'][1])
            observed.update(active_columns)
            observed.update(alias for alias, canonical in ALIASES.items() if canonical in active_columns)
        observed.discard('月破')
        if day.get('is_month_breaker'):
            observed.add('月破')
        if day.get('officer'):
            from .officer_source import OFFICER_NAMES
            # 同一建除日的异名依卷十合列，不漏掉成日天喜/天医等同日条。
            all_officer_names = {n for names in OFFICER_NAMES.values() for n in names}
            observed.difference_update(all_officer_names)
            observed.update(OFFICER_NAMES[day['officer']])
        gz = day.get('ganzhi', '')
        if len(gz) == 2:
            observed.update([gz[0] + '日', gz[1] + '日'])
    def hits(values, direction):
        return [{'name': value, 'meaning': f'卷十一「{clause["heading"]}」{direction}列此项；需再核同临与制化。'}
                for value in values if value in observed]
    support, against = hits(positives, '宜'), hits(negatives, '忌')
    level = '宜忌并见' if support and against else '见忌项' if against else '见宜项' if support else '未命中'
    names = lambda rows: '、'.join(row['name'] for row in rows) or '未见'
    note = f'按「{clause["heading"]}」专条，宜项命中：{names(support)}；忌项命中：{names(against)}。'
    note += '这是条目核对，不以数量、净分或通用德神自动决定成败、解煞；其余同临情力须继续核。'
    if clause['purpose'] == '求医':
        note += '此为历史用事记录，不作为延误就医、手术或服药的依据。'
    return {'purpose': purpose, 'canonical': clause['purpose'], 'available': True,
            'support': support, 'against': against, 'positive_terms': list(positives), 'negative_terms': list(negatives),
            'net': None, 'level': level, 'verdict': note, 'diagnostic_only': True,
            'source': {k: v for k, v in clause.items() if k != 'body'},
            'unresolved': ['全部神煞起例与同临情力制化未全部独立复算；未命中不等于不存在',
                           '原条中的附注、每月特定日与朔弦望条件须结合实际历日，不由名称匹配补断']}


def reconcile_activity_conditions(result):
    """One-way review guard; never upgrade a rejection or invent a remedy."""
    from .reading import distinct_explanations
    for day in result.get('all_days', []):
        decision = day.get('selection_decision') or {}
        if decision.get('eligibility') in ('avoid', 'reject'):
            continue
        clause = day.get('shensha_purpose') or {}
        pending = [r['name'] for r in clause.get('against', []) if not r.get('resolved_by_grade')]
        decided = [r for r in clause.get('against', []) if not r.get('resolved_by_grade') and
                   ((r.get('grade_adjudication') or {}).get('mode') == 'follow_ji' or
                    ((r.get('grade_adjudication') or {}).get('mode') == 'follow_yi' and
                     (r.get('grade_adjudication') or {}).get('exception_for_purpose')))]
        # 已有完整列位及明确本事裁决的忌项应实际落到结果，不能一直标待核。
        # 求医只保留历史条件，不把择日表变成延误诊疗的建议。
        if decided and clause.get('canonical') != '求医':
            decision['base_eligibility'] = decision.get('eligibility')
            decision.update(eligibility='avoid', rank=0, activity_decided=[r['name'] for r in decided],
                reason='本事专条列忌，并已按月令及对应德合核定：' +
                       distinct_explanations(r['grade_adjudication']['explanation'] for r in decided))
            continue
        month = decision.get('month_break_condition') or {}
        if month.get('rejects_purpose') is False:
            pending = [name for name in pending if name != '月破']
        if pending or not clause.get('available'):
            decision['base_eligibility'] = decision.get('eligibility')
            decision.update(eligibility='review', rank=1,
                activity_pending=pending, reason=('用事专条另见' + '、'.join(pending) + '，同临情力与制化未核完；不能由净分抵消。')
                    if pending else '本次缺少用事专条核对结果，不能仅凭黄道、建除或总分推荐。')
    result['auspicious_days'] = [d for d in result.get('all_days', [])
                                 if (d.get('selection_decision') or {}).get('eligibility') in ('preferred', 'candidate')]
    result['best_days'] = sorted(result['auspicious_days'], key=lambda d:
        (-(d.get('selection_decision') or {}).get('rank', 0), d.get('date', '')))[:3]
    result['inauspicious_days'] = [d for d in result.get('all_days', [])
        if (d.get('selection_decision') or {}).get('eligibility') in ('reject','avoid')]
    result.setdefault('methodology', {})['activity_clause'] = '卷十一完整用事专条逐项核对；未完成制化的忌项进入待核，不作神煞净分排序'

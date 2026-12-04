"""Apply an explicitly named witness to unambiguous example inputs; never infer a birth chart."""
import re

from knowledge.corpus.meaning_units import BRANCHES, JIE
from .reading_intents import clauses, subject_text, unwitnessed_outcome

_NUM = r'(?:[0-9]{1,2}|[零一二两三四五六七八九十]{1,3})'
_CHARS = '零一二三四五六七八九'


def _number(raw):
    if raw.isascii(): return int(raw)
    raw = raw.replace('两','二')
    if raw in _CHARS and len(raw)==1: return _CHARS.index(raw)
    if re.fullmatch('[二三四五六七八九]?十[一二三四五六七八九]?', raw):
        a,b = raw.split('十')
        return (1 if not a else _CHARS.index(a))*10 + (0 if not b else _CHARS.index(b))
    return None


def month_examples(question, sources):
    from core.bazi.seasonal import first_table_interval
    marked = {m['key'] for s in sources for m in s.get('meaning_marks',())}
    examples = []
    for part in clauses(question):
        q = subject_text(part)
        branches = [b for b,j in zip(BRANCHES,JIE) if b+'月' in q or j in q]
        if len(branches)!=1 or 'month-'+branches[0] not in marked: continue
        if unwitnessed_outcome(q) or re.search(r'不[满到足]|未[满到足]|没[过到满]|大[概约]|左右|将近|差不多|接近|节前|交节前|之前|几天|半天|小时|时辰|玉井|[至到~～—-][第零一二两三四五六七八九十\d]',q):
            continue
        # Distinguish ordinal "第七日" (elapsed=6) from duration "已过七天" (elapsed=7).
        hits = list(re.finditer(r'(?P<base>第|已满|满了|过了|已过|才过|过满|已过去|过去了?|满|交节后|节后|(?:'+'|'.join(JIE)+r')后)\s*(?P<num>'+_NUM+r')[天日](?![半多余餘]|以[内上下外前后]|之[内前后])',q))
        if not hits: continue
        # A partially understood range/comparison must not leave a misleading one-sided example.
        if len(hits)!=len(re.findall(_NUM+r'[天日]',q)): continue
        rows, samples = [], []
        for m in hits:
            n = _number(m['num'])
            if n is None: break
            ordinal = m['base']=='第'
            elapsed = n-1 if ordinal else n
            interval = first_table_interval(branches[0],elapsed)
            if interval is None: break
            label, start, end = interval
            samples.append({'elapsed_whole_days':elapsed, 'ordinal':elapsed+1, 'label':label})
            rows.append(f'{"第"+str(n)+"日" if ordinal else "已过"+str(n)+"整天（第"+str(elapsed+1)+"日）"}：{label}（表内第{start+1}至{end}日）')
        else:
            key = 'month-'+branches[0]
            text = '依明万历本首表的'+branches[0]+'月条，'+'；'.join(rows)+'。本例从交节时刻起每满24小时计一日，是项目的换算口径，不是古书原句。'
            if text not in [e['text'] for e in examples]: examples.append({'key':key,'text':text,'samples':samples})
    return examples


def check_month_assignments(text,examples):
    """Reject missing names or *explicit* swapped assignments. Prose without an
    unambiguous syntactic assignment is still checked by the independent reviewer."""
    from .evidence import AnswerRejected
    from knowledge.corpus.normalization import normalize_fidelity_text
    t=normalize_fidelity_text(text)
    for example in examples:
        samples=example['samples']
        labels={s['label'] for s in samples}
        if any(label not in t for label in labels):
            raise AnswerRejected('answer 节：请直接给出各日数对应的原表项名称，不能只说二者不同或只列日期。')
        for m in re.finditer(r'(第|满(?:了)?|已过|过了)('+_NUM+r')(?:个)?(?:整)?[日天]',t):
            n=_number(m[2])
            same={s['label'] for e in examples for s in e['samples'] if n==s['ordinal' if m[1]=='第' else 'elapsed_whole_days']}
            if len(same)!=1: continue
            # E.g. “满两天是己土” is testable; “两日和二十日分别……”
            # or a negated/corrected description is not decided by this parser.
            assignment=re.match(r'(?:者|时|的|这一例|出生者|则|已|还|仍|就|应|为|是|属|归|落|在|于|对应|轮到|进入|，|、|：|:|\s){1,13}('+
                                '|'.join(map(re.escape,sorted(labels)))+r')',t[m.end():])
            if assignment and assignment[1] not in same:
                raise AnswerRejected('answer 节：具体日数与原表换算错配，请对照起算口径逐项核对，不可将两个时段互换。')


def month_row_plain(key, original):
    """Name each interval, keeping the row's own qualifiers rather than guessing from a branch."""
    from knowledge.corpus.meaning_units import MONTH_ROWS
    from core.bazi.seasonal import SILING_FIRST_PARAGRAPH
    branch = key.removeprefix('month-')
    if len(branch)!=1 or branch not in BRANCHES or original!=MONTH_ROWS[BRANCHES.index(branch)]: return ''
    elapsed, parts=0,[]
    for name,days in SILING_FIRST_PARAGRAPH[branch]:
        found = re.search(re.escape(name)+r'(墓庫|長生|用事)?',original)
        if not found: return ''
        term = {'墓庫':'墓库','長生':'长生','用事':'用事'}.get(found[1],'')
        parts.append(f'第{elapsed+1}至{elapsed+days}日是{name}{term}（{days}日）')
        elapsed+=days
    return branch+'月首表按原列天数累计：'+'；'.join(parts)+'。'


def first_table_for_reader(sources):
    from knowledge.corpus.meaning_units import MONTH_ROWS
    from knowledge.corpus.reading_context import passage_link
    from core.bazi.seasonal import SILING_FIRST_PARAGRAPH
    for source in sources:
        mark=next((m for m in source.get('meaning_marks',[]) if m['key']=='month-full-table'),None)
        if not mark: continue
        whole=source['context_original'][mark['start']-source['context_start']:mark['end']-source['context_start']]
        if any(row not in whole for row in MONTH_ROWS): return None
        return {'title':'十二月分日首表','note':'按明万历本本篇首段重排；表中天数为各项历时，不是累计日序。',
            'reader_href':passage_link(source,mark['start'],mark['end']),
            'rows':[{'month':b+'月','items':[{'name':label,'days':days} for label,days in SILING_FIRST_PARAGRAPH[b]]} for b in BRANCHES]}
    return None

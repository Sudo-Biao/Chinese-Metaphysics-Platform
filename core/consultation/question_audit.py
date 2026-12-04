"""Run-scoped question → visible answer → bound evidence links.

The independent module reviewer judges meaning; this gate verifies the
reviewer's witnesses against the actual candidate, not its own assertions.
Nothing here stores a person's question, birth details or a reusable answer.
"""
from __future__ import annotations

import hashlib
import json
import re


AUDIT_VERSION = 'question-witness-v1'

REVIEW_INSTRUCTIONS = """
在顶层返回与本份审稿请求完全相同的 review_ticket；它只标识本次题目、本次依据和本版草稿。
你也是本模块的逐题审核 Agent。将原问题和直接回答并排阅读，重点核对主体、所问事项、时间、位置及比较双方。
做换题检查：若把事业换成配偶、求财换成求职、日期或宫位换掉，该答仍能原封不动成立，就不能凭术语相似判已回答。
已知可读的结果不得改称没有资料。拆题遗漏、只说方法、复述问题、靠结尾免责声明或在附件堆证据，都不算直接回答。
question_coverage 每行含 question_id/status/reason。answered 和 limited_with_reason 还须含
claim_id（section=answer 的 explanation 编号）、excerpt（这条白话里逐字连续的直接回答，不省略不改写）、
evidence_ids（该条已绑定且实际支持这句话的 fact_ids 或 passage_ids，非目录号）。不同子问分别定位具体答句。
同一子问需要比较多条不相邻的答句时，可加 additional（最多十二项，每项仅含 claim_id、excerpt、evidence_ids），不要把整节复制几遍。
answered 不可只绑定 B 类边界。若确实只能部分回答，limited_with_reason 另含 missing、next_step：
missing 是直接回答中具体缺少的条件原话，next_step 是直接回答或 next_steps 白话中可执行的补充动作原话。
若这些文字并不存在，应标 not_answered 并说明要修哪一处，绝不替原稿编出一句话。不要给 not_answered 编造定位。
"""


def review_ticket(payload, run_id, module):
    material = [AUDIT_VERSION,run_id,module,payload['original_question'],payload['focus'],
                payload['claims'],payload['claim_evidence'],payload.get('history_not_evidence',[]),
                payload.get('expected_question_bindings',[]),payload.get('expected_record_targets',[])]
    if payload.get('parent_question_context'): material.append(payload['parent_question_context'])
    if payload.get('expected_meaning_bindings'): material.append(payload['expected_meaning_bindings'])
    blob = json.dumps(material, ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
    return 'qa-'+hashlib.sha256(blob).hexdigest()[:20]


def _span(value, body, minimum=2, maximum=350):
    return isinstance(value, str) and minimum <= len(value.strip()) <= maximum and value == value.strip() and value in body


def _boilerplate_only(text):
    parts = re.split(r'[，。；、：！？,;.!?\s]+', text)
    return all(not p or re.fullmatch(r'(?:本题|本盘|当前|因此|具体|还)?(?:建议|请|须|需|应)?(?:要|当)?'
        r'(?:结合(?:实际|具体)情况|结合全盘|视实际情况而定|以实际情况为准|综合(?:分析|考虑|判断)|进一步核实)+', p) for p in parts)


def verify_witnesses(coverage, focus, claims, *, targets=(),record_targets=()):
    """Failures are repair feedback. Only a passing draft gets public links."""
    by_q = {q['id']: q['question'] for q in focus}
    direct = {c['id']: c for c in claims if c.get('kind') == 'explanation' and c.get('section') == 'answer'}
    steps = [c['text'] for c in claims if c.get('section') == 'next_steps' and c.get('kind') == 'explanation']
    failures, links, used = [], [], set()
    candidates=[]
    for row in coverage:
        candidates.append(row)
        extra=row.get('additional',[])
        if (not isinstance(extra,list) or len(extra)>12 or
                any(not isinstance(v,dict) or set(v)!={'claim_id','excerpt','evidence_ids'} for v in extra)):
            failures.append({'question_id':row['question_id'],'issues':['同一子题的补充答句须逐条绑定，不能以整篇替代。']})
        else:
            candidates.extend({**row,**v} for v in extra)
    for row in candidates:
        qid = row['question_id']
        if row['status'] == 'not_answered':
            continue  # Already rejected by the independent semantic check.
        def reject(why):
            failures.append({'question_id': qid, 'issues': [why]})
        cid = row.get('claim_id')
        claim = direct.get(cid) if isinstance(cid, str) else None
        excerpt, refs = row.get('excerpt'), row.get('evidence_ids')
        if not claim or not _span(excerpt, claim['text']):
            reject('请在直接回答的白话中给出本题专属结果；逐题审核没有定位到原稿中的连续答句。')
            continue
        if (cid, excerpt) in used or excerpt.strip('。？！? ') == by_q[qid].strip('。？！? '):
            reject('复述原问题或重复定位同一句话，不能证明另一子问也已回答。')
            continue
        allowed = set(claim.get('fact_ids', [])) | set(claim.get('passage_ids', []))
        if (not isinstance(refs, list) or not 1 <= len(refs) <= 24 or
                not all(isinstance(r, str) and r in allowed for r in refs) or len(refs) != len(set(refs))):
            reject('直接答句须链接本条实际绑定的盘面记录或原文段落，不可借别节的依据。')
            continue
        # Keep reviewer-only prose and internal identifiers out of visible answers.
        link = {'question_id': qid, 'question': by_q[qid], 'status': row['status'], 'claim_id': cid,
                'excerpt': excerpt, 'evidence_ids': refs}
        if row['status'] == 'answered':
            if _boilerplate_only(excerpt):
                reject('这句话没有说出本题的结果。请写出所指的盘面或典籍含义，不以通用建议代答。')
                continue
            if not any(re.fullmatch(r'F\d+|S\d+\.P\d+', r) for r in refs):
                reject('处理规则和资料边界不是本题的盘面结果或典籍依据，不能标为已回答。')
                continue
        else:
            gap, action = row.get('missing'), row.get('next_step')
            generic={'信息不足','资料不足','条件未备','证据不足','无法判断','进一步核查','进一步核实','补充资料','补充信息','需综合分析',
                     '尚不能直接作出完整判断','进一步核对条件','请补充更多信息','需要更多信息'}
            if (not _span(gap, claim['text'],4) or not any(_span(action, body,4) for body in [claim['text'], *steps])
                    or gap == action or gap in generic or action in generic):
                reject('受限答文必须让读者知道具体缺哪项，以及如何补足；泛称信息不足不算答复。')
                continue
            link.update(missing=gap, next_step=action)
        used.add((cid, excerpt))
        links.append(link)
    # A known purpose must point to ITS evidence in a matching visible span,
    # not just somewhere in the same claim.
    from .question_binding import positive_subjects
    questions={qid:positive_subjects(text) for qid,text in by_q.items()}
    def relevant_subsets(t):
        # If the intake agent split two purposes, matching both somewhere in
        # the whole report is insufficient: each must be linked to its own Q.
        terms=t.get('terms') or [t['label']]
        owners=[qid for qid,q in questions.items() if any(term in q for term in terms)]
        return [[l for l in links if l['question_id']==qid] for qid in owners] if owners else [links]
    for t in targets:
        if not all(any(t['fact_id'] in l['evidence_ids'] and all(a in l['excerpt'] for a in t.get('anchors',[])) for l in subset)
                   for subset in relevant_subsets(t)):
            failures.append({'issues':['逐题答句未定位到'+t['label']+'的实际结果与对应依据 '+t['fact_id']+'。']})
    from .focused_records import target_supported
    for t in record_targets:
        if not all(any(target_supported(t,l['excerpt'],l['evidence_ids']) for l in subset) for subset in relevant_subsets(t)):
            failures.append({'issues':['逐题审核没有把'+t['label']+'的答句与所指记录相连。']})
    grouped={}
    for link in links:
        qid=link['question_id']
        if qid not in grouped: grouped[qid]=link
        else: grouped[qid].setdefault('additional',[]).append({k:link[k] for k in ('excerpt','claim_id','evidence_ids')})
    return failures, list(grouped.values())

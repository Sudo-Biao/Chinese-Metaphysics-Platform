"""Keep recorded pair relations separate from a matched complete source case.

No new divination rule is introduced here. The fixed-witness case belongs to
the original engine; this layer prevents a question's premise from overriding
that case in the generated answer. AI semantic review remains necessary.
"""
import re


def case_constraints(view):
    from .record_consistency import decoded_facts
    facts = decoded_facts(view)
    record = facts.get('decision.classical_case', {})
    case = record.get('decoded')
    if not isinstance(case, dict) or not case.get('layout_matched'):
        return {}
    return {'specific_case': case, 'fact_ids': [record['id']],
            'pairwise_controls': facts.get('decision.pairwise_controls', {}).get('decoded', []),
            'interpretation_order': [
                '先给该门主灶组合的专条结论及原有条件，再说明基础两两五行关系。',
                '用户问哪组矛盾不证明整局必有未解矛盾；专条有相生链时应直接澄清该预设。',
                '基础相克记录不能被删掉，也不能被升格为专条未曾裁定的整体重点牵制。',
                '专条的历史吉称与实地适用分开；保留门主总论和各灶分支限制，不作现实人事保证。']}


def check_case_claim(text, claim, view):
    from .evidence import AnswerRejected
    records = case_constraints(view)
    case = records.get('specific_case', {})
    if not case.get('source_favorable') or not case.get('generating_chain'):
        return
    # Observed failure: a matched water→wood→fire branch was acknowledged but
    # immediately recast as an overall unresolved obstacle. Only this narrow
    # assertion is checked; quoted source qualifications stay available.
    priorities = r'(?:矛盾重点|重点牵制项|主要障碍|核心矛盾)'
    relation = r'门主(?:水火)?相克'
    patterns = (relation + r'[^。；\n]{0,24}?(?<!不)(?:是|为)' + priorities,
                priorities + r'(?:是|为|在于)' + relation)
    for sentence in re.split(r'[。；\n]', text):
        for pattern in patterns:
            for match in re.finditer(pattern, sentence):
                prefix = sentence[:match.start()]
                suffix = sentence[match.end():]
                negated = re.search(r'(?:不能|不应|不可|并非|不是|不把|不将)[^，,]{0,16}$', prefix)
                # A reported premise immediately denied is not an assertion.
                # Keep the denial local; a later unrelated disclaimer must not
                # excuse an actual claim that the matched case is obstructed.
                denied_premise = (re.search(r'(?:问题中|提问中|用户(?:问题)?中)[^。；]{0,12}(?:把|将)?$', prefix)
                                  and re.match(r'[，,]?\s*(?:这(?:一)?(?:预设|说法))?(?:并|并且)?不成立', suffix))
                denied_promotion = re.search(r'(?:不能|不可|不应)(?:单独)?(?:升格|升级|认定|改判|说成)为[^，。；]{0,10}' + priorities + '$', match[0])
                relational = re.search(r'(?:仅|只|单)(?:看|论|从)[^。；]{0,16}(?:基础|两两|五行表)|基础关系层面|表面矛盾', sentence)
                if negated or denied_premise or denied_promotion or relational:
                    continue
                raise AnswerRejected(claim.get('section', '解释') + ' 节：本次已匹配门生灶、灶生主的完整专条，不能把基础门主相克升级为整局矛盾重点；先说明专条分支，再明确两两关系与原书限制。问题中的预设不是证据。核对' + '、'.join(records['fact_ids']))

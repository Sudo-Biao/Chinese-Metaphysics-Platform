"""Keep the calculated repetition layer in transport, composition and review.

The primary bound text is 遁甲演义卷二·伏吟格/反吟格. Its 甲子加甲子
clause is not established by an isolated 八门伏吟 detection. This is a narrow
application regression, not a prohibition on quoting the original chapter or
on separately labelled modern advice. No chart is recalculated here.
"""
import re


def repetition_records(facts):
    records = []
    for path, fact in facts.items():
        value = fact['decoded']
        if not re.fullmatch(r'patterns\.\d+', path or '') or not isinstance(value, dict):
            continue
        states = value.get('states')
        if isinstance(states, list) and states and all(isinstance(s, str) for s in states):
            records.append({'states': states, 'fact_id': fact['id'],
                            'interpretation_scope': value.get('interpretation_scope', '')})
        # If the fact encoder splits a long pattern, the exact state list is
        # still a citable field. Do not reconstruct it from a prose description.
    for path, fact in facts.items():
        if re.fullmatch(r'patterns\.\d+\.states', path or ''):
            states = fact['decoded']
            if isinstance(states, list) and states and all(isinstance(s, str) for s in states):
                records.append({'states': states, 'fact_id': fact['id']})
    return records


def check_repetition_claim(claim, records, text):
    from .evidence import AnswerRejected
    rows = records.get('plate_repetition', [])
    if not rows or '伏吟' not in text:
        return
    only_doors = any(set(row['states']) == {'八门伏吟'} for row in rows)
    if not only_doors:
        return  # other actual states remain subject to their own source review
    section = claim.get('section', '解释') + ' 节：'
    for sentence in re.split(r'[。；;\n]', text):
        if not re.search(r'伏吟|收敛货财', sentence):
            continue
        consequence = re.search(r'收敛(?:货财|图谋)?|宜收[束敛]?|暂缓外攻|不宜(?:用兵|出战)', sentence)
        if not consequence:
            continue
        # A denial must qualify the application, not just deny a different
        # outcome such as "不保证成败". Explicit hypothetical source premises
        # may be explained when clearly separated from the current chart.
        denial = re.search(r'(?:不能|不可|不得|不应|不等于|并非|不是)[^。；]{0,30}(?:套|借|推|断|认|作|说|收敛|宜收|用兵|出战)', sentence)
        direct_denial = re.search(r'(?:不取|不用|不套|不借|非指|勿混)[^，,。；]{0,8}$', sentence[:consequence.start()])
        source_premise = '甲子' in sentence and re.search(r'原(?:篇|文|书|伏吟格)|若|假如', sentence)
        if denial or direct_denial or source_premise:
            continue
        raise AnswerRejected(section + '本盘 states 只有八门伏吟，未成立九星伏吟或甲子加甲子的前提。不能据此断收敛货财、宜收束或不宜用兵；请绑定反吟格末的门若遇此条及本盘状态解释门盘限制。原伏吟格可以忠实释义，但须明说其不同前提未在本盘成立；现代沟通建议另标，不能冒作门盘条文')


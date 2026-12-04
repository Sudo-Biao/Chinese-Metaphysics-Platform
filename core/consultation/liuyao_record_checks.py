"""Existing directed relations are not absent merely because a citation is missing.

This is a reading/binding check, not another five-element calculation engine.
It never promotes a structural edge into an effective transmission or outcome.
"""
import re

EDGE_FIELDS = ('source_position', 'source_branch', 'target_position', 'target_branch',
               'target_hidden', 'relation', 'effective', 'status_label', 'waiting',
               'conditions', 'resolution')

NUMERALS = {'初': 1, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '上': 6,
            **{str(i): i for i in range(1, 7)}}
BRANCH = r'[子丑寅卯辰巳午未申酉戌亥]'
POSITION = r'(?:第?([初上一二三四五六1-6])爻)?'
RELATION = re.compile(POSITION + '(' + BRANCH + r')[木火土金水]?(?:爻)?(?:发动|动)?'
                      r'(生扶|生|克制|克)' + POSITION + '(' + BRANCH + r')[木火土金水]?(?:爻)?')


def relation_records(facts):
    """Find complete edge records in the bounded, possibly split fact payload."""
    def edges(value):
        if isinstance(value, dict):
            required = {'source_position', 'target_position', 'source_branch', 'target_branch', 'relation'}
            if required <= value.keys():
                yield value
            else:
                for child in value.values():
                    yield from edges(child)
        elif isinstance(value, list):
            for child in value:
                yield from edges(child)

    rows = []
    originals = []
    for path, fact in facts.items():
        if not (path or '').startswith('line_interactions.'):
            continue
        for edge in edges(fact['decoded']):
            if edge['relation'] not in ('生', '克'):
                continue
            projection = {key: edge.get(key) for key in EDGE_FIELDS}
            originals.append(projection)
            rows.append(projection | {'fact_id': fact['id']})
    for path, fact in facts.items():
        if not (path or '').startswith('zonghe_duan.decision_model.effects.'):
            continue
        for edge in edges(fact['decoded']):
            # An aggregate is an alternative citation only if it retains the
            # complete typed projection AND matches an available original edge.
            # A same-branch different-position record, a prose summary, or a
            # changed effective/waiting value must never acquire this authority.
            if not set(EDGE_FIELDS) <= edge.keys():
                continue
            projection = {key: edge[key] for key in EDGE_FIELDS}
            if projection in originals:
                rows.append(projection | {'fact_id': fact['id']})
    return rows


def check_liuyao_relations(claim, rows, text):
    from .evidence import AnswerRejected
    cited = set(claim.get('fact_ids', []))
    for match in RELATION.finditer(text):
        source_position, source, relation, target_position, target = match.groups()
        applicable = [row for row in rows if row['source_branch'] == source and row['target_branch'] == target
                      and row['relation'] == relation[0]
                      and (not source_position or row['source_position'] == NUMERALS[source_position])
                      and (not target_position or row['target_position'] == NUMERALS[target_position])]
        if not applicable:
            continue  # no new edge may be manufactured by this checker
        prefix = re.split(r'[。；，\n]', text[:match.start()])[-1]
        suffix = re.split(r'[。；，\n]', text[match.end():])[0]
        if re.search(r'若|假如|假设|原书|原文|古例|另卦', prefix) and not re.search(r'本次|本卦|本盘', prefix):
            continue
        # Negating effectiveness is correct when unresolved; negating the
        # recorded edge's existence is a different and falsifiable assertion.
        absence = bool(re.search(r'(?:未见|不见|没有|并无|并没有|未给出|未提供|不是来自)$', prefix)
                       or re.match(r'(?:的)?(?:关系|结构|记录|这条关系)(?:尚|仍|还)?(?:不存在|未提供|未给出|没有记录)', suffix))
        denial_of_absence = bool(re.search(r'(?:不能说|不应说|不可说|并非)[^。；，\n]{0,10}$', prefix))
        ids = list(dict.fromkeys(row['fact_id'] for row in applicable))
        if absence and not denial_of_absence:
            raise AnswerRejected(claim.get('section', '解释') + ' 节：' + match[0]
                + '的结构关系已经记录，不能把本节漏绑说成原盘未提供。核对并显式绑定' + '、'.join(ids)
                + '；结构存在与生克效力未裁定是两回事，不改变原引擎条件。')
        if not cited.intersection(ids):
            raise AnswerRejected(claim.get('section', '解释') + ' 节：' + match[0]
                + '须绑定该作用对象的原关系记录' + '、'.join(ids)
                + '；不能借同一来源作用于另一爻的记录，也不能因漏绑而否认关系存在。')

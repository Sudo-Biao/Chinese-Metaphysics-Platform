"""Navigation from calculated names to reviewed headings, never interpretations.

The electronic witness prints 隔 in these headings and 格 in its clauses. Keep
both unchanged. These mappings locate sources; they do not establish whether
a named pattern applies to a person's question or certifies an engine method.
"""
EDITION = 'dunjia-yanyi-kanripo-kr3g0048'
UNIT = 'KR3g0048_002.txt'
PATTERN_CHAPTERS = {
    **{name: ('三詐五假',) for name in ('真诈', '重诈', '休诈', '天假', '地假', '人假', '神假', '鬼假')},
    '大格': ('大隔',),
    **{name: ('小隔并嵗隔月隔日隔時隔',) for name in ('小格', '年格', '岁格', '月格', '日格', '时格')},
    '伏吟': ('伏吟格', '反吟格'),
    '反吟': ('伏吟格', '反吟格'),
    '天网四张': ('天網四張格　地網即壬臨時干不贅',),
}


def pattern_chapters(name):
    return PATTERN_CHAPTERS.get(name, ())


def source_requirements(patterns):
    titles = list(dict.fromkeys(title for row in patterns if isinstance(row, dict)
                               for title in pattern_chapters(row.get('name'))))
    return [{'title': title, 'edition_id': EDITION, 'unit_key': UNIT,
             'work_id': 'dunjia-yanyi', 'whole_unit_budget': 16000} for title in titles]


def passage_candidates(view, name):
    """Only expose indexed spans present in this packet's verified source.

    Offsets are absolute Unicode positions, just as in the reader. Candidate
    paragraphs may cross a heading boundary and must be read in full context;
    the generator still selects its own actual citations for each assertion.
    """
    from .answer_protocol import passages_for
    titles = pattern_chapters(name)
    sources = [s for s in view.get('sources', []) if s.get('integrity_checked')
               and s.get('edition_id') == EDITION and s.get('unit_key') == UNIT]
    if not titles or not sources:
        return []
    passages = passages_for({'sources': sources})
    result = []
    for source in sources:
        for span in source.get('section_spans', []):
            if (span.get('title') not in titles
                    or not source['context_start'] <= span['start'] < span['end'] <= source['context_end']):
                continue
            ids = [p['id'] for p in passages.values() if p['source_id'] == source['id']
                   and p['start_offset'] < span['end'] and p['end_offset'] > span['start']]
            if ids:
                result.append({'chapter': span['title'], 'candidate_passage_ids': ids,
                               'source_id': source['id'], 'start_offset': span['start'], 'end_offset': span['end']})
    return result

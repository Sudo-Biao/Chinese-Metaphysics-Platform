"""Read complete fixed-edition rule clauses, not only broad search windows.

The date engine already binds these unchanged clauses by hash and headings.
Expose the same complete text to its own question-answer mechanism. This is
electronic text integrity / boundary checking, NOT scan collation or proof.
"""
from .normalization import normalize_fidelity_text


def date_contexts(library, query, works):
    if 'xieji-bianfang' not in works:
        return []
    from core.date_selection.grade_conditions import source_sections, ALIASES
    original = source_sections()['originals']
    normalized = normalize_fidelity_text(query)
    names = [name for name in original if normalize_fidelity_text(name) in normalized
             or any(target == name and normalize_fidelity_text(alias) in normalized
                    for alias, target in ALIASES.items())]
    if not names:
        return []
    edition, unit = 'xieji-bianfang-kanripo-kr3g0051', 'KR3g0051_010.txt'
    with library.db.connect() as conn:
        row = conn.execute('SELECT * FROM book_units WHERE edition_id=? AND unit_key=?', (edition,unit)).fetchone()
    if row is None:
        raise ValueError('规则绑定的固定版本正文缺失，不能用搜索摘要替代')
    # source_sections separately pins the original file; checked_context also
    # verifies the registered book's raw/derived bytes, edition, and rights.
    result=[]
    for name in names:
        text=original[name]
        if row['text_original'].count(text) != 1:
            raise ValueError('专条与书库正文或篇界不一致，停止自动绑定')
        start=row['text_original'].index(text)
        hit=library.checked_context({'id':f'book:{edition}:{unit}:rule:{name}',
            'edition_id':edition,'unit_key':unit,'revision_id':row['revision'],
            'context_original':text,'context_start':start,'context_end':start+len(text)})
        hit.update(section_complete=True, context_scope='linked_whole_clause',
            context_scope_label='完整专条及按语（电子本，非影印校勘）',
            section_titles=[name], linked_rule_name=name,
            text_status_note='读取固定电子底本同题专条至下一原题头，保留宜忌、月份分支和连续按语；不代表整卷、全书校勘或方法已获认证。')
        result.append(hit)
    return result

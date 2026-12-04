"""Display-only labels shared with the UI; never rewrite evidence or facts."""
from functools import lru_cache
import json
from pathlib import Path
import re


@lru_cache(maxsize=1)
def labels():
    return json.loads((Path(__file__).resolve().parents[2] / 'shared/result-labels.json').read_text(encoding='utf-8'))


def record_display(fact):
    """Keep machine values separately inspectable, not disguised as prose.

    This is not a clinical/traditional judgement, translation of source text,
    or a source of new evidence. Unknown enums are NOT inferred from spelling.
    """
    raw_label = fact.get('label') or '原始计算明细'
    def field(match):
        token = match[0]
        return token if token in ('UTC', 'IANA', 'PDF', 'API') else labels()['fields'].get(token, '补充资料')
    label = re.sub(r'[A-Za-z_][A-Za-z0-9_]*(?:-[A-Za-z0-9_]+)*', field, raw_label)
    value = fact.get('value', fact.get('text', ''))
    structured = isinstance(value, (dict, list))
    if not isinstance(value, str):
        value = '是' if value is True else '否' if value is False else '' if value is None else str(value)
    translated = labels()['statuses'].get(value)
    if translated:
        return {'label': label, 'value': translated, 'text': label + '：' + translated,
                'technical': True, 'known_enum': True}
    technical = structured or bool(re.search(r'\b[a-z][a-z0-9]*(?:[_-][a-z0-9]+)+\b|\bfunction\b|=>', value))
    if value.lstrip().startswith(('{', '[')):
        try:
            technical = isinstance(json.loads(value), (list, dict)) or technical
        except ValueError:
            pass
    technical = technical or bool(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]*', value))
    display = '结构化结果，请展开核对原始明细。' if technical else value
    return {'label': label, 'value': display, 'text': label + '：' + display,
            'technical': technical, 'known_enum': False}

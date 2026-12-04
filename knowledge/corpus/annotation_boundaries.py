"""Known modern insertions inside an otherwise complete public witness.

The stored electronic witness, its offsets and hashes are never rewritten.
Only explicitly attributed modern notes are excluded from classical evidence;
an anonymous 按 is not guessed to be modern or silently reassigned an author.
"""
import re


def excluded_annotations(edition, text):
    if edition != 'zengshan-buyi-wikisource-2572918':
        return []
    return [{'start': m.start(), 'end': m.end(), 'kind': 'modern_editorial',
             'label': '原剑现代增订按语（非古籍作者原文）'}
            for m in re.finditer(r'〈原劍按[：:﹕][^〉]*〉', text)]


def ancient_ranges(edition, text):
    cursor = 0
    for note in excluded_annotations(edition, text):
        if cursor < note['start']:
            yield cursor, note['start']
        cursor = note['end']
    if cursor < len(text):
        yield cursor, len(text)


def search_text(edition, text, start=0, end=None):
    end = len(text) if end is None else end
    pieces, cursor = [], start
    for note in excluded_annotations(edition, text):
        left, right = max(start, note['start']), min(end, note['end'])
        if left < right:
            pieces.extend((text[cursor:left], '\ufffc'))
            cursor = right
    pieces.append(text[cursor:end])
    return ''.join(pieces)

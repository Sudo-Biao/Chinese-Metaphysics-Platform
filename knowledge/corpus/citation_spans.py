"""Lossless citation spans respecting visible headings and negation joins.

Book bytes, retrieval indexes and edition offsets are never changed. Printed
line/page breaks are not sentence boundaries. This is navigation, not automatic
punctuation or a claim to understand every unpunctuated classical sentence.
See LangChain's official recursive-splitter/CJK separator guidance; retain our
non-overlapping exact offsets rather than importing overlapping quote strings.
"""
from collections import Counter
import re

POLICY = 'heading-aware-lossless-v3'
# Siku body columns themselves have two leading fullwidth spaces. Treating
# every indented line as a heading fragmented a 4,298-character preface into
# 197 fragments. Accept short extra-indented titles or explicit 第… headings;
# uncertain lines retain the ordinary bounded-paragraph fallback.
HEADING_CANDIDATES = re.compile(r'(?m)^([ \u3000]{2,})([^\s\n。；！？]{2,18})[ \u3000]*(?=\n|$)')
BODY_LINES = re.compile(r'(?m)^([ \u3000]*)(\S[^\n]*)$')
DANGLING = re.compile(r'(?:不|非|未|无|無|勿|毋|莫|不可|不宜|不得|不能|不利|惟|但|若|如|虽|雖|则|則)$')


def _heading_starts(text):
    # Different transcriptions use different body indentation. Two spaces are
    # a heading in unindented Dunjiayanyi, but ordinary body text in Zhouyi.
    # Infer only visible layout, never add punctuation or change book bytes.
    counts = Counter(len(m[1]) for m in BODY_LINES.finditer(text) if len(m[2].rstrip()) >= 18)
    body_indent = counts.most_common(1)[0][0] if counts else 2
    for match in HEADING_CANDIDATES.finditer(text):
        if len(match[1]) > body_indent or re.match(r'第[一二三四五六七八九十百0-9]+', match[2]):
            yield match.start()


def _bounded_spans(text, size):
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            minimum = start + size // 2
            # Prefer actual punctuation before physical line wrapping.
            boundary = max(text.rfind(c, minimum, end) for c in '。；！？')
            if boundary < minimum:
                boundary = text.rfind('\n', minimum, end)
            if boundary >= minimum:
                end = boundary + 1
            # Carry the last printed line to the next span when the cut would
            # leave a negation/condition on the preceding side. Do not insert
            # the lost-looking character or silently correct the ancient text.
            visible = text[start:end].rstrip()
            if DANGLING.search(visible):
                line_start = text.rfind('\n', start, start + len(visible)) + 1
                if start < line_start < end:
                    end = line_start
                else:
                    token = DANGLING.search(visible)
                    if token and token.start() > 0:
                        end = start + token.start()
        yield start, end, text[start:end]
        start = end


def citation_spans(text, size=480):
    if type(size) is not int or size < 1:
        raise ValueError('citation span size must be a positive integer')
    boundaries = sorted({0, len(text), *_heading_starts(text)})
    for left, right in zip(boundaries, boundaries[1:]):
        for start, end, value in _bounded_spans(text[left:right], size):
            yield left + start, left + end, value

"""Documented comparison candidates, never modifications to stored quotations.

MOE dictionary entries inspected 2026-11-18. Mapping is for cross-edition
location only, not proof of textual identity, authorship or rule application.
"""
import re

GLYPHS = {'㸔': '看', '徤': '健', '曽': '曾', '㤀': '忘', '刼': '劫', '刧': '劫'}
SOURCES = {
    '刼': 'https://dict.variants.moe.edu.tw/dictView.jsp?ID=-4110&la=0',
    '刧': 'https://dict.variants.moe.edu.tw/dictView.jsp?ID=-4110&la=0',
    '㸔': 'https://dict.revised.moe.edu.tw/dictView.jsp?ID=77324&la=0&powerMode=0',
    '徤': 'https://dict.variants.moe.edu.tw/dictView.jsp?ID=1738&q=1',
    '曽': 'https://dict.variants.moe.edu.tw/dictView.jsp?ID=-20325&la=0',
    # A01309-001: 亡 shape written 亾, above 心 (㤀).
    '㤀': 'https://dict.variants.moe.edu.tw/dictView.jsp?ID=-14705',
    '湏': 'https://dict.variants.moe.edu.tw/dictView.jsp?educode=A04541-002&powerMode=2',
}


def comparison_text(text):
    """One code point in/out so the original offsets remain authoritative."""
    value = text.translate(str.maketrans(GLYPHS))
    # 湏 also reads hui (washing one's face, C06276). Only the attested
    # Sanming sentence's 又湏日主 is folded; never globally turn 湏 into 須.
    return re.sub(r'(?<=又)湏(?=[\s\u3000]*日[\s\u3000]*主)', '須', value)


def comparison_notes(text):
    changed = comparison_text(text)
    return [{'original': a, 'comparison': b, 'source_url': SOURCES[a]}
            for a, b in dict.fromkeys(zip(text, changed)) if a != b]

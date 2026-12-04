"""One edition-bound progress/retreat table shared by all LiuYao consumers.

1925 文明书局《增删卜易》卷二，进神退神章第二十九，PDF 116
(printed 四六), checked against the scan, with the chapter continuing to 124.
The printed table has SEVEN pairs: it does not add a 戌→丑 wraparound.
This is a structural classification, not a judgement of benefit or timing.
"""
from types import MappingProxyType

PROGRESSION_SOURCE = {
    'scan_id': 'zengshan-buyi-1925', 'file_key': 'complete-file',
    'pdf_pages_1_based': [116, 117, 118, 119, 120, 121, 122, 123, 124],
    'table_page': 116, 'printed_page': '卷二四六',
    'source_url': 'https://commons.wikimedia.org/w/index.php?oldid=808899674',
    'source_sha256': 'caac111bc5c5b1c08fd27b3828e7cf6b5430503800f2427d8f2b28809022abaa',
    'scope': '本版本所列七组进退关系；不宣称各版本全同，不把进神一概判吉或退神一概判凶。',
}
PROGRESS = MappingProxyType({'亥': '子', '寅': '卯', '巳': '午', '申': '酉',
                            '丑': '辰', '辰': '未', '未': '戌'})
RETREAT = MappingProxyType({value: key for key, value in PROGRESS.items()})


def classify_progression(original: str, changed: str, *, include_earth=True) -> str:
    # The old strict=True API selected only the four non-earth pairs. Keep
    # that explicit subset without inventing a school or a book attribution.
    if not include_earth and original in '丑辰未戌':
        return ''
    if PROGRESS.get(original) == changed:
        return '进'
    if RETREAT.get(original) == changed:
        return '退'
    return ''

"""卷五天赦、天愿独立起例；天愿采用按语校正表而非被驳旧表。"""
from functools import lru_cache
from hashlib import sha256
from .four_de import VOLUME, SHA256, MONTHS, calculate_four_de
from knowledge.corpus.import_books import reading_projection

WISH = dict(zip(MONTHS, '乙亥 甲戌 乙酉 丙申 丁未 戊午 己巳 庚辰 辛卯 壬寅 癸丑 甲子'.split()))
OLD_WISH = dict(zip(MONTHS, '甲午 甲戌 乙酉 丙子 丁丑 戊午 甲寅 丙辰 辛卯 戊辰 甲子 癸未'.split()))
PARDON = dict.fromkeys('寅卯辰', '戊寅') | dict.fromkeys('巳午未', '甲午') | dict.fromkeys('申酉戌', '戊申') | dict.fromkeys('亥子丑', '甲子')


@lru_cache(maxsize=1)
def source_context():
    from knowledge.corpus.public_seed import source_bytes
    raw = source_bytes(VOLUME, SHA256)
    if sha256(raw).hexdigest() != SHA256:
        raise ValueError('协纪卷五摘要变化，停止德赦愿起例')
    text, _ = reading_projection(raw.decode('utf-8'))
    start = text.index('天寳歴曰天赦')
    middle = text.index('總要歴曰天願', start)
    end = text.index('天寳歴曰母倉', middle)
    return {'work': '钦定协纪辨方书', 'chapter': '卷五·天赦、天愿（含驳误按语）',
        'volume_sha256': SHA256,
        'url': 'https://zh.wikisource.org/zh-hant/欽定協紀辨方書_(四庫全書本)/卷05',
        'sections': [{'name': '天赦', 'original': text[start:middle]},
                     {'name': '天愿', 'original': text[middle:end]}],
        'reading_note': '天愿采用本卷按语校正起例；前引历例旧表完整保留但不参与计算。电子本与原刻的全面校勘分开记录。'}


def calculate_pardon_wish(month_branch, day_ganzhi, calendar_deities=()):
    calculate_four_de(month_branch, day_ganzhi)  # shared valid month/sexagenary validation
    source_context()
    items = [{'name': name, 'target': table[month_branch], 'matched': day_ganzhi == table[month_branch]}
             for name, table in (('天赦', PARDON), ('天愿', WISH))]
    matches = [r['name'] for r in items if r['matched']]
    observed = [n for n in ('天赦', '天愿') if n in (calendar_deities or ())]
    return {'available': True, 'month_branch': month_branch, 'day_ganzhi': day_ganzhi,
        'day_matches': matches, 'items': items,
        'wish_variant': {'adopted': WISH[month_branch], 'rejected_quotation': OLD_WISH[month_branch],
                         'different': WISH[month_branch] != OLD_WISH[month_branch]},
        'calendar_comparison': {'observed': observed, 'only_in_calendar': [n for n in observed if n not in matches],
                                'only_in_recalculation': [n for n in matches if n not in observed]},
        'scope': '这里只确认日干支起例，能否解除具体事项之忌须继续核卷十、卷十一，不是百事皆吉。'}

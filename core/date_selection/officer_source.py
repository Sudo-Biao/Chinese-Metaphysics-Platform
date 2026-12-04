"""十二建除：完整卷十连续条文 × 卷十一用事，不按字义想象宜忌。"""
from functools import lru_cache
from hashlib import sha256
import re

from knowledge.corpus.import_books import reading_projection
from .calendar_conditions import VOLUME, TEXT_SHA
from .activity_evidence import XIEJI_EDITION, source_span

# 卷十在同一条合列的名称。满日之天狗只在申月，不混入全年同义名。
OFFICER_NAMES = {
    '建': ('建日', '月建', '小时', '土府', '兵福'),
    '除': ('除日', '吉期', '兵宝'),
    '满': ('满日', '天巫', '福德'),
    '平': ('平日', '死神'), '定': ('定日', '时阴', '三合'), '执': ('执日',),
    '破': ('破日', '月破', '大耗'), '危': ('危日',),
    '成': ('成日', '天喜', '天医', '三合'), '收': ('收日',),
    '开': ('开日', '时阳', '生气'), '闭': ('闭日', '血支'),
}
SOURCE = {'work': '钦定协纪辨方书', 'chapter': '卷十·宜忌',
    'edition': XIEJI_EDITION, 'unit_key': VOLUME.name,
    'volume_sha256': TEXT_SHA, 'status': 'electronic_full_volume_not_scan_collated',
    'url': 'https://zh.wikisource.org/zh-hant/欽定協紀辨方書_(四庫全書本)/卷10',
    'note': '按连续条文及按语解释；电子全文有固定版本，不冒称全书影印校勘。'}


@lru_cache(maxsize=1)
def source_sections():
    from knowledge.corpus.public_seed import source_bytes
    raw = source_bytes(VOLUME, TEXT_SHA)
    if sha256(raw).hexdigest() != TEXT_SHA:
        raise ValueError('协纪卷十版本变化，建除条文须重新核对')
    text, metadata = reading_projection(raw.decode('utf-8'))
    # 目录项有缩进；正文无缩进。保留宜、忌两处同名条及完整按语。
    headings = list(re.finditer(r'(?m)^([^\s\n][^\n]*)\n', text))
    names = dict(zip('建除满平定执破危成收开闭',
                     ('建日', '除日', '滿日', '平日', '定日', '執日', '破日', '危日', '成日', '收日', '開日', '閉日')))
    result = {}
    for officer, title in names.items():
        accepted = {title} | ({'月建'} if officer == '建' else {'月破'} if officer == '破' else set())
        if officer in ('定', '成'):
            accepted.add('三合')  # 卷十明确“又三合即成定日”，保留全文而非按字义想象。
        sections = []
        for i, match in enumerate(headings):
            heading = re.split(r'[（(]', match[1])[0]
            if heading not in accepted:
                continue
            end = headings[i+1].start() if i+1 < len(headings) else len(text)
            sections.append({'heading': match[1], 'original': text[match.start():end],
                **source_span(metadata, VOLUME.name, match.start(), end)})
        if not sections:
            raise ValueError('建除正文篇界缺失：' + title)
        result[officer] = {'source': SOURCE, 'sections': sections}
    return result


def officer_condition(officer, purpose):
    from .purpose_source import activity_terms
    if officer not in OFFICER_NAMES:
        raise ValueError('无效建除名称')
    clause, positive, negative = activity_terms(purpose)
    names = OFFICER_NAMES[officer]
    support = [n for n in names if n in positive]
    against = [n for n in names if n in negative]
    suitability = '忌用' if against else '宜用' if support else '可用'
    note = (f'卷十一「{clause["heading"]}」：本建除同日宜项' + ('、'.join(support) or '未列') +
            '；忌项' + ('、'.join(against) or '未列') + '。所忌须进入卷十同临制化，不由建除名称直接否决。') if clause else '未建立本事专条对应，不能按建除名称推定宜忌。'
    return {'available': bool(clause), 'officer': officer, 'purpose': purpose,
        'suitability': suitability, 'support_names': support, 'against_names': against,
        'note': note, 'chapter': clause['chapter'] if clause else None,
        'volume_sha256': clause['volume_sha256'] if clause else None,
        'method_id': 'xieji-officer-activity-full-clause-v1', 'unconditional_veto': False}

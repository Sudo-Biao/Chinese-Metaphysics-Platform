"""卷五月家四德：按节气月建独立复算，不混同黄道天德或方位卦。

The complete electronic sections are retained, with their competing explanations.
This implements the stem-based day rule in this witness, not every school's
directional method or a universal remedy for activity-specific prohibitions.
"""
from functools import lru_cache
import hashlib
from pathlib import Path

from knowledge.corpus.import_books import reading_projection

VOLUME = Path(__file__).resolve().parents[2] / 'knowledge/corpus/data/books/KR3g0051/KR3g0051_005.txt'
SHA256 = '93e4a01b085403bd50da4f1efdd107bab4e39a3b1e2247acb958e87dc51eb9c4'
MONTHS = '寅卯辰巳午未申酉戌亥子丑'
TIAN_DE = dict(zip(MONTHS, '丁坤壬辛乾甲癸艮丙乙巽庚'))
YUE_DE = dict(zip(MONTHS, '丙甲壬庚丙甲壬庚丙甲壬庚'))
FIVE_COMBINES = dict(zip('甲乙丙丁戊己庚辛壬癸', '己庚辛壬癸甲乙丙丁戊'))
NAMES = ('天德', '月德', '天德合', '月德合')
SOURCE = {
    'work': '钦定协纪辨方书', 'chapter': '卷五·天道天德、月德、天德合、月德合（含各条按语）',
    'edition': 'xieji-bianfang-kanripo-kr3g0051', 'volume_sha256': SHA256,
    'url': 'https://github.com/kanripo/KR3g0051/blob/8b5522eb0299afbd575f1cb556e972c71c40c42a/KR3g0051_005.txt',
    'status': 'electronic_full_sections_with_explicit_reading_notes',
    'scan_witness': {'source_id': 'xieji-wuyingdian-1741-book4', 'file_key': 'book-4',
        'pdf_pages': list(range(4, 14)), 'volume': '卷五',
        'sha256': 'a1e3fae9e167d32e933ee721afe4c8765d7bd100a10a125fb92f780c6bf081d8',
        'href': '/api/v1/knowledge/corpus/scans/xieji-wuyingdian-1741-book4/files/book-4',
        'scope': '四德相关连续页已目视对读；不是全册校勘。'},
}


@lru_cache(maxsize=1)
def source_sections():
    from knowledge.corpus.public_seed import source_bytes
    raw = source_bytes(VOLUME, SHA256)
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError('卷五版本摘要不符，停止天月德复算，不回退为历表标签')
    text, metadata = reading_projection(raw.decode('utf-8'))
    markers = ('乾坤寳典曰天道者', '天寳歴曰月徳者', '天寳歴曰天徳合者', '五行論曰月徳合者', '厯例曰寅午戌月壬')
    positions = [text.index(marker) for marker in markers]
    if positions != sorted(positions):
        raise ValueError('卷五四德条次发生变化，须重新核对')
    sections = []
    for name, start, end in zip(NAMES, positions, positions[1:]):
        pages = metadata['page_locators']
        previous = [p['locator'] for p in pages if p['offset'] <= start]
        locators = previous[-1:] + [p['locator'] for p in pages if start < p['offset'] < end]
        sections.append({'name': name, 'original': text[start:end], 'start_offset': start,
                         'end_offset': end, 'page_locators': list(dict.fromkeys(locators))})
    return {**SOURCE, 'sections': sections,
        'reading_notes': [
            '电子本天德合六月及月德合二六十月录作巳；乾隆武英殿本第四册（卷五）PDF第11、13页均刻己，与甲己五合相符，计算取己。电子原文保留巳，不静默改字或抹去版本差异。',
            '保留四仲天德居四维及蠡海集等异说；当前日法不将坤乾艮巽替成申亥寅巳或未戌丑辰。',
            '四仲无天德合日；按语另论天德合方，仅供方位对读，不由日支推定。',
        ],
        'scope': '四德起例独立计算；不是全书情力制化、方位取用或全部神煞已经实现。'}


def calculate_four_de(month_branch: str, day_ganzhi: str, calendar_deities=()):
    source_sections()  # Verify the fixed source before emitting a confirmed rule.
    stems, branches = '甲乙丙丁戊己庚辛壬癸', '子丑寅卯辰巳午未申酉戌亥'
    if month_branch not in MONTHS or len(month_branch) != 1:
        raise ValueError('四德须输入实际节气月支')
    if (len(day_ganzhi) != 2 or day_ganzhi[0] not in stems or day_ganzhi[1] not in branches
        or stems.index(day_ganzhi[0]) % 2 != branches.index(day_ganzhi[1]) % 2):
        raise ValueError('四德须输入六十甲子中的有效日干支')
    td, yd = TIAN_DE[month_branch], YUE_DE[month_branch]
    directional = td not in stems
    targets = (td, yd, None if directional else FIVE_COMBINES[td], FIVE_COMBINES[yd])
    items = []
    for name, target in zip(NAMES, targets):
        kind = '方卦' if name == '天德' and directional else '无日干' if target is None else '日干'
        matched = day_ganzhi[0] == target if kind == '日干' else None
        explanation = (f'{month_branch}月天德在{td}方，不以日支代替方卦。' if kind == '方卦'
            else '四仲月天德居四维，本篇无天德合日，另论方位。' if kind == '无日干'
            else f'{month_branch}月{name}取{target}干；本日{day_ganzhi[0]}干' + ('相符。' if matched else '不符。'))
        items.append({'name': name, 'target': target, 'kind': kind, 'matched': matched, 'explanation': explanation})
    matches = [i['name'] for i in items if i['matched'] is True]
    observed = [name for name in NAMES if name in (calendar_deities or ())]
    return {'available': True, 'confirmed': True, 'month_branch': month_branch, 'day_ganzhi': day_ganzhi,
        'day_matches': matches, 'items': items, 'source': dict(SOURCE),
        'calendar_comparison': {'observed': observed, 'only_in_calendar': [n for n in observed if n not in matches],
                                'only_in_recalculation': [n for n in matches if n not in observed]},
        'scope': '按本次采样时刻的节气月建复算；只确认四德日法起例，不等于解煞、整日可用或全书审核通过。'}


def reconcile_calendar_deities(calendar_deities, calculation):
    """Replace just these four names; retain the original list separately."""
    return list(dict.fromkeys([n for n in calendar_deities if n not in NAMES] + calculation['day_matches']))

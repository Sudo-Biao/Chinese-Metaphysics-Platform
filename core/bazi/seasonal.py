"""Separate seasonal background from a named, disputed day-allotment model.

No unsupported '藏干气势派'; no Gregorian day-of-month masquerading as
days after a Jie. The named Wanli chapter is independent of the unchanged
Siku electronic witness, not a claim to have collated either complete book.
"""
from datetime import datetime

from core.constants import JIE_TO_DIZHI, get_wuxing_strength
from core.calendar.solar_terms import get_jie_dates, get_solarterm_provenance

SEASON_SOURCE = 'https://www.shidianguji.com/book/SDZJ0478/chapter/1lcpfztgs6fje'
SILING_SOURCE = 'https://commons.wikimedia.org/w/index.php?oldid=1207461157'
SILING_REVISION = '47170cce78a7791e53e1c69660ded96f1787b6b44958a8f8faf04ad09067cca7'
SILING_READER = '/knowledge?reviewed=sanming-renyuan-wanli'

# The first continuous paragraph of 三命通会 卷二·论人元司事, NOT its
# following 玉井 table or 醉醒子 criticism. Duration, not cumulative end day.
# The Wanli scan PDF27 reads 己土 for 未/丑; the Siku electronic file's
# 巳土 is NOT modified. Preserve 壬/甲/丙/庚 rather than substituting the
# usual 藏干 table. 艮土/坤土 cannot assert a stem by themselves.
SILING_FIRST_PARAGRAPH = {
    '寅': (('艮土', 5), ('丙火', 5), ('甲木', 20)),
    '卯': (('甲木', 7), ('乙木', 23)),
    '辰': (('乙木', 7), ('壬水', 5), ('戊土', 18)),
    '巳': (('戊土', 7), ('庚金', 5), ('丙火', 18)),
    '午': (('丙火', 7), ('丁火', 23)),
    '未': (('丁火', 7), ('甲木', 5), ('己土', 18)),
    '申': (('坤土', 5), ('壬水', 5), ('庚金', 20)),
    '酉': (('庚金', 7), ('辛金', 23)),
    '戌': (('辛金', 7), ('丙火', 5), ('戊土', 18)),
    '亥': (('戊土', 5), ('甲木', 5), ('壬水', 20)),
    '子': (('壬水', 7), ('癸水', 23)),
    '丑': (('癸水', 7), ('庚金', 5), ('己土', 18)),
}


def seasonal_basis(element, month_branch):
    season = next(name for name, branches in (('春', '寅卯辰'), ('夏', '巳午未'),
                                               ('秋', '申酉戌'), ('冬', '亥子丑')) if month_branch in branches)
    return {
        'method_id': 'four-season-background-v1', 'season': season,
        'status': get_wuxing_strength(element, month_branch),
        'label': '四时旺相概览（非司令与全局旺衰）',
        'source': '《三车一览命书详论》卷一·论五行旺相休囚死', 'source_url': SEASON_SOURCE,
        'season_end_month': month_branch in '辰未戌丑',
        'limitations': [
            '仅表示所属季节的背景状态，不代表月内每一天的司令，更不是十二长生。',
            '原书另列六月土旺；《三命通会》另论土旺四季及司事分日。此概览不把季月一律改判土旺，也不否认土用事。',
            '旺、相、休、囚、死是此表的术语，不能直接断身强弱、用神或现实吉凶。',
        ],
    }


def first_table_interval(month_branch, elapsed):
    """One shared half-open interval lookup for a natal calculation or a textual worked example."""
    end = 0
    for label, days in SILING_FIRST_PARAGRAPH[month_branch]:
        start, end = end, end + days
        if start <= elapsed < end:
            return label, start, end
    return None


def commander_context(month_branch: str, dt: datetime):
    """Compute an explicit source-table candidate, never a universal commander.

    A source day is implemented as 24 elapsed hours from the exact Jie. The
    source's 30-day template is not stretched to fit the astronomical month;
    its uncovered tail remains uncovered, and dubious glyphs stay unresolved.
    """
    entries = SILING_FIRST_PARAGRAPH[month_branch]
    previous = sorted((instant, name) for year in (dt.year - 1, dt.year)
                      for name, instant in get_jie_dates(year) if instant <= dt)
    base = {
        'method_id': 'sanming-wanli-v2-first-paragraph-elapsed-days-v2',
        'method_label': '《三命通会》明万历本首段分日表候选（非唯一司令）',
        'month_zhi': month_branch, 'source_url': SILING_SOURCE, 'reader_href': SILING_READER,
        'source_revision': SILING_REVISION, 'expert_review': False,
        'table': [{'original_label': label, 'days': days} for label, days in entries],
        'limitations': [
            '采用本篇首段分日表，不混用后列玉井表；篇末醉醒子批评机械分日，故此处仅作具名方法比较，不能据此独断格局或用神。',
            '本次首段以明万历本PDF27为据：未、丑两处录己土；四库电子本的巳土保留不回改。辰壬、未甲、戌丙、丑庚也按本见证保留，不换成常见藏干表。仅此篇复核，非全书校勘。',
            '后列玉井表与首段不同，酉月丁三日及子月合计二十六日原数保留；不把异表拼接或凑数。艮土、坤土未直接给天干，仍不代定戊己。',
            '节后日数从本盘历法口径的交节时刻累计满24小时，非公历几号；三十日模板不外推，不把时间精度冒充古法共识。',
        ],
        'available': False, 'commander': '', 'phase': '',
    }
    if not previous or JIE_TO_DIZHI[previous[-1][1]] != month_branch:
        return {**base, 'status': 'calendar_unavailable', 'note': '节气与月支无法相互核对，未推算司事候选。'}
    instant, name = previous[-1]
    elapsed = (dt - instant).total_seconds() / 86400
    base.update(jie=name, jie_time=instant.isoformat(), elapsed_days=round(elapsed, 6),
                day=int(elapsed) + 1, day_basis='elapsed_24h_after_jie',
                solar_term_provenance=get_solarterm_provenance(instant.year, name))
    if found := first_table_interval(month_branch, elapsed):
        label, start, end = found
        stem = label[0] if label[0] in '甲乙丙丁戊己庚辛壬癸' else ''
        return {**base, 'available': True, 'original_label': label, 'commander': stem,
                'phase': f'{label}（分日表候选）', 'status': 'source_table_candidate' if stem else 'source_glyph_unresolved',
                'interval_start_day': start, 'interval_end_day_exclusive': end}
    return {**base, 'status': 'outside_source_template', 'note': '已过表列三十日，尚未交下节；不将末项无依据延长。'}

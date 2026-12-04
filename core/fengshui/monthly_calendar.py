"""Gregorian query windows mapped to explicitly dated solar-term month layers.

The existing 8/5/2 monthly starting table is unchanged. Gregorian months are
NOT its month indices. Never silently choose the middle of a requested month.
This is a separate 紫白 time layer, not evidence that a Shen-school house
judgement or a Yangzhai three-essentials judgement has been established.
"""
from datetime import datetime

from core.calendar.solar_terms import get_jie_dates, month_ganzhi_at, get_solarterm_provenance
from .time_chapters import XINGLI_REV, UNIT


BRANCHES = '寅卯辰巳午未申酉戌亥子丑'
REVISION = '8b5522eb0299afbd575f1cb556e972c71c40c42a'
BASE = f'https://github.com/kanripo/KR3g0051/blob/{REVISION}/'


def annual_reference(year: int) -> dict:
    """Qualify the existing year-only engine; never imply January uses it.

    This names a 立春 year, not a Gregorian year or an entire queried month.
    The dated calendar below, not this reference, resolves the actual interval.
    """
    if type(year) is not int or not 1900 <= year <= 2100:
        raise ValueError('参照流年须在1900至2100之间')
    start = next(t for name, t in get_jie_dates(year) if name == '立春')
    end = next(t for name, t in get_jie_dates(year + 1) if name == '立春')
    return {'solar_year': year, 'calendar': 'lichun_year_reference', 'timezone': 'UTC+08:00',
            'start_inclusive': start.isoformat(), 'end_exclusive': end.isoformat(),
            'label': f'{year}立春年参照',
            'scope': '年号参照盘从当年立春起至下一年立春前有效，不等于公历整年。跨立春查询须逐段读取实际年月星位；参照盘的太岁、流年叠星和分析元运不自动适用于立春前。'}


def monthly_calendar(year: int, month: int) -> dict:
    """Every half-open segment of the chosen Gregorian month, in UTC+08.

    Calendar errors propagate instead of creating a guessed month. Seconds
    indicate the library's output resolution, not an accuracy certification.
    """
    from .xuankong_advanced import get_annual_directions, get_monthly_directions, overlay_monthly_on_annual
    if type(year) is not int or not 1900 <= year <= 2100:
        raise ValueError('分析公历年须在1900至2100之间')
    if type(month) is not int or not 1 <= month <= 12:
        raise ValueError('分析公历月须在1至12之间')
    start = datetime(year, month, 1)
    end = datetime(year + (month == 12), month % 12 + 1, 1)
    terms = get_jie_dates(year)
    lichun = next(instant for name, instant in terms if name == '立春')
    cuts = [start, *(instant for _, instant in terms if start < instant < end), end]
    boundaries = {instant: name for name, instant in terms}
    segments = []
    for left, right in zip(cuts, cuts[1:]):
        gz = month_ganzhi_at(left)
        if not gz or gz[-1] not in BRANCHES:
            raise ValueError('流月未取得完整节月月柱')
        solar_year = year if left >= lichun else year - 1
        month_index = BRANCHES.index(gz[-1]) + 1
        stars = overlay_monthly_on_annual(solar_year, month_index)
        segments.append({
            'start_inclusive': left.isoformat(), 'end_exclusive': right.isoformat(),
            'start_event': boundaries.get(left, '所选公历月起点'),
            'end_event': boundaries.get(right, '所选公历月终点'),
            'solar_year': solar_year, 'year_branch': '子丑寅卯辰巳午未申酉戌亥'[(solar_year - 1984) % 12],
            'month_ganzhi': gz, 'month_branch': gz[-1], 'solar_month_index': month_index,
            'annual_center': stars[5]['annual'], 'monthly_center': stars[5]['monthly'],
            'palaces': [{'palace': pos, **stars[pos]} for pos in range(1, 10)],
            'positions': get_monthly_directions(solar_year, month_index),
        })
    annual_segments = []
    for segment in segments:
        if annual_segments and annual_segments[-1]['solar_year'] == segment['solar_year']:
            annual_segments[-1]['end_exclusive'] = segment['end_exclusive']
            continue
        annual_segments.append({k: segment[k] for k in
            ('start_inclusive', 'end_exclusive', 'solar_year', 'year_branch', 'annual_center')})
        annual_segments[-1]['palaces'] = [{k: row[k] for k in ('palace', 'direction', 'annual')}
                                         for row in segment['palaces']]
        annual_segments[-1]['positions'] = get_annual_directions(segment['solar_year'])
    return {
        'available': True, 'calendar': 'gregorian_window_split_by_jie',
        'year': year, 'month': month, 'timezone': 'UTC+08:00',
        'range_semantics': '每段包含起点，不包含终点；恰逢交节时进入新段。',
        'basis': '查询输入是公历年、月；时间层以立春换年、十二节交接换月，寅月为月序一。不是农历初一换月，也不是公历每月一日换紫白。',
        'segments': segments,
        'annual_segments': annual_segments,
        'annual_reference': annual_reference(year),
        'astronomy': [get_solarterm_provenance(year, name) for name, instant in terms if start <= instant < end],
        'method_sources': [
            {'work': '御定星历考原', 'chapter': '卷二·三元年九星、三元月九星及各自的入中表（仅时间层）',
             'url': f'https://github.com/kanripo/KR3g0050/blob/{XINGLI_REV}/{UNIT}'},
            {'work': '钦定协纪辨方书', 'chapter': '卷八·三元九星（年月入中表、顺布九宫与连续按语）',
             'url': BASE + 'KR3g0051_008.txt'},
            {'work': '钦定协纪辨方书', 'chapter': '卷一·月建', 'url': BASE + 'KR3g0051_001.txt'},
            {'work': '钦定协纪辨方书', 'chapter': '卷二十至二十二·月表', 'url': BASE + 'KR3g0051_019.txt'},
            {'work': '钦定协纪辨方书', 'chapter': '卷三十四·造葬权法',
             'url': BASE + 'KR3g0051_033.txt'},
        ],
        'scope': '只列独立年月紫白星位；仍须与本盘、现场及具体用事分层核对，不能替代沈氏山向判断或阳宅三要裁决。',
        'verification': '固定电子全卷对读；未据此宣称影印逐字校勘、跨派一致或现实事件预测已验证。',
    }

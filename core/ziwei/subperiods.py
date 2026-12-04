"""Date-resolved Ziwei periods; the natal palace is a host, not a new natal star."""
from lunar_python import Lunar, LunarYear
from iztro_py import astro
from core.constants import DIZHI
from .chart import _IZTRO_STEM_MAP, _translate_star_name


def observed_periods(chart_date, birth_slot, gender, year, observation):
    signed = -observation.month if observation.is_leap else observation.month
    month = next((m for m in LunarYear.fromYear(year).getMonths()
                  if m.getYear() == year and m.getMonth() == signed), None)
    if month is None or observation.day > month.getDayCount():
        raise ValueError('所选农历月、闰月或日期不存在。')
    target = Lunar.fromYmd(year, signed, observation.day).getSolar().toYmd()
    if target < chart_date:
        raise ValueError('所选日期早于本命排盘日期。')
    natal = astro.by_solar(chart_date, birth_slot, gender)
    scope = natal.horoscope(target, observation.hour_index)
    rows = []
    for key, label in [('monthly','流月'), ('daily','流日'), ('hourly','流时')]:
        period = getattr(scope, key)
        palace = natal.palace(period.index)
        if palace is None or not 0 <= period.index < 12:
            raise ValueError('所选运限的宫位记录不完整。')
        # Library order is 禄、权、科、忌. Bind to the actual natal star and
        # look up its host; do not present an unlocated star as a placement.
        mutations = []
        for hua, raw in zip(('禄','权','科','忌'), period.mutagen or [], strict=True):
            name = _translate_star_name(raw)
            host = next((p for p in natal.palaces if any(s.translate_name() == name for s in [*p.major_stars,*p.minor_stars])), None)
            if host is not None:
                mutations.append({'hua': hua, 'star': name, 'palace': host.translate_name()})
        rows.append({'layer':label, 'index':period.index, 'natal_palace':palace.translate_name(),
                     'branch':DIZHI[(period.index+2)%12],
                     'stem':_IZTRO_STEM_MAP[period.heavenly_stem], 'mutations':mutations})
    return {'solar_date':target, 'month':signed, 'day':observation.day, 'hour_index':observation.hour_index,
            'layers':rows, 'method':'取本盘生月、生时及所选农历月日时；闰月过十五按下一月定位流月。流日自流月初一顺数，流时自流日子时顺数。四化按各层天干另列。'}

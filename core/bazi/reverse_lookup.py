"""按本项目正向排盘的节气及日界反查，返回精确的有效时间区间。"""
from datetime import datetime, timedelta
from core.bazi.chart import _year_ganzhi, _month_ganzhi, _day_ganzhi, _hour_ganzhi
from core.calendar.solar_terms import get_jie_dates
from core.calendar.ganzhi import ganzhi_from_index

_VALID = {"".join(ganzhi_from_index(i)) for i in range(60)}


def reverse_lookup(year_gz, month_gz=None, day_gz=None, hour_gz=None, year_range=(1940, 2050)):
    """每个区间左闭右开，UTC+08:00钟表时，午夜换日；不静默截断结果。"""
    for value in (year_gz, month_gz, day_gz, hour_gz):
        if value and value not in _VALID:
            raise ValueError("请输入六十甲子中的有效干支")
    start, end = map(int, year_range)
    if not year_gz or not 1900 <= start <= end <= 2100:
        raise ValueError("须提供年干支，反查年份须在1900至2100之间且起年不大于止年")
    results = []
    for year in range(start, end + 1):
        # 立春前后只可能属于这两个干支年，先滤掉其余59年，避免全时辰穷举。
        if year_gz not in {"".join(ganzhi_from_index((year - 1984) % 60)),
                          "".join(ganzhi_from_index((year - 1985) % 60))}:
            continue
        boundaries = {}
        for _, instant in get_jie_dates(year):
            # 正向接口精度为分钟：交节所在分钟若尚未交节，下一分钟才有效。
            minute = instant.replace(second=0, microsecond=0)
            if minute < instant:
                minute += timedelta(minutes=1)
            boundaries.setdefault(minute.date(), []).append(minute)
        dt = datetime(year, 1, 1)
        while dt.year == year:
            dg = "".join(_day_ganzhi(dt))
            if day_gz and dg != day_gz:
                dt += timedelta(days=1)
                continue
            points = {dt, dt + timedelta(days=1), *boundaries.get(dt.date(), [])}
            if hour_gz:
                points.update(dt.replace(hour=h) for h in range(1, 24, 2))
            points = sorted(points)
            for left, right in zip(points, points[1:]):
                yg = "".join(_year_ganzhi(left))
                mg = "".join(_month_ganzhi(left, yg[0]))
                hg = "".join(_hour_ganzhi(left, dg[0]))
                if (yg != year_gz or (month_gz and mg != month_gz) or (hour_gz and hg != hour_gz)):
                    continue
                row = {"date": left.strftime("%Y-%m-%d"), "hour": left.hour if hour_gz else None,
                       "minute": left.minute if hour_gz else None, "year_gz": yg, "month_gz": mg,
                       "day_gz": dg, "hour_gz": hg if hour_gz else None,
                       "interval_start": left.isoformat(timespec="minutes"),
                       "interval_end": right.isoformat(timespec="minutes"),
                       "interval_semantics": "左闭右开", "time_basis": "UTC+08:00钟表时、午夜换日、分钟精度"}
                results.append(row)
            dt += timedelta(days=1)
    return results


def quick_reverse(year_gz, day_gz, year_range=(1960, 2030)):
    return reverse_lookup(year_gz, day_gz=day_gz, year_range=year_range)

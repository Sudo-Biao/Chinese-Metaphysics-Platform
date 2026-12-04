"""One lunar-year label for natal virtual age, annual Tai Sui and replay."""
from datetime import date, datetime, timedelta, timezone

from lunar_python import Solar


def lunar_year(day: date) -> int:
    return Solar.fromYmd(day.year, day.month, day.day).getLunar().getYear()


def reference_lunar_year() -> int:
    return lunar_year(datetime.now(timezone(timedelta(hours=8))).date())


def chart_years(chart_date: str, reference_year: int | None = None) -> dict:
    born = lunar_year(date.fromisoformat(chart_date))
    year = reference_year if reference_year is not None else reference_lunar_year()
    return {'birth_lunar_year': born, 'reference_year': year, 'virtual_age': year - born + 1,
            'convention': '用排盘日期所属农历年计虚岁；正月初一换年，出生当年为一岁。'}

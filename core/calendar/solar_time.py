"""Explicit UTC+8 clock-to-apparent-solar conversion shared by chart modules.

NOAA's published fractional-year approximation, not an accuracy certification:
https://www.gml.noaa.gov/grad/solcalc/solareqns.PDF (p.1).
It includes the equation of time and preserves date rollover. Whether to use
solar time is an explicit user/method choice, never a universal school claim.
"""
import calendar
from datetime import datetime, timedelta
import math

METHOD = 'noaa_fractional_year_approximation_utc8'
SOURCE_URL = 'https://www.gml.noaa.gov/grad/solcalc/solareqns.PDF'


def equation_of_time(dt: datetime) -> float:
    year_days = 366 if calendar.isleap(dt.year) else 365
    hour = dt.hour + dt.minute / 60 + dt.second / 3600
    gamma = 2 * math.pi / year_days * (dt.timetuple().tm_yday - 1 + (hour - 12) / 24)
    return 229.18 * (0.000075 + 0.001868 * math.cos(gamma) - 0.032077 * math.sin(gamma)
                     - 0.014615 * math.cos(2 * gamma) - 0.040849 * math.sin(2 * gamma))


def apparent_solar_datetime(dt: datetime, longitude: float) -> datetime:
    if dt.tzinfo is not None:
        raise ValueError('真太阳时校正输入须先换算为UTC+08:00钟表时间')
    if not math.isfinite(longitude) or not -180 <= longitude <= 180:
        raise ValueError('经度必须是-180至180之间的有限数值')
    return dt + timedelta(minutes=4 * (longitude - 120) + equation_of_time(dt))


def time_basis(dt: datetime, longitude=None) -> dict:
    corrected = apparent_solar_datetime(dt, longitude) if longitude is not None else dt
    return {'original': dt.isoformat(timespec='minutes'),
            'corrected': corrected.isoformat(timespec='minutes'), 'longitude': longitude,
            'applied': longitude is not None, 'method': METHOD if longitude is not None else 'clock_time_utc8',
            'longitude_offset_minutes': round(4 * (longitude - 120), 3) if longitude is not None else 0,
            'equation_of_time_minutes': round(equation_of_time(dt), 3) if longitude is not None else 0,
            'total_offset_minutes': round((corrected - dt).total_seconds() / 60, 3),
            'date_rollover_days': (corrected.date() - dt.date()).days,
            'source_url': SOURCE_URL,
            'note': '采用固定UTC+08:00及NOAA近似时差方程；未自动处理历史夏令时或出生地法定时区，秒级输出不等于秒级精度。临近时辰或日界须复核。'}

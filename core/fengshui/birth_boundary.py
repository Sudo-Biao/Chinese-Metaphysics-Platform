"""Explicit birth-year resolution for life-trigram calculations.

The year-only API remains a year-only calculation. Exact Li Chun is an
explicit calendrical convention, not a claim about every historical school.
"""
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from core.calendar.solar_terms import lichun_of_year, get_solarterm_provenance


def resolve_birth_year(year, birth_datetime=None, birth_timezone="Asia/Shanghai"):
    if year is None:
        if birth_datetime is not None:
            raise ValueError("完整出生时刻还须同时提供出生年份和性别")
        return None
    if not isinstance(year, int) or isinstance(year, bool) or not 1800 <= year <= 2100:
        raise ValueError("出生年份须为1800—2100年")
    if birth_datetime is None:
        return {"input_year": year, "effective_year": year, "resolved": False,
                "method": "year_only", "label": "仅按所填生年计算，未核年界",
                "note": "未提供完整时刻，不推定立春前后，也不自动补生日。"}
    if isinstance(birth_datetime, str):
        birth_datetime = datetime.fromisoformat(birth_datetime)
    if not isinstance(birth_datetime, datetime):
        raise ValueError("出生时刻格式无效")
    try:
        zone = ZoneInfo(birth_timezone)
    except (ZoneInfoNotFoundError, ValueError, TypeError) as exc:
        raise ValueError("请选择有效的出生地IANA时区") from exc
    if birth_datetime.tzinfo is None:
        candidates = []
        for fold in (0, 1):
            aware = birth_datetime.replace(tzinfo=zone, fold=fold)
            if aware.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None) == birth_datetime:
                candidates.append(aware)
        if not candidates:
            raise ValueError("出生时刻处于夏令时跳时空档，请核对")
        if len({c.utcoffset() for c in candidates}) > 1:
            raise ValueError("出生时刻处于夏令时重复区间，请提供带UTC偏移的明确时刻")
        local = candidates[0]
    else:
        local = birth_datetime.astimezone(zone)
    if local.year != year:
        raise ValueError("出生年份与出生地时区中的完整时刻不一致")
    china = local.astimezone(timezone(timedelta(hours=8)))
    boundary = lichun_of_year(china.year)
    if boundary is None:
        raise ValueError("该年的立春时刻不可用，不能退回年份估算")
    if boundary.tzinfo is None:
        boundary = boundary.replace(tzinfo=timezone(timedelta(hours=8)))
    effective = china.year if china >= boundary else china.year - 1
    if effective < 1800:
        raise ValueError("该出生时刻换算后采用年为1799年，超出当前命卦支持范围")
    return {"input_year": year, "effective_year": effective, "resolved": True,
            "method": "lichun_exact", "label": "按立春交节时刻换年",
            "birth_local": local.isoformat(), "birth_timezone": birth_timezone,
            "lichun_china": boundary.isoformat(), "before_lichun": china < boundary,
            "calendar_provenance": get_solarterm_provenance(china.year, "立春"),
            "note": "本次明确采用立春时刻年界；不与公历元旦、春节换年混用。节气库按UTC+8计算后比较同一时刻。"}

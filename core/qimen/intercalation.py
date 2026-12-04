"""Continuous three-yuan calendar for the Xieji v35 *dingqi* convention.

This is a formalization of the source's solstice-distance rule, NOT the
Dunjia Yanyi nine-day (pingqi) convention or a lunar intercalary month.
Choose each solstice's nearest upper-yuan civil date; walk every fifteen
days between consecutive anchors. A thirteenth block repeats ONLY the
preceding Mangzhong/Daxue. No independent nearest-term lookup is allowed.

Dates use the project's existing UTC+08 civil-midnight day boundary.
The source discusses days (seven before/eight after), not elapsed seconds.
"""
from datetime import date, datetime, time, timedelta
from functools import lru_cache

from core.calendar.solar_terms import _get_solarterm_dt, day_ganzhi_at, get_solarterm_provenance

METHOD_ID = "xieji-35-dingqi-continuous-zhirun-v1"
SOURCE_URL = "https://www.shidianguji.com/zh/book/SK1619/chapter/1l9lm1lgevsir"
HALF_YEAR = {
    "冬至": ("冬至", "小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨", "立夏", "小满", "芒种"),
    "夏至": ("夏至", "小暑", "大暑", "立秋", "处暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪"),
}


@lru_cache(maxsize=8192)
def ganzhi(day: date) -> str:
    gan, zhi = day_ganzhi_at(datetime.combine(day, time()))
    return gan + zhi


def nearest_upper(day: date) -> date:
    """Unique nearest 甲子/己卯/甲午/己酉; 15-day spacing has no day tie."""
    candidates = [day + timedelta(days=offset) for offset in range(-7, 8)]
    matches = [candidate for candidate in candidates if ganzhi(candidate) in ("甲子", "己卯", "甲午", "己酉")]
    if len(matches) != 1:
        raise ValueError("甲己上元日历不连续，不能推定置闰")
    return matches[0]


def continuous_blocks(start: date, end: date, term: str) -> tuple[dict, ...]:
    """Pure recurrence, separately testable against source-relative examples."""
    if term not in HALF_YEAR or ganzhi(start) not in ("甲子", "己卯", "甲午", "己酉"):
        raise ValueError("连续历序必须从二至上元符头起算")
    length = (end - start).days
    if length not in (180, 195):
        raise ValueError("相邻二至元序不是十二或十三气，拒绝猜测或跨年补洞")
    names = HALF_YEAR[term]
    return tuple({"term": names[min(index, 11)], "start": start + timedelta(days=15 * index),
                  "end": start + timedelta(days=15 * (index + 1)), "intercalary": index == 12,
                  "index": index} for index in range(length // 15))


def _term(year: int, name: str) -> datetime:
    value = _get_solarterm_dt(year, name)
    if value is None:
        raise ValueError(f"缺少{year}年{name}历算，不能生成超接置闰盘")
    return value


@lru_cache(maxsize=512)
def half_year(year: int, term: str) -> dict:
    start_term = _term(year, term)
    next_name = "夏至" if term == "冬至" else "冬至"
    next_year = year + 1 if term == "冬至" else year
    end_term = _term(next_year, next_name)
    start, end = nearest_upper(start_term.date()), nearest_upper(end_term.date())
    blocks = continuous_blocks(start, end, term)
    enriched = []
    for block in blocks:
        term_year = year + 1 if term == "冬至" and block["index"] else year
        instant = _term(term_year, block["term"])
        enriched.append({**block, "solar_term_time": instant.isoformat(),
                         "term_delta_days": (block["start"] - instant.date()).days})
    return {"anchor_term": term, "anchor_year": year, "start": start, "end": end,
            "next_anchor_term": next_name, "blocks": tuple(enriched),
            "start_solar_term_time": start_term.isoformat(), "end_solar_term_time": end_term.isoformat(),
            "solar_term_provenance": [get_solarterm_provenance(year, term),
                                      get_solarterm_provenance(next_year, next_name)]}


def intercalation_context(dt: datetime) -> dict:
    if dt.tzinfo is not None:
        raise ValueError("奇门输入须为明确的 UTC+08 民用时间，不接受未转换时区")
    day = dt.date()
    cycle = next((candidate for year, term in ((dt.year - 1, "冬至"), (dt.year, "夏至"), (dt.year, "冬至"),
                                              (dt.year - 1, "夏至"))
                  if (candidate := half_year(year, term))["start"] <= day < candidate["end"]), None)
    if cycle is None:
        raise ValueError("未找到覆盖本日的连续二至历序")
    block = next(b for b in cycle["blocks"] if b["start"] <= day < b["end"])
    yuan_idx = (day - block["start"]).days // 5
    futou = block["start"] + timedelta(days=yuan_idx * 5)
    delta = block["term_delta_days"]
    # 闰奇 is separate from the term/upper-futou relation; do not hide either.
    relation = "正授" if delta == 0 else "超神" if delta < 0 else "接气"
    sequence = [{"jieqi": b["term"], "start": b["start"].isoformat(), "end_exclusive": b["end"].isoformat(),
                 "is_intercalary": b["intercalary"], "solar_term_time": b["solar_term_time"],
                 "upper_futou": ganzhi(b["start"]), "term_delta_days": b["term_delta_days"],
                 "yuan_starts": [{"yuan": name, "date": (b["start"] + timedelta(days=5*i)).isoformat(),
                                  "futou": ganzhi(b["start"] + timedelta(days=5*i))}
                                 for i, name in enumerate(("上元", "中元", "下元"))]}
                for b in cycle["blocks"]]
    return {"jieqi": block["term"], "yuan": ("上元", "中元", "下元")[yuan_idx], "yuan_idx": yuan_idx,
            "yang_dun": cycle["anchor_term"] == "冬至", "futou": ganzhi(futou), "futou_date": futou.isoformat(),
            "upper_futou_date": block["start"].isoformat(), "solar_term_time": block["solar_term_time"],
            "chaojie": relation, "futou_term_delta_days": delta, "method_complete": True,
            "is_intercalary": block["intercalary"], "ju_method_id": METHOD_ID,
            "calendar_trace": {"method_id": METHOD_ID, "source_url": SOURCE_URL,
                "reviewed_source_href": "/knowledge?reviewed=xieji-qimen-commentary-1741",
                "reviewed_source_edition": "1741年武英殿本卷三十五；PDF54—59页正文及按语，附图未逐格转录",
                "day_boundary": "UTC+08:00 民用零点换日；按日期远近，不按秒数远近",
                "anchor_term": cycle["anchor_term"], "anchor_start": cycle["start"].isoformat(),
                "anchor_solar_term_time": cycle["start_solar_term_time"],
                "next_anchor_term": cycle["next_anchor_term"], "next_anchor_start": cycle["end"].isoformat(),
                "next_anchor_solar_term_time": cycle["end_solar_term_time"],
                "intercalary_days": 15 if len(sequence) == 13 else 0, "selected_block": block["index"],
                "sequence": sequence, "solar_term_provenance": cycle["solar_term_provenance"],
                "interpretation": "二至各取日期最近的上元符头，逐十五日连续排十二气；多出一气仅重用末气三元。不另行逐节找最近符头。"}}

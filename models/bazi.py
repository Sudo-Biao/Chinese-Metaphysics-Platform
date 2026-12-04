"""
models/bazi.py
==============
Pydantic request / response schemas for the BaZi (八字) API.
"""
from __future__ import annotations
from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta, timezone


# ──────────────────────────────────────────────
# Requests
# ──────────────────────────────────────────────

class BaziRequest(BaseModel):
    """Birth data for a BaZi reading."""
    year:   int  = Field(..., ge=1900, le=2100)
    month:  int  = Field(..., ge=1, le=12)
    day:    int  = Field(..., ge=1, le=31)
    hour:   int  = Field(..., ge=0, le=23)
    minute: int  = Field(0, ge=0, le=59)
    gender: str  = Field("male", description="male | female")
    name:   Optional[str] = None
    use_true_solar_time: bool = Field(False, description="使用真太阳时")
    # ── Lunar calendar fields ──────────────────────────────────
    is_lunar:      bool = Field(True,  description="输入日期为农历（默认）")
    is_leap_month: bool = Field(False, description="农历闰月")
    # ── Birthplace ─────────────────────────────────────────────
    province: Optional[str] = Field(None, description="出生省份")
    city:     Optional[str] = Field(None, description="出生城市")
    analysis_time: Optional[str] = Field(None, description="本次查询记录时刻（UTC+08:00），仅用于复现当前运程和查询背景，不是出生时刻")

    @field_validator("analysis_time")
    @classmethod
    def validate_analysis_time(cls, value):
        if value is None:
            return None
        when = datetime.fromisoformat(value)
        if when.tzinfo is not None:
            when = when.astimezone(timezone(timedelta(hours=8))).replace(tzinfo=None)
        if not 1900 <= when.year <= 2100:
            raise ValueError("查询记录年份应在 1900–2100 之间")
        return when.replace(second=0, microsecond=0).isoformat(timespec="minutes")

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, v: str) -> str:
        if v not in ("male", "female", "男", "女"):
            raise ValueError("gender must be 'male' or 'female'")
        return v


class CompatibilityRequest(BaseModel):
    person_a: BaziRequest
    person_b: BaziRequest


class FortuneRequest(BaseModel):
    birth: BaziRequest
    query_year:  Optional[int] = Field(None, ge=1900, le=2100)
    query_month: Optional[int] = Field(None, ge=1, le=12)
    query_day:   Optional[int] = Field(None, ge=1, le=31)

    @model_validator(mode='after')
    def valid_civil_selection(self):
        if self.query_month is not None and self.query_year is None:
            raise ValueError('按月查询须同时选择公历年份')
        if self.query_day is not None:
            if self.query_month is None:
                raise ValueError('按日查询须同时选择公历年、月')
            try: datetime(self.query_year, self.query_month, self.query_day)
            except ValueError as exc: raise ValueError('所选公历日期不存在') from exc
        return self


# ──────────────────────────────────────────────
# Sub-objects in responses
# ──────────────────────────────────────────────

class HiddenStemGod(BaseModel):
    stem: str
    shishen: str


class PillarDetail(BaseModel):
    tiangan:     str
    dizhi:       str
    nayin:       Optional[str] = None
    canggan:     List[str] = []
    shishen_gan: Optional[str] = None   # ten-god of the stem
    shishen_zhi: Optional[str] = None   # ten-god of the branch's main hidden stem
    canggan_shishen: List[HiddenStemGod] = Field(default_factory=list)
    wuxing_gan:  Optional[str] = None
    wuxing_zhi:  Optional[str] = None


class ShishenSummary(BaseModel):
    shishen:  str
    count:    int
    stems:    List[str] = []
    strength: str = ""   # 旺/相/休/囚/死


class DayunPeriod(BaseModel):
    index:      int
    tiangan:    str
    dizhi:      str
    start_age:  float
    end_age:    float
    start_year: int
    end_year:   int
    quality:    str = ""   # 吉/凶/平


class LiunianDetail(BaseModel):
    year:     int
    tiangan:  str
    dizhi:    str
    age:      int
    shishen_gan: str = ""
    shishen_zhi: str = ""
    quality:  str = ""
    summary:  str = ""


class ShenSha(BaseModel):
    name:   str
    dizhi:  str
    pillar: str   # 年/月/日/时


# ──────────────────────────────────────────────
# Top-level responses
# ──────────────────────────────────────────────

class BaziChartResponse(BaseModel):
    year_pillar:  PillarDetail
    month_pillar: PillarDetail
    day_pillar:   PillarDetail
    hour_pillar:  PillarDetail
    day_master:   str
    day_master_wuxing: str
    shishen_list: List[ShishenSummary] = []
    pattern:      str = ""
    pattern_desc: str = ""
    shensha:      List[ShenSha] = []
    strength:     str = ""   # 身强/身弱/中和
    nayin_summary: str = ""


class FortuneResponse(BaseModel):
    dayun_list:   List[DayunPeriod] = []
    current_dayun: Optional[DayunPeriod] = None
    liunian_list: List[LiunianDetail] = []
    summary:      str = ""


class CompatibilityResponse(BaseModel):
    score:   int = Field(..., ge=0, le=100)
    summary: str = ""
    details: Dict[str, Any] = {}


class ApplicationResponse(BaseModel):
    topic:    str
    analysis: str
    advice:   List[str] = []
    lucky:    Dict[str, Any] = {}

"""
models/fengshui.py
==================
Pydantic schemas for FengShui (风水) and DateSelection (择日) APIs.
"""
from __future__ import annotations
from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from typing import Literal, Optional, List, Dict, Any


# ── FengShui ─────────────────────────────────

class BirthBoundaryInput(BaseModel):
    birth_datetime: Optional[datetime] = Field(None, description="公历出生时刻；填写后采用精确立春年界")
    birth_timezone: str = Field("Asia/Shanghai", min_length=1, max_length=80, description="出生地IANA时区")

    @model_validator(mode="after")
    def validate_birth_boundary(self):
        from core.fengshui.birth_boundary import resolve_birth_year
        resolve_birth_year(getattr(self, "birth_year", None), self.birth_datetime, self.birth_timezone)
        return self


class FengShuiRequest(BirthBoundaryInput):
    model_config = ConfigDict(extra="forbid")
    birth_year:   int = Field(..., ge=1800, le=2100, description="出生年份 (for 命卦)")
    gender:       Literal["male", "female"] = Field("male", description="male | female")
    house_facing: Literal["北", "东北", "东", "东南", "南", "西南", "西", "西北"] = Field(..., description="房屋朝向")
    house_sitting: Optional[Literal["北", "东北", "东", "东南", "南", "西南", "西", "西北"]] = Field(None, description="坐向 (auto-derived if omitted)")
    floors:       Optional[int] = Field(None, ge=1, le=200, description="层数")
    rooms:        Optional[List[Dict[str, str]]] = Field(None, max_length=100, description="房间朝向列表")

    @model_validator(mode="after")
    def validate_sitting_facing_pair(self):
        opposite = {
            "南":"北", "北":"南", "东":"西", "西":"东",
            "东南":"西北", "西北":"东南", "东北":"西南", "西南":"东北",
        }
        if self.house_sitting and self.house_sitting != opposite[self.house_facing]:
            raise ValueError("坐向与朝向必须互为相反方向")
        return self


class FengShuiSector(BaseModel):
    direction:  str
    star:       str
    quality:    str   # 吉/凶/平
    meaning:    str
    advice:     str = ""


class FengShuiResponse(BaseModel):
    ming_gua:           int
    ming_gua_group:     str   # 东四命/西四命
    house_gua:          int
    house_group:        str   # 东四宅/西四宅
    compatibility:      str   # 相配/不相配
    auspicious_sectors: List[FengShuiSector] = Field(default_factory=list)
    inauspicious_sectors: List[FengShuiSector] = Field(default_factory=list)
    all_sectors: List[FengShuiSector] = Field(default_factory=list)
    neutral_sectors: List[FengShuiSector] = Field(default_factory=list)
    overall_advice:     str = ""


# ── DateSelection ────────────────────────────

class DateSelectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purpose:    str   = Field(..., min_length=1, max_length=20, description="择日目的 e.g. 婚嫁, 开业, 动土, 搬家")
    year:       int = Field(..., ge=1900, le=2100)
    month:      int = Field(..., ge=1, le=12)
    birth_year: Optional[int]  = Field(None, ge=1900, le=2100)
    birth_month: Optional[int] = Field(None, ge=1, le=12)
    birth_day:  Optional[int]  = Field(None, ge=1, le=31)
    birth_hour: Optional[int]  = Field(None, ge=0, le=23)
    gender:     Optional[Literal["male", "female"]] = None

    @field_validator("purpose")
    @classmethod
    def validate_purpose(cls, value: str) -> str:
        from core.date_selection.selector import PURPOSE_ALIASES, PURPOSE_YI_KEYWORDS
        normalized = value.strip()
        canonical = PURPOSE_ALIASES.get(normalized, normalized)
        if canonical not in PURPOSE_YI_KEYWORDS:
            supported = "、".join(PURPOSE_YI_KEYWORDS)
            raise ValueError(f"尚不支持该择日事项；当前支持：{supported}")
        return normalized

    @model_validator(mode="after")
    def validate_birth_date(self):
        supplied = (self.birth_year, self.birth_month, self.birth_day)
        if any(value is not None for value in supplied) and not all(value is not None for value in supplied):
            raise ValueError("个性化择日必须同时提供出生年、月、日")
        if self.birth_hour is not None and not all(value is not None for value in supplied):
            raise ValueError("出生时辰不能脱离完整出生日期单独提供")
        if all(value is not None for value in supplied):
            try:
                date(self.birth_year, self.birth_month, self.birth_day)
            except ValueError as exc:
                raise ValueError("请输入真实存在的出生日期") from exc
        return self


def _validate_gua_input(value: str) -> str:
    from core.fengshui.yangzhai_sanyao import _to_gua_name
    normalized = str(value).strip()
    if not _to_gua_name(normalized):
        raise ValueError("请输入八卦名、八方位、二十四山或有效洛书数")
    return normalized


class SiteObservation(BaseModel):
    """逐方原始观察，不把用户填报冒充专业勘测。"""
    model_config = ConfigDict(extra="forbid")
    direction: Literal["北", "东北", "东", "东南", "南", "西南", "西", "西北"]
    solid_form: Literal["unknown", "mountain", "building", "wall", "none"] = "unknown"
    water_form: Literal["unknown", "water", "road", "open", "none"] = "unknown"
    solid_distance_m: Optional[float] = Field(None, ge=0, le=100000)
    water_distance_m: Optional[float] = Field(None, ge=0, le=100000)
    relative_height_m: Optional[float] = Field(None, ge=-10000, le=10000)
    opening: Optional[bool] = None
    use: str = Field("", max_length=80)
    note: str = Field("", max_length=400)


class SpatialContextInput(BirthBoundaryInput):
    site_observations: List[SiteObservation] = Field(default_factory=list, max_length=8)

    @field_validator("site_observations")
    @classmethod
    def unique_directions(cls, rows):
        if len({r.direction for r in rows}) != len(rows):
            raise ValueError("每个方位只能提交一条现场记录；请在同条记录中补充情况")
        return rows


class XuankongRequest(SpatialContextInput):
    model_config = ConfigDict(extra="forbid")

    sitting_mountain: Optional[str] = None
    sitting_degree: Optional[float] = Field(None, ge=0, lt=360)
    chart_method: Literal["lower", "substitute"] = "lower"
    year: int = Field(default_factory=lambda: datetime.now().year, ge=1864, le=2100)
    analysis_year: int = Field(default_factory=lambda: datetime.now().year, ge=1900, le=2100, description="查询公历年；独立紫白时间层按立春换年")
    analysis_month: int = Field(default_factory=lambda: datetime.now().month, ge=1, le=12, description="查询公历月；完整月份按十二节交接分段，不直接当作节月序或农历月")
    birth_year: Optional[int] = Field(None, ge=1800, le=2100)
    gender: Optional[Literal["male", "female"]] = None

    @model_validator(mode="after")
    def validate_xuankong_inputs(self):
        if self.sitting_degree is None and not self.sitting_mountain:
            raise ValueError("坐山与坐向度数至少提供一项")
        if self.sitting_mountain:
            from core.fengshui.xuankong import TWENTY_FOUR_MOUNTAINS
            valid = {item["name"] for item in TWENTY_FOUR_MOUNTAINS}
            if self.sitting_mountain not in valid:
                raise ValueError("坐山必须是二十四山之一")
        if (self.birth_year is None) != (self.gender is None):
            raise ValueError("命卦分析必须同时提供出生年和性别")
        return self


class HouseReportRequest(SpatialContextInput):
    model_config = ConfigDict(extra="forbid")

    sitting_mountain: str = "子"
    year: int = Field(default_factory=lambda: datetime.now().year, ge=1864, le=2100)
    analysis_year: int = Field(default_factory=lambda: datetime.now().year, ge=1900, le=2100)
    men: str
    zhu: str
    zao: str
    zao_facing: Optional[str] = None
    birth_year: Optional[int] = Field(None, ge=1800, le=2100)
    gender: Optional[Literal["male", "female"]] = None

    @field_validator("men", "zhu", "zao", "zao_facing")
    @classmethod
    def validate_gua_fields(cls, value):
        return _validate_gua_input(value) if value is not None else None

    @field_validator("sitting_mountain")
    @classmethod
    def validate_mountain(cls, value: str) -> str:
        from core.fengshui.xuankong import TWENTY_FOUR_MOUNTAINS
        normalized = value.strip()
        if normalized not in {item["name"] for item in TWENTY_FOUR_MOUNTAINS}:
            raise ValueError("坐山必须是二十四山之一")
        return normalized

    @model_validator(mode="after")
    def validate_personalization_pair(self):
        if (self.birth_year is None) != (self.gender is None):
            raise ValueError("命卦分析必须同时提供出生年和性别")
        return self


class YangzhaiSanyaoRequest(BirthBoundaryInput):
    model_config = ConfigDict(extra="forbid")

    men: str
    zhu: str
    zao: str
    zao_facing: Optional[str] = None
    floor: Optional[int] = Field(None, ge=1, le=200)
    jin: Optional[int] = Field(None, ge=1, le=15)
    first_star: Optional[Literal["生气", "伏位", "五鬼", "祸害", "天医", "延年", "绝命", "六煞"]] = None
    liushi: Optional[Dict[str, Any]] = Field(None, max_length=20)
    birth_year: Optional[int] = Field(None, ge=1800, le=2100)
    gender: Optional[Literal["male", "female"]] = None
    analysis_year: int = Field(default_factory=lambda: datetime.now().year, ge=1900, le=2100, description="查询公历年；独立紫白时间层按立春换年")
    analysis_month: int = Field(default_factory=lambda: datetime.now().month, ge=1, le=12, description="查询公历月；完整月份按十二节交接分段，不直接当作节月序或农历月")

    @field_validator("men", "zhu", "zao", "zao_facing")
    @classmethod
    def validate_gua_fields(cls, value):
        return _validate_gua_input(value) if value is not None else None

    @model_validator(mode="after")
    def validate_personalization_pair(self):
        if (self.birth_year is None) != (self.gender is None):
            raise ValueError("命卦分析必须同时提供出生年和性别")
        return self


class YangzhaiLiushiRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    men: str
    placements: Dict[str, Any] = Field(default_factory=dict, max_length=20)

    @field_validator("men")
    @classmethod
    def validate_men(cls, value: str) -> str:
        return _validate_gua_input(value)


class AuspiciousDay(BaseModel):
    date:     str   # ISO date string
    weekday:  str
    ganzhi:   str
    quality:  int   # 1–5 stars
    suitable: List[str] = Field(default_factory=list)
    avoid:    List[str] = Field(default_factory=list)
    notes:    str = ""


class DateSelectionResponse(BaseModel):
    purpose:         str
    month_summary:   str = ""
    auspicious_days: List[AuspiciousDay] = Field(default_factory=list)
    inauspicious_days: List[str] = Field(default_factory=list)
    best_day:        Optional[AuspiciousDay] = None

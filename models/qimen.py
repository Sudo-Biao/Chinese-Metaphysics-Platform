"""
models/qimen.py
===============
Pydantic schemas for the QiMen DunJia (奇门遁甲) API.
"""
from __future__ import annotations
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from typing import Optional, List, Dict, Any
from datetime import datetime


_PURPOSE_ALIASES = {
    "求财": ("财运", "投资", "经商", "生意", "赚钱"),
    "感情": ("恋爱", "桃花", "对象"),
    "事业": ("求职", "求官", "升职", "职位", "工作", "仕途", "升迁"),
    "出行": ("旅游", "出国", "远行", "行程", "搬家"),
    "健康": ("养生", "身体"),
    "学业": ("考试", "学习", "求学", "考研"),
    "官司": ("诉讼", "打官司", "纠纷"),
    "疾病": ("看病", "求医", "手术", "病情", "治病", "得病", "生病"),
    "失物": ("丢失", "寻物"),
    "寻人": ("找人",),
    "谋事": ("计划", "能否"),
    "婚姻": ("婚嫁", "结婚", "嫁娶"),
    "胜负": ("比赛", "竞争", "输赢"),
    "买卖": ("交易",),
}


def _normalize_purpose(value: str, *, allow_empty: bool) -> str:
    """Normalize supported user-facing aliases to the engine's canonical topic."""
    from core.qimen.purpose_analysis import PURPOSE_LOGIC

    normalized = str(value or "").strip()
    if not normalized and allow_empty:
        return ""
    if normalized in PURPOSE_LOGIC:
        return normalized
    for canonical, keywords in _PURPOSE_ALIASES.items():
        if any(keyword in normalized for keyword in keywords):
            return canonical
    raise ValueError(f"不支持的奇门用事；当前支持：{'、'.join(PURPOSE_LOGIC)}")


class QimenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    year:   int = Field(..., ge=1900, le=2100)
    month:  int = Field(..., ge=1, le=12)
    day:    int = Field(..., ge=1, le=31)
    hour:   int = Field(..., ge=0, le=23)
    minute: int = Field(0, ge=0, le=59)
    question: str = Field("", max_length=500)
    purpose: Optional[str] = Field(None, max_length=50)  # 用事类别（求财/事业/婚姻/疾病…见 PURPOSE_LOGIC），可选
    use_yang_dun: Optional[bool] = None   # None = auto-detect
    birth_year: Optional[int] = Field(None, ge=1900, le=2100)  # 求测人生年（定年命宫，可选）

    @field_validator("purpose")
    @classmethod
    def validate_purpose(cls, value):
        if value is None:
            return None
        return _normalize_purpose(value, allow_empty=True)

    @model_validator(mode="after")
    def validate_calendar_date(self):
        try:
            datetime(self.year, self.month, self.day, self.hour, self.minute)
        except ValueError as exc:
            raise ValueError("请输入真实存在的公历日期时间") from exc
        return self


class QimenZejiRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    purpose: str = Field("谋事", min_length=1, max_length=20)
    year: int = Field(..., ge=1900, le=2100)
    month: int = Field(..., ge=1, le=12)
    birth_year: Optional[int] = Field(None, ge=1900, le=2100)
    top_n: int = Field(8, ge=1, le=50)

    @field_validator("purpose")
    @classmethod
    def validate_purpose(cls, value: str) -> str:
        return _normalize_purpose(value, allow_empty=False)


class PalaceCell(BaseModel):
    position:    int          # 1–9 (洛书方位)
    palace_name: str          # 坎宫 etc.
    star:        str          # 天蓬 etc.
    door:        str          # 休门 etc.
    deity:       str          # 值符 etc.
    stem:        str          # 天干
    is_auspicious: bool = False
    notes:       str = ""


class QimenResponse(BaseModel):
    ju_type:     str           # 阳遁/阴遁
    ju_number:   int           # 1–9
    yuan:        str           # 上元/中元/下元
    palaces:     List[PalaceCell] = Field(default_factory=list)
    auspicious_directions: List[str] = Field(default_factory=list)
    inauspicious_directions: List[str] = Field(default_factory=list)
    summary:     str = ""
    advice:      str = ""

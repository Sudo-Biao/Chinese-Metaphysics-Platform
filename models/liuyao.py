"""
models/liuyao.py
================
Pydantic schemas for the LiuYao (六爻) API.
"""
from __future__ import annotations
from datetime import datetime, timezone, timedelta
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from typing import Annotated, Literal, Optional, List, Dict, Any
from core.constants import YaoType, LineType


class TrigramModel(BaseModel):
    name:      str
    symbol:    str
    wuxing:    str
    direction: str
    nature:    str
    number:    int
    lines:     List[str]   # ["阳","阳","阳"] etc.


class HexagramModel(BaseModel):
    number:       int
    name:         str
    upper:        TrigramModel
    lower:        TrigramModel
    judgment:     str
    image:        str = ""
    lines:        List[str] = Field(default_factory=list)   # line texts [1..6]


class DivinationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    method:    Literal["coin", "yarrow", "time", "number", "manual"] = Field("coin", description="coin | yarrow | time | number | manual")
    question:  str   = Field("", max_length=500, description="占卜问题")
    topic:     Optional[str] = Field(None, max_length=50, description="显式指定占卜主题（求财/求官仕途/婚姻感情/考试功名/求医疾病/出行远行/官司诉讼/求子嗣等），优先于 question 关键词匹配")
    gender:    Literal["male", "female"] = Field("male", description="占者性别: male(男) | female(女)")
    # 代占(proxy divination): 为他人代占时设置
    is_proxy:  bool  = Field(False, description="是否为他人代占")
    # For manual method: provide 6 yao values (6/7/8/9 from bottom to top)
    yao_values: Optional[List[Literal[6, 7, 8, 9]]] = Field(
        None, min_length=6, max_length=6,
        description="手动输入六爻值 [6/7/8/9] ×6",
    )
    # For time method
    query_time: Optional[str] = Field(None, description="ISO datetime string")
    numbers: Optional[List[Annotated[int, Field(strict=True, ge=1, le=999)]]] = Field(
        None, min_length=3, max_length=3, description="项目三数输入约定，非已校定的梅花原法")

    @field_validator("query_time")
    @classmethod
    def validate_query_time(cls, value: Optional[str]) -> Optional[str]:
        if value:
            try:
                parsed = datetime.fromisoformat(value)
                if parsed.tzinfo is not None:
                    parsed = parsed.astimezone(timezone(timedelta(hours=8))).replace(tzinfo=None)
                if not 1900 <= parsed.year <= 2100:
                    raise ValueError('起卦时刻须在1900至2100年之间')
                return parsed.isoformat()
            except ValueError as exc:
                raise ValueError("query_time 必须是有效的 ISO 日期时间") from exc
        return value

    @model_validator(mode="after")
    def validate_manual_values(self):
        if self.method == "manual" and self.yao_values is None:
            raise ValueError("manual 方法必须提供六个爻值")
        if self.method == 'number' and self.numbers is None:
            raise ValueError('number 方法必须提供三个数字')
        if self.method != 'number' and self.numbers is not None:
            raise ValueError('只有 number 方法接收 numbers，不能静默忽略数字输入')
        if self.method not in ('manual', 'coin') and self.yao_values is not None:
            raise ValueError('所选起卦方法不接收预填爻值')
        return self


class YaoDetail(BaseModel):
    position:    int     # 1=初爻 … 6=上爻
    yao_type:    YaoType
    line:        LineType
    is_changing: bool
    description: str = ""


class DivinationResponse(BaseModel):
    method:         str
    question:       str
    original:       HexagramModel
    changed:        Optional[HexagramModel] = None
    changing_lines: List[int] = Field(default_factory=list)
    yaos:           List[YaoDetail] = Field(default_factory=list)
    interpretation: str = ""
    advice:         str = ""

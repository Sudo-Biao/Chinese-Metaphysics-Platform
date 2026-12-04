"""Public multilingual boundary API."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field, model_validator

from core.localization import GLOSSARY_VERSION, SUPPORTED_LOCALES, detect_locale, get_localization_service, normalize_locale
from core.localization.service import TranslationIntegrityError, TranslationUnavailable
from models.common import ApiResponse, ContractRouter

router = ContractRouter(prefix="/i18n", tags=["多语言"])


class NormalizeTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=12000)
    source_locale: str = "zh-CN"
    domain: str = "general"


class NormalizePayloadRequest(BaseModel):
    payload: Dict[str, Any]
    source_locale: str = "zh-CN"
    domain: str = "general"


class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=100000)
    target_locale: str
    content_kind: str = "analysis"


class ResultSegmentsRequest(BaseModel):
    texts: list[str] = Field(min_length=1, max_length=30)
    target_locale: str

    @model_validator(mode="after")
    def bound_text(self):
        if self.target_locale not in {x["code"] for x in SUPPORTED_LOCALES}:
            raise ValueError("不支持的译文语言")
        if any(not t.strip() or len(t)>3600 for t in self.texts) or sum(map(len,self.texts))>4200:
            raise ValueError("单批译文过长或包含空段")
        return self


def _llm_cfg(request: Request) -> Dict[str, Any]:
    # Imported lazily to keep the domain service independent from the API layer.
    from api.agent import _get_llm_config
    return _get_llm_config(request)


@router.post("/result-segments")
async def result_segments(req: ResultSegmentsRequest, request: Request):
    try:
        cfg=_llm_cfg(request)
        if not cfg.get("translation_enabled", True):
            raise TranslationUnavailable("动态翻译已关闭")
        rows=await get_localization_service().translate_segments(req.texts, req.target_locale, cfg)
        return ApiResponse(success=True,data={"target_locale":req.target_locale,"texts":rows,
                          "original_retained":True,"semantic_review":"not_performed"})
    except TranslationIntegrityError as exc:
        raise HTTPException(422, {"code":"segment_integrity","message":"译文条目未通过核对，保留原文"}) from exc
    except TranslationUnavailable as exc:
        raise HTTPException(422, "翻译暂不可用，已保留中文") from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, "翻译暂不可用，已保留中文") from exc


@router.get("/locales")
async def locales():
    return ApiResponse(success=True, data={
        "canonical_locale": "zh-CN",
        "glossary_version": GLOSSARY_VERSION,
        "locales": SUPPORTED_LOCALES,
    })


@router.get("/detect")
async def detect(
    request: Request,
    browser_locale: Optional[str] = Query(default=None, max_length=80),
    timezone: Optional[str] = Query(default=None, max_length=100),
):
    """Detect presentation locale without sending the visitor IP to a third party."""
    data = detect_locale(request.headers, browser_locale=browser_locale, timezone=timezone)
    return ApiResponse(success=True, data=data)


@router.post("/normalize")
async def normalize_text(req: NormalizeTextRequest, request: Request):
    try:
        data = await get_localization_service().normalize_text(
            req.text, normalize_locale(req.source_locale), _llm_cfg(request), req.domain
        )
        return ApiResponse(success=True, data=data)
    except TranslationUnavailable as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="输入翻译暂不可用，原始问题未修改") from exc


@router.post("/normalize-payload")
async def normalize_payload(req: NormalizePayloadRequest, request: Request):
    try:
        data = await get_localization_service().normalize_payload(
            req.payload, normalize_locale(req.source_locale), _llm_cfg(request), req.domain
        )
        return ApiResponse(success=True, data=data)
    except TranslationUnavailable as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="请求语义标准化暂不可用，原始输入未修改") from exc


@router.post("/translate")
async def translate(req: TranslateRequest, request: Request):
    try:
        data = await get_localization_service().translate_text(
            req.text, normalize_locale(req.target_locale), _llm_cfg(request), req.content_kind
        )
        return ApiResponse(success=True, data=data)
    except TranslationUnavailable as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="输出翻译暂不可用，请查看中文原文") from exc

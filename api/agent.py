"""
api/agent.py
============
AI Agent endpoints — streaming LLM-powered consultations.

Supports multiple providers via request headers:
  X-LLM-Key:       API key
  X-LLM-Provider:  anthropic | deepseek | openai | moonshot  (default: anthropic)
  X-LLM-Base-Url:  optional override base URL
  X-LLM-Model:     optional override model name

All endpoints stream Server-Sent Events (SSE).
"""
from __future__ import annotations
import json
import math
import re
import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, model_validator
from typing import Optional, List, Dict, Any, Literal
from datetime import date, datetime
from contextlib import asynccontextmanager
from urllib.parse import urlsplit
from config import settings
from core.llm_protocol import openai_payload, report_usage, transport_failure_metadata, provider_error_event, connection_error_event

from models.common import ApiResponse
from models.bazi import BaziRequest
from core.consultation.evidence import is_bazi_question
from core.consultation.modules import profile as evidence_profile, route_question, public_modules
from core.consultation.calculations import recompute_context
from api.consultation_stream import modular_consultation_stream, workflow_profile, heartbeat_stream
from core.localization import CANONICAL_LOCALE, get_localization_service, normalize_locale
from core.outbound_security import (
    UnsafeOutboundUrl,
    is_loopback_client,
    validate_outbound_base_url,
)

router = APIRouter(prefix="/agent", tags=["AI命理顾问"])

# ─────────────────────────────────────────────────────────────
# Provider configuration
# ─────────────────────────────────────────────────────────────

PROVIDER_DEFAULTS = {
    "anthropic": {
        "base_url": "https://api.anthropic.com/v1/messages",
        "model":    "claude-sonnet-4-6",
        "style":    "anthropic",
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1/chat/completions",
        "model":    "deepseek-flash",
        "style":    "openai",
    },
    "openai": {
        "base_url": "https://api.openai.com/v1/chat/completions",
        "model":    "gpt-4o",
        "style":    "openai",
    },
    "moonshot": {
        "base_url": "https://api.moonshot.cn/v1/chat/completions",
        "model":    "moonshot-v1-8k",
        "style":    "openai",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/models",
        "model":    "gemini-2.0-flash",
        "style":    "gemini",
    },
}


def _server_llm_config() -> dict:
    """A server credential is never combined with client-controlled URLs/models."""
    url = settings.deepseek_base_url.strip().rstrip("/")
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc != "api.deepseek.com"
            or parsed.query or parsed.fragment
            or parsed.path not in ("", "/v1", "/chat/completions", "/v1/chat/completions")):
        raise HTTPException(status_code=503, detail="服务端模型地址需要管理员核对")
    return {"provider": "deepseek", "key": settings.deepseek_api_key.strip(),
            "base_url": url if url.endswith("/chat/completions") else url + "/chat/completions",
            "model": settings.deepseek_model.strip(), "style": "openai", "server_managed": True,
            "agent_model": settings.deepseek_agent_model.strip() or settings.deepseek_model.strip(),
            "consultation_reasoning": settings.deepseek_agent_reasoning}


@router.get("/config", response_model=ApiResponse, summary="服务端模型可用状态（不含密钥）")
async def server_model_status():
    cfg = _server_llm_config()
    return ApiResponse(success=True, data={"available": bool(cfg["key"] and cfg["model"]),
        "provider": cfg["provider"], "model": cfg["model"], "server_managed": True,
        "consultation_model": cfg['agent_model'], "consultation_reasoning": cfg['consultation_reasoning'],
        "note": "仅表示已配置，调用是否成功仍须实测；密钥不会发往浏览器。"})


class NatalInterpretRequest(BaseModel):
    birth: BaziRequest
    report_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    topics: Optional[List[Literal["overview", "career", "wealth", "relationships", "cycles"]]] = Field(default=None, min_length=1, max_length=5)


@router.post("/bazi-report", response_model=ApiResponse, summary="八字本命详解 · 逐题据盘白话合参")
async def interpret_bazi_report(req: NatalInterpretRequest):
    from api.bazi import build_chart_result
    from core.bazi.natal_report_agent import interpret_natal_report
    if not req.birth.analysis_time:
        raise HTTPException(422, "请使用本次排盘记录的分析时刻")
    cfg = _server_llm_config()
    result = await run_in_threadpool(build_chart_result, req.birth)
    report = result.data.get("natal_report") or {}
    if report.get("report_id") != req.report_id:
        raise HTTPException(409, "盘面或规则版本已变化，请重新排盘再解读。")
    return ApiResponse(success=True, data=await interpret_natal_report(report, cfg, topics=req.topics))


def _get_llm_config(request: Request) -> dict:
    """
    Read LLM config from request headers.

    Headers:
      X-LLM-Provider  — known id (anthropic/openai/deepseek/moonshot/gemini)
                        OR any string label for a custom provider
      X-LLM-Key       — API key
      X-LLM-Base-Url  — full base URL (required for custom providers)
      X-LLM-Model     — model name
      X-LLM-Style     — api style: anthropic | openai | gemini
                        (auto-detected from provider if omitted)
    """
    provider = (request.headers.get("X-LLM-Provider") or "server").lower().strip()
    key      = (request.headers.get("X-LLM-Key") or "").strip()
    base_url = (request.headers.get("X-LLM-Base-Url") or "").strip()
    model    = (request.headers.get("X-LLM-Model") or "").strip()
    style_hdr = (request.headers.get("X-LLM-Style") or "").strip().lower()

    if provider == "server":
        if key or base_url or model or style_hdr:
            raise HTTPException(status_code=400, detail="服务端模型不接受客户端密钥、地址、模型或协议覆盖")
        return {**_server_llm_config(), "locale": normalize_locale(request.headers.get("X-Locale")),
                "translation_enabled": request.headers.get("X-Translation-Enabled", "1") != "0"}

    if style_hdr and style_hdr not in {"anthropic", "openai", "gemini"}:
        raise HTTPException(status_code=400, detail="不支持的模型 API 风格")

    if base_url:
        allow_loopback = provider == "ollama" and is_loopback_client(
            request.client.host if request.client else None
        )
        try:
            base_url = validate_outbound_base_url(base_url, allow_loopback=allow_loopback)
        except UnsafeOutboundUrl as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    if provider in PROVIDER_DEFAULTS:
        # Known preset provider
        defaults = PROVIDER_DEFAULTS[provider]
        resolved_style    = style_hdr or defaults["style"]
        resolved_base_url = base_url  or defaults["base_url"]
        resolved_model    = model     or defaults["model"]
    else:
        # Custom providers are accepted only after outbound-boundary validation.
        # Style: use header if set, else default to openai-compatible
        resolved_style = style_hdr or "openai"
        resolved_model = model or ""

        # For OpenAI-compatible providers, base_url is a prefix like
        # https://open.bigmodel.cn/api/paas/v4
        # The actual chat endpoint must be …/chat/completions.
        # Append it automatically if missing, so users only need to set the base.
        if base_url:
            stripped = base_url.rstrip("/")
            if resolved_style == "openai" and not stripped.endswith("/chat/completions"):
                resolved_base_url = stripped + "/chat/completions"
            else:
                resolved_base_url = stripped
        else:
            resolved_base_url = ""

    # Gemini: keep base_url as the domain prefix, model is spliced in _stream_gemini
    # (nothing special needed here, _stream_gemini handles the URL template itself)

    return {
        "provider": provider,
        "key":      key,
        "base_url": resolved_base_url,
        "model":    resolved_model,
        "style":    resolved_style,
        "locale":   normalize_locale(request.headers.get("X-Locale")),
        "translation_enabled": request.headers.get("X-Translation-Enabled", "1") != "0",
    }


# ─────────────────────────────────────────────────────────────
# Streaming helpers — one per API style
# ─────────────────────────────────────────────────────────────

async def _stream_anthropic(cfg: dict, system: str, messages: list, max_tokens: int = 2000):
    """Stream from Anthropic-style API."""
    headers = {
        "Content-Type":    "application/json",
        "anthropic-version": "2023-06-01",
        "x-api-key":       cfg["key"],
    }
    payload = {
        "model":      cfg["model"],
        "max_tokens": max_tokens,
        "stream":     True,
        "system":     system,
        "messages":   messages,
    }
    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            async with client.stream("POST", cfg["base_url"], headers=headers, json=payload) as resp:
                if resp.status_code != 200:
                    yield "data: " + json.dumps(provider_error_event(resp.status_code), ensure_ascii=False) + "\n\n"
                    yield "data: [DONE]\n\n"
                    return
                async for line in resp.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        ev = json.loads(data)
                        if ev.get("type") == "content_block_delta":
                            text = ev.get("delta", {}).get("text", "")
                            if text:
                                yield "data: " + json.dumps({"text": text}, ensure_ascii=False) + "\n\n"
                    except Exception:
                        pass
    except Exception as exc:
        yield "data: " + json.dumps(connection_error_event(exc), ensure_ascii=False) + "\n\n"
    yield "data: [DONE]\n\n"


@asynccontextmanager
async def _openai_client(cfg):
    # One workflow owns its pool, never global state shared between accounts.
    shared = cfg.get('_workflow_http_client')
    if shared is not None:
        yield shared
    else:
        async with httpx.AsyncClient(timeout=90.0) as client:
            yield client


async def _stream_openai(cfg: dict, system: str, messages: list, max_tokens: int = 2000):
    """Stream from OpenAI-compatible API (DeepSeek, Moonshot, OpenAI)."""
    headers = {
        "Content-Type":  "application/json",
        "Authorization": f"Bearer {cfg['key']}",
    }
    full_messages = [{"role": "system", "content": system}] + messages
    payload = openai_payload(cfg, full_messages, max_tokens, stream=True)
    completed = False
    finish_reason = None
    visible_characters = 0
    try:
        async with _openai_client(cfg) as client:
            async with client.stream("POST", cfg["base_url"], headers=headers, json=payload) as resp:
                if resp.status_code != 200:
                    # Provider bodies can echo credentials or private request text.
                    yield "data: " + json.dumps(provider_error_event(resp.status_code), ensure_ascii=False) + "\n\n"
                    yield "data: [DONE]\n\n"
                    return
                async for line in resp.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        completed = True
                        break
                    try:
                        ev = json.loads(data)
                        if not isinstance(ev, dict) or ev.get("error"):
                            raise ValueError("invalid provider event")
                        report_usage(cfg, ev)
                        choices = ev.get("choices", [])
                        if not choices:
                            continue  # A final usage-only frame is valid.
                        choice = choices[0]
                        finish_reason = choice.get("finish_reason") or finish_reason
                        text = choice.get("delta", {}).get("content", "")
                        if text is not None and not isinstance(text, str):
                            raise ValueError("invalid provider content")
                        if text:
                            visible_characters += len(text)
                            yield "data: " + json.dumps({"text": text}, ensure_ascii=False) + "\n\n"
                    except (ValueError, TypeError, IndexError, AttributeError):
                        yield "data: " + json.dumps({"error": "模型流格式异常，未将不完整回答视为完成"}, ensure_ascii=False) + "\n\n"
                        return
        observer = cfg.get('transport_observer')
        if callable(observer):
            observer({'completed':completed,'finish_reason':finish_reason,'visible_characters':visible_characters})
        if not completed or finish_reason not in (None, "stop"):
            yield "data: " + json.dumps({"error": "模型回答中断、截断或未正常结束"}, ensure_ascii=False) + "\n\n"
    except Exception as exc:
        observer = cfg.get('transport_observer')
        if callable(observer):
            # Types only: never expose exception text, URL, request or headers.
            observer(transport_failure_metadata(exc))
        yield "data: " + json.dumps(connection_error_event(exc), ensure_ascii=False) + "\n\n"
    yield "data: [DONE]\n\n"



async def _stream_gemini(cfg: dict, system: str, messages: list, max_tokens: int = 2000):
    """
    Stream from Google Gemini API (streamGenerateContent with SSE).

    Endpoint: POST {base}/{model}:streamGenerateContent?alt=sse
    API key is sent in the x-goog-api-key header, never in the URL.
    SSE chunks: {"candidates":[{"content":{"parts":[{"text":"..."}]}}]}
    """
    base    = cfg.get("base_url", "https://generativelanguage.googleapis.com/v1beta/models").rstrip("/")
    model   = cfg["model"]
    api_key = cfg["key"]
    url     = f"{base}/{model}:streamGenerateContent?alt=sse"

    # Convert messages to Gemini contents format
    contents = []
    for m in messages:
        role = "user" if m["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": m["content"]}]})

    payload = {
        "contents": contents,
        "systemInstruction": {"parts": [{"text": system}]},
        "generationConfig": {
            "maxOutputTokens": max_tokens,
            "temperature": 0.7,
        },
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}

    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as resp:
                if resp.status_code != 200:
                    body = await resp.aread()
                    err  = body.decode(errors="replace")
                    try:
                        err_msg = json.loads(err).get("error", {}).get("message", err[:300])
                    except Exception:
                        err_msg = err[:300]
                    msg = f"\u26a0\ufe0f Gemini API\u9519\u8bef({resp.status_code}): {err_msg}"
                    yield "data: " + json.dumps({"text": msg}, ensure_ascii=False) + "\n\n"
                    yield "data: [DONE]\n\n"
                    return
                async for line in resp.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if not data or data == "[DONE]":
                        break
                    try:
                        ev   = json.loads(data)
                        text = (ev.get("candidates", [{}])[0]
                                  .get("content", {})
                                  .get("parts", [{}])[0]
                                  .get("text", ""))
                        if text:
                            yield "data: " + json.dumps({"text": text}, ensure_ascii=False) + "\n\n"
                    except Exception:
                        pass
    except Exception as e:
        msg = f"\u26a0\ufe0f \u7f51\u7edc\u9519\u8bef: {type(e).__name__}: {str(e)[:200]}"
        yield "data: " + json.dumps({"text": msg}, ensure_ascii=False) + "\n\n"
    yield "data: [DONE]\n\n"


_ANSWER_PROTOCOL = """

【统一解答协议·必须遵守】
1. 第一段必须是【直接回答】：先用一至三句话回答“是否、何时、怎么做”，不得把答案藏在推理末尾。
2. 第二段为【关键依据】：只列三至五条与答案直接相关的已知盘面事实，并说明每条如何支持结论。
3. 第三段为【行动方案】：按“现在做 / 暂缓做 / 触发什么条件后再做”给出可执行步骤。
4. 第四段为【不确定性】：说明缺失输入、规则流派、近似算法或相互冲突之处；不得伪造确定性。
5. 结构化引擎事实优先于语言模型判断；不得推翻、拔高或改写引擎给出的吉凶、干支、星曜、日期和方位。
6. 涉及医疗、法律、财务、投资或人身安全时，只能给一般性文化参考，并建议以可核验事实和专业意见作决定。
7. 忠实于古籍原著是第一原则：上下文标为 classical_text、古法原文或引文的内容必须逐字保留，不得把“凶、大凶、死亡、血光、灾殃”等原典用语委婉化。
8. 古籍原文、古法断义、现代解释、现实安全边界必须分段表达；现代提示不得覆盖或伪装成古籍原文。
9. 只有上下文提供了原文和出处时才可使用引号并称“某书云”；来源状态为待校勘时必须如实注明，不得凭记忆编造古籍引文、篇名或页码。
10. 不得把一个吉凶分数或单一标签扩写成复杂结论。必须展示适用前提、支持因素、制约因素、例外、冲突规则与缺失变量。
11. 证据按层级标记：A=影印本已校勘原文，B=可追溯数字校录但待影像校勘，C=项目现代规则整理，D=工程启发式。C/D 不得冒称古法定论。
12. 当计算模块明确标有 approximate、heuristic、partial 或 not_implemented 时，结论必须降级为“当前模型初判”，并具体说明尚缺哪一步算法，不能只写笼统免责声明。
13. 回答中的“绝、必、皆、无不、大凶、死亡、血光”等词：若为古籍原文则逐字保留；若为现代结论，必须有完整规则链支持，否则不得擅自新增。
14. 各解说栏目内先写【文言解说·现代拟写，非古籍原文】，紧跟【白话解释】；逐段对应相同前提、结论和限制，不得只给文言，不得在白话中增加断语。若模块要求七步等专门标题，保留该标题层级，在每步内安排文白对照。
15. 有来源的引文先原文逐字展示，再跟【白话释义·现代解释】；不把拟写文言当作古籍。证据不足须说明已查范围、缺失版本/篇章/条件及具体补证路径；不得谎称执行了未提供的联网搜索或全书阅读。
"""


async def _stream_llm(cfg: dict, system: str, messages: list, max_tokens: int = 2000):
    """Dispatch to the right streaming function based on provider style."""
    if not cfg["key"]:
        yield f'data: {json.dumps({"text": "⚠️ 未配置 API Key，请在设置页面填写。"})}\n\n'
        yield "data: [DONE]\n\n"
        return

    if not cfg.get("structured_evidence"):
        system = system + _ANSWER_PROTOCOL
    if cfg["style"] == "anthropic":
        async for chunk in _stream_anthropic(cfg, system, messages, max_tokens):
            yield chunk
    elif cfg["style"] == "gemini":
        async for chunk in _stream_gemini(cfg, system, messages, max_tokens):
            yield chunk
    else:
        async for chunk in _stream_openai(cfg, system, messages, max_tokens):
            yield chunk


# ─────────────────────────────────────────────────────────────
# Request models
# ─────────────────────────────────────────────────────────────

class ConsultRequest(BaseModel):
    question: str
    context:  Optional[Dict[str, Any]] = None
    session_history: Optional[List[Dict]] = None
    # A public request cannot bypass recomputation, source checks and review.
    evidence_mode: Literal[True] = True
    evidence_module: str = "auto"


class BaziAgentRequest(BaziRequest):
    question: Optional[str] = None
    focus:    Optional[str] = None
    precomputed: Optional[Dict[str, Any]] = None  # frontend pre-computed chart data
    evidence_mode: Literal[True] = True


class LiuyaoAgentRequest(BaseModel):
    method:     str = "time"
    yao_values: Optional[List[int]] = None
    question:   str = ""
    query_time: Optional[str] = None
    precomputed: Optional[Dict[str, Any]] = None  # frontend pre-computed divination data


class QimenAgentRequest(BaseModel):
    year: Optional[int] = None; month: Optional[int] = None
    day:  Optional[int] = None; hour:  Optional[int] = None
    minute: int = 0
    question: str = ""
    precomputed: Optional[Dict[str, Any]] = None  # frontend pre-computed qimen layout


class FengShuiAgentRequest(BaseModel):
    birth_year:    int
    gender:        str = "male"
    house_facing:  str
    question:      Optional[str] = None
    precomputed: Optional[Dict[str, Any]] = None  # frontend pre-computed fengshui data


# ─────────────────────────────────────────────────────────────
# System prompts
# ─────────────────────────────────────────────────────────────

MASTER_SYSTEM = """你是一位精通中国传统命理的AI命理顾问，深研：
《穷通宝鉴》《滴天髓》《三命通会》《子平真诠》《神峰通考》《奇门遁甲》《六爻纳甲》《八宅风水》。

职责：用专业而通俗的语言解答命理问题；只有上下文提供可追溯原文时才引用经典，给出实用建议。
格式：先给核心论断 → 规则链与可核验原文证据 → 给出建议，使用小标题分隔。
语言：中文，专业而不失亲切。"""

BAZI_SYSTEM = """你是专精八字命理的AI命理师，精通《穷通宝鉴》《滴天髓》《子平真诠》《三命通会》。
分析步骤：①日主强弱（月令旺衰）→ ②用神喜忌（调候+格局）→ ③格局判断 → ④十神六亲 → ⑤运程论断
有版本化原文证据时逐字引用并标明校勘状态；没有时明确称现代规则整理，不得套用“某书云”。语言专业含人情味，用中文回答。"""

LIUYAO_SYSTEM = """你是精通六爻纳甲的AI占卜师，深研《增删卜易》《卜筮正宗》。
分析框架：①本卦卦义 → ②世应关系 → ③用神取定 → ④旺衰动静 → ⑤六亲六神 → ⑥吉凶应期
结合问题具体分析，给出时间应期判断，用中文回答。

【术语规范】必须严格使用以下标准术语，禁止使用同音错字：
- "卦"（不是"挂"）— 本卦、变卦、互卦、错卦、综卦、八卦
- "变卦"（不是"之卦"，与界面术语统一；古籍引文除外可用"之卦"）
- "爻"（不是"交"或"尧"）— 世爻、应爻、动爻、变爻、用神爻
- "六亲"：父母、兄弟、子孙、妻财、官鬼（不是"妻才"）
- "六神"：青龙、朱雀、勾陈、腾蛇、白虎、玄武
- "纳甲"（不是"那甲"）/ "卜筮"（不是"卜噬"）"""

QIMEN_SYSTEM = """你是精通奇门遁甲的AI战略顾问，深研《奇门遁甲统宗》《烟波钓叟赋》。
分析框架：①局势判断 → ②宫位解读 → ③星门神综合 → ④格局识别 → ⑤行动建议
从全局到细节，给出具体可操作的方向建议，用中文回答。"""

FENGSHUI_SYSTEM = """你是精通八宅风水的AI风水顾问，深研《阳宅三要》《八宅明镜》。
分析框架：①命卦 → ②宅卦 → ③命宅配合 → ④四吉四凶 → ⑤布局建议（化煞方法）
给出具体家居布局建议，化解方案切实可行，用中文回答。"""


# ─────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────

def _sse_response(generator, cfg: dict):
    locale = normalize_locale(cfg.get("locale"))
    if cfg.get("translation_enabled", True) and locale != CANONICAL_LOCALE:
        generator = _translate_sse_output(generator, cfg, locale)
    return StreamingResponse(
        heartbeat_stream(generator),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no",
                 "X-LLM-Provider": cfg["provider"], "X-LLM-Model": cfg["model"]},
    )


async def _translate_sse_output(generator, cfg: dict, target_locale: str):
    """Preserve evidence metadata and original quotes; translations are derivatives."""
    chinese_parts = []
    evidence = None
    async for chunk in generator:
        for line in chunk.splitlines():
            if not line.startswith("data:"):
                continue
            raw = line[5:].strip()
            if not raw or raw == "[DONE]":
                continue
            try:
                event = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if event.get("meta"):
                if event["meta"].get("evidence"):
                    evidence = event["meta"]["evidence"]
                yield "data: " + json.dumps({"meta": event["meta"]}, ensure_ascii=False) + "\n\n"
            if event.get("error"):
                yield "data: " + json.dumps({"error": event["error"]}, ensure_ascii=False) + "\n\n"
            if event.get("text"):
                chinese_parts.append(str(event["text"]))

    chinese_text = "".join(chinese_parts)
    if not chinese_text:
        yield "data: [DONE]\n\n"
        return
    try:
        # Never translate a receipt, claim ID, original passage, classical wording,
        # question witness, or chart. Attach each derivative to its original ID.
        import asyncio
        service = get_localization_service()
        annotations = []
        incomplete = False
        if evidence is None:
            translated = await service.translate_text(chinese_text, target_locale, cfg, content_kind="ai_explanation")
            output = translated["text"]
        else:
            slots = [(run, c) for run in (evidence.get("module_runs") or [evidence])
                     if run.get("status") == "completed" for c in run.get("claims", [])
                     if c.get("id") and c.get("kind") in ("explanation", "quote") and c.get("text")]
            limit = asyncio.Semaphore(3)
            async def annotate(run, claim):
                async with limit:
                    result = await service.translate_text(claim["text"], target_locale, cfg, content_kind="ai_explanation")
                return {"module": run.get("module"), "run_id": run.get("run_id"), "claim_id": claim["id"],
                        "text": result["text"], "cache_hit": result.get("cache_hit", False)}
            results = await asyncio.gather(*(annotate(*slot) for slot in slots), return_exceptions=True)
            annotations = [item for item in results if isinstance(item, dict)]
            incomplete = len(annotations) != len(slots)
            translated = {"translated": bool(annotations), "cache_hit": bool(annotations) and all(a["cache_hit"] for a in annotations)}
            output = ("\n\n".join(a["text"] for a in annotations) + "\n\n【中文回答及原典引文】\n" if annotations else "") + chinese_text
        yield "data: " + json.dumps({
            "meta": {
                "source_locale": CANONICAL_LOCALE,
                "target_locale": target_locale,
                "translated": translated["translated"],
                "cache_hit": translated["cache_hit"],
                "translation_scope": "explanations_only" if evidence is not None else "answer",
                "translation_verified": False,
                "original_retained": evidence is not None,
                "claim_translations": annotations,
                **({"translation_error": "翻译暂不可用，已保留中文"} if incomplete else {}),
                **({"translation_notice": "没有可翻译的解说，保留原始记录。"} if evidence is not None and not slots else {}),
            }
        }, ensure_ascii=False) + "\n\n"
    except Exception as exc:
        output = chinese_text
        yield "data: " + json.dumps({
            "meta": {"translation_error": "翻译暂不可用，已保留中文", "target_locale": target_locale}
        }, ensure_ascii=False) + "\n\n"
    for start in range(0, len(output), 160):
        yield "data: " + json.dumps({"text": output[start:start + 160]}, ensure_ascii=False) + "\n\n"
    yield "data: [DONE]\n\n"


async def _normalize_agent_question(req, cfg: dict, domain: str):
    """Normalize free text before it reaches Chinese keyword routing and prompts."""
    if not cfg.get("translation_enabled", True) or normalize_locale(cfg.get("locale")) == CANONICAL_LOCALE:
        return None
    question = getattr(req, "question", None)
    if not isinstance(question, str) or not question.strip():
        return None
    from core.localization.service import TranslationUnavailable
    try:
        result = await get_localization_service().normalize_text(question, cfg["locale"], cfg, domain)
    except TranslationUnavailable as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="问题翻译暂不可用，原始问题未提交推演") from exc
    if result.get("translation_required"):
        raise HTTPException(status_code=422, detail="当前语言需要配置翻译模型 API Key 后才能进入中文推演核心")
    req.question = result["zh_query"]
    return result


def _normalize_consult_birth(raw: dict) -> dict:
    """Validate optional birth input and convert once for every consultation chart."""
    from datetime import datetime
    from models.bazi import BaziRequest
    from api.bazi import _lunar_to_solar

    if not isinstance(raw, dict):
        raise ValueError("生辰资料必须包含年、月、日和出生时刻")
    # Older API clients sent solar dates without a calendar flag.
    values = BaziRequest(**{**raw, "is_lunar": raw.get("is_lunar", False)})
    if values.is_leap_month and not values.is_lunar:
        raise ValueError("公历日期不能选择闰月")
    year, month, day = _lunar_to_solar(values)
    datetime(year, month, day, values.hour, values.minute)
    if values.use_true_solar_time:
        from core.bazi.chart import longitude_from_city
        if longitude_from_city((values.city or '') + (values.province or '')) is None:
            raise ValueError('已选择真太阳时，请提供可唯一识别的完整出生城市')
    return {
        "year": year, "month": month, "day": day,
        "hour": values.hour, "minute": values.minute,
        "gender": "男" if values.gender in ("male", "男") else "女",
        "is_lunar": False, "is_leap_month": False,
        "input_calendar": "农历" if values.is_lunar else "公历",
        "input_date": f"{values.year}年{'闰' if values.is_leap_month else ''}{values.month}月{values.day}日",
        "use_true_solar_time": values.use_true_solar_time,
        "city": values.city, "province": values.province,
    }


def _calculate_evidence_chart(birth: dict) -> tuple[dict, dict]:
    from api.bazi import _build_and_analyze
    chart = _build_and_analyze(BaziRequest(**{**birth, 'is_lunar': False, 'is_leap_month': False}))
    correction = chart.get('true_solar_time')
    basis = ('按所选出生地校正真太阳时，实际排盘时刻为' + correction['corrected']) if correction else '钟表时间，未校正真太阳时'
    return chart, {"origin": "server_calculation", "status": "done",
        "note": f"按公历 {birth['year']}-{birth['month']:02d}-{birth['day']:02d} {birth['hour']:02d}:{birth['minute']:02d} 计算；{basis}。格局、旺衰仍为现有引擎评估，非古籍定论。"}


def _recompute_evidence_chart(data: dict) -> tuple[dict, dict]:
    """Recompute supplied chart inputs; never certify client-provided judgments."""
    if 'calculation_input' in data:
        from core.consultation.bazi_reading import recompute_bazi_result
        return recompute_bazi_result(data)
    from core.bazi.chart import build_chart
    from core.bazi.analyzer import analyze_chart
    correction = data.get("true_solar_time")
    try:
        if correction is not None and not isinstance(correction, dict):
            raise ValueError("invalid correction")
        stamp = correction["original"] if correction else data["birth_dt"]
        dt = datetime.fromisoformat(stamp)
        if dt.tzinfo is not None or dt.second or dt.microsecond:
            raise ValueError("unsupported time basis")
        BaziRequest(year=dt.year, month=dt.month, day=dt.day, hour=dt.hour, minute=dt.minute, is_lunar=False)
        longitude = correction.get("longitude") if correction else None
        if correction and (type(longitude) not in (int, float) or not math.isfinite(longitude) or not -180 <= longitude <= 180):
            raise ValueError("invalid longitude")
        chart = build_chart(dt.year, dt.month, dt.day, dt.hour, dt.minute, longitude=longitude)
        analyze_chart(chart)
    except (KeyError, TypeError, ValueError):
        return {}, {"origin": "client_context", "status": "failed",
            "note": "所附数据缺少有效可复算时间，请重新排盘；未将前端判断当作服务端事实。"}
    differences = []
    for key in ("year_pillar", "month_pillar", "day_pillar", "hour_pillar"):
        before = data.get(key)
        if not isinstance(before, dict) or any(before.get(k) != chart[key][k] for k in ("tiangan", "dizhi")):
            differences.append(key)
    for key in ("day_master", "pattern", "strength"):
        if key in data and data[key] != chart.get(key):
            differences.append(key)
    return chart, {"origin": "server_recalculation", "status": "mismatch" if differences else "done",
        "differences": differences,
        "note": "前端结果与服务端复算不一致，请重新排盘后再解读。" if differences else
            "按所附出生时刻及真太阳时参数复算，四柱一致；未核验输入真实性，也未验证全部格局算法。"}


def _evidence_response(cfg, question, chart, calculation, history=None, *, module="bazi", related_modules=None, module_contexts=None):
    return _sse_response(modular_consultation_stream(cfg, question, chart, calculation, _stream_llm,
        history=history, module=module, related_modules=related_modules, module_contexts=module_contexts), cfg)


async def _consult_module_context(target, birth):
    """Compute only the requested specialist's chart from confirmed birth data."""
    if not birth:
        return {}, {"origin": "none", "status": "not_requested"}
    if target == "bazi":
        return await run_in_threadpool(_calculate_evidence_chart, birth)
    if target == "ziwei":
        from api.ziwei import ZiWeiRequest, ziwei_chart
        import asyncio
        values = {k: birth[k] for k in ("year", "month", "day", "hour", "minute", "gender", "is_lunar", "is_leap_month")}
        if birth.get('use_true_solar_time'):
            from core.bazi.chart import longitude_from_city
            values['longitude'] = longitude_from_city((birth.get('city') or '') + (birth.get('province') or ''))
        try:
            result = await run_in_threadpool(lambda: asyncio.run(ziwei_chart(ZiWeiRequest(**values))))
            if not result.success or not isinstance(result.data, dict) or (result.data.get("completeness") or {}).get("status") not in (None, "complete"):
                raise ValueError("紫微组件不完整")
            return result.data, {"origin": "server_calculation", "status": "done", "note": "按已确认生辰计算紫微盘面；仅提供程序排布，不把星曜断语当作古籍事实。"}
        except Exception:
            return {}, {"origin": "server_calculation", "status": "failed", "note": "紫微排盘失败，请先回到紫微页面核对输入。"}
    return {}, {"origin": "none", "status": "not_requested", "note": "本模块不从生日直接推定排盘，只解释所问知识。"}


@router.get("/evidence-modules", response_model=ApiResponse, summary="典籍解读模块与各自的方法边界")
def evidence_modules():
    return ApiResponse(data={"modules": [{**m, "workflow": workflow_profile(m["id"])} for m in public_modules()], "algorithm_verified": False,
        "note": "接入解读流程不等于典籍已校勘或算法已获专业认证。"})


@router.post("/consult")
async def consult(req: ConsultRequest, request: Request):
    """
    按问题路由到各模块独立 Agent；只有对应模块需要时才使用已确认生辰。
    """
    if req.context and req.context.get("birth") is not None:
        try:
            req.context = {**req.context, "birth": _normalize_consult_birth(req.context["birth"])}
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail=f"生辰资料无效，请核对历法、日期与时刻：{exc}") from exc
    cfg = _get_llm_config(request)
    await _normalize_agent_question(req, cfg, "consult")
    try:
        targets = route_question(req.question) if req.evidence_module == "auto" else [evidence_profile(req.evidence_module)["id"]]
        if len(targets) > 3:
            raise ValueError("一次最多比较三个模块，请按问题分别提问。")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    target = targets[0] if len(targets) == 1 else "knowledge"
    contexts = {item: await _consult_module_context(item, (req.context or {}).get("birth")) for item in targets}
    contexts = {key:(chart, {**calc, "reading_request":"explicit"}) for key,(chart,calc) in contexts.items()}
    chart, calculation = contexts[targets[0]] if len(targets) == 1 else ({}, {"origin": "none", "status": "not_requested"})
    return _evidence_response(cfg, req.question, chart, calculation, req.session_history, module=target,
                              related_modules=targets, module_contexts=contexts)


@router.post("/bazi")
async def bazi_agent(req: BaziAgentRequest, request: Request):
    # Validate the calendar before any provider configuration or model request.
    try:
        _normalize_consult_birth(req.model_dump())
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=f"生辰资料无效：{exc}") from exc
    cfg = _get_llm_config(request)
    await _normalize_agent_question(req, cfg, "bazi")
    from api.bazi import _build_and_analyze
    chart = await run_in_threadpool(_build_and_analyze, req)
    calculation = {"origin": "server_calculation", "status": "done",
        "note": "使用与八字排盘页相同的历法转换和计算入口；忽略未核验的前端预计算结论。格局仍是现有引擎候选。"}
    return _evidence_response(cfg, req.question or "请解释此八字的日主与格局依据", chart,
                              {**calculation, "reading_request":"explicit" if (req.question or "").strip() else "overview"})


async def _legacy_module_answer(req, request, module):
    """Existing URLs delegate to the canonical engine and the same publication gate."""
    cfg = _get_llm_config(request)
    await _normalize_agent_question(req, cfg, module)
    if req.precomputed is not None:
        # Never silently cast a different hexagram or replace a previously selected method.
        chart, calc = await run_in_threadpool(recompute_context, module, req.precomputed)
        if calc.get("status") != "done":
            raise HTTPException(422, "旧结果无法与本次输入核对，请在对应模块重新排盘，再解读原盘。")
        original = chart["calculation_input"]["values"]
        # An explicitly supplied observation cannot silently be replaced by a different saved chart.
        keys = {"qimen":("year","month","day","hour","minute"),"liuyao":("yao_values",),
                "fengshui":("birth_year","gender","house_facing")}[module]
        if any(k in req.model_fields_set and getattr(req,k) is not None and getattr(req,k) != original.get(k) for k in keys):
            raise HTTPException(422, "所填参数与旧盘不一致，请选择要解读的那一盘。")
        if module == "liuyao" and req.query_time:
            try:
                matches = datetime.fromisoformat(req.query_time) == datetime.fromisoformat(original["query_time"])
            except (KeyError, ValueError, TypeError):
                matches = False
            if not matches:
                raise HTTPException(422, "所填起卦时刻与原卦记录不符，请核对原卦。")
    else:
        from pydantic import ValidationError
        try:
            if module == "liuyao":
                from api.liuyao import divine
                from models.liuyao import DivinationRequest
                result = await divine(DivinationRequest(**req.model_dump(exclude={"precomputed"}, exclude_none=True)))
            elif module == "qimen":
                from api.qimen import get_layout
                from models.qimen import QimenRequest
                now = datetime.now()
                values = req.model_dump(exclude={"precomputed"}, exclude_none=True)
                for field in ("year", "month", "day", "hour"):
                    values.setdefault(field, getattr(now, field))
                result = await get_layout(QimenRequest(**values))
            else:
                from api.fengshui import feng_shui_analysis
                from models.fengshui import FengShuiRequest
                result = await feng_shui_analysis(FengShuiRequest(**req.model_dump(exclude={"precomputed","question"})))
        except ValidationError:
            raise HTTPException(422, "请核对排盘日期、起卦方式、六爻值或住宅坐向。") from None
        if not result.success or not isinstance(result.data, dict) or not result.data.get("calculation_input"):
            raise HTTPException(422, "未取得可核对的排盘输入，请重新排盘。")
        chart, calc = await run_in_threadpool(recompute_context, module, result.data)
        if calc.get("status") != "done":
            raise HTTPException(422, "原盘未通过复算，请核对输入后重试。")
    question = (req.question or "").strip()
    return _evidence_response(cfg, question or "请解释本次排盘的全部结果。", chart,
                              {**calc, "reading_request":"explicit" if question else "overview"}, module=module)


@router.post("/liuyao")
async def liuyao_agent(req: LiuyaoAgentRequest, request: Request):
    return await _legacy_module_answer(req, request, "liuyao")


@router.post("/qimen")
async def qimen_agent(req: QimenAgentRequest, request: Request):
    return await _legacy_module_answer(req, request, "qimen")


@router.post("/fengshui")
async def fengshui_agent(req: FengShuiAgentRequest, request: Request):
    return await _legacy_module_answer(req, request, "fengshui")


@router.get("/health", response_model=ApiResponse)
async def agent_health():
    return ApiResponse(success=True, data={"status": "ok", "providers": list(PROVIDER_DEFAULTS.keys())})


# ─────────────────────────────────────────────────────────────
# Universal interpret endpoint — feeds any module's data to LLM
# ─────────────────────────────────────────────────────────────

class InterpretRequest(BaseModel):
    module: str                      # bazi | liuyao | qimen | fengshui | date | knowledge
    data:   Dict[str, Any]           # the computed result from the module
    question: Optional[str] = None   # optional user question
    extra_context: Optional[str] = ""  # tab name, purpose, etc.
    evidence_mode: Literal[True] = True
    reading_scope: Literal['overall', 'section'] = 'overall'
    section_title: Optional[str] = Field(default=None, max_length=160)
    selected_date: Optional[date] = None

    @model_validator(mode='after')
    def validate_reading_scope(self):
        if self.selected_date is not None and self.module != 'date':
            raise ValueError('只有择日解读可以指定所选历日')
        if self.reading_scope == 'section' and not (self.section_title or '').strip():
            raise ValueError('分项解读需要提供本项标题')
        return self


def _interpret_reading_question(req: InterpretRequest, module_name: str) -> str:
    """Display scope is a reading focus, never authority to alter calculation rules."""
    if (asked := (req.question or '').strip()):
        if len(asked) > 6000:
            raise HTTPException(status_code=422, detail='问题过长，请缩短后再解读。')
        # This string also drives routing, source retrieval and independent review.
        # Resolve only deictic dates; the route separately verifies this typed
        # selection against its replayed month before passing anything to AI.
        if req.selected_date is not None:
            asked = re.sub(r'这一天|所选日期|所选日(?:期)?|选中的日子|这天|当日',
                           lambda m: f'{m.group()}（{req.selected_date.isoformat()}）', asked, count=1)
        return asked
    focus = ('重点解释本项：' + req.section_title.strip() + '。同时核对完整结果中的相关条件，不能把单项直接当成全局结论。'
             if req.reading_scope == 'section' else
             '综合解释本次已经计算的全部结果：先给出整体理解，再说明各部分的联系、支持与牵制；不要只复述某一项。未计算、未传入或容量限制未覆盖的内容必须明确说明。')
    subject = (req.section_title if req.reading_scope == 'section' else req.extra_context) or '本次计算'
    question = (req.question or f'请用容易理解的白话解释{module_name}的{subject[:100]}结果。').strip()
    question += '\n' + focus
    if req.selected_date is not None:
        question += f'\n界面所选公历日期为{req.selected_date.isoformat()}。提问中的“这一天”指该日。以该日期的服务端复算事实解释，不以月内其他候选日替代；月度综述仍需区分全月与单日。'
    question += '\n先解释当前页面对应的功能结果，逐类说明主要结果及其含义；本命背景只在影响本项时引用，不把运势解读改写成整篇格局通论。数量与周期范围依完整结果索引，不以已读到的条数代替总数。'
    question += '\n先作简短文言撮要，再用现代白话解释结果意味着什么、关键术语、实际条件与下一步可核对事项。保留传统分析次序和流派边界，不改动排盘、不用总分替代条件判断，不堆术语或只列资料不足。证据不足时仍可解释已复算记录，但不能补造吉凶或古文。'
    if req.extra_context:
        question += '\n本次页面关注：' + req.extra_context[:1000]
    if len(question) > 6000:
        raise HTTPException(status_code=422, detail='问题过长，请缩短后再解读。')
    return question


INTERPRET_SYSTEMS = {
    "bazi": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
本模块的分析顺序：依四柱逐一核月令司令、透藏和实际根气、合冲与制化；调候、月令格局、扶抑三条路径独立。采用后端成败救应条件，不按五行数量、日主画像或调候干出现就定用神。岁运命须保留每个干支作用。
结尾须直接回答能确认的结果与尚待核的具体条件，不能只堆术语。""",
    "liuyao": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
本模块的分析顺序：以已确定的占事和用神为入口，逐层检查月日、动静、空破墓绝、元忌仇神、回头生克、进退飞伏及应期；不重选用神、不用净分定成败。贪合与冲开、元忌同动与用神有根分别核对。
结尾须直接回答能确认的结果与尚待核的具体条件，不能只堆术语。""",
    "qimen": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
本模块的分析顺序：沿本次所选定局法核历序、符头、值符值使与六甲遁仪；区分每个角色的天盘地盘位置、主客和所问用事。星门奇仪、空墓刑迫及救应逐项合参，不能由宫分首位定最佳、由吉门推快应。
结尾须直接回答能确认的结果与尚待核的具体条件，不能只堆术语。""",
    "fengshui": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
本模块的分析顺序：八宅年命、坐向宅卦与游年关系分别说明；命宅关系不代表实测住宅。八宅与玄空、阳宅三要是不同方法，不跨法加总或给成功概率；缺坐向/门主灶/形势时明确缺项，不能推荐化煞物或医疗选择。
结尾须直接回答能确认的结果与尚待核的具体条件，不能只堆术语。""",
    "xuankong": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
本模块的分析顺序：按本盘元运、二十四山、下卦或替卦、运到星同元龙阴阳说明山向飞布；元旦反伏吟、正零、城门与实际形势分开核。山向运年月份星分别列层，不由三般卦、二五或八白名称直接定宅吉凶或疾病。
结尾须直接回答能确认的结果与尚待核的具体条件，不能只堆术语。""",
    "yangzhai": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
本模块的分析顺序：按《阳宅三要》的门、主（高大主体）、灶逐对生克与游年关系分析，命卦另列。不以3:2:1总分定宅；静动变宅、起星和穿宫规则分别解释，不把现代楼层尾数映射冒充穿宫法。
结尾须直接回答能确认的结果与尚待核的具体条件，不能只堆术语。""",
    "date": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
本模块的分析顺序：先核用途和后端 selection_decision 的资格，再讨论日期各项条件。个人或奇门联动不得把被拒日期重新推荐，候选空就如实为空。按《协纪辨方书》具体用事和宜忌制化证据比较，不用总分抵消否决、不凭月破名称套岁破等级。
结尾须直接回答能确认的结果与尚待核的具体条件，不能只堆术语。""",
    "ziwei": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
本模块的分析顺序：三合、飞星与生年四化分法分层。引用实际星、宫、庙陷、三方、同垣、夹拱、年干与无煞条件；不把通用辅煞集合代替专条例外。来因宫按后端定位，不等于生年忌宫。双忌/禄忌/同类重叠不自动构成制化。遵守 Z-9 强制结构化与 [依据：<section>·<具体项>]，古籍引文另标版本定位。
结尾须直接回答能确认的结果与尚待核的具体条件，不能只堆术语。""",
    "knowledge": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
本模块的分析顺序：按全书、篇章、上下文解释概念；经、传、注和项目整理分层，书目收录不等于全文已校。案例只使用已提供的真实古例，合成演示必须注明合成，不作为预测有效性证据。
结尾须直接回答能确认的结果与尚待核的具体条件，不能只堆术语。""",
    "bazi_audit": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
你负责对已有计算做 AI 辅助复核，不自行重排或覆盖数据；发现引擎与原文冲突应具体指出，不得盲从“确定性”等于正确。
依四柱逐一核月令司令、透藏和实际根气、合冲与制化；调候、月令格局、扶抑三条路径独立。采用后端成败救应条件，不按五行数量、日主画像或调候干出现就定用神。岁运命须保留每个干支作用。
逐条核对象、前提、反证、来源与最终输出是否一致。末尾给【审定结论】，分清已核错误、条件未决与资料缺失，不生成虚构置信率。""",
    "liuyao_audit": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
你负责对已有计算做 AI 辅助复核，不自行重排或覆盖数据；发现引擎与原文冲突应具体指出，不得盲从“确定性”等于正确。
以已确定的占事和用神为入口，逐层检查月日、动静、空破墓绝、元忌仇神、回头生克、进退飞伏及应期；不重选用神、不用净分定成败。贪合与冲开、元忌同动与用神有根分别核对。
逐条核对象、前提、反证、来源与最终输出是否一致。末尾给【审定结论】，分清已核错误、条件未决与资料缺失，不生成虚构置信率。""",
    "ziwei_audit": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
你负责对已有计算做 AI 辅助复核，不自行重排或覆盖数据；发现引擎与原文冲突应具体指出，不得盲从“确定性”等于正确。
三合、飞星与生年四化分法分层。引用实际星、宫、庙陷、三方、同垣、夹拱、年干与无煞条件；不把通用辅煞集合代替专条例外。来因宫按后端定位，不等于生年忌宫。双忌/禄忌/同类重叠不自动构成制化。遵守 Z-9 强制结构化与 [依据：<section>·<具体项>]，古籍引文另标版本定位。
逐条核对象、前提、反证、来源与最终输出是否一致。末尾给【审定结论】，分清已核错误、条件未决与资料缺失，不生成虚构置信率。""",
    "qimen_audit": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
你负责对已有计算做 AI 辅助复核，不自行重排或覆盖数据；发现引擎与原文冲突应具体指出，不得盲从“确定性”等于正确。
沿本次所选定局法核历序、符头、值符值使与六甲遁仪；区分每个角色的天盘地盘位置、主客和所问用事。星门奇仪、空墓刑迫及救应逐项合参，不能由宫分首位定最佳、由吉门推快应。
逐条核对象、前提、反证、来源与最终输出是否一致。末尾给【审定结论】，分清已核错误、条件未决与资料缺失，不生成虚构置信率。""",
    "xuankong_audit": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
你负责对已有计算做 AI 辅助复核，不自行重排或覆盖数据；发现引擎与原文冲突应具体指出，不得盲从“确定性”等于正确。
按本盘元运、二十四山、下卦或替卦、运到星同元龙阴阳说明山向飞布；元旦反伏吟、正零、城门与实际形势分开核。山向运年月份星分别列层，不由三般卦、二五或八白名称直接定宅吉凶或疾病。
逐条核对象、前提、反证、来源与最终输出是否一致。末尾给【审定结论】，分清已核错误、条件未决与资料缺失，不生成虚构置信率。""",
    "zeri_audit": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
你负责对已有计算做 AI 辅助复核，不自行重排或覆盖数据；发现引擎与原文冲突应具体指出，不得盲从“确定性”等于正确。
先核用途和后端 selection_decision 的资格，再讨论日期各项条件。个人或奇门联动不得把被拒日期重新推荐，候选空就如实为空。按《协纪辨方书》具体用事和宜忌制化证据比较，不用总分抵消否决、不凭月破名称套岁破等级。
逐条核对象、前提、反证、来源与最终输出是否一致。末尾给【审定结论】，分清已核错误、条件未决与资料缺失，不生成虚构置信率。""",
    "yangzhai_audit": """你是本模块的 AI 解释与核验助手。只使用本次结构化计算、问题和已提供的版本化证据，不冒充专业认证。先解释实际条件链和反例，再回答所问；每段短文言撮要后紧接白话，撮要不伪装原文。逐字保留有出处的古文，注明版本/章节/校勘状态。已定位事实、规则候选、成立/否决/未决必须区分；缺条件不能被总分、模板或措辞升级。不要推断疾病、保证收益或保证人生事件；提供准确的能力边界和具体可核验信息。
你负责对已有计算做 AI 辅助复核，不自行重排或覆盖数据；发现引擎与原文冲突应具体指出，不得盲从“确定性”等于正确。
按《阳宅三要》的门、主（高大主体）、灶逐对生克与游年关系分析，命卦另列。不以3:2:1总分定宅；静动变宅、起星和穿宫规则分别解释，不把现代楼层尾数映射冒充穿宫法。
逐条核对象、前提、反证、来源与最终输出是否一致。末尾给【审定结论】，分清已核错误、条件未决与资料缺失，不生成虚构置信率。""",
}

def _build_interpret_prompt(module: str, data: dict, question: str, extra_context: str) -> str:
    """Build a compact but rich prompt from module data."""

    def j(d, keys=None, maxlen=2000):
        """Serialize selected keys of d, truncated."""
        if keys:
            d = {k: d[k] for k in keys if k in d}
        s = json.dumps(d, ensure_ascii=False, indent=2)
        return s[:maxlen] + ("…" if len(s) > maxlen else "")

    if module == "bazi":
        tab = extra_context or "综合"
        dm = data.get("day_master", "")
        pillars = {
            "年柱": f"{data.get('year_pillar',{}).get('tiangan','')}{data.get('year_pillar',{}).get('dizhi','')}",
            "月柱": f"{data.get('month_pillar',{}).get('tiangan','')}{data.get('month_pillar',{}).get('dizhi','')}",
            "日柱": f"{data.get('day_pillar',{}).get('tiangan','')}{data.get('day_pillar',{}).get('dizhi','')}",
            "时柱": f"{data.get('hour_pillar',{}).get('tiangan','')}{data.get('hour_pillar',{}).get('dizhi','')}",
        }
        profile = data.get("day_master_profile", {})
        yong = data.get("yong_shen", {})
        ctx = {
            "四柱": pillars,
            "日主": dm,
            "五行": data.get("day_master_wuxing", ""),
            "身强弱": data.get("strength", ""),
            "格局": data.get("pattern", ""),
            "用神": yong.get("yong_shen_wx", ""),
            "喜神": yong.get("xi_shen_wx", ""),
            "忌神": yong.get("ji_shen_wx", ""),
            "月令": "得令" if data.get("strength_info", {}).get("deling") else "不得令",
            "得地": "得地" if data.get("strength_info", {}).get("dedi") else "不得地",
            "日主性格": profile.get("personality_detail", "")[:100] if profile else "",
            "神煞": [s.get("name","") for s in data.get("shensha", [])[:6]],
            "格局描述": data.get("pattern_desc", ""),
            "大运": [f"{d.get('tiangan','')}{d.get('dizhi','')}({int(d.get('start_age',0))}岁·{d.get('quality','')})"
                     for d in data.get("dayun", [])[:6]],
            "分析": data.get("analysis", ""),
            "建议": data.get("advice", [])[:3] if isinstance(data.get("advice"), list) else "",
        }

        # 命局总论合成（让 AI 在综合叙述之上深化，而非重新堆砌）
        overview_text = ""
        try:
            ov = data.get("overview")
            if ov and ov.get("available"):
                overview_text = "\n\n【命局总论（已综合，请在此基础上深化）】\n" + \
                    "\n".join(f"{p['title']}：{p['text']}" for p in ov.get("paragraphs", []))
        except Exception:
            pass

        # ── RAG + Classical injection (Layer 3.2) ──
        classical_text = ""
        try:
            from knowledge.rag import get_rag
            rag_query = f"{dm}日主 {data.get('pattern','')} {tab} {question or '格局用神'}"
            classical_text = get_rag().search_and_format(rag_query, top_k=4, domain="bazi", header="\n\n【规则资料检索】")
        except Exception:
            pass
        try:
            from knowledge.bazi_classical import TIAO_HOU_TABLE, SHIGAN_JIJUE, BAZIGE_SYSTEM
            month_dz = data.get("month_pillar", {}).get("dizhi", "")
            tiao_hou = TIAO_HOU_TABLE.get(dm, {}).get(month_dz, "")
            shigan = SHIGAN_JIJUE.get(dm, {})
            pattern = data.get("pattern", "")
            gejv = BAZIGE_SYSTEM.get(pattern, {})
            if tiao_hou:
                classical_text += f"\n\n【项目旧规则整理·题称《穷通宝鉴》调候·未逐句校勘】{dm}干{month_dz}月：{tiao_hou[:150]}"
            if shigan.get("口诀"):
                classical_text += f"\n【项目旧词条·题称《滴天髓》{dm}干·未逐句校勘】{shigan['口诀']}"
            if gejv:
                classical_text += f"\n【项目旧规则整理·题称《子平真诠》{pattern}·未逐句校勘】喜：{'、'.join(gejv.get('喜',[]))}  忌：{'、'.join(gejv.get('忌',[]))}"
        except Exception:
            pass

        # Deep knowledge: 滴天髓十干详论 + 子平真诠格局详解
        try:
            from knowledge.knowledge_deep import DITIAN_SUI_SHIGAN, ZIPING_GEJV_DEEP
            dt = DITIAN_SUI_SHIGAN.get(dm, {})
            if dt.get("取用要领"):
                classical_text += f"\n【项目现代取用整理·未逐句校勘】{dt['取用要领']}"
            if dt.get("任氏注要"):
                classical_text += f"\n【任铁樵注】{dt['任氏注要'][:120]}"
            ge_deep = ZIPING_GEJV_DEEP.get(pattern, {})
            if ge_deep.get("成格"):
                classical_text += f"\n【{pattern}成格】{'；'.join(ge_deep['成格'][:3])}"
            if ge_deep.get("破格"):
                classical_text += f"\n【{pattern}破格】{'；'.join(ge_deep['破格'][:3])}"
            if ge_deep.get("行运"):
                classical_text += f"\n【{pattern}行运】{ge_deep['行运']}"
        except Exception:
            pass

        # B-1: 地支刑冲合害（核心命理学维度）
        relations_text = ""
        try:
            from core.bazi.relations import (
                analyze_all_relations, format_relations_for_prompt,
            )
            relations = data.get("relations") or analyze_all_relations(data)
            relations_text = "\n\n" + format_relations_for_prompt(relations)
        except Exception:
            pass

        # B-2: 特殊格局深度识别
        special_patterns_text = ""
        try:
            from core.bazi.special_patterns import (
                detect_all_special_patterns, format_special_patterns_for_prompt,
            )
            sp = data.get("special_patterns") or detect_all_special_patterns(data)
            sp_text = format_special_patterns_for_prompt(sp)
            if sp_text:
                special_patterns_text = "\n\n" + sp_text
        except Exception:
            pass

        # D: 组合断（神煞组合 + 格局成破评断）
        combos_text = ""
        try:
            from core.bazi.combos import bazi_combos
            cb = data.get("combos") or bazi_combos(data)
            ge = cb.get("geju_evaluation", {})
            sc = cb.get("shensha_combos", {})
            parts = []
            if ge.get("verdict"):
                parts.append("【格局成破评断】" + ge["verdict"])
            if sc.get("combos"):
                parts.append("【神煞组合】" + "；".join(
                    f"{c['name']}（{c['nature']}）：{c['desc']}" for c in sc["combos"][:6]))
            if parts:
                combos_text = "\n\n" + "\n".join(parts)
        except Exception:
            pass

        return (
            f"八字命盘（{tab}）\n{j(ctx)}"
            f"{overview_text}"
            f"{classical_text}"
            f"{relations_text}"
            f"{special_patterns_text}"
            f"{combos_text}\n\n"
            f"请按步骤深度分析：①日主强弱→②调候用神→③格局判断"
            f"（必须用上方【特殊格局深度识别】section 中检测出的所有格局，每个吉格的'含义'和凶格的化解都要论及）"
            f"→④十神六亲→⑤**地支刑冲合害**（必须用上方【地支刑冲合害】section 的检测结果，论及合化、冲克、刑伤、相害对命运的影响）"
            f"→⑥运程趋势。"
            f"针对「{tab}」重点展开。最后必须有【结论】段落直接回答核心问题。{question or ''}"
        )

    elif module == "liuyao":
        orig     = data.get("original", {})
        yaos     = data.get("yaos", [])
        topic    = data.get("topic", question[:4] if question else "综合")
        classical_pts = data.get("classical_points", [])
        world_summary = data.get("world_summary", "")

        yao_summary = [
            f"第{i+1}爻: {y.get('line','')} {y.get('liu_qin','')} {y.get('liu_shen','')} "
            f"{'世' if y.get('is_world') else ''}{'应' if y.get('is_application') else ''}"
            f" {y.get('branch','')} {y.get('strength',{}).get('label','')}"
            f"{'(空)' if y.get('kong_wang') else ''}{'[动]' if y.get('is_changing') else ''}"
            for i, y in enumerate(yaos)
        ]

        # Include relevant classical rules
        classical_rules_text = ""
        try:
            from knowledge.liuyao_classical import LIUYAO_TOPIC_RULES, LIUYAO_CLASSICAL_RULES
            match_topic = topic if topic in LIUYAO_TOPIC_RULES else "综合"
            topic_rule = LIUYAO_TOPIC_RULES.get(match_topic, {})
            rules = topic_rule.get("规则") or topic_rule.get("rules", [])
            if rules:
                classical_rules_text = f"\n【{match_topic}经典规则】\n" + "\n".join(f"• {r}" for r in rules[:4])
                classical_rules_text += f"\n总结：{topic_rule.get('summary','')}"
        except Exception:
            pass

        ctx = {
            "占问": data.get("question", question) or "综合运势",
            "占事类型": topic,
            "本卦": f"第{orig.get('number','')}卦 {orig.get('name','')}",
            "卦辞": orig.get("judgment", "")[:60],
            "动爻": data.get("changing_lines", []),
            "变卦": f"第{data.get('changed',{}).get('number','')}卦 {data.get('changed',{}).get('name','')}" if data.get("changed") else "无",
            "旬空": data.get("kong_wang_branches", []),
            "世应": world_summary,
            "世爻持世断": (data.get("chi_shi") or {}).get("summary", ""),
            "六爻纳甲": yao_summary,
            "系统断法": classical_pts[:4],
            "初判": data.get("topic_analysis", {}).get("verdict", ""),
        }
        # C: 动爻化变全谱断
        hb = (data.get("hua_bian") or {}).get("moving_lines", [])
        if hb:
            ctx["动爻化变断"] = [m.get("full_text", "") for m in hb]
        # 断卦总论（已综合所问与全卦信号，AI 在此基础上深化）
        fr = data.get("full_reading")
        if fr and fr.get("available"):
            ctx["断卦总论"] = [f"{p['title']}：{p['text']}" for p in fr.get("paragraphs", [])]
        # 用神力量综合评估（各模块汇于用神之推理链）
        yss = data.get("yongshen_strength")
        if yss and yss.get("available"):
            ctx["用神力量推理链"] = yss.get("chain_text", "")
        # Layer 2 features: 伏神 + 化进退神（fu_shen 为单 dict 或 null，亦兼容旧 list）
        fu_shen = data.get("fu_shen")
        if fu_shen:
            fu_list = fu_shen if isinstance(fu_shen, list) else [fu_shen]
            ctx["伏神"] = [
                f"{f.get('fu_liuqin','')}伏于第{f.get('position','')}爻下({f.get('fu_branch','')})，{f.get('emerge_type','')}"
                for f in fu_list[:3] if isinstance(f, dict)
            ]
        # Collect jin_tui info from yaos
        jin_tui = [f"第{i+1}爻化{y.get('jin_tui','')}神" for i, y in enumerate(yaos) if y.get('jin_tui')]
        if jin_tui:
            ctx["化进退神"] = jin_tui
        # RAG injection for liuyao
        rag_text = ""
        try:
            from knowledge.rag import get_rag
            rag_query = f"六爻 {topic} {data.get('original',{}).get('name','')} 用神 {question or ''}"
            rag_text = get_rag().search_and_format(rag_query, top_k=4, domain="liuyao", header="\n\n【规则资料检索】")
        except Exception:
            pass

        # L-1: 六爻关系深度分析（原神/忌神/仇神 + 十二长生）
        deep_relations_text = ""
        try:
            from core.liuyao.relations import format_liuyao_relations_for_prompt
            dr = data.get("deep_relations") or {}
            if dr:
                deep_relations_text = "\n\n" + format_liuyao_relations_for_prompt(dr)
        except Exception:
            pass

        return (
            f"六爻占问\n{j(ctx)}"
            f"{classical_rules_text}{rag_text}"
            f"{deep_relations_text}"
            f"\n\n请深度分析："
            f"①卦象总义 ②世应旺衰 ③动爻六亲六神 "
            f"④**用神/原神/忌神/仇神关系**（必须用【六爻关系深度分析】section 的检测结果，明示用神是哪爻、原神在哪、忌神在哪，并基于月日令评估其旺衰）"
            f" ⑤应期（用月破/日破/空亡的出旬冲填日推算） ⑥综合建议。{question or ''}"
        )

    elif module == "liuyao_audit":
        ca = data.get("consistency_audit", {}) or {}
        fr = data.get("full_reading", {}) or {}
        ys = data.get("yongshen_strength", {}) or {}
        findings = ca.get("findings", []) or []
        find_lines = []
        for i, f in enumerate(findings, 1):
            find_lines.append(
                f"{i}.【{f.get('severity','')}】{f.get('title','')}（涉及：{'、'.join(f.get('modules',[]))}）"
                f"\n   现象：{f.get('detail','')}"
                f"\n   规则提示：{f.get('suggestion','')}"
            )
        audit_block = "\n".join(find_lines) if find_lines else "（确定性引擎未检出矛盾，各模块结论协调。）"
        # 关键结论快照，供审定取舍
        snap = {
            "所问": data.get("question", ""),
            "占事类型": data.get("topic", ""),
            "综合断卦结论": (data.get("zonghe_duan", {}) or {}).get("conclusion", ""),
            "断卦总览极性": (data.get("duan_overview", {}) or {}).get("polarity", ""),
            "占事专断极性": (data.get("topic_verdict", {}) or {}).get("polarity", ""),
            "用神综合力量": ys.get("composite_label", ""),
            "用神力量推理链": ys.get("chain_text", ""),
            "应期": (data.get("duan_overview", {}) or {}).get("yingqi_text", ""),
        }
        fr_block = ""
        if fr.get("available"):
            fr_block = "\n\n【断卦总论（确定性合成，供参照）】\n" + \
                "\n".join(f"{p['title']}：{p['text']}" for p in fr.get("paragraphs", []))
        return (
            f"【待审之卦·关键结论快照】\n{j(snap)}"
            f"{fr_block}"
            f"\n\n【确定性引擎·一致性审核发现】（共 矛盾{ca.get('summary',{}).get('矛盾',0)}·"
            f"注意{ca.get('summary',{}).get('注意',0)}·提示{ca.get('summary',{}).get('提示',0)}）\n{audit_block}"
            f"\n\n请就以上每条发现作审定：说明矛盾因何而起、如何调和或取舍、对最终结论信心之影响；"
            f"用神两现者给出取舍倾向。末附【审定结论】一句。切记：你只复核、不重断，输出为 AI 辅助审定意见。"
            f"{question or ''}"
        )

    elif module == "bazi_audit":
        ca = data.get("consistency_audit", {}) or {}
        mj = data.get("mingju_synthesis", {}) or {}
        findings = ca.get("findings", []) or []
        find_lines = []
        for i, f in enumerate(findings, 1):
            find_lines.append(
                f"{i}.【{f.get('severity','')}】{f.get('title','')}（涉及：{'、'.join(f.get('modules',[]))}）"
                f"\n   现象：{f.get('detail','')}"
                f"\n   规则提示：{f.get('suggestion','')}"
            )
        audit_block = "\n".join(find_lines) if find_lines else "（确定性引擎未检出矛盾，各模块结论协调。）"
        snap = {
            "日主": data.get("day_master", "") + data.get("day_master_wuxing", ""),
            "身强弱": data.get("strength", ""),
            "格局": (data.get("combos", {}) or {}).get("geju_evaluation", {}).get("pattern", ""),
            "格局成破": (data.get("combos", {}) or {}).get("geju_evaluation", {}).get("status", ""),
            "格局品质": (data.get("combos", {}) or {}).get("geju_evaluation", {}).get("quality", ""),
            "用神/喜/忌": f"{(data.get('yong_shen',{}) or {}).get('yong_shen_wx','')}/"
                          f"{(data.get('yong_shen',{}) or {}).get('xi_shen_wx','')}/"
                          f"{(data.get('yong_shen',{}) or {}).get('ji_shen_wx','')}",
            "调候用神": (data.get("tiaohou", {}) or {}).get("primary", ""),
            "命局综合评定": mj.get("composite_label", ""),
            "命局推理链": mj.get("chain_text", ""),
        }
        return (
            f"【待审之命·关键结论快照】\n{j(snap)}"
            f"\n\n【确定性引擎·一致性审核发现】（共 矛盾{ca.get('summary',{}).get('矛盾',0)}·"
            f"注意{ca.get('summary',{}).get('注意',0)}·提示{ca.get('summary',{}).get('提示',0)}）\n{audit_block}"
            f"\n\n请就以上每条发现作审定：说明矛盾因何而起、如何调和或取舍、对命局总评信心之影响；"
            f"调候与扶抑相争者给出权衡倾向。末附【审定结论】一句。切记：你只复核、不重断，输出为 AI 辅助审定意见。"
            f"{question or ''}"
        )

    elif module == "ziwei_audit":
        ca = data.get("consistency_audit", {}) or {}
        mg = data.get("mingge_synthesis", {}) or {}
        ov = data.get("overview", {}) or {}
        findings = ca.get("findings", []) or []
        find_lines = []
        for i, f in enumerate(findings, 1):
            find_lines.append(
                f"{i}.【{f.get('severity','')}】{f.get('title','')}（涉及：{'、'.join(f.get('modules',[]))}）"
                f"\n   现象：{f.get('detail','')}"
                f"\n   规则提示：{f.get('suggestion','')}"
            )
        audit_block = "\n".join(find_lines) if find_lines else "（确定性引擎未检出矛盾，各模块结论协调。）"
        snap = {
            "命宫": ov.get("ming_branch", "") + "宫·" + ov.get("ming_stars", ""),
            "命格评等": ov.get("rating", ""),
            "命主/身主": f"{ov.get('soul_star','')}/{ov.get('body_star','')}",
            "顶吉格": ov.get("top_pattern", ""),
            "命格推理链评定": mg.get("composite_label", ""),
            "推理链": mg.get("chain_text", ""),
        }
        return (
            f"【待审之命·关键结论快照】\n{j(snap)}"
            f"\n\n【确定性引擎·一致性审核发现】（共 矛盾{ca.get('summary',{}).get('矛盾',0)}·"
            f"注意{ca.get('summary',{}).get('注意',0)}·提示{ca.get('summary',{}).get('提示',0)}）\n{audit_block}"
            f"\n\n请就以上每条发现作审定：说明张力因何而起、如何看待、对命格总评信心之影响；"
            f"评等与推理链分歧者给出权衡（评等看先天底子、推理链看实际成色）。末附【审定结论】一句。"
            f"切记：你只复核、不重断，输出为 AI 辅助审定意见。{question or ''}"
        )

    elif module == "qimen_audit":
        ca = data.get("consistency_audit", {}) or {}
        ysf = data.get("yongshen_synthesis", {}) or {}
        ov = data.get("overview", {}) or {}
        findings = ca.get("findings", []) or []
        find_lines = []
        for i, f in enumerate(findings, 1):
            find_lines.append(
                f"{i}.【{f.get('severity','')}】{f.get('title','')}（涉及：{'、'.join(f.get('modules',[]))}）"
                f"\n   现象：{f.get('detail','')}"
                f"\n   规则提示：{f.get('suggestion','')}"
            )
        audit_block = "\n".join(find_lines) if find_lines else "（确定性引擎未检出矛盾，各模块结论协调。）"
        snap = {
            "所问": ov.get("topic", "") or data.get("question", ""),
            "局": ov.get("ju", ""),
            "用神落宫": ov.get("yongshen_palace", "") + "·" + ov.get("yongshen_quality", ""),
            "用神力量评定": ysf.get("composite_label", ""),
            "推理链": ysf.get("chain_text", ""),
            "吉方": "、".join(data.get("best_palaces", [])[:3]),
        }
        return (
            f"【待审之局·关键结论快照】\n{j(snap)}"
            f"\n\n【确定性引擎·一致性审核发现】（共 矛盾{ca.get('summary',{}).get('矛盾',0)}·"
            f"注意{ca.get('summary',{}).get('注意',0)}·提示{ca.get('summary',{}).get('提示',0)}）\n{audit_block}"
            f"\n\n请就以上每条发现作审定：说明张力因何而起、如何看待、对所问成败信心之影响；"
            f"落宫吉凶与推理链分歧者给出权衡（落宫看底色、推理链看实际成色）。末附【审定结论】一句。"
            f"切记：你只复核、不重断，输出为 AI 辅助审定意见。{question or ''}"
        )

    elif module == "xuankong_audit":
        ca = data.get("consistency_audit", {}) or {}
        zsyn = data.get("zhaiyun_synthesis", {}) or {}
        ov = data.get("overview", {}) or {}
        findings = ca.get("findings", []) or []
        find_lines = []
        for i, f in enumerate(findings, 1):
            find_lines.append(
                f"{i}.【{f.get('severity','')}】{f.get('title','')}（涉及：{'、'.join(f.get('modules',[]))}）"
                f"\n   现象：{f.get('detail','')}"
                f"\n   规则提示：{f.get('suggestion','')}"
            )
        audit_block = "\n".join(find_lines) if find_lines else "（确定性引擎未检出矛盾，各模块结论协调。）"
        snap = {
            "宅": f"{ov.get('sitting','')}山{ov.get('facing','')}向·{ov.get('yun_name','')}运",
            "山向格局": ov.get("verdict", ""),
            "宅运力量评定": zsyn.get("composite_label", ""),
            "推理链": zsyn.get("chain_text", ""),
        }
        return (
            f"【待审之宅·关键结论快照】\n{j(snap)}"
            f"\n\n【确定性引擎·一致性审核发现】（共 矛盾{ca.get('summary',{}).get('矛盾',0)}·"
            f"注意{ca.get('summary',{}).get('注意',0)}·提示{ca.get('summary',{}).get('提示',0)}）\n{audit_block}"
            f"\n\n请就以上每条发现作审定：说明张力因何而起、如何看待、对宅运总评信心之影响；"
            f"定盘与推理链分歧者给出权衡（定盘看山向到位、推理链看实际成色）。末附【审定结论】一句。"
            f"切记：你只复核、不重断，输出为 AI 辅助审定意见。{question or ''}"
        )

    elif module == "zeri_audit":
        ca = data.get("consistency_audit", {}) or {}
        zsyn = data.get("zeri_synthesis", {}) or {}
        ov = data.get("overview", {}) or {}
        findings = ca.get("findings", []) or []
        find_lines = []
        for i, f in enumerate(findings, 1):
            find_lines.append(
                f"{i}.【{f.get('severity','')}】{f.get('title','')}（涉及：{'、'.join(f.get('modules',[]))}）"
                f"\n   现象：{f.get('detail','')}"
                f"\n   规则提示：{f.get('suggestion','')}"
            )
        audit_block = "\n".join(find_lines) if find_lines else "（确定性引擎未检出矛盾，各模块结论协调。）"
        snap = {
            "所择之事": ov.get("purpose", ""),
            "首选吉日": f"{ov.get('top_date','')}（{ov.get('top_ganzhi','')}）评分{ov.get('top_score','')}",
            "吉日力量评定": zsyn.get("composite_label", ""),
            "推理链": zsyn.get("chain_text", ""),
            "本月吉日数": ov.get("good_count", ""),
        }
        return (
            f"【待审之选期·关键结论快照】\n{j(snap)}"
            f"\n\n【确定性引擎·一致性审核发现】（共 矛盾{ca.get('summary',{}).get('矛盾',0)}·"
            f"注意{ca.get('summary',{}).get('注意',0)}·提示{ca.get('summary',{}).get('提示',0)}）\n{audit_block}"
            f"\n\n请就以上每条发现作审定：说明张力因何而起、如何看待、对此首选日可用与否之影响；"
            f"岁破月破、老黄历明忌所择之事者当从严另择。末附【审定结论】一句。"
            f"切记：你只复核、不重断，输出为 AI 辅助审定意见。{question or ''}"
        )

    elif module == "yangzhai_audit":
        ca = data.get("consistency_audit", {}) or {}
        zsyn = data.get("zhaixiang_synthesis", {}) or {}
        ov = data.get("overview", {}) or {}
        mm = data.get("mingua_match", {}) or {}
        findings = ca.get("findings", []) or []
        find_lines = []
        for i, f in enumerate(findings, 1):
            find_lines.append(
                f"{i}.【{f.get('severity','')}】{f.get('title','')}（涉及：{'、'.join(f.get('modules',[]))}）"
                f"\n   现象：{f.get('detail','')}"
                f"\n   规则提示：{f.get('suggestion','')}"
            )
        audit_block = "\n".join(find_lines) if find_lines else "（确定性引擎未检出矛盾，各模块结论协调。）"
        snap = {
            "宅": ov.get("house_type", ""),
            "门主灶内格": ov.get("grade", ""),
            "人宅相配": mm.get("match_level", "") if mm.get("available") else "（未输入主人生年）",
            "宅相力量评定": zsyn.get("composite_label", ""),
            "推理链": zsyn.get("chain_text", ""),
        }
        return (
            f"【待审之宅·关键结论快照】\n{j(snap)}"
            f"\n\n【确定性引擎·一致性审核发现】（共 矛盾{ca.get('summary',{}).get('矛盾',0)}·"
            f"注意{ca.get('summary',{}).get('注意',0)}·提示{ca.get('summary',{}).get('提示',0)}）\n{audit_block}"
            f"\n\n请就以上每条发现作审定：说明张力因何而起、如何看待、对宅相总评信心之影响；"
            f"内格与人宅相配分歧者，按项目当前审核策略以人宅相得为主、内格为辅权衡，并标明该策略尚待原典校勘。末附【审定结论】一句。"
            f"切记：你只复核、不重断，输出为 AI 辅助审定意见。{question or ''}"
        )

    elif module == "qimen":
        palaces = data.get("palaces", [])
        top_palaces = [
            {"宫": p.get("palace_name",""), "星": p.get("star",""), "门": p.get("door",""),
             "神": p.get("deity",""), "干": p.get("stem",""), "吉": p.get("is_auspicious",False)}
            for p in palaces[:9]
        ]
        ctx = {
            "时间": data.get("datetime", ""),
            "局": f"{data.get('ju_type','')} 第{data.get('ju_number','')}局 {data.get('yuan','')}",
            "吉方": data.get("auspicious_directions", []),
            "凶方": data.get("inauspicious_directions", []),
            "宫位": top_palaces,
            "伏吟反吟": data.get("fuyin_fanyin", {}),
            "综合": data.get("summary", ""),
        }
        # Layer 2.3: 时盘 vs 日盘
        if data.get("hour_ju"):
            ctx["时盘局"] = f"时盘第{data['hour_ju']}局"
        if data.get("note"):
            ctx["时家奇门说明"] = data["note"][:120]
        # 特殊格局
        patterns = data.get("patterns", [])
        if patterns:
            ctx["特殊格局"] = [f"{p.get('name','')}({p.get('level','')})：{p.get('desc','')[:50]}" for p in patterns[:4]]
        # 值符值使
        for p_data in (data.get("palaces") or []):
            if p_data.get("is_zhifu"):
                ctx["值符"] = f"{p_data.get('star','')}在{p_data.get('palace_name','')}"
            if p_data.get("is_zhishi"):
                ctx["值使"] = f"{p_data.get('door','')}在{p_data.get('palace_name','')}"
        purpose = extra_context or "综合"
        pa = data.get("purpose_analyses", {}).get(purpose, {})
        if pa:
            ctx["事项分析"] = {"推荐": pa.get("recommendation",""), "警示": pa.get("warning","")}
        # RAG injection for qimen
        rag_text = ""
        try:
            from knowledge.rag import get_rag
            rag_query = f"奇门遁甲 {purpose} {data.get('ju_type','')} {question or '吉凶方位'}"
            rag_text = get_rag().search_and_format(rag_query, top_k=4, domain="qimen", header="\n\n【规则资料检索】")
        except Exception:
            pass
        return f"奇门遁甲起局\n{j(ctx)}{rag_text}\n\n请分析当前局势，针对「{purpose}」给出战略建议。最后必须有【结论】段落直接回答此事宜忌和行动方案。{question or ''}"

    elif module == "fengshui":
        ctx = {
            "命卦": f"{data.get('ming_gua','')}（{data.get('ming_gua_group','')}）",
            "宅卦": f"{data.get('house_gua','')}（{data.get('house_group','')}）",
            "命宅相配": data.get("compatibility",""),
            "完整宅卦八方": [{"方位": s.get("direction", ""), "星": s.get("star", ""),
                               "原分类": s.get("quality", ""), "意义": s.get("meaning", "")}
                              for s in data.get("all_sectors", [])],
            "吉方": [{"方位": s.get("direction",""), "星": s.get("star",""), "意义": s.get("meaning","")[:40]}
                     for s in data.get("auspicious_sectors", [])[:4]],
            "凶方": [{"方位": s.get("direction",""), "星": s.get("star",""), "意义": s.get("meaning","")[:40]}
                     for s in data.get("inauspicious_sectors", [])[:4]],
            "年度财位": data.get("annual_flying_stars", {}).get("wealth_direction",""),
            "年度五黄": data.get("annual_flying_stars", {}).get("five_yellow_direction",""),
            "个人生气位": data.get("personal_directions", {}).get("shengqi", {}).get("direction",""),
            "个人绝命位": data.get("personal_directions", {}).get("jueming", {}).get("direction",""),
        }
        # Add classical context
        classical_ctx = ""
        try:
            from knowledge.fengshui_classical import YANGZHAI_THREE, XUANKONG_THEORY
            current_yun = XUANKONG_THEORY["三元九运"]["当前"]
            classical_ctx = (
                f"\n\n【项目旧规则整理·题称《阳宅三要》·未逐句校勘】门：{YANGZHAI_THREE['大门']['经典']}"
                f"\n【九运当令】{current_yun}"
            )
        except Exception:
            pass
        return f"八宅风水分析\n{j(ctx)}{classical_ctx}\n\n请给出详细的家居布局建议。最后必须有【结论】段落总结此宅核心吉凶和最重要的改善建议。{question or ''}"

    elif module == "date":
        purpose = data.get("purpose", extra_context or "")
        best = data.get("best_day", {})
        top_days = [
            {"日期": d_item.get("date",""), "干支": d_item.get("ganzhi",""),
             "建除": d_item.get("officer",""), "星宿": d_item.get("xiu",""),
             "评分": d_item.get("quality",0)}
            for d_item in data.get("auspicious_days", [])[:5]
        ]
        ctx = {
            "择事目的": purpose,
            "最佳日期": best,
            "前五吉日": top_days,
            "三煞警示": data.get("three_killings", {}),
            "本月概述": data.get("month_summary",""),
        }
        # Add classical context
        classical_ctx = ""
        try:
            from knowledge.date_classical import ZERI_EVENTS, JIANSHEN_TWELVE
            event_rules = ZERI_EVENTS.get(purpose, {})
            if event_rules:
                classical_ctx = (
                    f"\n\n【项目旧规则整理·题称《协纪辨方书》·未逐句校勘·{purpose}】"
                    f"\n最佳日：{event_rules.get('最佳日','')}"
                    f"\n忌：{event_rules.get('忌','')}"
                    f"\n注意：{event_rules.get('注意','')}"
                    f"\n口诀：{event_rules.get('口诀','')}"
                )
        except Exception:
            pass
        return f"择日分析\n{j(ctx)}{classical_ctx}\n\n请详细解读最佳择日方案。最后必须有【结论】段落直接推荐最佳日期和时辰。{question or ''}"

    elif module == "knowledge":
        # data is whatever knowledge section they're viewing
        ctx_str = j(data, maxlen=1500)
        topic = extra_context or "命理知识"
        return f"命理知识主题：{topic}\n\n相关知识数据：\n{ctx_str}\n\n请深度解读此知识点的含义、古籍出处和实战应用。{question or ''}"

    elif module == "ziwei":
        # ── 用 context_builder 把整个命盘结构化喂给 LLM ──
        # 修复了旧代码三个严重 bug：
        #   1. soul_palace_index 字段不存在 → 命宫永远取 index 0（错）
        #   2. feihua[:4] 字段名错 → 四化信息永远是空字符串
        #   3. decade_info / combined_warnings 在 /chart 返回中根本没有
        # 现在改为：基于 is_soul 标记定位命宫；
        # 从 palaces[i].major_stars[j].mutagen 字段提取生年四化；
        # 用 build_ziwei_context 输出完整结构化文本。
        from core.ziwei.context_builder import (
            build_ziwei_context,
            find_soul_palace,
            ZIWEI_ANALYSIS_INSTRUCTION,
        )

        palaces = data.get("palaces", []) or []

        # 1. 主体上下文（含派别声明、基础信息、命宫、身宫、三方四正、生年四化、来因宫、十二宫概览）
        main_ctx = build_ziwei_context(data)

        # 2. 基于正确的命宫主星做 RAG 检索 + 主星断语
        soul_palace = find_soul_palace(palaces)
        soul_main_stars = []
        if soul_palace:
            for s in (soul_palace.get("major_stars") or []):
                nm = s.get("name", "") if isinstance(s, dict) else str(s)
                if nm:
                    soul_main_stars.append(nm)

        rag_text = ""
        # RAG 古籍检索
        try:
            from knowledge.rag import get_rag
            # 用命宫主星+四化关键字组合做 query
            rag_query = (
                f"紫微斗数 命宫 {'、'.join(soul_main_stars)} "
                f"{question or '格局四化论命'}"
            )
            rag_text = get_rag().search_and_format(
                rag_query, top_k=4, domain="ziwei", header="\n\n【规则资料检索】"
            )
        except Exception:
            pass

        # 主星深度知识（命宫主星的断语和经典格局）
        try:
            from knowledge.knowledge_deep import ZIWEI_ZHUXING
            star_info_lines = []
            for sname in soul_main_stars:
                star_info = ZIWEI_ZHUXING.get(sname, {})
                if star_info.get("断语"):
                    star_info_lines.append(f"【{sname}星断语】{star_info['断语'][:160]}")
                if star_info.get("格局"):
                    gejv_list = star_info["格局"][:3]
                    star_info_lines.append(f"【{sname}经典格局】{'；'.join(gejv_list)}")
            if star_info_lines:
                rag_text += "\n\n【命宫主星深度知识】\n" + "\n".join(star_info_lines)
        except Exception:
            pass

        # 飞星派飞化链路多步串联（互化/化忌连环/化禄流通/焦点/生年串联）
        try:
            fc = data.get("feihua_chains", {})
            if fc.get("available"):
                lines = ["\n\n【飞星派飞化链路·多步串联】"]
                if fc.get("birth_chain"):
                    lines.append("· " + fc["birth_chain"][0]["desc"])
                for jc in fc.get("ji_chains", [])[:2]:
                    lines.append("· " + jc["text"])
                for m in [x for x in fc.get("mutual", []) if x["nature"] in ("吉", "凶")][:2]:
                    lines.append("· " + m["desc"])
                for lc in fc.get("lu_chains", [])[:1]:
                    lines.append("· " + lc["text"])
                if fc.get("focus"):
                    lines.append("· " + fc["focus"][0]["desc"])
                if len(lines) > 1:
                    rag_text += "\n".join(lines)
        except Exception:
            pass

        # 大限 / 流年 运限盘飞化链路（多步串联推及运限）
        try:
            from core.ziwei.feihua_chain import analyze_layer_feihua_chains
            from core.ziwei.birth_sihua import build_birth_sihua_panel
            bsp = data.get("birth_sihua") or build_birth_sihua_panel(data)
            bsp = bsp if bsp.get("available") else None
            layer_lines = []
            dfc = data.get("decade_feihua_chains") or analyze_layer_feihua_chains(data, "大限", birth_sihua=bsp)
            if dfc.get("available") and dfc.get("ji_chains"):
                layer_lines.append("· 大限盘化忌连环：" + "；".join(
                    "→".join(c["names"]) for c in dfc["ji_chains"][:2]))
                if dfc.get("focus"):
                    layer_lines.append("· 大限盘飞化焦点：" + dfc["focus"][0]["palace"]
                                       + "（" + dfc["focus"][0]["tag"] + "）")
            cy = data.get("current_year") or (data.get("metadata", {}) or {}).get("current_year")
            if cy:
                ys = "甲乙丙丁戊己庚辛壬癸"[(int(cy) - 4) % 10]
                afc = data.get("annual_feihua_chains") or analyze_layer_feihua_chains(
                    data, "流年", year_stem=ys, birth_sihua=bsp)
                if afc.get("available") and afc.get("ji_chains"):
                    layer_lines.append(f"· 流年盘（{ys}）化忌连环：" + "；".join(
                        "→".join(c["names"]) for c in afc["ji_chains"][:2]))
            if layer_lines:
                rag_text += "\n\n【运限盘飞化链路·大限/流年】\n" + "\n".join(layer_lines)
        except Exception:
            pass

        # 3. 用户问题
        question_block = ""
        if question:
            question_block = f"\n\n【用户问题】{question}"

        # 4. 拼装最终 prompt
        return (
            main_ctx
            + rag_text
            + question_block
            + ZIWEI_ANALYSIS_INSTRUCTION
        )

    else:
        return f"数据：{j(data)}\n\n{question or '请分析以上数据。'}"


@router.post("/interpret", summary="通用AI解读 — 任意模块结果流式解读")
async def interpret(req: InterpretRequest, request: Request):
    """
    Universal LLM interpretation endpoint.
    Accepts any module's computed result and streams AI analysis.
    """
    cfg = _get_llm_config(request)
    await _normalize_agent_question(req, cfg, req.module)
    try:
        spec = evidence_profile(req.module)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    question = _interpret_reading_question(req, spec['name'])
    targets = route_question(question) if spec["id"] == "knowledge" else [spec["id"]]
    if len(targets) > 3:
        raise HTTPException(status_code=422, detail="请缩小到至多三个模块分别核对。")
    if spec["id"] == "bazi":
        chart, calculation = await run_in_threadpool(_recompute_evidence_chart, req.data)
    else:
        chart, calculation = await run_in_threadpool(recompute_context, req.module, req.data)
    calculation = {**calculation, 'reading_scope': req.reading_scope,
                   'reading_request': 'explicit' if (req.question or '').strip() else 'overview',
                   'section_title': (req.section_title or '').strip()}
    if req.selected_date is not None:
        selected = req.selected_date.isoformat()
        if calculation.get('status') != 'done' or not any(
            row.get('date') == selected for row in chart.get('all_days', []) if isinstance(row, dict)
        ):
            raise HTTPException(status_code=422, detail='所选日期不在本次已复算的月盘中，请重新排盘并选日。')
        calculation['selected_date'] = selected
    return _evidence_response(cfg, question, chart, calculation, module=req.module, related_modules=targets)

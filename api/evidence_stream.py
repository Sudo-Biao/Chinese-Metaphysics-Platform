"""SSE adapter: prepare -> generate privately -> check -> publish, with bounds."""
from __future__ import annotations

import asyncio
import json

from starlette.concurrency import run_in_threadpool

from core.consultation.evidence import (AnswerRejected, system_for, check_answer, fallback_answer,
                       prepare_evidence, prompt_for, public_packet, render_answer)
from core.consultation.modules import profile
from core.llm_protocol import PROVIDER_ERRORS
from core.consultation.answer_protocol import VERSION as ANCHORED_VERSION


def event(payload: dict) -> str:
    return "data: " + json.dumps(payload, ensure_ascii=False) + "\n\n"


async def collect_model(generator, *, max_characters: int = 48000) -> str:
    """Never leak a partial model answer, an API error, or an unfinished JSON."""
    buffer, pieces, total, completed = "", [], 0, False
    try:
        async for chunk in generator:
            if not isinstance(chunk, str):
                raise AnswerRejected("模型流格式无效")
            buffer += chunk
            if len(buffer) > max_characters * 2:
                raise AnswerRejected("模型响应超出限制")
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                if not line.startswith("data:"):
                    continue
                raw = line[5:].strip()
                if raw == "[DONE]":
                    completed = True
                    continue
                if not raw:
                    continue
                if completed:
                    raise AnswerRejected("完成标记之后仍有模型输出")
                try:
                    item = json.loads(raw)
                except ValueError:
                    raise AnswerRejected("模型流包含无效数据") from None
                if isinstance(item, dict) and item.get('error'):
                    code = item.get('error_code')
                    message = PROVIDER_ERRORS.get(code) if isinstance(code, str) else None
                    raise AnswerRejected(message or '模型服务未成功完成请求')
                if not isinstance(item, dict):
                    raise AnswerRejected("模型服务未成功完成请求")
                if "text" in item:
                    if not isinstance(item["text"], str):
                        raise AnswerRejected("模型文本格式无效")
                    total += len(item["text"])
                    if total > max_characters:
                        raise AnswerRejected("模型响应超出限制")
                    pieces.append(item["text"])
        if buffer.strip() or not completed:
            raise AnswerRejected("模型响应中断或缺少完成标记")
        result = "".join(pieces)
        if not result.strip():
            raise AnswerRejected("模型服务正常结束但没有返回答文；未生成可校验的结果，未自动重试")
        return result
    finally:
        if hasattr(generator, "aclose"):
            await generator.aclose()


async def evidence_stream(cfg: dict, question: str, chart: dict, calculation: dict,
                          model_stream, *, history: list | None = None, timeout_seconds: float = 90,
                          module: str = "bazi", related_modules: list[str] | None = None):
    spec = profile(module)
    yield event({"meta": {"evidence": {"schema_version": 3, "status": "preparing", "module": spec["id"], "scope": spec["name"] + "典籍解读",
        "steps": [{"name": "准备依据", "status": "running", "detail": "核对整书、版本和计算输入"}]}}})
    packet = await run_in_threadpool(prepare_evidence, question, chart, calculation=calculation, module=module, related_modules=related_modules)
    yield event({"meta": {"evidence": public_packet(packet)}})
    reason = None
    if packet["status"] != "ready":
        reason = "原典依据或计算输入尚不具备本次解读条件"
    elif not cfg.get("key"):
        reason = "未配置 AI 服务，已返回依据与计算记录"
    else:
        packet["steps"].append({"name": "组织回答", "status": "running", "detail": "先完成回答检查，再显示模型正文"})
        yield event({"meta": {"evidence": public_packet(packet)}})
        try:
            anchored = packet.get('schema_version', 2) >= 3
            stream = model_stream({**cfg, "structured_evidence": True}, system_for(module, anchored=anchored),
                [{"role": "user", "content": prompt_for(packet, question, history)}], 6000)
            raw = await asyncio.wait_for(collect_model(stream), timeout=timeout_seconds)
            claims = await run_in_threadpool(check_answer, raw, packet)
            packet["claims"] = claims
            packet["verification"] = {"status": "mechanical_checks_passed",
                "quote_matches": sum(c["kind"] == "quote" for c in claims),
                "paired_explanations": sum(c["kind"] == "explanation" for c in claims),
                "required_sections_present": True, "pair_semantics_verified": False,
                "protocol": ANCHORED_VERSION if anchored else "legacy-reading-v2",
                "quote_origin": "server_bound_spans" if anchored else "model_copy_exact_checked",
                "pair_invariants_checked": anchored,
                "reference_checks": len(claims), "semantic_review": "not_performed", "algorithm_verified": False}
            packet["status"] = "completed"
            packet["steps"][-1].update(status="done", detail="引用位置、文白字段与前提/例外/边界栏目检查通过；两种表达的完整语义一致性和专业判断仍待复核")
            text = render_answer(claims, packet)
        except AnswerRejected as exc:
            reason = str(exc)
        except asyncio.TimeoutError:
            reason = "模型生成超过本次时间预算"
        except Exception:
            reason = "模型服务或回答检查暂不可用"
    if reason:
        packet["status"] = "fallback"
        packet["verification"] = {"status": "not_published", "reason": reason,
            "semantic_review": "not_performed", "algorithm_verified": False}
        if packet["steps"][-1]["status"] == "running":
            packet["steps"][-1].update(status="failed", detail=reason)
        text = fallback_answer(packet, reason)
    yield event({"meta": {"evidence": public_packet(packet)}})
    for offset in range(0, len(text), 180):
        yield event({"text": text[offset:offset + 180]})
    yield "data: [DONE]\n\n"

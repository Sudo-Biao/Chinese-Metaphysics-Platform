"""Three bounded AI roles around server-owned calculation/evidence tools.

No raw draft is sent to the browser. Each module owns its prompts and evidence.
Transport failures never auto-retry. At most three localized corrections may be
used within nine total calls; a final independent review is always required.
"""
from __future__ import annotations

import asyncio
import json
from time import perf_counter
from uuid import uuid4

from starlette.concurrency import run_in_threadpool

from api.evidence_stream import collect_model, event
from core.consultation.agents import (
    VERSION, MAX_MODEL_CALLS, MAX_REVISIONS, intake_prompt, read_plan, fallback_focus, question_clauses, revision_prompt, validation_feedback,
    revision_targets, merge_revision,
    answer_view, compose_prompt, read_answer, review_prompt, read_review,
)
from core.consultation.module_agents import module_agent_set
from core.consultation.evidence import (
    AnswerRejected, POLICY, prepare_evidence, public_packet,
    render_answer, fallback_answer,
)
from core.consultation.modules import profile, route_question


def role_runtime(cfg, role, timeout_seconds):
    """Server-owned reasoning policy; never inherit it into a personal provider."""
    deep_reading = role.id != 'intake' and cfg.get('provider') == 'deepseek'
    reasoning = deep_reading and bool(cfg.get('agent_reasoning', cfg.get('consultation_reasoning', False)))
    model = (cfg.get('agent_model') or cfg['model']) if deep_reading and cfg.get('server_managed') else cfg['model']
    # Real Pro review exhausted all 16k completion tokens before visible JSON.
    # Thinking and the final result share max_tokens. Keep a finite, role-only
    # allowance, never auto-retry or publish an unfinished review.
    # https://api-docs.deepseek.com/api/create-chat-completion/
    extended_review = reasoning and role.id == 'review' and model == 'deepseek-v4-pro'
    # A real whole-result run used all 16k tokens on thinking plus a partial
    # answer (finish_reason=length). Reserve bounded output room for that task,
    # not for intake, translations, ordinary chat, or personal-provider defaults.
    # Direct questions can read whole specialist chapters too; they do not
    # necessarily carry the UI's overall-result marker. Budget by the actual
    # verified context, never by a client-supplied token override.
    long_primary_context = cfg.get('source_context_characters', 0) >= 12000
    extended_result = (reasoning and cfg.get('server_managed') and model == 'deepseek-v4-pro'
                       and role.id in ('compose', 'revise')
                       and (cfg.get('result_reading_scope') == 'overall' or long_primary_context))
    extended = extended_review or extended_result
    # Whole primary chapters + independent review can still be generating at
    # 240 seconds. DeepSeek documents keep-alive comments while requests queue;
    # network read timeout is an inactivity limit, not a generation deadline.
    # Give server-managed Pro roles a finite ten-minute wall budget, preserving
    # cancellation, idle/connect limits, call ceilings and zero network retries.
    # https://api-docs.deepseek.com/quick_start/rate_limit/
    professional = reasoning and cfg.get('server_managed') and model == 'deepseek-v4-pro'
    return {'model': model, 'reasoning': reasoning,
            'tokens': max(role.max_tokens, 32768 if extended else 16000) if reasoning else role.max_tokens,
            'deadline': max(timeout_seconds, 600 if professional else 360 if extended else 240) if reasoning else timeout_seconds}


async def heartbeat_stream(generator, *, interval=15):
    """Keep long reviews connected; cancelling a browser cancels the live role."""
    from contextlib import suppress
    pending = None
    try:
        while True:
            pending = asyncio.create_task(anext(generator))
            while True:
                done, _ = await asyncio.wait({pending}, timeout=interval)
                if done:
                    break
                yield ": keepalive\n\n"
            try:
                item = pending.result()
            except StopAsyncIteration:
                return
            pending = None
            yield item
    finally:
        if pending is not None and not pending.done():
            pending.cancel()
            with suppress(asyncio.CancelledError, StopAsyncIteration):
                await pending
        if hasattr(generator, 'aclose'):
            await generator.aclose()


def workflow_profile(module):
    definition = module_agent_set(module)
    return {"version": VERSION, "module": definition["id"], "module_name": definition["name"],
            "workflow_id": definition["version"], "max_model_calls": MAX_MODEL_CALLS, "revision_limit": MAX_REVISIONS,
            "automatic_retries": 0, "required_works": definition["required_works"],
            "agents": [{"id": key, "module_role": definition["id"] + "." + key,
                        "name": definition["roles"][key].name, "status": "pending"}
                       for key in ("intake", "compose", "review")],
            "expert_review": "not_performed"}


async def consultation_agent_stream(cfg, question, chart, calculation, model_stream, *,
                                    history=None, timeout_seconds=90, module="bazi", related_modules=None):
    spec = profile(module)
    definition = module_agent_set(module)
    INTAKE, COMPOSE, REVIEW, REVISE = [definition["roles"][key] for key in ("intake", "compose", "review", "revise")]
    workflow = {**workflow_profile(module), "model_calls": 0, "revisions": 0, "status": "running"}
    packet = {"schema_version": 3, "answer_format": "wenyan_then_plain", "run_id": uuid4().hex,
              "module": spec["id"], "scope": spec["name"] + "综合解答", "status": "preparing",
              "calculation": calculation, "sources": [], "rules": [], "facts": [], "steps": [],
              "limitations": [POLICY], "workflow": workflow,
              "verification": {"status": "not_run", "semantic_review": "not_performed", "algorithm_verified": False}}
    role_rows = {row["id"]: row for row in workflow["agents"]}
    step_rows = {}

    def start(role):
        if role.id not in role_rows:
            row = {"id": role.id, "module_role": spec["id"] + "." + role.id, "name": role.name, "status": "pending"}
            role_rows[role.id] = row
            workflow["agents"].insert(2, row)
        role_rows[role.id]["status"] = "running"
        role_rows[role.id]["attempts"] = role_rows[role.id].get("attempts", 0) + 1
        row = {"name": role.name, "status": "running", "detail": "处理中；未审答文不会显示"}
        step_rows[role.id] = row
        packet["steps"].append(row)

    def finish(role, detail):
        role_rows[role.id]["status"] = "done"
        step_rows[role.id].update(status="done", detail=detail)

    async def invoke(role, prompt):
        if workflow["model_calls"] >= MAX_MODEL_CALLS:
            raise AnswerRejected("已到达本模块解答调用上限")
        workflow["model_calls"] += 1
        started = perf_counter()
        try:
            context_characters = sum(len(s.get('context_original', '')) for s in packet.get('sources', []))
            runtime = role_runtime({**cfg, 'result_reading_scope': calculation.get('reading_scope'),
                                    'source_context_characters': context_characters}, role, timeout_seconds)
            stream = model_stream({**cfg, "model": runtime['model'], "structured_evidence": True, "agent_role": role.id,
                                  "agent_module": spec["id"], "agent_reasoning": runtime['reasoning']},
                                  role.system, [{"role": "user", "content": prompt}], runtime['tokens'])
            # Long primary-text reasoning has a bounded deadline and still
            # cancels immediately when the request is cancelled.
            return await asyncio.wait_for(collect_model(stream), timeout=runtime['deadline'])
        finally:
            role_rows[role.id]["elapsed_ms"] = round((perf_counter() - started) * 1000)

    yield event({"meta": {"evidence": public_packet(packet)}})
    reason = None
    intake_unavailable = None
    try:
        # Refuse an oversized batch before retrieval or any provider call; never omit overflow questions.
        baseline_focus = fallback_focus(question)
        if related_modules and any(profile(m)["id"] != spec["id"] for m in related_modules):
            raise AnswerRejected("不同模块必须分别运行专属解答流程，不能混用资料")
        if calculation.get("status") in ("failed", "mismatch"):
            raise AnswerRejected("计算输入未通过复核，请重新排盘后再解答")
        from core.consultation.question_binding import bind_result_question
        bound = await run_in_threadpool(bind_result_question, spec['id'], question, chart, calculation)
        packet.update(bound)
        facts = bound['facts']
        prompt = intake_prompt(question, spec["id"], facts, history)
        plan = None
        if cfg.get("key"):
            start(INTAKE)
            yield event({"meta": {"evidence": public_packet(packet)}})
            try:
                raw_plan = await invoke(INTAKE, prompt)
            except (AnswerRejected, asyncio.TimeoutError) as exc:
                from core.consultation.reading_intents import requested
                if calculation.get('status') != 'not_requested' or not requested(spec['id'], question):
                    raise
                # The provider is done for this request. Read the literal user
                # question locally; do not publish a draft or attempt a second call.
                intake_unavailable = str(exc) if isinstance(exc, AnswerRejected) else '本阶段模型调用超时'
                raw_plan = ''
            try:
                plan = read_plan(raw_plan, facts, original_question=question)
            except AnswerRejected:
                # Planning is an optional search optimization, not classical
                # evidence. Reject the entire malformed plan (including any
                # forged facts / foreign module) and keep the original request.
                plan = {'focus': baseline_focus,
                        'result_fact_ids': [], 'retrieval_queries': []}
                workflow['intake_status'] = 'original_question_fallback'
                role_rows[INTAKE.id]['status'] = 'limited'
                step_rows[INTAKE.id].update(status='limited', detail='梳理格式或原问对应不合要求，已丢弃改写，直接按完整原问题查书并解答；引用与独立复核不放宽')
                if intake_unavailable:
                    workflow['intake_status'] = 'provider_unavailable'
                    role_rows[INTAKE.id]['status'] = 'failed'
                    step_rows[INTAKE.id].update(status='failed', detail='模型未完成问题梳理；仅查本地原典，不再调用模型')
            else:
                finish(INTAKE, "已梳理关注点；原问题与已复算结果仍完整保留")
            workflow["focus"] = plan["focus"]
            workflow["result_fact_ids"] = plan["result_fact_ids"]
            workflow["retrieval_queries"] = plan.get("retrieval_queries", [])
            if plan.get("retrieval_note"):
                workflow["retrieval_note"] = plan["retrieval_note"]

        packet["steps"].append({"name": "准备完整典籍依据", "status": "running", "detail": "检索本地全书正文，核对本题的方法缺项"})
        yield event({"meta": {"evidence": public_packet(packet)}})
        prepared = await run_in_threadpool(prepare_evidence, question, chart, calculation=calculation,
            module=module, related_modules=[spec["id"]],
            retrieval_focus="；".join(q["question"] for q in plan["focus"]) if plan else "",
            retrieval_queries=plan.get("retrieval_queries", []) if plan else [], bound_results=bound,
            **({'reading_hints':plan['reading_candidates']} if plan and plan.get('reading_candidates') else {}))
        prepared["run_id"] = packet["run_id"]
        prepared["steps"] = [s for s in packet["steps"] if s in step_rows.values()] + prepared["steps"]
        packet = {**prepared, "workflow": workflow}
        if packet.get('focus_notice'):
            raise AnswerRejected(packet['focus_notice'])
        if intake_unavailable:
            raise AnswerRejected(intake_unavailable + '；本次没有生成或发布 AI 答文')
        if not cfg.get("key"):
            raise AnswerRejected("未配置 AI 服务，已返回原典依据与结果记录")
        if packet.get("research", {}).get("status") == "failed":
            raise AnswerRejected("正文检索或完整性检查失败，请先恢复资料核验")
        if any(source.get("evidence_module", spec["id"]) != spec["id"] for source in packet["sources"]):
            raise AnswerRejected("检测到其他模块的证据包，已停止混用；请分别运行模块解答")
        view = answer_view(packet)
        workflow["answer_mode"] = packet["answer_mode"] = view["answer_mode"]
        packet["facts"] = view["facts"]
        packet["status"] = "generating"
        start(COMPOSE)
        yield event({"meta": {"evidence": public_packet(packet)}})
        raw = await invoke(COMPOSE, compose_prompt(view, question, plan, history))
        workflow["review_attempts"] = []
        for attempt in range(MAX_REVISIONS + 1):
            feedback, claims = None, None
            try:
                claims = await run_in_threadpool(read_answer, raw, view)
            except AnswerRejected as exc:
                feedback = {"mechanical_error": str(exc), "field_checks": await run_in_threadpool(validation_feedback, raw, view)}
                failed_role = REVISE if attempt else COMPOSE
                role_rows[failed_role.id]["status"] = "needs_revision"
                step_rows[failed_role.id].update(status="limited", detail=str(exc))
            if feedback is None:
                if attempt:
                    finish(REVISE, "局部修订稿通过引用、结构和文白字段检查")
                finish(COMPOSE, "本模块解答已完成结构与引用检查；等待独立复核")
                start(REVIEW)
                yield event({"meta": {"evidence": public_packet(packet)}})
                review_input = review_prompt(view, question, plan, claims, history=history)
                raw_review = await invoke(REVIEW, review_input)
                try:
                    review_request = json.loads(review_input)
                    review = read_review(raw_review, plan, claims, expected_ticket=review_request['review_ticket'],
                                         targets=view.get('question_bindings',[]), record_targets=view.get('record_targets',[]),
                                         **({'meaning_targets':review_request['expected_meaning_bindings']} if review_request.get('expected_meaning_bindings') else {}))
                except AnswerRejected:
                    workflow["review"] = {"status":"invalid_receipt","reason":"审核回执不完整，或与本次题目、依据及答稿不符。"}
                    workflow["review_attempts"].append(workflow["review"])
                    raise
                workflow["review"] = review
                workflow["review_attempts"].append(review)
                if review["status"] == "passed":
                    break
                feedback = {"semantic_review": review}
                role_rows[REVIEW.id]["status"] = "needs_revision"
                step_rows[REVIEW.id].update(status="limited", detail="语义复核未通过，交回本模块局部修订")
            if attempt == MAX_REVISIONS or workflow['revisions'] >= MAX_REVISIONS or workflow['model_calls'] + 2 > MAX_MODEL_CALLS:
                raise AnswerRejected(feedback.get("mechanical_error") or "复核 Agent 发现依据、文白一致性或问题覆盖不足，本次答文未发布")
            feedback["repair_targets"] = revision_targets(feedback, claims)
            while True:
                # A malformed patch consumes the same finite revision budget.
                # Keep the prior draft intact and send the exact schema error;
                # never parse duplicate fields permissively or skip review.
                if workflow['revisions'] >= MAX_REVISIONS or workflow['model_calls'] + 2 > MAX_MODEL_CALLS:
                    raise AnswerRejected(feedback.get('patch_format_error') or feedback.get('mechanical_error') or '修订次数已用尽，未发布未审答文')
                workflow["revisions"] += 1
                start(REVISE)
                yield event({"meta": {"evidence": public_packet(packet)}})
                candidate = await invoke(REVISE, revision_prompt(view, question, plan, raw, feedback, history))
                try:
                    raw = merge_revision(raw, candidate, feedback["repair_targets"])
                    break
                except AnswerRejected as exc:
                    feedback['patch_format_error'] = str(exc)
                    role_rows[REVISE.id]['status'] = 'needs_revision'
                    step_rows[REVISE.id].update(status='limited', detail=str(exc))
        finish(REVIEW, "AI 已逐条辅助复核依据、文白一致性及问题覆盖；不等于专家审定")
        packet["claims"] = claims
        packet["verification"] = {"status": "mechanical_checks_passed", "protocol": VERSION,
            "question_audit": {"protocol":review["audit_protocol"], "receipt":review['receipt'], "run_id":packet["run_id"], "module":spec["id"],
                "status":"partial" if any(row["status"]=="limited_with_reason" for row in review["verified_links"]) else "answered",
                "links":review["verified_links"]},
            "quote_matches": sum(c["kind"] == "quote" for c in claims),
            "paired_explanations": sum(c["kind"] == "explanation" for c in claims),
            "reference_checks": len(claims), "required_sections_present": True,
            "pair_invariants_checked": True, "pair_semantics_verified": False,
            "pair_mode": "brief_summary_then_grounded_expansion",
            "quote_origin": "server_bound_spans", "semantic_review": "ai_review_passed",
            "expert_review": "not_performed", "algorithm_verified": False}
        packet["status"] = "completed"
        workflow["status"] = "completed"
        text = render_answer(claims, packet)
    except AnswerRejected as exc:
        reason = str(exc)
    except asyncio.TimeoutError:
        reason = "本阶段模型调用超时，未发布未完成答文；可稍后重新发起"
    except Exception:
        reason = "解答服务或资料检查暂不可用，未发布未审答文"

    if reason:
        packet.pop("claims", None)
        packet["status"] = "fallback"
        workflow["status"] = "not_published"
        packet["verification"] = {"status": "not_published", "reason": reason,
            "semantic_review": {"rejected":"ai_review_rejected","invalid_receipt":"ai_review_invalid_receipt"}.get(
                workflow.get("review", {}).get("status"), "not_performed"),
            "expert_review": "not_performed", "algorithm_verified": False}
        for row in workflow["agents"]:
            if row["status"] in ("running", "needs_revision"):
                row["status"] = "failed"
                step_rows[row["id"]].update(status="failed", detail=reason)
            elif row["status"] == "pending":
                row["status"] = "skipped"
        for row in packet["steps"]:
            if row["status"] == "running":
                row.update(status="failed", detail=reason)
        from core.consultation.reading_witnesses import editorial_guide
        if packet.get('required_meanings') and (guide := editorial_guide(packet)):
            packet['reading_guide'] = guide
        elif (spec["id"] in ("knowledge","sanqing","agent","yijing") and (calculation or {}).get("status")=="not_requested"
                and packet.get("research", {}).get("status")=="bounded_search_completed"):
            from core.consultation.reading_guides import reading_guide
            from knowledge.corpus.book_library import BookLibrary
            from sqlite3 import DatabaseError
            try:
                guide = await run_in_threadpool(reading_guide, spec["id"], question, BookLibrary())
            except (DatabaseError, ValueError, OSError):
                guide = None  # No verified reader bytes: leave only the existing source locators.
            if guide: packet["reading_guide"] = guide
        text = fallback_answer(packet, reason)
    yield event({"meta": {"evidence": public_packet(packet)}})
    for offset in range(0, len(text), 180):
        yield event({"text": text[offset:offset + 180]})
    yield "data: [DONE]\n\n"


async def modular_consultation_stream(cfg, question, chart, calculation, model_stream, *,
                                      history=None, module="bazi", related_modules=None,
                                      timeout_seconds=90, module_contexts=None):
    """Pool transport inside one request, retaining isolated specialist runs."""
    from contextlib import aclosing
    import httpx
    async def run(scoped_cfg):
        async with aclosing(_modular_consultation_stream(scoped_cfg, question, chart, calculation, model_stream,
                history=history, module=module, related_modules=related_modules,
                timeout_seconds=timeout_seconds, module_contexts=module_contexts)) as stream:
            async for chunk in stream:
                yield chunk
    if cfg.get('key') and cfg.get('provider') in ('deepseek', 'openai', 'moonshot'):
        read_timeout = 240 if cfg.get('agent_reasoning', cfg.get('consultation_reasoning', False)) else 90
        async with httpx.AsyncClient(timeout=httpx.Timeout(read_timeout, connect=20, write=60, pool=10),
                limits=httpx.Limits(max_connections=3, max_keepalive_connections=2, keepalive_expiry=120)) as client:
            async with aclosing(run({**cfg, '_workflow_http_client': client})) as stream:
                async for chunk in stream:
                    yield chunk
    else:
        async with aclosing(run(cfg)) as stream:
            async for chunk in stream:
                yield chunk


def _module_questions(question,targets):
    """Only separate unambiguous single-school questions; keep comparisons and shared conditions intact."""
    shared={t:question for t in targets}
    items=question_clauses(question)
    if len(items)<2 or len(targets)<2:return shared
    owned={t:[] for t in targets}
    for item in items:
        owners=route_question(item)
        # 'knowledge' is also the default for an unassigned/shared clause.
        if len(owners)!=1 or owners[0]=='knowledge' or owners[0] not in owned:return shared
        owned[owners[0]].append(item)
    if not all(owned.values()):return shared
    return {t:' '.join(qs) for t,qs in owned.items()}


async def _modular_consultation_stream(cfg, question, chart, calculation, model_stream, *,
                                       history=None, module="bazi", related_modules=None,
                                       timeout_seconds=90, module_contexts=None):
    """Dispatch separate specialist runs; never synthesize cross-school verdicts."""
    targets = list(dict.fromkeys(profile(value)["id"] for value in (related_modules or [module])))
    if not 1 <= len(targets) <= 3:
        raise ValueError("一次只能分别解答一至三个模块")
    if len(targets) == 1:
        selected_chart, selected_calculation = (module_contexts or {}).get(targets[0], (chart, calculation))
        async for chunk in consultation_agent_stream(cfg, question, selected_chart, selected_calculation, model_stream,
                history=history, module=targets[0], timeout_seconds=timeout_seconds):
            yield chunk
        return
    envelope = {"schema_version": 4, "run_id": uuid4().hex, "module": "comparison", "status": "preparing",
                "scope": "跨模块分别解答", "module_runs": [], "sources": [], "facts": [], "rules": [], "steps": [],
                "limitations": ["各模块使用自己的结果、专书和复核机制；不融合不同流派规则或给出统一吉凶。"]}
    yield event({"meta": {"evidence": envelope}})
    all_text = []
    assignments = _module_questions(question,targets)
    for target in targets:
        own_chart, own_state = (module_contexts or {}).get(target, (chart, calculation) if target == profile(module)["id"]
            else ({}, {"origin": "none", "status": "not_requested", "note": "本分项未附个人排盘，仅讨论本模块所问。"}))
        envelope["module_runs"].append({"module": target, "status": "preparing"})
        text_parts = []
        own_question = assignments[target]
        if own_question!=question:
            own_state = {**own_state, "parent_question_context":question,
                         "scope_note":"比较题的原话仅作语境，本模块只负责分派的子问。"}
        async for chunk in consultation_agent_stream(cfg, own_question, own_chart, own_state, model_stream,
                history=history, module=target, timeout_seconds=timeout_seconds):
            for line in chunk.splitlines():
                if not line.startswith("data: ") or line[6:] == "[DONE]":
                    continue
                data = json.loads(line[6:])
                if data.get("meta", {}).get("evidence"):
                    envelope["module_runs"][-1] = data["meta"]["evidence"]
                    yield event({"meta": {"evidence": envelope}})
                if isinstance(data.get("text"), str): text_parts.append(data["text"])
        envelope["module_runs"][-1]["display_text"] = "".join(text_parts)
        all_text.append("【" + profile(target)["name"] + " · 独立解答】\n" + "".join(text_parts))
    completed = sum(run["status"] == "completed" for run in envelope["module_runs"])
    envelope["status"] = "completed" if completed == len(targets) else "partial" if completed else "fallback"
    envelope["verification"] = {"status": "separate_module_reviews", "expert_review": "not_performed", "algorithm_verified": False}
    yield event({"meta": {"evidence": envelope}})
    rendered = "\n\n".join(all_text)
    for offset in range(0, len(rendered), 180):
        yield event({"text": rendered[offset:offset + 180]})
    yield "data: [DONE]\n\n"

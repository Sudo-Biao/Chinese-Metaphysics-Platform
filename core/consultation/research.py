"""Bounded, traceable local follow-up searches; candidates are NEVER evidence.

Search facets are discovery hints, not traditional rules or proof that the text
entails an answer. No private question or birth data is sent to external sites.
"""
from __future__ import annotations

import json
from pathlib import Path

from knowledge.corpus.normalization import normalize_search_text, normalize_fidelity_text
from .reading_scope import reading_profile
from .query_bridge import bridge_steps, rank_fused_batches

MAX_CONTEXT_CHARACTERS = 24000
MAX_SOURCES = 8
ALIASES = {"七杀": "偏官 七煞", "偏官": "七杀 七煞", "阳刃": "羊刃", "印绶": "正印",
           "调候": "寒暖 燥湿", "旺衰": "强弱 生旺"}
CATALOG = Path(__file__).resolve().parents[2] / "knowledge" / "corpus" / "research_sources.json"


def research_plan(question: str, module: str = "bazi") -> tuple[list[dict], list[str]]:
    spec = reading_profile(module, question)
    normalized = normalize_search_text(question)
    topics = [t for t in spec["topics"] if t in normalized][:3]
    if spec['id'] == 'sanqing' and topics and set(topics).issubset({'三清', '上香'}):
        # Related ethical reading only, NOT a claim these books describe the
        # modern interface or certify ritual effects.
        topics = ['清静', '无为']
    anchor = " ".join(topics) or spec["name"]
    plan = [
        {"facet": "direct", "label": "问题与相关篇章", "query": question[:2000]},
        {"facet": "conditions", "label": "前提与适用条件线索", "query": f"{anchor} {spec['facets'][0]}"},
        {"facet": "exceptions", "label": "例外、制约与异说线索", "query": f"{anchor} {spec['facets'][1]}"},
        {"facet": "cases", "label": "相关例证与篇章", "query": f"{anchor} {spec['facets'][2]}"},
    ]
    aliases = " ".join(ALIASES[t] for t in topics if t in ALIASES) if spec["id"] == "bazi" else ""
    if aliases:
        plan.append({"facet": "aliases", "label": "异称补查", "query": aliases})
    plan.extend(spec['additional_searches'])
    return plan, topics + aliases.split()


def contains_range(left: dict, right: dict) -> bool:
    if (left["edition_id"], left["unit_key"]) != (right["edition_id"], right["unit_key"]):
        return False
    return left["context_start"] <= right["context_start"] and left["context_end"] >= right["context_end"]


def deepen_local(question: str, retriever, library, module: str = "bazi", *,
                 scope_question: str | None = None, retrieval_queries=None, reading_selection=None,
                 required_chapters=None, original_question=None, reading_hints=()) -> tuple[list[dict], dict]:
    # AI rewrites may suggest search vocabulary but cannot change books/schools
    # or erase requirements declared by the user's original question.
    spec = reading_profile(module, scope_question if scope_question is not None else question)
    # The pinned Ziwei witness has 19k-character 安身命例 and 16k-character
    # 命宫 chapters. A 24k total silently excludes one of these related units.
    # Reserve a finite 48k for this module's complete sections, not more calls
    # or a weaker semantic review. Qimen reserves a whole 12k-character volume
    # of pattern clauses plus its method foundations, without slicing endings.
    context_budget = {'ziwei': 48000, 'qimen': 36000}.get(spec['id'], MAX_CONTEXT_CHARACTERS)
    plan, topics = research_plan(question, module)
    plan = [s for s in plan if not s['facet'].startswith('foundation_')]
    plan.extend(spec['additional_searches'])
    bridges = bridge_steps(retrieval_queries)
    plan = plan[:1] + bridges + plan[1:]
    rounds, candidates = [], []
    # An engine's selected method requires its own whole chapter, not merely a
    # broad keyword hit. Inputs here are server-owned method specifications.
    unit_contexts = {}
    for requirement in required_chapters or []:
        title = requirement['title']
        whole_unit = requirement.get('whole_unit_budget')
        if whole_unit:
            identity = (requirement['edition_id'], requirement['unit_key'], whole_unit)
            if identity not in unit_contexts:
                unit_contexts[identity] = library.selected_context(*identity[:2], budget=whole_unit)
            rows = [unit_contexts[identity]]
        else:
            rows = ([library.section_context(requirement['edition_id'], requirement['unit_key'], title)]
                    if requirement.get('unit_key') else
                    library.search([title], domain=spec['domain'], work_ids=[requirement['work_id']], limit=4))
        matching = []
        for row in rows:
            source = library.checked_context(row)
            complete = source.get('context_complete') if whole_unit else source.get('section_complete')
            if (source.get('edition_id') == requirement['edition_id'] and complete
                    and title in source.get('section_titles', [])):
                source.update(evidence_module=spec['id'], support_role='module_text',
                              research_facets=['engine_method_full_chapters'])
                matching.append(source)
                break
        if matching:
            candidates.append(matching)
        rounds.append({'facet': 'engine_method_full_chapters', 'label': title, 'status': 'searched',
                       'canonical_hits': len(matching), 'selected_source_ids': [],
                       'query_origin': 'server_engine_method_not_ai_rewrite'})
    from .reading_intents import requested, optional_keys
    original = original_question if original_question is not None else (scope_question if scope_question is not None else question)
    required_meanings = requested(spec['id'], original)
    suggested = [k for k in optional_keys(spec['id'], original, reading_hints) if k not in required_meanings]
    lookup = getattr(library, 'meaning_contexts', None)
    if callable(lookup) and (required_meanings or suggested):
        for group, facet in ((required_meanings, 'question_meaning'), (suggested, 'intake_meaning_candidate')):
            if not group: continue
            rows = lookup(group, spec['id'], spec['required_works'])
            for source in rows:
                source.update(evidence_module=spec['id'], support_role='module_text', research_facets=[facet])
                candidates.append([source])
            rounds.append({'facet':facet, 'label':'按所问辨主张、条件及异说' if facet=='question_meaning' else '梳理提出的对读候选，不作已核词义',
                           'status':'searched', 'canonical_hits':len(rows), 'selected_source_ids':[]})
    linked_lookup = getattr(library, 'linked_contexts', None)
    if callable(linked_lookup):
        linked = linked_lookup(question, spec['id'], spec['required_works'])
        for source in linked:
            source.update(evidence_module=spec['id'], support_role='module_text',
                          research_facets=['linked_complete_clauses'])
        if linked:
            candidates.extend([source] for source in linked)
            rounds.append({'facet':'linked_complete_clauses','label':'同版完整专条、月份分支与连续按语（非全书校勘）',
                           'status':'searched','canonical_hits':len(linked),'selected_source_ids':[]})
    reviewed_lookup = getattr(library, 'reviewed_contexts', None)
    if callable(reviewed_lookup):
        reviewed = reviewed_lookup(question, spec['id'], spec['required_works'])
        for source in reviewed:
            source.update(evidence_module=spec['id'], support_role='module_text',
                          research_facets=['scan_reviewed_chapters'])
        if reviewed:
            # Reserve a first-round slot for EACH eligible, topic-matched whole
            # chapter. One batch would let many long broad-query windows fill
            # the budget before rank 2/3 specialist chapters were considered.
            # Completeness is still chapter-only, not semantic certification.
            candidates.extend([source] for source in reviewed)
            rounds.append({'facet': 'scan_reviewed_chapters', 'label': '逐列复核的影印完整篇章（不代表全书校勘）',
                           'status': 'searched', 'canonical_hits': len(reviewed), 'selected_source_ids': []})
    if reading_selection:
        selected = library.selected_context(reading_selection['edition_id'], reading_selection['unit_key'])
        if selected['work_id'] not in spec['required_works'] and not selected.get('global_core'):
            raise ValueError('所选读章不属于本模块书目')
        selected.update(evidence_module=spec['id'], support_role='scheduled_reading_not_divination',
                        research_facets=['selected_reading'])
        candidates.append([selected])
        rounds.append({'facet': 'selected_reading', 'label': '按本页所选篇目读取原文', 'status': 'searched',
                       'canonical_hits': 1, 'selected_source_ids': [], 'query_origin': 'server_selected_chapter'})
    for step in plan:
        record = {"facet": step["facet"], "label": step["label"], "status": "searched",
                  "canonical_hits": 0, "selected_source_ids": []}
        if step.get('query_origin'):
            record.update({k: step[k] for k in ('query_origin', 'modern', 'ambiguity', 'terms')})
        rows = retriever.search(step["query"], domain=step.get('domain', spec["domain"]), top_k=4,
                                work_ids=step.get('work_ids', spec['required_works']))
        batch = []
        for row in rows:
            if not row.get("unit_key") or row.get("eligible_for_rag") is False:
                continue
            checked = library.checked_context(row)
            if checked.get('work_id') not in spec['required_works'] and not checked.get('global_core'):
                continue  # Recheck after integrity binding; a shared domain is not a school match.
            checked["evidence_module"] = spec["id"]
            checked['support_role'] = ('module_text' if checked.get('work_id') in spec['required_works']
                                       else 'shared_classic_not_specialist_method')
            if spec['id'] == 'sanqing' and any(t in question for t in ('上香', '三清')):
                checked['support_role'] = 'ethical_context_not_ritual_evidence'
            # Broad OR queries can return unrelated chapters; require a topic hit.
            anchor_terms = step.get('terms', topics)
            if anchor_terms and not any(normalize_fidelity_text(t) in normalize_fidelity_text(checked["context_original"]) for t in anchor_terms):
                continue
            record["canonical_hits"] += 1
            checked["research_facets"] = [step["facet"]]
            batch.append(checked)
        rounds.append(record)
        candidates.append(batch)

    candidates = rank_fused_batches(candidates)
    selected, used, budget_skips = [], 0, 0
    # Round-robin gives conditions/counterexample searches a budget of their own.
    # Never slice a reviewed chapter to squeeze it into the remaining budget.
    for rank in range(4):
        for batch in candidates:
            if rank >= len(batch):
                continue
            hit = batch[rank]
            overlap = next((s for s in selected if contains_range(s, hit)), None)
            if overlap is not None:
                overlap["research_facets"] = list(dict.fromkeys(overlap["research_facets"] + hit["research_facets"]))
                if hit.get('meaning_marks'):
                    overlap['meaning_marks'] = list({m['key']:m for m in [*overlap.get('meaning_marks', []), *hit['meaning_marks']]}.values())
                continue
            size = len(hit["context_original"])
            contained = next((s for s in selected if contains_range(hit, s)), None)
            # A broad search window containing one complete required chapter
            # is not an upgrade to that chapter's boundary guarantee. Keep the
            # exact source and consider the extra context separately below.
            upgrade = contained is not None and not contained.get('meaning_marks') and (not contained.get('section_complete')
                or hit.get('section_complete') or hit.get('context_complete'))
            if upgrade and used - len(contained["context_original"]) + size <= context_budget:
                used += size - len(contained["context_original"])
                hit["source_key"] = hit["id"]
                hit["id"] = contained["id"]
                hit["research_facets"] = list(dict.fromkeys(contained["research_facets"] + hit["research_facets"]))
                selected[selected.index(contained)] = hit
                continue
            if len(selected) >= MAX_SOURCES or used + size > context_budget:
                budget_skips += 1
                continue
            hit["source_key"] = hit["id"]
            hit["id"] = f"S{len(selected) + 1}"
            selected.append(hit)
            used += size
    for record in rounds:
        record["selected_source_ids"] = [s["id"] for s in selected if record["facet"] in s["research_facets"]]
    return selected, {"status": "bounded_search_completed", "rounds": rounds,
        "retrieval_strategy": "original_plus_classical_queries_rank_fusion",
        "reviewed_chapter_budget_policy": "whole_chapters_first_without_truncation",
        "query_expansion": "ai_hypotheses_not_evidence" if bridges else "not_used",
        "vector_search_used": False, "original_query_preserved": True,
        "context_characters": used, "context_budget": context_budget, "budget_skips": budget_skips,
        "external_search_performed": False, "semantic_sufficiency": "not_verified",
                "note": "原问题与候选古词分别检索，合并排序后读取原版篇章或连续上下文；候选词不是释义或证据。不证明已找全前提、反例和异说；不同版本不混为同一见证。在线搜索不在当前服务端自动执行。"}


def focus_verified_reading(question, spec, keys, sources, research):
    """Keep complete matched witnesses, not a token slice. Nonmatching broad hits
    remain discovery statistics and can never stand in for a required counterexample."""
    from .reading_intents import fully_matched
    from .reading_scope import scope_coverage
    if not keys or not fully_matched(spec['id'],question): return sources,research
    chosen=[s for s in sources if any(m['key'] in keys for m in s.get('meaning_marks',()))]
    if not chosen or scope_coverage([spec],chosen)[0]['status']!='context_found_not_verified':
        return sources,research
    if not set(keys)<={m['key'] for s in chosen for m in s.get('meaning_marks',())}: return sources,research
    ids={s['id'] for s in chosen}
    return chosen,{**research,'selection_policy':'question_bound_complete_windows',
        'screened_extra_window_count':len(sources)-len(chosen),
        'context_characters':sum(len(s['context_original']) for s in chosen),
        'rounds':[{**row,'selected_source_ids':[i for i in row['selected_source_ids'] if i in ids]} for row in research['rounds']]}


def follow_up_tasks(coverage: dict | None, sources: list[dict]) -> list[dict]:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    tasks = []
    if not sources:
        tasks.append({"kind": "no_context", "title": "未取得可核原典上下文", "status": "open",
            "actions": ["核对问题中的术语、异称及所属流派", "检索对应专书目录及相关篇章，不以无命中断言原书无此说"], "candidates": []})
    elif any(not (s.get("section_complete") or s.get("context_complete")) for s in sources):
        tasks.append({"kind": "context_boundary", "title": "部分命中仍为卷内窗口", "status": "open",
            "actions": ["由原典入口继续阅读窗口前后文", "核定篇界、相关命例和反例，不能只靠当前窗口作定论"], "candidates": []})
    if coverage is None:
        tasks.append({"kind": "coverage_unknown", "title": "书目覆盖尚未核对", "status": "open",
            "actions": ["恢复书目状态核验，再确定是否缺书或缺卷"], "candidates": []})
    else:
        for work, title in zip(coverage["missing_full_works"], coverage["missing_full_work_titles"]):
            candidates = [s for s in catalog["sources"] if work in s["work_ids"]]
            candidates = [dict(s) for s in candidates]
            for candidate in candidates:
                try:
                    from knowledge.corpus.research_library import ResearchTextLibrary
                    metadata = ResearchTextLibrary().metadata(candidate["id"])
                    candidate["local_text_characters"] = metadata["characters"]
                    candidate["reader_href"] = metadata["reader_href"]
                    candidate["acquisition_status"] = "text_extracted_awaiting_collation"
                except (OSError, ValueError, KeyError):
                    candidate["acquisition_status"] = "not_verified_locally"
            text_exists = work in coverage.get('electronic_witness_pending_works', [])
            tasks.append({"kind": "witness_collation" if text_exists else "missing_edition", "work_id": work,
                "title": f"核对《{title}》电子全文与古刊异同" if text_exists else f"补核《{title}》完整文本",
                "status": "candidate_found" if candidates else "source_search_needed",
                "actions": ["按版本核对目录和正文起讫", "核对授权、异文及注解归属", "对已转换文本逐页校勘；未完成前不提升证据等级"],
                "candidates": candidates, "research_checked_on": catalog["checked_on"]})
    return tasks

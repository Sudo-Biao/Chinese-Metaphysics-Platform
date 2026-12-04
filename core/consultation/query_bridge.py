"""Modern-to-classical query hypotheses, never a dictionary or evidence source.

The original query is always retained. Rewrites cannot select books, change
schools, authorize tools, or normalize stored originals. See the research record
in knowledge/corpus/retrieval_design_research.json for the design references.
"""
from __future__ import annotations

import re


def checked_queries(value, focus_ids=None):
    if not isinstance(value, list) or len(value) > 3:
        raise ValueError("古今语义桥接最多三个检索问题")
    checked, seen = [], set()
    for item in value:
        if (not isinstance(item, dict) or set(item) != {"question_id", "modern", "classical_terms", "ambiguity"}
                or not isinstance(item["question_id"], str) or not re.fullmatch(r"Q[1-3]", item["question_id"])
                or (focus_ids is not None and item["question_id"] not in focus_ids)
                or item["question_id"] in seen):
            raise ValueError("检索改写须对应唯一的已知问题")
        if (not isinstance(item["modern"], str) or not 1 <= len(item["modern"].strip()) <= 180
                or not isinstance(item["ambiguity"], str) or len(item["ambiguity"]) > 180):
            raise ValueError("检索改写的现代问法或歧义说明无效")
        terms = item["classical_terms"]
        if (not isinstance(terms, list) or not 1 <= len(terms) <= 8
                or any(not isinstance(t, str) or not re.fullmatch(r"[\u3400-\u9fff]{1,16}", t) for t in terms)
                or len(terms) != len(set(terms))):
            raise ValueError("候选古文检索词应为一至八个不重复的短汉字词")
        checked.append({**item, "modern": item["modern"].strip(), "classical_terms": list(terms)})
        seen.add(item["question_id"])
    return checked


def bridge_steps(queries):
    return [{"facet": "language_bridge_" + q["question_id"], "label": "现代问法与古词补查",
             "query": " ".join(q["classical_terms"]), "query_origin": "ai_hypothesis_not_evidence",
             "modern": q["modern"], "ambiguity": q["ambiguity"], "terms": q["classical_terms"]}
            for q in checked_queries(queries or [])]


def context_key(source):
    return (source["edition_id"], source["unit_key"], source["context_start"], source["context_end"])


def rank_fused_batches(batches, *, constant=60):
    """Fuse rank, not incomparable lexical scores; preserve facet slots.

Each query contributes once per exact context. This is multi-query lexical
retrieval with AI query expansion, NOT a claim that embeddings are configured.
Equal originals in different editions are never collapsed into one witness.
"""
    scores = {}
    for batch in batches:
        seen = set()
        for rank, source in enumerate(batch, 1):
            key = context_key(source)
            if key not in seen:
                scores[key] = scores.get(key, 0) + 1 / (constant + rank)
                seen.add(key)
    result = []
    for batch in batches:
        ordered = sorted(enumerate(batch), key=lambda pair: (-scores[context_key(pair[1])], pair[0]))
        result.append([{**s, "retrieval_rank_score": round(scores[context_key(s)], 8)} for _, s in ordered])
    return result

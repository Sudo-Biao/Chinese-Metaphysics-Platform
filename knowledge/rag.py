"""
knowledge/rag.py
================
BM25 + jieba Knowledge RAG Engine.

Replaces static prompt-injection with semantic retrieval:
every LLM call now gets the TOP-K most relevant classical
passages for the specific question, rather than fixed snippets.

Usage:
    from knowledge.rag import ClassicalRAG
    rag = ClassicalRAG()                        # auto-indexes on first call
    chunks = rag.search("日主强弱用神", top_k=5)
    context = rag.format_context(chunks)        # ready for LLM prompt
"""
from __future__ import annotations
import importlib, pkgutil
from typing import List, Dict, Tuple, Any, Optional

_rag_instance: Optional["ClassicalRAG"] = None


class ClassicalRAG:
    """
    Lightweight BM25-based RAG over the classical text knowledge base.
    Tokenises with jieba (Chinese word segmentation).
    Thread-safe read after build; build is done once at startup.
    """

    def __init__(self):
        self._corpus: List[Tuple[str, str]] = []   # [(doc_id, text), ...]
        self._bm25 = None
        self._built = False
        self.build_warnings: List[str] = []

    # ── Build index ──────────────────────────────────────────────────────────

    def build(self) -> None:
        """Harvest all knowledge modules and build the BM25 index."""
        import knowledge as _kb_pkg
        import jieba
        from rank_bm25 import BM25Okapi

        jieba.setLogLevel("ERROR")

        corpus: List[Tuple[str, str]] = []
        seen: set = set()

        def harvest(obj: Any, prefix: str, depth: int = 0) -> None:
            if depth > 5:
                return
            if isinstance(obj, str):
                text = obj.strip()
                if len(text) >= 20 and text not in seen:
                    seen.add(text)
                    corpus.append((prefix, text))
            elif isinstance(obj, dict):
                for k, v in obj.items():
                    harvest(v, f"{prefix}.{k}", depth + 1)
            elif isinstance(obj, (list, tuple)):
                for i, v in enumerate(obj):
                    if isinstance(v, str):
                        harvest(v, f"{prefix}[{i}]", depth + 1)
                    else:
                        harvest(v, prefix, depth + 1)

        for info in pkgutil.iter_modules(_kb_pkg.__path__):
            if info.name in ("rag", "manager"):
                continue
            try:
                mod = importlib.import_module(f"knowledge.{info.name}")
                # Check for explicit chunk generator (e.g. get_all_deep_chunks)
                chunk_fn = getattr(mod, "get_all_deep_chunks", None)
                if callable(chunk_fn):
                    for chunk in chunk_fn():
                        text = chunk.get("content", "").strip()
                        if text and text not in seen:
                            seen.add(text)
                            corpus.append((chunk.get("source", info.name), text))
                # Also harvest raw module attributes
                for attr in dir(mod):
                    if attr.startswith("_"):
                        continue
                    val = getattr(mod, attr)
                    if isinstance(val, (str, dict, list)):
                        harvest(val, f"{info.name}.{attr}")
            except Exception as exc:
                self.build_warnings.append(f"knowledge.{info.name}: {type(exc).__name__}: {exc}")

        self._corpus = corpus
        tokenized = [list(jieba.cut(text)) for _, text in corpus]
        self._bm25 = BM25Okapi(tokenized)
        self._built = True

    def _ensure_built(self) -> None:
        if not self._built:
            self.build()

    # ── Search ───────────────────────────────────────────────────────────────

    def search(
        self,
        query: str,
        top_k: int = 6,
        min_score: float = 1.0,
        exclude_prefix: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Return top_k most relevant classical text chunks for the query.

        Each result: { "id": str, "text": str, "score": float }
        """
        self._ensure_built()
        import jieba
        import numpy as np

        jieba.setLogLevel("ERROR")

        # ── Synonym expansion for classical metaphysics terms ──────────────
        _SYNONYMS: Dict[str, List[str]] = {
            "用神":    ["用神", "喜用", "取用", "忌神", "调候"],
            "格局":    ["格局", "格", "正格", "变格", "外格"],
            "日主":    ["日主", "日干", "日元", "我"],
            "四化":    ["四化", "飞化", "化禄", "化权", "化科", "化忌"],
            "飞星":    ["飞星", "紫白", "九星", "年飞星", "流年飞星"],
            "六爻":    ["六爻", "纳甲", "卜筮", "摇卦"],
            "用神取法":["用神", "取用", "用神取法", "用神喜忌"],
            "世爻":    ["世爻", "世", "世应"],
            "应爻":    ["应爻", "应", "世应"],
            "旺相":    ["旺相", "旺衰", "当令", "得令", "失令"],
            "空亡":    ["空亡", "旬空", "截空"],
            "大限":    ["大限", "小限", "大运", "流年", "运程"],
            "三方":    ["三方四正", "三合", "命迁财官"],
            "真太阳时":["真太阳时", "地方时", "经度修正"],
            "调候":    ["调候", "调候用神", "穷通宝鉴"],
            "伏吟":    ["伏吟", "反伏吟", "反吟"],
        }

        # Expand query terms
        expanded_queries = [query]
        query_lower = query
        for key, synonyms in _SYNONYMS.items():
            if key in query_lower:
                expanded_queries.append(" ".join(synonyms))

        # Multi-query BM25: take element-wise max across all query expansions
        scores = None
        for eq in expanded_queries[:3]:  # cap at 3 expansions
            tokens = [t for t in jieba.cut(eq) if len(t) > 1]
            if not tokens:
                tokens = list(jieba.cut(eq))
            eq_scores = self._bm25.get_scores(tokens)
            if scores is None:
                scores = eq_scores
            else:
                scores = np.maximum(scores, eq_scores)

        if scores is None:
            scores = [0.0] * len(self._corpus)

        # 精确词加权：BM25 分词可能把“世爻空亡”等复合命理词拆散，导致泛论排在
        # 直接回答之前。对查询中实际出现于正文的词加分，保证“先答所问”。
        exact_terms = {t for t in jieba.cut(query) if len(t.strip()) >= 2}
        if exact_terms:
            scores = list(scores)
            for idx, (_, text) in enumerate(self._corpus):
                scores[idx] += sum(4.0 for term in exact_terms if term in text)

        # Build sorted results
        indexed = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)
        results = []
        for idx, score in indexed:
            if score < min_score:
                break
            if len(results) >= top_k:
                break
            doc_id, text = self._corpus[idx]
            if exclude_prefix and any(doc_id.startswith(p) for p in exclude_prefix):
                continue
            is_sourced = ".source" in doc_id or "出处" in doc_id or "《" in text
            results.append({
                "id": doc_id,
                "text": text,
                "score": round(float(score), 2),
                "provenance": {
                    "locator": doc_id,
                    "kind": "attributed_text" if is_sourced else "modern_summary",
                    "verified_against_edition": False,
                },
            })

        return results

    def format_context(
        self,
        chunks: List[Dict[str, Any]],
        header: str = "【相关知识（含古籍摘录与现代整理）】",
    ) -> str:
        """Format retrieved chunks into a prompt-ready string."""
        if not chunks:
            return ""
        lines = [header]
        for i, c in enumerate(chunks, 1):
            # Extract module/section name for attribution
            parts = c["id"].split(".")
            section = ".".join(parts[:2]) if len(parts) >= 2 else c["id"]
            kind = (c.get("provenance") or {}).get("kind", "modern_summary")
            label = "有出处字段" if kind == "attributed_text" else "现代整理"
            lines.append(f"{i}. [{label}·{section}] {c['text']}")
        lines.append("注：检索标注仅说明代码中的来源字段；未经版本、卷章和页码核对者，不视为校勘本原文。")
        return "\n".join(lines)

    def search_and_format(
        self,
        query: str,
        top_k: int = 6,
        header: str = "【相关知识（含古籍摘录与现代整理）】",
        *, domain: str | None = None,
    ) -> str:
        """Convenience: search + format in one call."""
        verified_context = ""
        try:
            from knowledge.corpus.retrieval import CorpusEvidenceRetriever
            verified_context = CorpusEvidenceRetriever().search_and_format(
                query, domain=domain, top_k=min(top_k, 4), header="【古籍原文证据·版本化语料库】"
            )
        except Exception as exc:
            self.build_warnings.append(f"corpus retrieval: {type(exc).__name__}: {exc}")
            verified_context = "【原典检索状态：失败】\n本次无法核对版本化原典。回答必须说明这一限制，不能把下面的项目整理冒充已核原文或声称已经通读全本。"
        if not verified_context:
            verified_context = "【原典检索状态：未检得】\n本次未取得可用原典证据，不代表原书没有相关论述；不能用项目整理补造原文。"
        chunks = self.search(query, top_k=top_k)
        legacy_context = self.format_context(chunks, header=header)
        if legacy_context:
            legacy_context = "【次级参考：项目整理，不是完整原典】\n" + legacy_context
            legacy_context += "\n使用次序：先核对版本化全书原文与前后文，再使用本节辅助解释。整理内容与原典不合时明确指出，不能改写原典来迁就整理。"
        return "\n\n".join(part for part in (verified_context, legacy_context) if part)

    @property
    def corpus_size(self) -> int:
        self._ensure_built()
        return len(self._corpus)


# ── Singleton accessor ────────────────────────────────────────────────────────

def get_rag() -> ClassicalRAG:
    """Return the shared (lazily-built) RAG instance."""
    global _rag_instance
    if _rag_instance is None:
        _rag_instance = ClassicalRAG()
    return _rag_instance

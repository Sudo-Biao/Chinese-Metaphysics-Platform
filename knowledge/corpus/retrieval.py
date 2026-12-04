"""Evidence-first retrieval over the versioned corpus database."""
from __future__ import annotations

import re
import warnings
from collections import defaultdict
from pathlib import Path
from typing import Any

from .database import CorpusDatabase
from .normalization import normalize_search_text


DOMAIN_HINTS = {
    "yijing": ("周易", "易经", "易經", "系辞", "繫辭", "乾卦", "坤卦", "说卦", "十翼"),
    "sanqing": ("三清", "清静经", "清靜經", "道德经", "道德經", "上香"),
    "qimen": ("奇门", "奇門", "遁甲", "值符", "值使", "符头", "符頭", "定元", "九星", "八门", "八門", "超接", "置闰", "置閏"),
    "bazi": ("八字", "子平", "日主", "四柱", "格局", "调候", "調候", "十神"),
    "liuyao": ("六爻", "纳甲", "納甲", "世爻", "应爻", "應爻", "用神", "卜筮"),
    "ziwei": ("紫微", "斗数", "斗數", "四化", "星曜", "大限", "命宫", "命宮", "三方四正", "流年太岁", "流年太歲"),
    "fengshui": ("风水", "風水", "玄空", "飞星", "飛星", "阳宅", "陽宅", "八宅"),
    "date": ("择日", "擇日", "宜忌", "建除", "神煞", "协纪", "協紀"),
}

GENERIC_TERMS = {
    "奇门", "奇門", "遁甲", "八字", "六爻", "紫微", "斗数", "斗數",
    "风水", "風水", "择日", "擇日", "命理", "分析", "如何", "什么", "什麼",
}

QUERY_EXPANSIONS = {
    "值符": ("旬首", "所临之宫", "以旬首取符使法", "加时干"),
    "值使": ("旬首", "所临之宫", "以旬首取符使法", "加时支"),
    "超接": ("节气未至", "节气先到", "符头先到", "符头未到"),
    "置闰": ("芒种", "大雪", "闰奇", "超遇九日"),
    "置閏": ("芒种", "大雪", "闰奇", "超遇九日"),
    "符头": ("甲子", "己卯", "甲午", "己酉"),
    "符頭": ("甲子", "己卯", "甲午", "己酉"),
    "命宫": ("安身命例", "本生月", "本生时", "逆至本生时", "顺至本生时"),
    "命宮": ("安身命例", "本生月", "本生时", "逆至本生时", "顺至本生时"),
    "三方四正": ("守照", "上格", "中格", "下格", "凶星恶杀"),
    "四化": ("禄权科忌", "生年干", "甲廉破武阳", "四星变化诀"),
    "大限": ("阳男阴女", "阴男阳女", "顺行", "逆行", "安大限诀"),
    "流年": ("太岁看三方", "对照星辰", "太岁在命宫"),
}


def infer_domain(query: str) -> str | None:
    scores = {
        domain: sum(1 for hint in hints if hint in query)
        for domain, hints in DOMAIN_HINTS.items()
    }
    domain, score = max(scores.items(), key=lambda item: item[1])
    return domain if score else None


def _query_terms(query: str) -> list[str]:
    try:
        # jieba 0.42.x still imports setuptools' deprecated pkg_resources API.
        # Keep that third-party warning local instead of hiding project warnings.
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=DeprecationWarning)
            import jieba
        tokens = [token.strip() for token in jieba.cut(query) if len(token.strip()) >= 2]
    except ImportError:  # pragma: no cover
        tokens = re.findall(r"[\u3400-\u9fff]{2,8}|[A-Za-z0-9_]{2,}", query)
    domain_terms = [
        hint for hints in DOMAIN_HINTS.values() for hint in hints if hint in query
    ]
    expansions = [
        value for key, values in QUERY_EXPANSIONS.items() if key in query for value in values
    ]
    ordered: list[str] = []
    for token in domain_terms + expansions + tokens + [query.strip()]:
        if token and token not in ordered:
            ordered.append(token)
    return ordered[:12]


class CorpusEvidenceRetriever:
    def __init__(self, database: str | Path | None = None):
        default = Path(__file__).resolve().parent / "data" / "classics.sqlite3"
        self.database = CorpusDatabase(database or default)

    @property
    def available(self) -> bool:
        return self.database.path.exists()

    def search(
        self, query: str, *, domain: str | None = None, top_k: int = 4, work_ids: list[str] | None = None
    ) -> list[dict[str, Any]]:
        if not self.available or top_k <= 0:
            return []
        domain = domain or infer_domain(query)
        terms = _query_terms(query)
        ranked: dict[int, dict[str, Any]] = {}
        scores: defaultdict[int, float] = defaultdict(float)
        matched_terms: defaultdict[int, set[str]] = defaultdict(set)
        normalized_query = normalize_search_text(query)
        for term in terms:
            for row in self.database.search(term, domain=domain, limit=max(top_k * 8, 20)):
                passage_id = int(row["id"])
                ranked[passage_id] = row
                text = normalize_search_text(row["text_original"])
                term_normalized = normalize_search_text(term)
                weight = 0.5 if term in GENERIC_TERMS else min(max(len(term_normalized), 2), 6)
                scores[passage_id] += weight * (1 + min(text.count(term_normalized), 3))
                matched_terms[passage_id].add(term_normalized)
                if normalized_query and normalized_query in text:
                    scores[passage_id] += 12.0
        result = []
        for passage_id, terms_hit in matched_terms.items():
            specific_count = sum(1 for term in terms_hit if term not in GENERIC_TERMS)
            scores[passage_id] += specific_count * specific_count * 3.0
            row = ranked[passage_id]
            if "目录" in row["text_original"][:120] or row.get("section") == "凡例":
                scores[passage_id] -= 12.0
        ordered_ids = sorted(scores, key=lambda key: (-scores[key], key))
        non_toc = [
            passage_id for passage_id in ordered_ids
            if "目录" not in ranked[passage_id]["text_original"][:120]
        ]
        if non_toc:
            ordered_ids = non_toc
        for passage_id in ordered_ids[:top_k]:
            row = dict(ranked[passage_id])
            row["score"] = round(scores[passage_id], 2)
            result.append(row)
        from .book_library import BookLibrary
        library = BookLibrary(self.database.path)
        # Expand a selected hit to its complete source unit whenever it fits.
        # Bound total prompt cost; long units explicitly expose continuation offsets.
        context_budget = max(3000, min(12000, 24000 // max(1, top_k)))
        book_rows = library.search(terms, domain=domain, limit=top_k, context_budget=context_budget, work_ids=work_ids,
            specialist_only=bool(domain and domain not in ("yijing", "sanqing")))
        # Include the shared classics only when there is a real matching passage;
        # never manufacture a Zhouyi citation to justify a specialist algorithm.
        if domain and domain not in ("yijing", "sanqing"):
            specialist = [r for r in book_rows if not r.get("global_core")]
            foundation_terms = ("周易", "易经", "阴阳", "八卦", "太极", "两仪", "系辞", "说卦", "天道", "乾卦", "坤卦", "卦爻", "卦辞", "爻辞", "彖传", "象传", "序卦", "杂卦")
            core_terms = [t for t in foundation_terms if t in normalized_query]
            core = library.search(core_terms, core_only=True, limit=1, context_budget=context_budget) if core_terms else []
            # The direct question's shared-classic match must not fall behind
            # four long specialist windows and be dropped by the context budget.
            # It still cannot justify a specialist algorithm merely by existing.
            book_rows = (core + specialist[:max(0, top_k - len(core))]) if core else specialist
        if work_ids is not None:
            result = [r for r in result if r.get('work_id') in work_ids]
        if not book_rows:
            return result
        # Preserve specialist legacy witnesses and their stable rule links.
        combined = book_rows + result
        seen = set()
        selected = []
        for row in combined:
            key = (row["edition_id"], row["text_original"])
            if key not in seen:
                selected.append(row)
                seen.add(key)
            if len(selected) == top_k:
                break
        return selected

    def format_context(self, rows: list[dict[str, Any]], header: str = "【古籍原文证据】") -> str:
        if not rows:
            return ""
        lines = [header]
        for index, row in enumerate(rows, 1):
            locator = "·".join(
                str(item) for item in (row.get("volume"), row.get("chapter"), row.get("section")) if item
            )
            lines.extend([
                f"{index}. [classical_text]《{row['title']}》｜{row['edition_label']}｜{locator or '篇章待细分'}",
                f"来源状态：{row['verification_status']}｜来源：{row['source_url']}",
                f"{row.get('context_scope_label', '既有段落摘录（非完整篇卷）')}：{row.get('context_original', row['text_original'])}",
            ])
            if row.get("reader_url"):
                lines.extend([
                    f"全书状态：{row['book_status']}；固定修订：{row['revision_id']}；卷内位置：{row['start_offset']}",
                    f"整卷阅读：{row['reader_url']}；授权：{row['license']}；署名：{row['attribution']}",
                    "引用层次：共同经典用于义理框架，不是后世专门算法的直接证明。" if row.get("global_core") else "引用层次：模块专书，仍须核对具体规则的前提和流派。",
                ])
                lines.append(f"本次读取范围：[{row['context_start']}, {row['context_end']}) / {row['unit_characters']} 字符；整卷已读：{'是' if row['context_complete'] else '否'}。")
                if not row["context_complete"]:
                    lines.append(f"卷内前文尚余 {row['omitted_before']} 字符，后文尚余 {row['omitted_after']} 字符；不能声称整卷或全书已读完，也不能据此断言全书无例外。读者入口：{row['reader_href']}")
                if row.get("section_complete"):
                    lines.append("本次完整读取的篇章：" + "、".join(row["section_titles"]) + "；题头、篇内例外与命例按校录本一并保留，篇界核对不等于逐字校勘。")
        lines.append("使用约束：以上原文逐字保留；待校勘状态必须如实说明，不得把现代解释混入引号。")
        return "\n".join(lines)

    def search_rules(
        self, query: str, *, domain: str | None = None, top_k: int = 3
    ) -> list[dict[str, Any]]:
        if not self.available or top_k <= 0:
            return []
        domain = domain or infer_domain(query)
        terms = _query_terms(query)
        scores: defaultdict[str, float] = defaultdict(float)
        with self.database.connect() as conn:
            sql = "SELECT * FROM rules"
            params: list[Any] = []
            if domain:
                sql += " WHERE domain=?"
                params.append(domain)
            candidates = [dict(row) for row in conn.execute(sql, params)]
        for row in candidates:
            haystack = normalize_search_text(" ".join(str(value) for value in row.values()))
            for term in terms:
                normalized = normalize_search_text(term)
                if normalized and normalized in haystack:
                    weight = 0.5 if term in GENERIC_TERMS else min(max(len(normalized), 2), 6)
                    scores[row["id"]] += weight * (1 + min(haystack.count(normalized), 3))
        ordered = sorted(scores, key=lambda key: (-scores[key], key))[:top_k]
        return [self.database.rule_evidence(rule_id) for rule_id in ordered]

    def format_rules(self, rules: list[dict[str, Any]]) -> str:
        if not rules:
            return ""
        lines = ["【条件化规则链·不得省略前提与例外】"]
        for index, rule in enumerate(rules, 1):
            lines.extend([
                f"{index}. [conditional_rule] {rule['name']}｜流派：{rule['school']}｜实现：{rule['implementation_status']}",
                f"前提：{rule['premises']}",
                f"结论：{rule['conclusion']}",
                f"例外：{rule['exceptions']}",
            ])
            for evidence in rule.get("evidence", []):
                lines.append(
                    f"证据：《{evidence['work_title']}》{evidence.get('chapter') or ''}"
                    f"{evidence.get('section') or ''}：“{evidence['quote']}”"
                    f"（{evidence['confidence']}；{evidence['source_url']}）"
                )
            for conflict in rule.get("conflicts", []):
                lines.append(
                    f"冲突：与“{conflict['other_rule_name']}”构成 {conflict['conflict_type']}；"
                    f"处理：{conflict.get('resolution_policy') or '并列呈现，暂不裁并'}"
                )
        return "\n".join(lines)

    def search_and_format(
        self, query: str, *, domain: str | None = None, top_k: int = 4,
        header: str = "【古籍原文证据】",
    ) -> str:
        passages = self.format_context(
            self.search(query, domain=domain, top_k=top_k), header=header
        )
        rules = self.format_rules(
            self.search_rules(query, domain=domain, top_k=min(top_k, 3))
        )
        from .book_library import BookLibrary
        library = BookLibrary(self.database.path)
        books = library.books(domain or infer_domain(query))
        selected_domain = domain or infer_domain(query)
        missing = [m for m in library.coverage()["modules"]
                   if m["domain"] == selected_domain and selected_domain and m["missing_full_works"]]
        bibliography = ""
        if books:
            bibliography = "【全书支撑与使用边界】\n" + "\n".join(
                f"《{b['title']}》 {b['edition_label']}：{b['received_count']}/{b['expected_count']}篇卷文件；{b['status_label']}。"
                + "；".join(b.get("known_gaps", [])) for b in books
            )
            bibliography += "\n整书已供索引和逐卷阅读，不意味着此次回答阅读了全部卷文；不得把目录齐备宣称为校勘定本。经、传、注、疏、现代推论须分别注明；未见原文不得补造。"
        if missing:
            bibliography += "\n【本模块实际引用专书的缺本项】\n" + "\n".join(
                f"{m['name']}：{'、'.join(m['missing_full_work_titles'])}。零散摘录、扫描链接和通论不能代替这些全本。"
                for m in missing)
        return "\n\n".join(part for part in (bibliography, rules, passages) if part)

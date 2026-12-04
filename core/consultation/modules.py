"""Module boundaries for evidence reading; retrieval hints are NOT school rules.

The book requirements come from the shared corpus catalogue. A module being
enabled here means its workflow is connected, not its algorithms are certified.
"""
from __future__ import annotations

import json
from pathlib import Path

from knowledge.corpus.normalization import normalize_search_text

CATALOG = Path(__file__).resolve().parents[2] / "knowledge/corpus/module_books.json"
ALIASES = {"bazi_audit": "bazi", "ziwei_audit": "ziwei", "liuyao_audit": "liuyao",
           "qimen_audit": "qimen", "zeri_audit": "date", "xuankong_audit": "xuankong",
           "yangzhai_audit": "yangzhai", "date_selection": "date"}
SUBMODULES = {
    "xuankong": {"name": "玄空飞星", "parent": "fengshui", "works": ["tianyu-jing", "shen-shi-xuankong"],
                  "scope": "玄空的元运、山向与峦头分别核对，不以八宅命卦代替飞星方法。"},
    "yangzhai": {"name": "阳宅三要", "parent": "fengshui", "works": ["yangzhai-sanyao"],
                 "scope": "门、主、灶及宅形条件分别核对，不以玄空星盘替代三要的论法。"},
}
# These lists only guide discovery. No implication or equivalence is asserted.
TOPICS = {
    "bazi": ("正官", "偏官", "七杀", "伤官", "食神", "正财", "偏财", "印绶", "偏印", "阳刃", "建禄", "比肩", "劫财", "格局", "用神", "月令", "调候", "旺衰", "十神"),
    "ziwei": ("命宫", "身宫", "四化", "三方四正", "紫微", "天府", "太阴", "太阳", "大限", "庙旺", "煞曜"),
    "liuyao": ("用神", "世应", "世爻", "应爻", "纳甲", "月建", "日辰", "动爻", "旬空", "反吟", "伏吟", "应期"),
    "qimen": ("值符", "值使", "三奇", "六仪", "九星", "八门", "旬首", "置闰", "超接", "伏吟", "反吟", "定局"),
    "date": ("建除", "宜忌", "岁破", "月破", "神煞", "节气", "嫁娶", "动土", "入宅"),
    "daily": ("周易", "卦辞", "爻辞", "节气", "干支", "历法"),
    "fengshui": ("八宅", "命卦", "宅卦", "坐向", "生气", "延年", "门主灶", "峦头"),
    "xuankong": ("玄空", "山向", "元运", "飞星", "城门", "正神", "零神", "峦头", "三般卦"),
    "yangzhai": ("门", "主", "灶", "游年", "静宅", "动宅", "变宅", "化宅"),
    "yijing": ("卦辞", "爻辞", "彖", "象", "系辞", "说卦", "序卦", "杂卦", "乾", "坤"),
    "sanqing": ("三清", "道德经", "清静经", "清静", "无为", "上香"),
    "knowledge": ("阴阳", "五行", "八卦", "太极", "河图", "洛书", "干支"),
}
FACETS = {
    "bazi": ("月令 成立 条件", "破格 救应 忌神", "命例 行运 成败"),
    "ziwei": ("身命 宫位 庙旺", "陷地 煞忌 制化", "诸星 限运 命例"),
    "liuyao": ("月建 日辰 动静", "旬空 月破 墓绝", "占验 应期 得失", "用神 世身 卦身 学说"),
    "qimen": ("定局 三元 符使", "空亡 击刑 入墓", "用事 占验 格局"),
    "date": ("用事 起例 时日", "宜忌 制化 辨伪", "历法 选择 通例"),
    "daily": ("历法 节气 时序", "义例 辨正", "读章 经传"),
    "fengshui": ("宅向 命卦 宅形", "方位 形势 制化", "宅例 门路"),
    "xuankong": ("元运 山向 峦头", "反伏吟 形局", "宅例 水口"),
    "yangzhai": ("门 主 灶 宅形", "游年 配合 禁忌", "静宅 动宅 宅例"),
    "yijing": ("经传 义例 卦爻", "得失 当位 不当位", "彖 象 系辞"),
    "sanqing": ("经义 清静", "义理 行持", "经文 注解"),
    "knowledge": ("定义 出处", "异说 前提", "经传 注疏"),
}
EXPLICIT_HINTS = {
    "bazi": ("八字", "子平", "日主", "四柱", "正官", "伤官", "调候", "十神", "三命通会"),
    "ziwei": ("紫微", "斗数", "四化", "命宫", "三方四正"),
    "liuyao": ("六爻", "纳甲", "世爻", "应爻", "增删卜易", "卜筮正宗"),
    "qimen": ("奇门", "遁甲", "值符", "值使"),
    "date": ("择日", "选择吉日", "协纪", "建除"),
    "fengshui": ("风水", "八宅", "命卦", "宅卦"),
    "xuankong": ("玄空", "山向飞星", "沈氏玄空"),
    "yangzhai": ("阳宅三要", "门主灶", "阳宅六事"),
    "yijing": ("周易", "易经", "卦辞", "爻辞", "十翼", "说卦", "系辞"),
    "sanqing": ("三清", "上香", "道德经", "清静经"),
    "daily": ("日课", "每日读章"),
}


def profile(module: str) -> dict:
    canonical = ALIASES.get(module, module)
    entries = {row["id"]: row for row in json.loads(CATALOG.read_text(encoding="utf-8"))["modules"]}
    if canonical in SUBMODULES:
        sub = SUBMODULES[canonical]
        result = {**entries[sub["parent"]], "id": canonical, "name": sub["name"],
                  "required_works": sub["works"], "scope": sub["scope"], "coverage_id": sub["parent"]}
    elif canonical in entries:
        result = {**entries[canonical], "coverage_id": canonical}
    else:
        raise ValueError("不支持的解读模块，请从模块页面重新进入")
    result["requested_module"] = module
    result["audit"] = module.endswith("_audit")
    result["domain"] = result.get("domain") or "yijing"
    result["topics"] = TOPICS.get(canonical, TOPICS["knowledge"])
    result["facets"] = FACETS.get(canonical, FACETS["knowledge"])
    return result


def route_question(question: str) -> list[str]:
    from .question_binding import positive_subjects
    normalized = normalize_search_text(positive_subjects(question))
    result = [module for module, hints in EXPLICIT_HINTS.items() if any(h in normalized for h in hints)]
    if (("xuankong" in result or "yangzhai" in result) and "fengshui" in result
            and not any(term in normalized for term in ("八宅", "命卦", "宅卦"))):
        result.remove("fengshui")
    if not result:
        # Only infer a school from a recognised subject AND relation when the
        # user has not already identified one. A lone 五行/生气 never routes it.
        from .reading_intents import requested, outcome_only
        result = [mod for mod in EXPLICIT_HINTS if mod != 'daily' and requested(mod, question)]
        if not result and outcome_only('bazi',question): result = ['bazi']
    return result or ["knowledge"]


def public_modules() -> list[dict]:
    return [{k: spec[k] for k in ("id", "name", "scope", "domain", "required_works")}
            for spec in (profile(module) for module in [*TOPICS, "agent"])]

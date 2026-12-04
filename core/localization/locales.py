"""Supported locales and protected Chinese-metaphysics terminology."""

from __future__ import annotations

from typing import Any, Dict

CANONICAL_LOCALE = "zh-CN"
GLOSSARY_VERSION = "2026.07.1"

SUPPORTED_LOCALES = [
    {"code": "zh-CN", "name": "简体中文", "native_name": "简体中文", "english_name": "Simplified Chinese", "rtl": False},
    {"code": "zh-TW", "name": "繁體中文", "native_name": "繁體中文", "english_name": "Traditional Chinese", "rtl": False},
    {"code": "en-US", "name": "英语", "native_name": "English", "english_name": "English", "rtl": False},
    {"code": "ja-JP", "name": "日语", "native_name": "日本語", "english_name": "Japanese", "rtl": False},
    {"code": "ko-KR", "name": "韩语", "native_name": "한국어", "english_name": "Korean", "rtl": False},
    {"code": "es-ES", "name": "西班牙语", "native_name": "Español", "english_name": "Spanish", "rtl": False},
    {"code": "fr-FR", "name": "法语", "native_name": "Français", "english_name": "French", "rtl": False},
    {"code": "de-DE", "name": "德语", "native_name": "Deutsch", "english_name": "German", "rtl": False},
    {"code": "pt-BR", "name": "葡萄牙语", "native_name": "Português", "english_name": "Portuguese", "rtl": False},
    {"code": "ru-RU", "name": "俄语", "native_name": "Русский", "english_name": "Russian", "rtl": False},
    {"code": "ar-SA", "name": "阿拉伯语", "native_name": "العربية", "english_name": "Arabic", "rtl": True},
    {"code": "hi-IN", "name": "印地语", "native_name": "हिन्दी", "english_name": "Hindi", "rtl": False},
]

_LOCALE_MAP: Dict[str, Dict[str, Any]] = {item["code"].lower(): item for item in SUPPORTED_LOCALES}
_ALIASES = {
    "zh": "zh-CN", "zh-cn": "zh-CN", "zh-hans": "zh-CN",
    "zh-tw": "zh-TW", "zh-hk": "zh-TW", "zh-hant": "zh-TW",
    "en": "en-US", "en-gb": "en-US", "en-us": "en-US",
    "ja": "ja-JP", "jp": "ja-JP", "ko": "ko-KR",
    "es": "es-ES", "fr": "fr-FR", "de": "de-DE",
    "pt": "pt-BR", "pt-br": "pt-BR", "ru": "ru-RU",
    "ar": "ar-SA", "hi": "hi-IN",
}


def normalize_locale(value: str | None) -> str:
    raw = (value or CANONICAL_LOCALE).strip().replace("_", "-")
    alias = _ALIASES.get(raw.lower(), raw)
    item = _LOCALE_MAP.get(alias.lower())
    return item["code"] if item else CANONICAL_LOCALE


def get_locale(value: str | None) -> Dict[str, Any]:
    return dict(_LOCALE_MAP[normalize_locale(value).lower()])


# Chinese is canonical.  Translations are guidance for the presentation agent,
# never replacements for rule-engine identifiers or classical source text.
PROTECTED_GLOSSARY = {
    "八字": "BaZi / Four Pillars",
    "六爻": "Liu Yao / Six Lines",
    "奇门遁甲": "Qi Men Dun Jia",
    "紫微斗数": "Zi Wei Dou Shu",
    "风水": "Feng Shui",
    "择日": "Date Selection",
    "天干": "Heavenly Stems",
    "地支": "Earthly Branches",
    "五行": "Five Phases",
    "阴阳": "Yin and Yang",
    "用神": "useful influence (用神)",
    "喜神": "favorable influence (喜神)",
    "忌神": "unfavorable influence (忌神)",
    "世爻": "self line (世爻)",
    "应爻": "response line (应爻)",
    "变卦": "changed hexagram (变卦)",
    "生年四化": "birth-year Four Transformations (生年四化)",
    "三方四正": "Three Directions and Four Axes (三方四正)",
    "命宫": "Life Palace (命宫)",
    "岁破": "Year Breaker (岁破)",
    "月破": "Month Breaker (月破)",
}


# Deterministic aliases protect rule routing when an LLM is unavailable.
INTENT_ALIASES = {
    "wealth": ("wealth", "求财"), "finance": ("wealth", "求财"), "money": ("wealth", "求财"),
    "财运": ("wealth", "求财"), "求财": ("wealth", "求财"),
    "marriage": ("marriage", "婚姻感情"), "love": ("marriage", "婚姻感情"),
    "relationship": ("marriage", "婚姻感情"), "婚姻": ("marriage", "婚姻感情"),
    "感情": ("marriage", "婚姻感情"),
    "health": ("health", "求医疾病"), "illness": ("health", "求医疾病"),
    "disease": ("health", "求医疾病"), "健康": ("health", "求医疾病"),
    "疾病": ("health", "求医疾病"),
    "career": ("career", "求官仕途"), "job": ("career", "求官仕途"),
    "work": ("career", "求官仕途"), "事业": ("career", "求官仕途"),
    "工作": ("career", "求官仕途"),
    "exam": ("study", "考试功名"), "study": ("study", "考试功名"),
    "education": ("study", "考试功名"), "考试": ("study", "考试功名"),
    "lawsuit": ("lawsuit", "官司诉讼"), "legal": ("lawsuit", "官司诉讼"),
    "诉讼": ("lawsuit", "官司诉讼"), "官司": ("lawsuit", "官司诉讼"),
    "travel": ("travel", "出行行人"), "trip": ("travel", "出行行人"),
    "出行": ("travel", "出行行人"),
    "lost": ("lost_property", "失物寻人"), "missing": ("lost_property", "失物寻人"),
    "失物": ("lost_property", "失物寻人"),
    "business": ("business", "合作谋事"), "cooperation": ("business", "合作谋事"),
    "合作": ("business", "合作谋事"), "谋事": ("business", "合作谋事"),
    "general": ("general", "综合"), "overall": ("general", "综合"),
    "综合": ("general", "综合"),
}

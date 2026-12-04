"""Search normalization that never mutates the stored source transcription."""
from __future__ import annotations

from functools import lru_cache
import re

try:
    import opencc
except ImportError:  # pragma: no cover - dependency may be absent during bootstrap
    opencc = None


@lru_cache(maxsize=1)
def _traditional_to_simplified():
    return opencc.OpenCC("t2s.json") if opencc is not None else None


def simplify_domain_text(text: str) -> str:
    """Simplify new explanatory prose without guessing ambiguous classical names.

    OpenCC t2s turns isolated 乾宮/乾六/乾為天 into 干宫/干六/干为天,
    although 乾 (qian, trigram) is not 干 (gan, stem). Likewise 徵 (zhi,
    musical tone) must not become 征. Preserve these characters conservatively
    even when context is ambiguous, instead of inventing a semantic correction.
    MOE entries: https://dict.revised.moe.edu.tw/dictView.jsp?ID=6488
    https://dict.revised.moe.edu.tw/dictView.jsp?ID=7557
    This function must never be applied to stored/displayed source quotations.
    Splitting avoids placeholder collisions and does not change original spans.
    """
    converter = _traditional_to_simplified()
    if converter is None:
        return text
    return ''.join(part if part in ('乾', '徵') else converter.convert(part)
                   for part in re.split(r'([乾徵])', text))


def normalize_search_text(text: str) -> str:
    """Lossy recall/index form only, never display or fidelity evidence.

    Keep existing search indexes compatible. Candidate retrieval is followed by
    original-text verification; a lossy search match is not semantic support.
    """
    compact = " ".join(text.replace("\u3000", " ").split())
    converter = _traditional_to_simplified()
    return converter.convert(compact) if converter is not None else compact


def normalize_fidelity_text(text: str) -> str:
    """Comparison only: typesetting breaks and documented glyph variants.

    Never used for stored/displayed quotations or quote-offset calculation.
    刧/刼 -> 劫: Taiwan MOE variant dictionary A00383,
    https://dict.variants.moe.edu.tw/dictView.jsp?ID=-4110&la=0
    徳 -> 德: MOE A01302-005, https://dict.variants.moe.edu.tw/dictView.jsp?ID=14600
    隂 -> 陰/阴: https://dict.revised.moe.edu.tw/dictView.jsp?ID=156419&la=0&powerMode=0
    竒 -> 奇: MOE A00859-001, https://dict.variants.moe.edu.tw/dictView.jsp?ID=9353
    干支中的夘 -> 卯: MOE A00448-009,
    https://dict.variants.moe.edu.tw/dictView.jsp?ID=-4810&la=0&powerMode=2
    Other readings of 夘 exist: only a valid stem-branch pair is folded.
    No 己/巳/已 folding: those distinctions remain meaningful.
    """
    compact = ' '.join(text.replace('\u3000', ' ').split())
    value = simplify_domain_text(compact).translate(str.maketrans({'刧':'劫', '刼':'劫', '徳':'德', '隂':'阴', '竒':'奇'}))
    value = re.sub(r'(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff])', '', value)
    return re.sub(r'(?<=[乙丁己辛癸])夘', '卯', value)


def normalize_module_terms(text: str, module: str | None = None) -> str:
    """Comparison-only, school-scoped vocabulary, never source rewriting.

    渊海子平卷三「論七殺」 uses 七殺/七煞 within the same definition
    and examples: https://www.shidianguji.com/zh/book/SDZJ0626/chapter/1lctut1kn9cti
    Only this complete Bazi term is paired. Do not fold all 煞/殺 characters,
    equate 偏官's conditional definitions, or lend this alias to Ziwei stars.
    """
    value = normalize_fidelity_text(text)
    if module == 'bazi':
        return value.replace('七煞', '七杀')
    if module == 'qimen':
        # Same named star/door offices, not a mapping of their various methods:
        # 遁甲演义卷二 uses 直符/直使; 奇门遁甲统宗卷二 defines
        # 值使八门、天乙值符. 秘笈大全卷十三「论值使」body uses 直使.
        # https://ctext.org/wiki.pl?chapter=841572&if=gb
        # Preserve source glyphs/offsets, and never replace every 直 character.
        return value.replace('直符', '值符').replace('直使', '值使')
    return value


def fidelity_search_aliases(text: str) -> list[str]:
    """Query existing indexes without modifying source text or old index bytes.

    Documented glyph families only; this is not fuzzy OCR correction.
    At most 12 combinations, regardless of the number of repeated characters.
    """
    variants = [normalize_fidelity_text(text)]
    for canonical, aliases in (('劫', ('刧', '刼')), ('德', ('徳',)), ('阴', ('隂',)), ('奇', ('竒',))):
        variants += [value.replace(canonical, alias) for value in list(variants)
                     if canonical in value for alias in aliases]
    variants += [re.sub(r'(?<=[乙丁己辛癸])卯', '夘', value) for value in list(variants)]
    return list(dict.fromkeys(variants))[:12]

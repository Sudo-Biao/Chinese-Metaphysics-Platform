"""High-precision grammatical spans used ONLY by the prose term comparator.

The dictionary contains cross-module homographs. A raw substring hit is not
always an entity mention. Keep uncertain cases subject to evidence checks.
This is not a tokenizer, source normalizer, or a substitute for semantic review.

References: MOE 國語辭典簡編本「將」 (ID=23427), sense 把;
https://spacy.io/usage/rule-based-matching (local-context span matching).
No NLP model/dependency is needed for this narrowly delimited construction.
"""
import re


_STEM_NEGATION = re.compile(r'([甲乙丙丁戊己庚辛壬癸])未(?=透干|透出|透(?:[，。；、,;：:\s]|$)|藏于)')
_PILLAR_PREFIX = re.compile(r'(?:[年月日时]柱|四柱|大运|流年|流月|流日|干支|[柱日时年旬])(?:为|是|作|乃|为之)?[：:\s]*$')


def disambiguate_stem_negation(text, anchors=None):
    """In a comparison copy only, distinguish 己 + 未透 from the pillar 己未.

    未 is both a branch name and an adverb (MOE revised dictionary ID 11444).
    Only a local, complete predicate qualifies; calendar/pillar prefixes remain
    conservative. A prose evidence check additionally requires the actual stem
    in the bound records. This does not establish whether the negation is true.
    """
    def replace(match):
        if _PILLAR_PREFIX.search(text[max(0, match.start() - 12):match.start()]):
            return match[0]
        if anchors is not None and not any(match[1] in anchor for anchor in anchors):
            return match[0]
        return match[1] + '尚未'
    return _STEM_NEGATION.sub(replace, text)


def ziwei_name_aliases(anchors):
    """Name expansion only in a bound Ziwei stellar phrase, not new evidence.

    Fixed witness: 紫微斗數全書/卷一 oldid=7913704, 諸星問答論:
    問紫微/天府, 問文昌/文曲, 問流年昌曲, 問左輔/右弼,
    問天魁天鉞. The complete paired chapters explicitly name the stars.
    Do not expand ambiguous 空劫/日月 or ordinary spatial 左右.
    https://zh.wikisource.org/w/index.php?title=紫微斗數全書/卷一&oldid=7913704
    """
    names = set()
    for anchor in anchors:
        for short, full in (('紫府', ('紫微', '天府')), ('昌曲', ('文昌', '文曲')),
                            ('魁钺', ('天魁', '天钺')), ('辅弼', ('左辅', '右弼'))):
            if short in anchor:
                names.update(full)
        if re.search(r'左右(?:昌曲|魁钺|同宫|同垣|拱照|会于(?:紫府|紫微|天府)|吉聚)|'
                     r'(?:会|遇|逢|见|加)左右(?=[、，。；]|昌曲|魁钺|星)', anchor):
            names.update(('左辅', '右弼'))
    return names


def disambiguate_qimen_copresence(text, anchors):
    """九天 + 同宫/符合 is not the separate name 天同/天符.

    Require the full Qimen deity in the bound evidence and a complete local
    copresence predicate; comparison copy only. 九天、天同 remains two names.
    """
    if any('九天' in anchor for anchor in anchors):
        text = re.sub(r'九天同(?=宫|在|临|落)', '九天、同', text)
        return re.sub(r'九天符(?=合)', '九天、符', text)
    return text


def qimen_gate_aliases(anchors):
    """Expand only the explicit eight-door verse's abbreviated door names.

    遁甲演义卷一「烟波钓叟歌」 labels the series 八门若遇开休生,
    then uses 伤/杜/景/惊 in their individual clauses. Those source-local
    abbreviations are not permission to infer a gate from any single character.
    Source text and offsets are never changed; this only allows ordinary gloss
    vocabulary, not the claims about a gate's applications or effectiveness.
    """
    names = set()
    for anchor in anchors:
        if '八门若遇开休生' not in anchor:
            continue
        names.update(('开门', '休门', '生门'))
        for clause, name in (('伤宜捕猎', '伤门'), ('杜好邀遮', '杜门'),
                             ('景上投书', '景门'), ('惊能擒讼', '惊门')):
            if clause in anchor:
                names.add(name)
    return names


_DISPOSAL = re.compile(
    r'不将(?P<object>[^。！？；，,\n不将]{1,64}?)'
    r'(?P<verb>作为|视为|当作|当成|等同|看作|用于|列为|转为|改判为|推断为|认定为|说成|代作|据为|并为|合为|归为)'
)
_ENTITY_PREFIX = re.compile(r'^(?:日(?!主|干|支|柱|期|数|课)|与|和|及|属|是|为|宜|忌|亦|又|可|须|应|能|吉神|吉日|神煞)')


def disambiguate_disposal_bujiang(text):
    """Separate 不 + 将 + object + predicate, never whitelist deity 不将.

Only the two grammatical characters are changed in the comparison copy:
all terms inside the object/predicate still require their original evidence.
Enumerated objects (、) work; sentences/clauses/quoted terms cannot be crossed.
"""
    spans = [match.span() for match in _DISPOSAL.finditer(text)
             if not _ENTITY_PREFIX.match(match['object'])]
    for start, _ in reversed(spans):
        text = text[:start] + '不把' + text[start + 2:]
    return text


def disambiguate_utc_hours(text, anchors):
    """UTC加八小时 is a time offset, not the Xieji deity 小时.

    Only an offset actually present in this section's bound records qualifies.
    Do not whitelist 小时, change source text, or permit a different UTC offset.
    Xieji 卷10 月建（小時、土府） retains its separate deity meaning.
    """
    words = {word: n for n, word in enumerate(
        ('零', '一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二', '十三', '十四'))}
    offsets = set()
    for anchor in anchors:
        for m in re.finditer(r'UTC\s*([+＋−\-])\s*(\d{1,2})(?!\d|:\d*[1-9])(?::00)?', anchor, re.I):
            offsets.add((1 if m[1] in '+＋' else -1) * int(m[2]))

    def replace(match):
        value = int(match[2]) if match[2].isdigit() else words.get(match[2])
        signed = value * (1 if match[1] in ('加', '+', '＋') else -1) if value is not None else None
        return match[0][:-2] + '钟头' if signed in offsets else match[0]
    return re.sub(r'UTC\s*(加|减|[+＋−\-])\s*([零一二三四五六七八九十\d]+)\s*小时(?![神煞星])', replace, text, flags=re.I)

"""Specific chart assertions are checked against the original Ziwei records.

No star placement, school, classical wording or divination rule is recalculated.
These checks do not prove that a traditional interpretation predicts reality.
"""
import re


def _qualified(text, start, end):
    prefix = re.split(r'[。；，\n]', text[:start])[-1]
    suffix = re.split(r'[。；，\n]', text[end:])[0]
    return bool(re.search(r'若|如果|假设|假如|原文|原书|异说|不能说|不能写成|不可说|并非|不是', prefix)
                or re.match(r'(?:的说法)?(?:不成立|不正确|有误|是错误的)', suffix))


def check_ziwei_records(claim, records, text):
    from .evidence import AnswerRejected
    section = claim.get('section', '解释') + ' 节：'
    hour = records.get('birth_hour')
    if hour:
        for match in re.finditer(r'(?:按|生于|生时为|出生时辰为)([子丑寅卯辰巳午未申酉戌亥]时)', text):
            if _qualified(text, match.start(), match.end()):
                continue
            if match[1] != hour['value']:
                raise AnswerRejected(section + f"出生时辰与本次原记录不一致，记录为{hour['value']}；请核对{hour['fact_id']}，不能自行更改时辰重新解释。")
            if hour['fact_id'] not in claim.get('fact_ids', []):
                raise AnswerRejected(section + f"本节陈述出生时辰，须绑定实际时辰记录{hour['fact_id']}；其他章节或宫位记录不能代替。")
    for palace in records.get('palace_stars', []):
        name = palace['palace']
        short = name.removesuffix('宫')
        # An asserted local placement needs the local palace record in THIS
        # paragraph (including "核对财帛宫擎羊的…"). A different paragraph's
        # F-id, another palace's star or a whole book does not attest to it.
        if palace['stars'] and palace['fact_id'] not in claim.get('fact_ids', []):
            stars = '|'.join(map(re.escape, sorted(palace['stars'], key=len, reverse=True)))
            for match in re.finditer(re.escape(short) + r'(?:宫)?(?:内|中)?(?:有|见|坐守|坐|列有|实见)?('
                                     + stars + ')', text):
                if not _qualified(text, match.start(), match.end()):
                    raise AnswerRejected(section + f"提到{name}{match[1]}的实际落宫，请在本节绑定{palace['fact_id']}。")
        pattern = re.escape(short) + r'(?:宫)?(?:中|内)?(?:并)?(?:未见|不见|没有|无)([^，。；\n]{1,64})'
        for match in re.finditer(pattern, text):
            if (_qualified(text, match.start(), match.end())
                    or re.search(r'的说法(?:不成立|不正确|有误|是错误的)$', match[1])):
                continue
            denied = [star for star in palace['stars'] if re.search(re.escape(star) + r'(?!化)', match[1])]
            if denied:
                raise AnswerRejected(section + name + '实际列有' + '、'.join(denied)
                                     + '，不能写成未见。请核对' + palace['fact_id']
                                     + '；星曜存在、亮度、成破条件是不同层次，不由本检查另作吉凶判断。')

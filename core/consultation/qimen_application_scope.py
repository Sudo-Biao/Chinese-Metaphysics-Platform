"""Source-local regressions for use-case extrapolation, not an oracle.

Both hints and checks require the actual bound text. They do not replace the
original engine or assert that other books/schools lack a particular rule.
The general and special statements of 三诈五假 must both remain available.
"""
import re


def source_hints(source):
    hints = []
    if '甲子来加甲子为伏吟' in source and '收敛货财' in source:
        hints.append('此处收敛货财的前提是甲子来加甲子，前段另说九星仍在本宫。先与本次 states 核对，只有八门伏吟时不能套此断语；反吟格末另有反吟伏吟门若遇此虽得奇不可用，解释门盘须绑定该末条，不能把只需慎用改写成原文教人收敛。')
    if '惊能擒讼有声名' in source:
        hints.append('本段列惊门用于擒讼，不等于惊门导致本次合作口舌、生疑或争执。若另有这种取象，须绑定实际同派原段和本盘条件；不能从惊字或所问沟通反推。本段吉凶星还含旺相、休囚、无气的相反条件，不以单个名字裁决现实结果。')
    if '真诈宜施恩隐遁求仙' in source:
        hints.append('真诈的专条列施恩、隐遁、求仙，不能静默译为私下谈判、对方信任或合作沟通助缘；若作现代建议须独立说明，不冒充原书词义。')
        if '凡欲经求万事' in source:
            hints.append('同时保留本节三诈总论凡欲经求万事，以及奇、门、阴是否齐备的不同分支。不能因真诈专条列三事便否认总论，将原书改成只适用于这三事；总论与本题的适用程度仍须分别交代，不代替具体人事证据。十分、七分是原文措辞，不是经验统计成功率。')
    return hints


def _denied(clause, start, end):
    # This only handles the observed failure shapes. An earlier disclaimer is
    # not permission to assert an unsupported conclusion in a later sentence.
    prefix = clause[:start]
    nearby = clause[max(0, start - 18):end]
    return bool(re.search(r'非(?:必|必然)?(?:口舌|争执|生疑)(?:取象|之象|之义|之证)?', clause[start:end])
                or re.search(r'(?:并未|未曾|没有)[^，,]{0,20}(?:把|将|定义|说明|记载|证明)[^，,]{0,24}(?:口舌|争执|生疑)', clause[start:end])
                or re.search(r'不能|不可|不得|不应|并非|不是|不等于|未能|不代表|不能据|无据', nearby)
                or re.search(r'(?:不能|不可|不得|不应|并非|不是|不等于|未能|不代表|无据)[^，,]{0,18}$', prefix)
                or re.search(r'(?:没有|缺少|尚缺|未有).{0,8}依据[^，,]{0,8}$', prefix))


def check_application_scope(gloss, source):
    from .evidence import AnswerRejected
    # A further bound original explicitly mentioning 口舌/争执 may support a
    # different rule; leave that to semantic review rather than override it.
    if ('惊能擒讼有声名' in source
            and not re.search(r'口舌|争执|生疑', source)):
        for clause in re.split(r'[。；;\n]', gloss):
            for match in re.finditer(r'(?:惊门|兑惊使)[^。；\n]{0,65}?(?:口舌|争执|生疑)', clause):
                if not _denied(clause, match.start(), match.end()):
                    raise AnswerRejected('所绑原段说惊能擒讼有声名，不支持由惊门直接推出本次沟通口舌、争执或生疑；请解释实际宫位和原书用途，现代沟通建议另列，不冒作该门的传统词义')
    if '凡欲经求万事' in source and '真诈宜施恩隐遁求仙' in source:
        for clause in re.split(r'[。；;\n]', gloss):
            for match in re.finditer(r'真诈(?:只|仅|专门)(?:能|适用|用于|限于|说|列)?[^。；\n]{0,12}(?:施恩|隐遁|求仙)', clause):
                if not _denied(clause, match.start(), match.end()):
                    raise AnswerRejected('所绑整段同时有三诈经求万事的总论与真诈专用条，不可将原书缩成真诈只适用施恩隐遁求仙；须保留总论、专条及各自前提，也不据此编造现代心理事实')

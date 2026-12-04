"""Locate explicit discourse cues in a retrieved witness, including works without curated propositions.

This is reading navigation, NEVER an automatic assertion about authorship,
scope, truth, or fulfilment of a specialist evidence requirement.
"""
import re
from .reading_intents import subject_text

_INTERESTS = {
    'voice': re.compile(r'谁(说|主张|赞同)|谁的说法|作者|古注|旧注|旧说|转述|引用|自述|反[对驳]|异说|各家|不同说法|通说|共识|都(?:这样|这么|同意)|批评|赞[成同]|辨驳'),
    'scope': re.compile(r'条件|前提|如果|假如|例外|除外|特例|一律|一概|所有情况|不适用|反过来|反之|对调|做不到|改不了|动不了|仍然|也能|还算'),
}
_MARKERS = {
    'voice': (
        ('引入一说，留意下文是否赞同', re.compile(r'其註云|其注云|舊註[云曰]|旧注[云曰]|或人[問问]曰|或[問问]曰|或曰|一[說说]曰|一云|[經经傳传]曰')),
        ('答语或按语的转折处', re.compile(r'(?:師|师|答|辨|辯|辩)曰|愚按|今按|謹按|谨按|今人宗之大[誤误]|又[豈岂]可')),
    ),
    'scope': (
        ('开始一个条件或例子', re.compile(r'假[令使]|設若|设若|若[逢遇見见有無无在]|如[逢遇]|倘若|譬如|若前之|如前之')),
        ('另一分支或保留条件', re.compile(r'否[則则]|不然[則则]|反是|惟有|除此之外|又[問问]|[則则]當|则当')),
    ),
}


def interests(question):
    q = subject_text(question)
    return tuple(k for k,pattern in _INTERESTS.items() if pattern.search(q))


def cues(passages,lenses):
    """Keep the source's exact glyphs, character positions and order. Bound output size."""
    found = []
    for p in passages:
        matches = sorted((m.start(),m.end(),label) for kind in lenses for label,rx in _MARKERS[kind]
                         for m in rx.finditer(p['text']))
        for a,b,label in matches[:3]:
            found.append({'passage_id':p['id'],'start':p['start_offset']+a,'end':p['start_offset']+b,
                          'original_marker':p['text'][a:b],'look_for':label})
        if len(found)>=18: break
    return found[:18]


NOTE = ('这些字仅指向原段中的引说、答语或条件转折，不是作者身份标签、规则或新增依据。'
        '先读说法前后，辨明是谁说的、答者赞成还是反驳、是在举例还是立通则。'
        '若原段不能区分，只陈述可辨部分；不能把一个提示词当成断语。')

"""Fixed-witness three-part cases; never replace them with pairwise vote counts.

Only visually transcribed complete cases are registered. Position matching is
not site verification or a prediction of residents' lives. The full historical
text (including its qualifications) is supplied separately by the corpus.
"""
from copy import deepcopy

SECTION = 'yangzhai-kanmen-lizhu-eight-stoves'
SOURCE = {'work': '阳宅三要', 'chapter': '卷三·坎门离主及门主配八灶',
          'scan_id': 'yangzhai-sanyao-qianlong', 'file_id': 'volume-2',
          'pdf_pages': [13, 14, 15], 'reviewed_section_id': SECTION,
          'reader_href': '/knowledge?reviewed=' + SECTION,
          'verification': '完整小篇影印对读；非全书校勘或现实效力验证'}

# The stove directions are not interchangeable, even within the same element.
# Every item corresponds to its own branch of the same complete source section.
KAN_LI = {
    '艮': ('专条相生相克并见', '与主相生、与门相克，原条另列五鬼；不得因生主便改作全吉。', False),
    '震': ('专条门灶主相生', '坎门水生震灶木、震灶木生离主火；原条明确论门生灶、灶生主，称三吉宅。不能只凭门主水火相克否定这一专条，也不是以吉星数量抵消相克。', True),
    '巽': ('专条生气天乙配灶', '原条将巽灶列为生气天乙灶并称灶中最吉；不能只因巽震同属木，省去各自分支。', True),
    '离': ('专条正配与比和', '原条分别论灶与门为夫妇正配、与主比和；不是三组五行都相生。', True),
    '坤': ('专条泄气与相克', '原条明言与主相生却生而不生、为泄气，并另论与门绝命；不可把相生标签单独算作有利。', False),
    '兑': ('专条主灶火金相克', '原条以主灶火金相克另断；不能拿门灶相生替代主灶分支。', False),
    '乾': ('专条主灶相克', '原条对乾灶与主相克另列限制；不将其人事断语冒称住户已发生的事实。', False),
    '坎': ('专条比和与正配', '原条分别论与门比和、与主正配，称吉；不能仅因门主水火关系一律否决。', True),
}


def reviewed_layout_case(men, zhu, zao):
    if (men, zhu) != ('坎', '离') or zao not in KAN_LI:
        return None
    label, reason, favorable = KAN_LI[zao]
    return {'id': SECTION + '-' + zao, 'layout': {'men': men, 'zhu': zhu, 'zao': zao},
            'label': label, 'reason': reason, 'source_favorable': favorable,
            'layout_matched': True, 'site_verified': False, 'source': deepcopy(SOURCE),
            'generating_chain': ['坎门水→震灶木', '震灶木→离主火'] if zao == '震' else [],
            'scope': '仅确认输入卦位与该底本分支对应；不由标签确认实地布局、健康、财富、子女或应期。',
            'source_limit': '同时保留门主总论的但年久限制及八灶各自条件；不得把专条吉称改成无条件现实承诺。'}

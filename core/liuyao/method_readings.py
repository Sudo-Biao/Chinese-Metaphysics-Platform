"""Verified navigation into intact chapters, not another source of verdicts.

These links do not assert that every rule in these chapters was implemented or
read by the model. They never rewrite the pinned witness or its RAG metadata.
"""
import sqlite3

from knowledge.corpus.book_library import BookLibrary
from knowledge.corpus.pinned_zengshan import EDITION, LABEL, heading_offset
from knowledge.corpus.reading_context import reader_link

CHAPTERS = (
    ('juan-1.txt', '各門類應期總注章第又二十六', '歸魂遊魂章第又二十六',
     '应期分别核静动、空破墓合、整体顺逆及远近；不是七条无条件的铁律。'),
    ('juan-1.txt', '元神忌神衰旺章第十', '五行相生章第十一',
     '用元忌有力与无力、同动通关及“用神无根”的反例同读；通关路径不能反过来证明用神有根。'),
    ('juan-1.txt', '動變生克沖合章第十五', '四時旺相章第又十五',
     '变爻回头作用本位；日月与动爻各有作用范围，不能把不同层次互换。'),
    ('juan-1.txt', '六合章第十九', '六沖章第二十',
     '合起、合绊、三合成局及占例同读；出行、行人、诉讼等所问不能套成同一吉断。'),
    ('juan-2.txt', '進神退神章第二十九', '隨鬼入墓章第三十',
     '动变旺衰、空破及近事久事分别判断，不能见进退二字就定事情成败。'),
)


def chapter_readings(library=None):
    library = library or BookLibrary()
    items, bodies, pages = [], {}, {}
    try:
        for key, title, following, note in CHAPTERS:
            if key not in bodies:
                parts, offset = [], 0
                while True:
                    page = library.unit(EDITION, key, offset, 30000)
                    if page is None:
                        raise ValueError('正文未登记')
                    parts.append(page['text_original'])
                    pages[key] = page
                    if page['next_offset'] is None:
                        break
                    offset = page['next_offset']
                bodies[key] = ''.join(parts)
            start, end = heading_offset(bodies[key], title), heading_offset(bodies[key], following)
            if start >= end:
                raise ValueError('篇题次序不符')
            items.append({'title': title, 'work_title': '增删卜易', 'edition_id': EDITION,
                'edition_label': LABEL, 'unit_key': key, 'start_offset': start, 'end_offset': end,
                'reader_href': reader_link(EDITION, key, start), 'source_url': pages[key]['source_url'],
                'text_sha256': pages[key]['text_sha256'], 'note': note, 'navigation_only': True})
        return {'available': True, 'items': items,
                'scope': '完整原章阅读入口；保留原书强断措辞与全部前提，不等于本盘已执行篇中所有规则。电子传本尚未逐页影印校勘。'}
    except (ValueError, KeyError, OSError, sqlite3.Error):
        return {'available': False, 'items': [], 'scope': '完整篇章定位暂未通过核验；不以速查口诀冒充已核依据。'}

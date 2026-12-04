"""An explicitly reviewed electronic witness, not a promoted OCR/ancient edition.

Only these three already archived public revisions are accepted. Their whole
HTML, exact text and chapter boundaries are checked again on every book read.
The original research archive stays isolated and unchanged. No rule is promoted,
no ancient seven-juan inventory is inferred, and no character is corrected.
"""
from functools import lru_cache
from hashlib import sha256
import json
import re

EDITION = 'ziwei-quanshu-wikisource-three-juan-20261117'
REVISION = 'wikisource-7913704-1963110-2268626'
LABEL = '维基文库三卷电子传本（非七卷古刻校本）'
NOTE = ('固定修订的三卷电子正文，篇界按原网页题头核验；保留繁简混排、原有疑字及作者断语。'
        '尚未逐页影印校勘，不等于七卷古刻全本、图式齐备、诸家方法一致或算法已获验证。'
        '电子本闰月文字及旧称须与具体流派另核，不能静默修改排盘算法。')
PINS = {
    'juan-1.txt': {
        'source_id': 'ziwei-quanshu-juan1-7913704', 'revision_id': '7913704',
        'title': '紫微斗數全書卷一', 'url_title': '紫微斗數全書/卷一',
        'raw_sha256': 'ce52d84936880b64dcf289eaaea75315c71a136498f61ccaf1c3f859faefdb92',
        'text_sha256': '0455f28e5ad3b8317718e3a0089ff757a8ab2fd7e6fd2e476ad41463e0118dc0',
        'headings': ('羅序','太微賦','形性賦','星垣論','斗數準繩','斗數發微論','重補斗數彀率','增補太微賦',
                     '諸星問答論','斗数骨髓赋','女命骨髓赋','定富贵贫贱十等论','十二宫诸星得地合格诀',
                     '十二宫诸星失陷破格诀','十二宫诸星得地富贵论','十二宫诸星失陷贫贱论',
                     '定富局','定贵局','定贫贱局','定杂局'),
    },
    'juan-2.txt': {
        'source_id': 'ziwei-quanshu-juan2-1963110', 'revision_id': '1963110',
        'title': '紫微斗数全书卷二', 'url_title': '紫微斗數全書/卷二',
        'raw_sha256': 'e7c56163ab62ad2e6cd0c725c0d347280f4698b3dae58ed1beaf24c2654fef2b',
        'text_sha256': '1382791e407978f9f35851bd600e29b81a47b1f0ff6a0cd637e09c8ffc9a65d1',
        'headings': ('安身命例','一 命宫','二兄弟','三妻妾','四子女','五财帛','六疾厄','七迁移',
                     '八奴仆','九官禄','十田宅','十一福德','十二父母'),
    },
    'juan-3.txt': {
        'source_id': 'ziwei-quanshu-juan3-2268626', 'revision_id': '2268626',
        'title': '紫微斗数全书卷三', 'url_title': '紫微斗數全書/卷三',
        'raw_sha256': 'dceec04e83e210e678cbe78cb6c7a77da94fa5bdd8aa5df6517a3cd5c3bac132',
        'text_sha256': 'f8d9bea40edcf9f96652ebc19aa2d4ac2d9192ea1ecad92b3748f0d8b368aba5',
        'headings': ('谈星要论','论人命入格','论格星数高下','论男女命同异','论小儿命','定小儿生时诀',
                     '论人生时安命吉凶','论人生时要审的确','论小儿克亲','论命先贫后富','论大限十年祸福何如',
                     '论二限太岁吉凶','论行限分南北斗','论流年太岁吉凶星杀','论阴骘延寿','论羊陀迭并',
                     '论七杀重逢','论大小限星辰过十二宫遇十二支所忌诀','论立命行限宫歌',
                     '论诸星同垣各司所宜分别富贵贫贱夭寿'),
    },
}


def source_url(key):
    from urllib.parse import urlencode
    pin = PINS[key]
    return 'https://zh.wikisource.org/w/index.php?' + urlencode({'title': pin['url_title'], 'oldid': pin['revision_id']})


def sections_for_text(key, revision, text):
    pin = PINS.get(key)
    if not pin or revision != REVISION or sha256(text.encode()).hexdigest() != pin['text_sha256']:
        raise ValueError('紫微电子传本的修订或正文与核定记录不符')
    starts = []
    for title in pin['headings']:
        matches = list(re.finditer(r'(?m)^[ \t\u3000]*' + re.escape(title) + r'[ \t\u3000]*$', text))
        if len(matches) != 1:
            raise ValueError('紫微电子传本篇界重复或缺失')
        starts.append(matches[0].start())
    if starts != sorted(set(starts)):
        raise ValueError('紫微电子传本篇序改变')
    return [{'title': title, 'start': starts[i], 'end': starts[i+1] if i+1 < len(starts) else len(text),
             'boundary_review': '固定电子修订的完整三级题头篇界；含其下问答小节，不是影印校勘。'}
            for i, title in enumerate(pin['headings'])]


@lru_cache(maxsize=3)
def projection(key, raw):
    # Caching uses the complete immutable input, not a mutable manifest's digest.
    from .import_research_texts import project
    pin = PINS.get(key)
    if not pin or sha256(raw).hexdigest() != pin['raw_sha256']:
        raise ValueError('紫微电子传本原网页不属于已核固定修订')
    text, headings = project(raw, {'id': pin['source_id'], 'revision_id': pin['revision_id']})
    if tuple(h['title'] for h in headings if h['level'] == 3) != pin['headings']:
        raise ValueError('紫微电子传本目录与已核题头不符')
    titles = list(re.finditer(r'(?m)^' + re.escape(pin['title']) + r'$', text))
    if len(titles) != 1:
        raise ValueError('紫微电子传本卷题不能唯一定位')
    # Only remove the preceding modern previous/next-volume navigation. Nothing
    # inside the ancient text is normalized, deduplicated or silently repaired.
    start = titles[0].start()
    body = text[start:]
    sections = sections_for_text(key, REVISION, body)
    metadata = {'source_id': pin['source_id'], 'source_revision_id': pin['revision_id'],
        'source_url': source_url(key), 'projection_version': 1,
        'projection': '原归档网页重提取；仅去卷题之前的网页上/下卷导航，不改正文字符、次序及换行。',
        'excluded_navigation_characters': start, 'text_status_note': NOTE,
        'sections': sections, 'registered_electronic_text_complete': True,
        'ancient_edition_complete': False, 'collation_complete': False, 'algorithm_verified': False}
    return body, metadata


def verify_record(row):
    if row['revision'] != REVISION or row['unit_key'] not in PINS:
        raise ValueError('未知紫微电子版本')
    text, metadata = projection(row['unit_key'], row['raw_text'].encode('utf-8'))
    if (text != row['text_original'] or metadata != json.loads(row['source_metadata_json'])
            or row['source_url'] != source_url(row['unit_key'])):
        raise ValueError('紫微正文、篇界或出处与固定网页不一致')

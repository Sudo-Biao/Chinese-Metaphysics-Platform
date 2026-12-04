"""Fixed public four-juan electronic witness with modern additions separated.

This is NOT the six-juan 1925 scan and is never spliced into its transcription.
Whole volumes remain available; explicitly delimited method chapters can be
retrieved as complete units. Uncollated characters and original cases survive.
"""
from functools import lru_cache
from hashlib import sha256
import json
import re

from .import_research_texts import ReadingText

EDITION = 'zengshan-buyi-wikisource-2572918'
REVISION = '2572918'
SOURCE_URL = 'https://zh.wikisource.org/w/index.php?oldid=2572918&title=%E5%A2%9E%E5%88%AA%E5%8D%9C%E6%98%93'
RAW_SHA256 = '752f78fc2822dd844ce0ee790a902c1a2a7ffde18ee9fbd6cbfbdc30f4ca2391'
LABEL = '维基文库四卷电子传本·固定修订2572918（非1925影印校本）'
NOTE = ('本电子传本自述录入未仔细校对，保留疑字、缺题和卦例，不凭模型补字。'
        '现代录入者言、原剑增订及网页目录另存，不进入古籍证据。'
        '本条只核电子文字、篇界与归属，不等于影印校勘、原刊完整或规则的现实效力已验证。')
PINS = {
    'preface.txt': ('增刪卜易序', 'f83c7ab507db7c350dd07a3e30549a115d4a88bf3bd0fab6dbb42ba3099ec72c'),
    'juan-1.txt': ('增刪卜易卷之一', 'b58a46abe101a054b228dfbf527e10d48ac853416805acb57ae70e5f0817a9d4'),
    'juan-2.txt': ('增刪卜易卷之二', 'ab3e567be6ac1f334fcf45f4978a0cd5f75c78c830ceda4685c41b2ee13067c9'),
    'juan-3.txt': ('增刪卜易卷之三', '4738137cd8196d1f7368e7f053646d4455782d15d2730d5323fd8a4d0dccb886'),
    'juan-4.txt': ('增刪卜易卷之四', '45b4b612fd3d1ad6ce35eccc94531729fefb4df0e510830a1d8187850e91403b'),
}
# Exact headings, not a classifier that might mistake a case sentence for a
# boundary. Only complete spans below receive section_complete; the rest of the
# volumes are retained and readable but do not acquire invented chapter marks.
CHAINS = {
    'juan-1.txt': [
        ['用神章第八','用神元神忌神仇神章第九','元神忌神衰旺章第十','五行相生章第十一',
         '五行相克章第十二','克處逢生章第十三','動靜生克章第十四','動變生克沖合章第十五',
         '四時旺相章第又十五','月將章第十六','日辰章第十七','六神章第十八'],
        ['旬空章第二十六','生旺墓絕章第又二十六','各門類題頭總注章第又二十六',
         '各門類應期總注章第又二十六','歸魂遊魂章第又二十六']],
    'juan-2.txt': [['月破章第二十七','飛伏神章第二十八','進神退神章第二十九',
                    '隨鬼入墓章第三十','獨發章第三十一','兩現章第三十二','《星煞章》第三十三']],
    'juan-3.txt': [['終身功名有無章第三十八','壽元章第三十九'],
                   ['學業章第四十五','治經章第四十六','延師章第四十七','求名章第四十八','童試章第四十九'],
                   ['署印謀差章第六十一','面聖上書﹑叩閹﹑獻策﹑入條陳﹑劾奏章第六十二']],
}


def heading_offset(text, title):
    found = list(re.finditer(r'(?m)^' + re.escape(title) + r'$', text))
    if len(found) != 1:
        raise ValueError('固定电子本题头缺失或重复，停止猜测篇界')
    return found[0].start()


def sections_for_text(key, revision, text):
    if key not in PINS or revision != REVISION or sha256(text.encode()).hexdigest() != PINS[key][1]:
        raise ValueError('增删卜易电子本正文或修订不一致')
    result = []
    for chain in CHAINS.get(key, []):
        for title, following in zip(chain, chain[1:]):
            start, end = heading_offset(text, title), heading_offset(text, following)
            if start >= end or (result and start < result[-1]['end']):
                raise ValueError('增删卜易原题头次序不符')
            result.append({'title': title, 'start': start, 'end': end,
                'boundary_review': '固定电子修订原题至下一原题；保留全部连续说明与卦例，尚未影印校勘。'})
    return result


@lru_cache(maxsize=1)
def project_document(raw):
    if sha256(raw).hexdigest() != RAW_SHA256:
        raise ValueError('网页不是已核定的增删卜易固定修订')
    html = raw.decode('utf-8')
    revision = re.search(r'"wgRevisionId"\s*:\s*(\d+)', html)
    if not revision or revision[1] != REVISION or 'creativecommons.org/licenses/by-sa/4.0' not in html:
        raise ValueError('固定修订或授权不符')
    parser = ReadingText(require_content_root=True)
    parser.feed(html)
    text = parser.text()
    if not parser.root_seen or len(text) != 132775:
        raise ValueError('正文没有完整提取，不能以状态标志或错误页充正文')
    titles = [h['title'] for h in parser.headings if h['level'] == 2]
    expected = ['增刪卜易序','錄入者言','原劍增訂說明','目錄', *[p[0] for k,p in PINS.items() if k != 'preface.txt']]
    if titles != expected or not text.rstrip().endswith('增刪卜易卷之四終。'):
        raise ValueError('序、现代说明、四卷的次序或末尾不符')
    offsets = [heading_offset(text, title) for title in expected]
    if offsets != sorted(offsets):
        raise ValueError('电子版本的分层次序改变')
    bodies = {'preface.txt': text[offsets[0]:offsets[1]]}
    for index, key in enumerate(k for k in PINS if k != 'preface.txt'):
        bodies[key] = text[offsets[index+4]:offsets[index+5] if index<3 else len(text)]
    for key, body in bodies.items():
        sections_for_text(key, REVISION, body)
    # Preserve, do not erase: these ranges have a separate editorial file and
    # are not indexed as ancient assertions, even when they contain old terms.
    editorial = text[:offsets[0]] + text[offsets[1]:offsets[4]]
    return bodies, editorial


def projection(key, raw):
    bodies, _ = project_document(raw)
    if key not in bodies:
        raise ValueError('未知增删卜易卷次')
    body = bodies[key]
    return body, {'source_url': SOURCE_URL, 'source_revision_id': REVISION,
        'source_raw_sha256': RAW_SHA256, 'projection_version': 1,
        'projection': '定位mw-content-text内的正文，按明确卷题连续切分；序单列，现代说明与网页目录隔离。正文、卦例、异体字和疑字不改。',
        'text_status_note': NOTE, 'sections': sections_for_text(key, REVISION, body),
        'collation_complete': False, 'ancient_edition_complete': False, 'algorithm_verified': False}


def verify_record(row):
    if row['revision'] != REVISION:
        raise ValueError('增删卜易电子本版本不符')
    text, metadata = projection(row['unit_key'], row['raw_text'].encode())
    if text != row['text_original'] or metadata != json.loads(row['source_metadata_json']) or row['source_url'] != SOURCE_URL:
        raise ValueError('增删卜易正文、分层或来源与原网页不一致')

"""把十二宫完整篇章、逐星条文与本盘实际位置绑定，不把关键词当成规则结论。

使用固定三卷电子传本中的卷二；原文、分段偏移与摘要保留。
这不是明刊七卷底本，也不是自动完成逐句生克制化或影印校勘。
"""
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import re

SOURCE_ID = 'ziwei-quanshu-juan2-1963110'
TEXT_SHA = '8f3355c23e324e2de6951f68566d5e7cf878187adb7662c63ac58020286def97'
PATH = Path(__file__).resolve().parents[2] / 'knowledge/corpus/data/research_texts' / SOURCE_ID / 'reading.txt'
PALACES = ('命宫','兄弟宫','夫妻宫','子女宫','财帛宫','疾厄宫','迁移宫','交友宫','官禄宫','田宅宫','福德宫','父母宫')
HEADINGS = ('一 命宫','二兄弟','三妻妾','四子女','五财帛','六疾厄','七迁移','八奴仆','九官禄','十田宅','十一福德','十二父母')
STARS = ('紫微','天机','太阳','武曲','天同','廉贞','天府','太阴','贪狼','巨门','天相','天梁','七杀','破军',
         '文昌','文曲','左辅','右弼','禄存','擎羊','陀罗','火星','铃星','天魁','天钺','斗君',
         '地劫','天空','天伤','天使','天马','化禄','化权','化科','化忌')
SOURCE = {'source_id':SOURCE_ID, 'work':'紫微斗数全书', 'chapter':'卷二·十二宫',
    'revision':'1963110','text_sha256':TEXT_SHA,'license':'CC-BY-SA-4.0','attribution':'维基文库贡献者',
    'url':'https://zh.wikisource.org/w/index.php?title=紫微斗數全書/卷二&oldid=1963110',
    'status':'固定电子传本待影印校勘；原文中的历史断语不是个人事实',
    'reader_href':'/api/v1/knowledge/corpus/research-texts/' + SOURCE_ID + '/download'}


@lru_cache(maxsize=1)
def palace_sections():
    raw = PATH.read_bytes()
    if sha256(raw).hexdigest() != TEXT_SHA:
        raise ValueError('紫微卷二原文摘要不符，停止条文绑定')
    text = raw.decode('utf-8')
    hits = [re.search(r'(?m)^' + re.escape(h) + r'\s*$',text) for h in HEADINGS]
    if any(h is None for h in hits) or [h.start() for h in hits] != sorted(h.start() for h in hits):
        raise ValueError('卷二十二宫篇界不齐或乱序')
    result = {}
    token = '|'.join(STARS + ('羊陀','火铃','魁钺','左辅右弼','文昌文曲'))
    for index,(palace,heading,hit) in enumerate(zip(PALACES,HEADINGS,hits)):
        end = hits[index+1].start() if index+1 < len(hits) else len(text)
        body = text[hit.end():end].strip()
        # 连续原文分块保留全部续行，不把“天府同”等分支误当新的天府主条。
        # 命宫先按“星名+五行”的论星总段定位，避免把正文换行后的天梁等续句误作主条。
        suffix = r'(?=(?:属|星)?[土水金木火]+[，,]|，南斗浮星|乃空亡)' if palace == '命宫' else r'(?!同|与)'
        # 官禄末尾的专题诗不是斗君续文或第二条太阳主文。
        prose_end = body.find('定公卿') if palace == '官禄宫' else -1
        prose = body[:prose_end] if prose_end >= 0 else body
        boundaries = [m for m in re.finditer(r'(?m)^('+token+r')'+suffix+r'[^\n]*',prose)
                      if not re.search(r'吉凶诀[：:]?\s*$',m.group())]
        # 迁移宫传本第一条为“紫微同左右…”，这是本宫首条，不是上条续句。
        first = re.match(r'('+token+r')[^\n]*',prose)
        if first and (not boundaries or boundaries[0].start() > 0):
            boundaries.insert(0,first)
        blocks = []
        for j,m in enumerate(boundaries):
            stop = boundaries[j+1].start() if j+1 < len(boundaries) else len(prose)
            block = body[m.start():stop].strip()
            names = [s for s in STARS if block.split('\n',1)[0].startswith(s)]
            if m[1] == '羊陀': names = ['擎羊','陀罗']
            if m[1] == '魁钺': names = ['天魁','天钺']
            if block.startswith('文昌文曲'): names = ['文昌','文曲']
            if block.startswith('左辅右弼'): names = ['左辅','右弼']
            if block.startswith('火星铃星'): names = ['火星','铃星']
            blocks.append({'anchor_names':names,'original':block,'start_offset':m.start(),'end_offset':stop})
        result[palace] = {'heading':heading,'original':body,'blocks':blocks,'start_offset':hit.start(),
                          'end_offset':end,'source':SOURCE}
    return result


def build_palace_text_contexts(chart):
    from .condition_analysis import palace_scope, stars
    sections = palace_sections()
    records = []
    for palace in chart.get('palaces') or []:
        name = palace.get('name')
        section = sections.get(name)
        if not section:
            continue
        scope = palace_scope(chart,palace)
        if not scope.get('available'):
            continue
        own = stars(palace)
        majors = [s for s in own if s['group'] == 'major_stars']
        anchor_names = {s['name'] for s in majors}
        blocks = [b for b in section['blocks'] if anchor_names & set(b['anchor_names'])]
        all_stars = [s for p in scope['palaces'] for s in p['stars']]
        contexts = []
        for b in blocks:
            mentions = [s for s in STARS if s in b['original']]
            contexts.append({**b, 'mentioned_star_locations':[s for s in all_stars if s['name'] in mentions],
                'missing_mentions':[s for s in mentions if not any(x['name'] == s for x in all_stars)],
                'interpretation':'上列是整条原文及本盘星位对照。原条的同宫、会照、庙陷、加煞和救应必须分支判断；点名不等于成立。'})
        absent = [s['name'] for s in majors if not any(s['name'] in b['anchor_names'] for b in blocks)]
        records.append({'palace':name,'branch':palace.get('earthly_branch'), 'palace_idx':palace.get('index'),
            'scope':scope,'source_chapter':section['heading'], 'full_chapter':section['original'],
            'star_contexts':contexts,'unmatched_star_texts':absent,'source':SOURCE,
            'modern_reading':scope['narrative'],
            'note':('本宫无正曜，展示整篇与对宫记录供核对；不把借照星直接写成坐守。' if not majors else
                    '已匹配本宫主星整条文字；未把所有原文分支转成可执行规则。') +
                    (' 本传本未定位到独立主条：'+'、'.join(absent)+'，不借其他宫补写。' if absent else '')})
    return {'available':bool(records), 'palaces':records,'indexed_palace_count':len(sections),
        'matched_palace_count':len(records),'source':SOURCE,
        'coverage':'十二宫完整篇章与实际主星整条上下文；结构定位与专业裁决分开记录'}

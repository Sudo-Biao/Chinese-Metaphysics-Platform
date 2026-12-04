"""Edition-bound reading help when there is no publishable model answer.

Editorial directions are explicitly labelled. Quotations are obtained from the registered
text, with byte-integrity checks, source offset and revision; never from an AI response.
"""
import re
from knowledge.corpus.normalization import normalize_search_text
from knowledge.corpus.reading_context import reader_link

ZHOU = 'zhouyi-kanripo-kr1a0001'
CLEAR = 'qingjing-jing-kanripo-kr5c0001'
CAL = 'xingli-kaoyuan-kanripo-kr3g0050'
LINE_MARKS=r'初[六九]|上[六九]|[六九][二三四五]|用[六九]'


def book_line(book, name, label, start, end, plain):
    raw = book['text_original']
    while start < end and raw[start].isspace():start+=1
    while end > start and raw[end-1].isspace():end-=1
    if end <= start or any(a['start'] < end and a['end'] > start for a in book.get('excluded_annotations', [])):
        return None
    return dict(title=name, label=label, chapter=book['title'], quote=raw[start:end], text=plain,
        edition_id=book['edition_id'], unit_key=book['unit_key'], revision=book['revision'],
        start=start, end=end, text_sha256=book['text_sha256'], reader_href=reader_link(book['edition_id'],book['unit_key'],start))


def anchored(library, edition, key, name, label, excerpt, plain):
    b=library.unit(edition,key,limit=30000)
    if not b:return None
    start=b['text_original'].find(excerpt)
    if start<0:return None
    return book_line(b,name,label,start,start+len(excerpt),plain)


def image_windows(book, segments):
    """This edition puts all Qian line images together; the other 63 interleave them."""
    images=[s for s in segments if '象传' in s['label']]
    if not images:return {}
    big=images[0]
    if book['unit_key']=='KR1a0001_001.txt':
        marks=[('初九','潛龍勿用'),('九二','見龍在田'),('九三','終日乾乾'),('九四','或躍在淵'),
               ('九五','飛龍在天'),('上九','亢龍有悔'),('用九','用九')]
        raw=book['text_original'][big['start']:big['end']]
        keys=['「'+anchor+'」' for _,anchor in marks]
        if any(raw.count(k)!=1 for k in keys):return {}
        offsets=[big['start']+raw.index(k) for k in keys]+[big['end']]
        if offsets!=sorted(offsets):return {}
        return {'大象':(big['start'],offsets[0]),**{name:(offsets[i],offsets[i+1]) for i,(name,_) in enumerate(marks)}}
    out={'大象':(big['start'],big['end'])}
    for line,s in zip(segments,segments[1:]):
        if line['kind']=='jing' and '象传' in s['label'] and re.fullmatch(LINE_MARKS,name:=line['label'].split(' · ')[-1]):
            out[name]=(s['start'],s['end'])
    return out


def reading_guide(module, question, library):
    if module not in ('yijing','sanqing','knowledge','agent'):return None
    q=normalize_search_text(question)
    label,body,quotes,links='','',[],[]
    if module in ('yijing','knowledge') and any(w in q for w in ('形而上','形而下','道器','道和器','道与器')):
        label='《系辞上传》如何区分道与器'
        body='这两个词在同一段里相对而说：“道”指向使事物如此的道理，“器”指已经落实成形的事物。下文接着谈变化与施行，并非给具体器物排等级。'
        quotes=[anchored(library,ZHOU,'KR1a0001_065.txt','周易','传 · 系辞上传','是故形而上者謂之道，\n形而下者謂之器。',
                         '这是本文对举的两句。上面的现代说法是导读，不是替原文增添的定义。')]
    elif module=='yijing':
        edition=next((b for b in library.books() if b['edition_id']==ZHOU and b['inventory_complete']),None)
        if not edition:return None
        units=[];mentions=[]
        for u in edition['units']:
            match=re.fullmatch(r'第\d+卦·(.+?)（.*',u['title'])
            if match:
                aliases=[normalize_search_text(match[1]+'卦'),normalize_search_text('《'+match[1]+'》')]
                for a in aliases:
                    mentions.extend((v.start(),v.end(),u['unit_key']) for v in re.finditer(re.escape(a),q))
                if any(a in q for a in aliases):units.append(u)
        if not units:
            if not ('卦辞' in q and '爻辞' in q):return None
            units=[next(u for u in edition['units'] if u['unit_key']=='KR1a0001_001.txt')]
            label='以乾卦区分经、爻、传'
        else:label='按所问卦读经传'
        wanted_all=list(dict.fromkeys(re.findall(LINE_MARKS,q)))
        per_unit={}
        mentions.sort()
        if len(units)>1 and any(re.search(LINE_MARKS,q[m[1]:n[0]]) for m,n in zip(mentions,mentions[1:])):
            for i,(_,end,key) in enumerate(mentions):
                per_unit.setdefault(key,[]).extend(re.findall(LINE_MARKS,q[end:mentions[i+1][0] if i+1<len(mentions) else None]))
        if len(units)>3:return None  # don't silently truncate a many-hexagram comparison
        body='卦辞说全卦，爻辞说特定爻位；《象》是传文。先看所问的是全卦还是某一爻，再回到同一篇对读。'
        for u in units:
            wanted=per_unit.get(u['unit_key'],wanted_all)
            b=library.unit(ZHOU,u['unit_key'],limit=30000)
            if not b or not b['context_complete']:return None
            segs=(b.get('textual_structure') or {}).get('segments',[])
            rows=[s for s in segs if s['label']=='经 · 卦辞']
            lines=[s for s in segs if s['kind']=='jing' and s['label']!='经 · 卦辞']
            chosen=[s for s in lines if s['label'].split(' · ')[-1] in wanted] if wanted_all else lines[:1]
            rows+=chosen
            if wanted and len(units)==1:
                not_here=[w for w in wanted if not any(s['label'].endswith(' · '+w) for s in lines)]
                if not_here:body+=' '+u['title'].split('（')[0]+'在此本没有标作“'+'、'.join(not_here)+'”的爻辞。'
            for s in rows:
                a,end=s['start'],s['end']
                plain=('这里是整卦的总辞，下列爻位另有自己的辞。' if s['label']=='经 · 卦辞' else
                       '这句针对'+s['label'].split(' · ')[-1]+'的位置，不是把整卦都断成这一句。')
                quotes.append(book_line(b,'周易',s['label'],a,end,plain))
            images=image_windows(b,segs)
            if u['unit_key']=='KR1a0001_001.txt' and '九五' in wanted and '大人' in q and any(w in q for w in ('何','谁','指','意思','解释','逐字')):
                label='乾九五的“大人”指什么'
                body='九五爻辞说利见大人。《文言》从德行解释“大人”，这里讲的是怎样的人值得相见，并没有指定现实中的某个人。'
                quotes.append(anchored(library,ZHOU,u['unit_key'],'周易','传 · 文言释大人',
                    '夫\n「大人」\n者、與天地合其德，\n與日月合其明，','这是《文言》对大人德行的说明，不是九五爻辞本身。'))
            for name in ['大象']+[s['label'].split(' · ')[-1] for s in chosen]:
                if name not in images:continue
                role='大象' if name=='大象' else name+'小象'
                gloss='这段以整卦的卦象说明取义。' if name=='大象' else '这段是《象》传针对'+name+'这一爻的解释，与整卦的大象分别阅读。'
                quotes.append(book_line(b,'周易','传 · '+role,*images[name],gloss))
    elif module=='sanqing' and any(t in q for t in ('上香','礼敬','清静','消灾')):
        label='这次上香在页面上意味着什么'
        body='如果今天已经在本页上过香，不用再点；本页按本机日期记录每日一次礼敬，鸣磬可自行开关。《清静经》这段讲澄心，与按钮是否点过是两件事。'
        quotes=[anchored(library,CLEAR,'KR5c0001_000.txt','太上老君说常清静妙经','清静之义',
            '夫人神好清而心擾之人心\n好靜而慾牽之常能遣其欲而心自靜澄其\n心而神自清',
            '这段说的是心受欲望牵扰，以及澄心的工夫；它不是对每天点击上香次数的规定。')]
        if not any(w in q for w in ('上香','礼敬','消灾')) and any(w in q for w in ('澄心','遣欲','清静')):
            label='《清静经》所说的澄心'
            body='这段先分说神与心受到怎样的牵扰，再说遣欲、澄心：欲念的牵引减轻，心才能安静；澄其心，才谈神自清。这是经文中的次第。'
    elif module=='knowledge' and '阴阳' in q and '五行' in q:
        label='阴阳和五行分别在讲什么'
        body='阴阳说的是两端相待、交替的关系；五行则分列水、火、木、金、土，并讨论它们怎样相生、相克。两套概念可以合读，却不是同一个分类。'
        quotes=[anchored(library,ZHOU,'KR1a0001_065.txt','周易','系辞上传','一陰一陽之謂道，','这里用一阴一阳说“道”，没有在此句列出五行。'),
                anchored(library,CAL,'KR3g0050_001.txt','御定星历考原','卷一 · 五行',
                         '六經論五行者始見於禹其作洪範也一五行一曰水\n二曰火三曰木四曰金五曰土',
                         '这是《星历考原》转述《洪范》的五行次序，并非本项目据《洪范》原本作的校勘。'),
                anchored(library,CAL,'KR3g0050_001.txt','御定星历考原','卷一 · 图书的生克说',
                         '在圖則左旋而相\n生在書則右轉而相克也','这里分别说图的相生与书的相克，是这一段的具体语境。')]
    elif module=='agent':
        from .modules import route_question, profile
        candidates=route_question(question)
        paths={'bazi':'/bazi','ziwei':'/ziwei','yijing':'/yijing','qimen':'/qimen','liuyao':'/liuyao','fengshui':'/fengshui',
               'xuankong':'/fengshui?view=xuankong','yangzhai':'/fengshui?view=yangzhai','daily':'/guardian','date':'/dayun','knowledge':'/knowledge','sanqing':'/sanqing'}
        if len(candidates)<2 or not all(k in paths for k in candidates):return None
        label='这个问题要分开核对'
        notes={'bazi':'用生辰排四柱，月令、透干与藏干属这一套方法。','ziwei':'从十二宫、三方四正与四化读本盘。','liuyao':'依据本次成卦、动爻、月建与日辰取用。',
               'qimen':'依起局时刻、用事及门星神所在宫位论条件。','yijing':'按所读卦、爻与传文解释文本。',
               'daily':'看具体一日的历注、十二时辰与当日读章。','date':'先定用事，再逐一比较候选日期的宜忌与制约。',
               'fengshui':'宅卦按坐方，命卦按人，两份方位表分别看。','xuankong':'按建造时段、坐山和向首排山向星，再叠加年月星。',
               'yangzhai':'分辨门、主、灶的实际卦位，核对三组配合和专条。','sanqing':'本页记录礼敬，也可对读经文，不作个人排盘。',
               'knowledge':'按书名、版本、篇章查原文，区分经文、传注和后人解释。'}
        body=' '.join(profile(k)['name']+'：'+notes[k] for k in candidates)+' 同名术语要回到各自的排法，不把一张盘的结果移作另一张盘的事实。'
        links=[dict(title=profile(k)['name'],href=paths[k]) for k in candidates]
    else:return None
    if not label or any(v is None for v in quotes) or (not quotes and not links):return None
    return dict(title=label,text=body,quotes=quotes,links=links,kind='edition_reading_guide_not_ai')

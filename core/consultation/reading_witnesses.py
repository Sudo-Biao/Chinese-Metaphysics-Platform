"""Carry the question/meaning/source relationship through composition and review."""
import re

from .reading_intents import clauses, resolved_parts
from knowledge.corpus.normalization import normalize_fidelity_text


def navigation(view, passages):
    """Use real passage IDs and offsets from this run, never copy sample S/P numbers."""
    required = set(view.get('required_meanings', ()))
    result = []
    for source in view.get('sources', []):
        own = [p for p in passages.values() if p['source_id'] == source['id']]
        for m in source.get('meaning_marks', []):
            a,b = m['start'],m['end']
            hits = [p for p in own if a<p['end_offset'] and p['start_offset']<b]
            if not hits or hits[0]['start_offset']>a or hits[-1]['end_offset']<b or any(
                    x['end_offset'] != y['start_offset'] for x,y in zip(hits,hits[1:])):
                from .evidence import AnswerRejected
                raise AnswerRejected('章义原句不能完整绑定本次引文：'+m['label'])
            result.append({'key':m['key'], 'question_relation':m['label'], 'speaker_or_role':m['voice'],
                'reading_aid_not_a_quote':m['gloss'], 'limit':m['limit'], 'required':m['key'] in required,
                'passage_ids':[p['id'] for p in hits]})
    return result


def expectations(view, plan, nav):
    result = []
    foci = plan.get('focus', [])
    pieces = [(f['id'],part) for f in foci for part in clauses(f['question'])]
    keys_by_id = {f['id']:set() for f in foci}
    for (qid,_),(_,matched) in zip(pieces,resolved_parts(view['module'],[p for _,p in pieces])):
        keys_by_id[qid].update(matched)
    for focus in foci:
        keys = keys_by_id[focus['id']]
        if len(plan['focus']) == 1: keys = view.get('required_meanings',keys)
        for item in nav:
            if item['required'] and item['key'] in keys:
                result.append({'question_id':focus['id'], 'key':item['key'], 'relation':item['question_relation'],
                    'role':item['speaker_or_role'], 'limit':item['limit'], 'passage_ids':item['passage_ids']})
    return result


def direct_check(claims, view):
    if view.get('answer_mode') != 'full_reading' or not view.get('required_meanings'): return
    from .answer_protocol import passages_for
    from .evidence import AnswerRejected
    nav = navigation(view, passages_for(view))
    if set(view['required_meanings']) - {i['key'] for i in nav}:
        raise AnswerRejected('直接回答所需的章义原段未全部定位，不能用同书别段代证')
    direct = next((x for x in claims if x.get('section')=='answer'),{})
    refs = set(direct.get('passage_ids',[]))
    if view.get('reading_examples'):
        from .reading_examples import check_month_assignments
        check_month_assignments(direct.get('text',''),view['reading_examples'])
    for f in view.get('facts',[]):
        if f.get('origin')=='server_worked_example' and f['id'] not in direct.get('fact_ids',[]):
            raise AnswerRejected('answer 节：本题有具体日数，请直接答出各日查表结果，绑定本次换算 '+f['id']+' 及原表。')
    for item in nav:
        if item['required'] and not set(item['passage_ids']) <= refs:
            raise AnswerRejected('answer 节：直接答句须挂接「'+item['question_relation']+'」的实际原段 '+
                                 '、'.join(item['passage_ids'])+'，不能只引同书别段或在文末补列。')
    if 'house-fixed' in view['required_meanings']:
        # The user should not have to read the limitations at the bottom to
        # learn that a concrete recommendation was drawn from one particular house.
        for part in re.split(r'\n\s*\n',direct.get('text','')):
            paragraph = normalize_fidelity_text(part)
            if re.search(r'左厢|左廊|西命子孙|自不安床|空作客座|留作客座',paragraph) and not (
                    re.search(r'艮山坤向|坐艮向坤|坐艮.{0,3}朝坤',paragraph) and re.search(r'东(?:四)?命',paragraph)):
                raise AnswerRejected('answer 节：若直接列原例的左厢、左廊等处置，须在同段交代艮山坤向、东命宅主；不要把个案读成通用住宅办法。')
    # High-specificity observed inversions. Other wording is judged against
    # the bound original by the independent semantic reviewer, not by regex.
    forbidden = {
        'month-dissent': r'醉醒子(?:明确|也|同样|完全)?(?:赞成|支持|主张|坚持|认可)(?:机械|严格|一律|只)?(?:按|以)?(?:固定[的]?天数|固定[的]?日数|三五七日为限|一刀切)|醉醒子(?:否认|否定)(?:月内)?(?:主气)?(?:有)?(?:初中末|深浅)',
        'house-fixed': r'(?:原书|书中|师答)(?:要求|主张)(?:所有|每[户个座]).{0,8}(?:都|必须).{0,4}(?:改[变换]?朝向|重建)',
        'body-rebuttal': r'(?:作者本人|作者最终|该篇作者)(?:赞成|主张|支持)(?:用|以)?(?:世身|身爻)(?:来)?(?:代替|取代|替代|代)世',
        'qimen-near-before': r'前近后远(?:时|则|应|要|可|仍|当|宜|用|是|归为)*(?:置闰)',
        'qimen-near-after': r'前远后近(?:时|则|应|要|可|仍|当|宜|用|是|归为)*(?:超神)',
    }
    for b in '未丑':
        forbidden['glyph-wanli-'+b] = r'(?:明万历本|明刻本|万历刻本)(?:在[未丑]月(?:首表)?末项|此处|这里|原字|一栏|末项|原文|明确|上|中|所)?(?:作|写作|录作|写的是|用的是)巳土'
        forbidden['glyph-siku-'+b] = r'四库(?:系|本|电子本|本电子录文|系电子本|电子录文|电子转录)(?:此处|原字|末项|中|所)?(?:作|写作|录作|写的是|用的是)己土'
    for claim in claims:
        if claim.get('kind') == 'explanation' and {'house-fixed','house-priority'}<=set(view['required_meanings']):
            text=normalize_fidelity_text(claim.get('text',''))
            for key,cue in [('house-priority','第一问|首问|前一问'),('house-fixed','第二问|后一问|这段追问')]:
                if re.search(r'(?:'+cue+r')[^。！？；]{0,26}(?:没有|未(?:见|列|给|提供)|只说|问的是|答的是|答者说|主张|说的是)',text):
                    need=next(i['passage_ids'] for i in nav if i['key']==key)
                    if not set(need)<=set(claim.get('passage_ids',[])):
                        raise AnswerRejected(claim.get('section','解释')+' 节：这一节说明了具体问答所说或未说的内容，须绑定那一问自己的原段 '+ '、'.join(need)+'。')
        for field in ('wenyan','text'):
            content = normalize_fidelity_text(claim.get(field,''))
            if 'house-fixed' in view['required_meanings'] and '子侄' in content and not re.search(r'(?:非|不是|并非|不能译[作成])子侄',content):
                raise AnswerRejected((claim.get('section') or '引文释义')+' 节：此宅例分别写西命子孙、与弟姪合命者，弟姪应释作弟侄，不要合并成子侄。')
            for key,pattern in forbidden.items():
                # “并不是醉醒子主张……” / “有人误以为……，其实……” are
                # not the author's assertion. Let the semantic reviewer inspect them.
                matches = re.finditer(pattern,content) if key in view['required_meanings'] else ()
                if any(not re.search(r'(?:并非|不是|并不是|误以为|误称|不能说|不代表|不等于|误读为|误解为).{0,4}$',content[:m.start()])
                       and not re.match(r'.{0,3}(?:是误读|的说法不对|并不成立|是错的)',content[m.end():]) for m in matches):
                    raise AnswerRejected((claim.get('section') or '引文释义')+' 节：主张归属或条件方向与绑定原段相反，请重读「'+
                                         next(i['question_relation'] for i in nav if i['key']==key)+'」。')


def review_link_failures(expected, links):
    failures = []
    for item in expected:
        refs = {pid for link in links if link['question_id']==item['question_id']
                for span in (link,*link.get('additional',())) for pid in span['evidence_ids']}
        if not set(item['passage_ids']) <= refs:
            failures.append({'question_id':item['question_id'],'issues':['此问的白话答句没有绑定「'+item['relation']+
                '」的对应原段（'+'、'.join(item['passage_ids'])+'），不能用另一子问或同书其他段代证。']})
    return failures


def editorial_guide(packet):
    """A transparent non-AI reading aid for a supported text question, even offline."""
    from knowledge.corpus.reading_context import passage_link
    from .reading_examples import month_row_plain
    keys = packet.get('required_meanings',[])
    if (not keys or packet['calculation'].get('status') != 'not_requested' or not packet.get('scope_coverage')
            or any(row['status']!='context_found_not_verified' for row in packet['scope_coverage'])
            or packet.get('research',{}).get('status')!='bounded_search_completed'):
        return None
    quotes = {}
    examples = {k:' '.join(e['text'] for e in packet.get('reading_examples',[]) if e['key']==k) for k in keys}
    for source in packet['sources']:
        for mark in source.get('meaning_marks', []):
            if mark['key'] not in keys: continue
            a,b = mark['start']-source['context_start'],mark['end']-source['context_start']
            literal = source['context_original'][a:b]
            plain = month_row_plain(mark['key'],literal) or mark['gloss']
            quotes[mark['key']] = {'meaning_key':mark['key'],'title':source['title'],'label':mark['voice'],'chapter':source['chapter'],
                'quote':literal, 'text':' '.join(filter(None,(plain,examples[mark['key']],mark['limit']))),
                'reader_href':passage_link(source,mark['start'],mark['end']), 'edition_id':source['edition_id'], 'unit_key':source['unit_key'],
                'revision':source['revision_id'], 'text_sha256':source['text_sha256'], 'start':mark['start'], 'end':mark['end']}
    if not all(k in quotes for k in keys): return None
    rest = packet.get('questions_without_reading_note',[])
    scope = '以下按提问条件选段；白话是编辑释读，不是个人排盘结论。'
    if rest:
        scope = '这份导读先答有原文可核的部分。另一问「'+'」「'.join(rest)+'」需要另外的依据。'
        if packet.get('module')=='bazi' and any(re.search(r'升职|升迁|晋升',normalize_fidelity_text(r)) for r in rest):
            scope += '分日表能查出月内用事，不能读出单位的人事决定。要判断自己的晋升机会，可以对照岗位要求、最近一次考核以及是否有职缺；若另问本盘传统上怎样看行运，则需四柱、起运及本步大运。'
    return {'title':'按这道问题对读原文', 'text':scope,
            'quotes':[quotes[k] for k in keys], 'links':[], 'kind':'edition_reading_guide_not_ai'}

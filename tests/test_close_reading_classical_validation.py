"""Real edition bytes, synthetic questions and adversarial receipts; not a scholarly certification."""
import asyncio
import json
from functools import lru_cache
from urllib.parse import parse_qs, urlsplit

import pytest

from api.consultation_stream import consultation_agent_stream
from core.consultation.agents import answer_view, compose_prompt, fallback_focus, read_review, review_prompt
from core.consultation.answer_protocol import passages_for, quote_selection
from core.consultation.evidence import AnswerRejected, prepare_evidence
from core.consultation.modules import public_modules, route_question
from core.consultation.reading_scope import reading_profile
from core.consultation.reading_examples import month_examples
from core.consultation.reading_intents import clauses, intake_hints, optional_keys, requested, resolved_parts
from core.consultation.reading_witnesses import direct_check, editorial_guide, expectations, navigation, review_link_failures
from knowledge.corpus.book_library import BookLibrary
from knowledge.corpus.meaning_units import BRANCHES, JIE, READINGS, catalog_for, locate

HOUSE_Q='八宅修造，住的人和房屋朝向冲突时以谁为先？如果老房子的朝向改不了怎么办？'
MONTH_Q='小暑过后出生，一个才过两天，另一个已经过了二十天，首表同一项吗？那各家都这么算吗？'
@lru_cache(maxsize=12)
def prepared(module,q):
    return prepare_evidence(q,module=module)


@pytest.mark.parametrize('module',[m['id'] for m in public_modules()])
def test_every_module_catalog_resolves_verified_original_not_gloss(module):
    menu=catalog_for(module)
    assert menu
    scope=reading_profile(module,'流年星放到中宫之后怎样顺飞？' if module=='xuankong' else '')
    sources=BookLibrary().meaning_contexts(menu,module,scope['required_works'])
    marks=[(s,m) for s in sources for m in s['meaning_marks']]
    assert {m['key'] for s,m in marks}==set(menu)
    for s,m in marks:
        a,b=m['start']-s['context_start'],m['end']-s['context_start']
        literal=s['context_original'][a:b]
        r=menu[m['key']]
        assert literal.startswith(r.first) and literal.endswith(r.last) and literal!=m['gloss']
        assert s['integrity_checked'] and s['revision_id'] and len(s['text_sha256'])==64
        with pytest.raises(ValueError): locate({**s,'work_id':'another-edition'},m['key'])


@pytest.mark.parametrize('module,q,wanted',[
    ('bazi','《三命通会》是不是说每过几天就一刀切地换一种五行，各家都这样认为？',['month-table','month-dissent']),
    ('bazi',MONTH_Q,['month-未','month-dissent']),
    ('bazi','不是问立春分日，只问小暑后的未月首表怎么分日？',['month-未']),
    ('fengshui',HOUSE_Q,['house-priority','house-fixed']),
    ('fengshui','屋基難更山向，書中有何解法？',['house-fixed']),
    ('fengshui','八宅：天醫和伏位各對應哪顆星？',['star-doctor','star-rest']),
    ('fengshui','我今天很生气。',[]),
    ('liuyao','卷三反对以世身代世，那月卦身也一样吗？',['body-old','body-rebuttal','body-month']),
    ('qimen','符首在节前七日、节后八日，取哪个更近？反过来呢？',['qimen-near-before','qimen-near-after']),
    ('qimen','符首节前八日、节后七日，互换又如何？',['qimen-near-before','qimen-near-after']),
    ('yangzhai','三进院子是哪一类？跟现代的三楼是一回事吗？',['yard-count']),
    ('ziwei','子女宫没有星曜，读哪一宫？',['palace-empty']),
    ('date','什么叫月破，为什么叫这个名字？',['calendar-month-break']),
    ('daily','日课里的月破是怎么定的，月建与日支要相冲吗？',['calendar-month-break']),
    ('xuankong','流年星放到中宫之后，怎样顺飞？',['calendar-year-star']),
    ('sanqing','清静经说遣欲澄心，是怎样说心被欲望牵扰的？',['clear-mind']),
    ('yijing','形而上和形而下是怎样区分的？',['way-vessel']),
    ('bazi','只凭小暑过去二十天就会升职吗？',[]),
])
def test_relation_changes_selected_propositions(module,q,wanted):
    assert requested(module,q)==wanted


def test_negative_prompts_do_not_remove_interrogatives_or_skip_unpunctuated_lines():
    from core.consultation.question_binding import positive_subjects
    assert '按人' in positive_subjects('是不是说按人，不是问宅卦，想问取舍？')
    assert '宅卦' not in positive_subjects('是不是说按人，不是问宅卦，想问取舍？')
    assert clauses('前一问没有标点\n第二问？')==['前一问没有标点','第二问？']
    assert route_question('我今天很生气')==['knowledge']
    assert 'bazi' in route_question(MONTH_Q)


def test_ambiguous_or_hostile_intake_cannot_install_a_witness():
    q='老屋的朝向动不了，有什么办法？'
    focus=[{'id':'Q1','question':q}]
    wrong={'question_id':'Q1','key':'star-rest','cue':'朝向动不了'}
    assert intake_hints([wrong],focus)==[wrong]
    assert not optional_keys('fengshui',q,[wrong]) # recognised question beats the AI suggestion
    assert not intake_hints([{**wrong,'cue':'用户根本没说过'}],focus)
    assert not intake_hints([{**wrong,'key':'another-database'}],focus)
    assert not optional_keys('bazi',q,[wrong])
    assert not BookLibrary().meaning_contexts(['house-fixed'],'fengshui',['zhouyi'])


def test_real_packet_preserves_the_complete_dialogue_and_narrow_source_grade():
    p=prepared('fengshui',HOUSE_Q)
    assert answer_view(p)['answer_mode']=='full_reading'
    src=next(s for s in p['sources'] if s.get('meaning_marks'))
    assert src['pdf_pages']==[38] and not src['section_complete'] and src['bounded_unit']=='dialogue'
    guide=editorial_guide(p)
    q1,q2=guide['quotes']
    assert '則當從命爲吉' in q1['quote'] and '又問' not in q1['quote']
    assert q2['quote'].startswith('又問屋基難更山向') and '大廳星子' in q2['quote']
    assert '左廂' in q2['quote'] and '自不安牀亦可' in q2['quote'] and '遙鞭' not in q2['quote']
    for row in guide['quotes']:
        qs=parse_qs(urlsplit(row['reader_href']).query)
        assert qs['revision']==[src['text_sha256']]
        assert src['context_original'][int(qs['start'][0]):int(qs['end'][0])]==row['quote']
    # Do not let this narrow text certify unrelated full methods, including in a compound request.
    for query in ('八宅怎么按出生年计算命卦？',HOUSE_Q+'另问，命卦怎么计算？'):
        pp=prepared('fengshui',query)
        assert answer_view(pp)['answer_mode']=='scope_only' and editorial_guide(pp) is None


def test_month_example_answers_each_day_and_preserves_disagreement():
    p=prepared('bazi',MONTH_Q)
    rows=editorial_guide(p)['quotes']
    assert '丁火用事七日' in rows[0]['quote'] and '己土一十八日' in rows[0]['quote']
    assert '第3日）：丁火' in rows[0]['text'] and '第21日）：己土' in rows[0]['text']
    assert '豈可以三五七日爲限哉' in rows[1]['quote']
    view=answer_view(p)
    plan={'focus':fallback_focus(MONTH_Q)}
    compiled=json.loads(compose_prompt(view,MONTH_Q,plan))
    assert compiled['meaning_navigation_not_evidence'] and 'worked_example_instruction' in compiled
    nav=navigation(view,passages_for(view))
    assert [(r['question_id'],r['key']) for r in expectations(view,plan,nav)]==[('Q1','month-未'),('Q2','month-dissent')]
    altered=prepare_evidence(MONTH_Q,module='bazi',retrieval_focus='立春玉井',reading_hints=[
        {'question_id':'Q1','cue':'小暑','key':'month-寅'}])
    assert {m['key'] for s in altered['sources'] for m in s.get('meaning_marks',[])}=={'month-未','month-dissent'}
    assert answer_view(prepared('bazi','只凭小暑过去二十天就会升职吗？'))['answer_mode']=='scope_only'


@pytest.mark.parametrize('b,j',list(zip(BRANCHES,JIE)))
def test_all_twelve_months_use_the_original_engine_interval_not_a_second_table(b,j):
    from core.bazi.seasonal import first_table_interval
    key='month-'+b
    source=BookLibrary().meaning_contexts([key],'bazi',['sanming-tonghui'])
    for ordinal in (1,7,8,12,13,30):
        expected=first_table_interval(b,ordinal-1)[0]
        result=month_examples(f'{j}后第{ordinal}日的首表怎么查？',source)
        assert len(result)==1 and f'第{ordinal}日：{expected}' in result[0]['text']
    assert not month_examples(f'{j}后第31日的首表怎么查？',source)
    assert not month_examples(f'{j}后大概过了七天，按首表怎么查？',source)
    assert not month_examples(f'{j}后第7至第8日，按首表怎么查？',source)


def test_distinct_printed_headings_do_not_become_a_continuous_quotation():
    p=prepared('fengshui','八宅的生气与天医对应哪颗星？')
    passages=passages_for(answer_view(p))
    ids=[k for k,x in passages.items() if x['text'].strip() in ('生氣貪狼木','天醫巨門土')]
    assert len(ids)==2 and all(passages[k]['separate_table_entry'] for k in ids)
    with pytest.raises(AnswerRejected,match='大字表项'): quote_selection({'passage_ids':ids,'text':'简释'},passages,set())


def test_swapped_references_reject_even_a_passing_independent_model_receipt():
    view=answer_view(prepared('fengshui',HOUSE_Q))
    plan={'focus':fallback_focus(HOUSE_Q)}
    nav=navigation(view,passages_for(view))
    first,second=[i['passage_ids'] for i in nav if i['required']]
    s1='原书第一问答的是人和宅冲突时先从命。'
    s2='屋基已经定下时，举例改换居住安排。'
    claim={'kind':'explanation','id':'C1','section':'answer','text':s1+s2,'wenyan':'宅命有别。',
           'passage_ids':first+second,'fact_ids':[]}
    direct_check([claim],view)
    with pytest.raises(AnswerRejected,match='实际原段'): direct_check([{**claim,'passage_ids':first}],view)
    req=json.loads(review_prompt(view,HOUSE_Q,plan,[claim]))
    def checked(a,b):
        receipt={'review_ticket':req['review_ticket'],'checks':[{'claim_id':'C1','grounded':True,
            'pair_consistent':True,'scope_respected':True,'issues':[]}],'original_question_covered':True,
            'question_coverage':[{'question_id':f'Q{i}','status':'answered','reason':'已对照',
                'claim_id':'C1','excerpt':snippet,'evidence_ids':refs} for i,(snippet,refs) in enumerate(((s1,a),(s2,b)),1)]}
        return read_review(json.dumps(receipt),plan,[claim],expected_ticket=req['review_ticket'],meaning_targets=req['expected_meaning_bindings'])
    assert checked(first,second)['status']=='passed'
    wrong=checked(second,first)
    assert wrong['status']=='rejected' and not wrong['verified_links']
    assert not review_link_failures([{'question_id':'Q1','relation':'复读','passage_ids':first+second}],
        [{'question_id':'Q1','evidence_ids':first,'additional':[{'evidence_ids':second}]}])


def test_wrong_attribution_rejected_even_with_both_correct_ids():
    q='《三命通会》是不是说每过几天就一刀切地换一种五行，各家都这样认为？'
    view=answer_view(prepared('bazi',q))
    refs=[p for row in navigation(view,passages_for(view)) if row['required'] for p in row['passage_ids']]
    claim={'section':'answer','passage_ids':refs,'text':'醉醒子赞成按固定天数截断变化。'}
    with pytest.raises(AnswerRejected,match='方向'): direct_check([claim],view)
    direct_check([{**claim,'text':'并非醉醒子赞成按固定天数截断变化。'}],view)


def test_user_visible_offline_sse_returns_original_plus_readable_explanation():
    async def collect():
        stream=consultation_agent_stream({'key':''},HOUSE_Q,{}, {'status':'not_requested','origin':'none'},None,module='fengshui')
        return [json.loads(line[6:]) async for chunk in stream for line in chunk.splitlines()
                if line.startswith('data: ') and line!='data: [DONE]']
    final=[r['meta']['evidence'] for r in asyncio.run(collect()) if 'evidence' in r.get('meta',{})][-1]
    assert final['status']=='fallback' and final['workflow']['model_calls']==0 and 'claims' not in final
    assert final['reading_guide']['kind']=='edition_reading_guide_not_ai'
    assert '左厢' in final['reading_guide']['quotes'][1]['text']


@pytest.mark.parametrize('b',['未','丑'])
def test_contrast_two_actual_editions_without_silently_fixing_their_words(b):
    p=prepared('bazi',f'明万历本和四库电子本的{b}月末项写的是同一个字吗？')
    rows=editorial_guide(p)['quotes']
    assert [r['meaning_key'] for r in rows]==['glyph-wanli-'+b,'glyph-siku-'+b]
    assert '己土一十八日' in ''.join(rows[0]['quote'].split()) and '巳土一十八日' in ''.join(rows[1]['quote'].split())
    assert rows[0]['edition_id']!=rows[1]['edition_id'] and rows[0]['text_sha256']!=rows[1]['text_sha256']
    row=rows[1]
    url=parse_qs(urlsplit(row['reader_href']).query)
    page=BookLibrary().unit(url['edition'][0],url['unit'][0],offset=int(url['offset'][0]))
    assert page['text_sha256']==url['revision'][0] and page['offset']==int(url['start'][0])
    assert page['text_original'][:int(url['end'][0])-page['offset']]==row['quote']


def test_complete_table_is_requested_and_bound_to_an_actual_twelve_row_witness():
    from knowledge.corpus.meaning_units import MONTH_ROWS
    from core.bazi.seasonal import SILING_FIRST_PARAGRAPH
    p=prepared('bazi','《三命通会》十二个月的分日首表怎样逐月排列？')
    table=p['edition_table']
    quote=editorial_guide(p)['quotes'][0]
    assert table['reader_href']==quote['reader_href'] and all(r in quote['quote'] for r in MONTH_ROWS)
    assert [r['month'] for r in table['rows']]==[b+'月' for b in BRANCHES]
    assert all([(i['name'],i['days']) for i in r['items']]==list(SILING_FIRST_PARAGRAPH[r['month'][0]]) for r in table['rows'])
    assert 'edition_table' not in prepared('bazi',MONTH_Q)


def test_curated_reading_does_not_recruit_extra_hits_or_restrict_an_open_survey():
    from core.consultation.reading_intents import fully_matched
    for module,q in [('bazi',MONTH_Q),('fengshui',HOUSE_Q)]:
        p=prepared(module,q)
        assert p['research']['selection_policy']=='question_bound_complete_windows'
        assert all(s.get('meaning_marks') for s in p['sources'])
        assert p['research']['context_characters']==sum(len(s['context_original']) for s in p['sources'])
        assert not fully_matched(module,q+'请逐本列出历代其他书的说法。')
    assert requested('ziwei','子女宫没有主星但只有辅星，等于书里的无星曜吗？')==['palace-no-major']
    assert requested('ziwei','子女宫一颗星也没有，怎么办？')==['palace-empty']


def test_explicit_assignment_swaps_and_house_case_misreadings_cannot_be_published():
    from core.consultation.reading_examples import check_month_assignments
    rows=prepared('bazi',MONTH_Q)['reading_examples']
    check_month_assignments('已过两天是丁火，已过二十天是己土。',rows)
    with pytest.raises(AnswerRejected,match='错配'):
        check_month_assignments('已过两天是己土，已过二十天是丁火。',rows)
    view=answer_view(prepared('fengshui',HOUSE_Q))
    nav=navigation(view,passages_for(view))
    refs=[i for r in nav for i in r['passage_ids']]
    c={'section':'answer','kind':'explanation','text':'对于艮山坤向的东命宅主，举例居左厢。','passage_ids':refs}
    direct_check([c],view)
    with pytest.raises(AnswerRejected,match='宅主'): direct_check([{**c,'text':'改住左厢就好。'}],view)
    with pytest.raises(AnswerRejected,match='弟侄'): direct_check([{**c,'text':'正文说弟姪就是子侄。'}],view)
    with pytest.raises(AnswerRejected,match='那一问'):
        direct_check([c,{**c,'section':'conditions','text':'第一问只说从命。','passage_ids':next(r['passage_ids'] for r in nav if r['key']=='house-fixed')}],view)


def test_unannotated_discourse_marks_literal_offsets_and_cannot_lend_uncited_text_to_reviewer():
    from core.consultation.discourse import cues,interests
    v={'id':'S1.P2','start_offset':81,'text':'𠀋或人問曰：若逢此事。師曰：當別。'}
    rows=cues([v],interests('作者的原意和适用条件是什么？'))
    assert [r['original_marker'] for r in rows]==['或人問曰','若逢','師曰']
    assert all(v['text'][r['start']-81:r['end']-81]==r['original_marker'] for r in rows)
    view=answer_view(prepared('fengshui',HOUSE_Q))
    ref=next(r['passage_ids'] for r in navigation(view,passages_for(view)) if r['key']=='house-fixed')
    c={'id':'C1','section':'answer','kind':'explanation','passage_ids':ref,'fact_ids':[],'wenyan':'宅例有别。','text':'书中举了一个旧屋的例子。'}
    check=json.loads(review_prompt(view,HOUSE_Q,{'focus':fallback_focus(HOUSE_Q)},[c]))
    markers=check['bound_discourse_pointers_not_evidence']['by_claim'][0]['markers']
    assert markers and all(m['passage_id'] in ref for m in markers)


def test_interrupted_intake_still_delivers_a_local_reading_without_retry():
    calls=[]
    async def broken(cfg,*args):
        calls.append(cfg['agent_role'])
        yield 'data: '+json.dumps({'error_code':'provider_connection','error':'upstream secret must never surface'})+'\n\n'
    async def collect():
        stream=consultation_agent_stream({'key':'offline-test','model':'offline-test-model'},HOUSE_Q,{}, {'status':'not_requested','origin':'none'},broken,module='fengshui')
        return [json.loads(line[6:]) async for chunk in stream for line in chunk.splitlines()
                if line.startswith('data: ') and line!='data: [DONE]']
    events=asyncio.run(collect())
    final=[e['meta']['evidence'] for e in events if 'evidence' in e.get('meta',{})][-1]
    assert calls==['intake'] and final['workflow']['intake_status']=='provider_unavailable'
    assert final['verification']['status']=='not_published' and 'claims' not in final
    assert 'upstream secret' not in str(events)
    assert [r['meaning_key'] for r in final['reading_guide']['quotes']]==['house-priority','house-fixed']


def test_public_network_status_codes_redact_connection_details():
    import httpx
    from core.llm_protocol import connection_error_event
    for error,code in [(httpx.ConnectError('private upstream'), 'provider_connection'),
                       (httpx.ReadTimeout('private upstream'), 'provider_read_timeout'),
                       (ValueError('private upstream'),None)]:
        event=connection_error_event(error)
        assert event['error_code']==code and 'private upstream' not in str(event)


def test_mixed_question_does_not_drop_answerable_table_or_publish_it_as_personal_outcome():
    from core.consultation.agents import read_plan
    from core.consultation.reading_intents import fully_matched
    q='未月的分日首表怎么排，另外我今年能升职吗？'
    focus=fallback_focus(q)
    assert [r['question'] for r in focus]==['未月的分日首表怎么排','另外我今年能升职吗？']
    assert [r['question'] for r in read_plan(json.dumps({'focus':focus,'result_fact_ids':[]}),[],q)['focus']]==[r['question'] for r in focus]
    reordered=[{'id':'Q1','question':focus[1]['question']},{'id':'Q2','question':focus[0]['question']}]
    with pytest.raises(AnswerRejected,match='次序'): read_plan(json.dumps({'focus':reordered,'result_fact_ids':[]}),[],q)
    p=prepared('bazi',q)
    assert not fully_matched('bazi',q) and not p['research'].get('selection_policy')
    guide=editorial_guide(p)
    assert p['required_meanings']==['month-未'] and focus[1]['question'] in guide['text']
    assert '第1至7日是丁火用事' in guide['quotes'][0]['text'] and '第8至12日是甲木墓库' in guide['quotes'][0]['text']
    assert '第13至30日是己土' in guide['quotes'][0]['text']
    assert not fully_matched('fengshui','八宅的老房子朝向改不了怎么办；另问命卦如何计算？')
    assert len(fallback_focus('符首节前七日、节后八日，反过来呢？'))==1
    assert len(fallback_focus('子女宫没主星是空宫吗？另外，古书说的对宫是哪个。'))==2


@pytest.mark.parametrize('b',list(BRANCHES))
def test_gloss_keeps_each_actual_month_row_and_never_relabels_a_different_witness(b):
    from core.consultation.reading_examples import month_row_plain
    from knowledge.corpus.meaning_units import MONTH_ROWS
    text=MONTH_ROWS[BRANCHES.index(b)]
    assert month_row_plain('month-'+b,text).startswith(b+'月首表')
    assert '至30日' in month_row_plain('month-'+b,text)
    assert not month_row_plain('month-'+b,'电子本异文'+text)

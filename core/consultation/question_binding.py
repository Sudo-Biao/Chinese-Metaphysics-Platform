"""Bind an explicit consultation to the original engine's result, never to another person's answer."""
import re

from .calculations import asked_calendar_dates, module_facts

ASPECTS = {
    'career': ('事业', ('事业','工作','职业','求职','面试','职场','岗位','职责','升职','升迁','仕途','职事')),
    'marriage': ('婚姻', ('配偶','伴侣','婚姻','夫妻','婚恋','婚配','婚缘','感情','结婚','对象')),
    'wealth': ('财星', ('财星','财运','财富','收入','求财','正财','偏财','财源','钱财','赚钱')),
    'health': ('传统养生', ('养生','体质','健康','身体','脏腑')),
}

def positive_subjects(question):
    from knowledge.corpus.normalization import simplify_domain_text
    q = simplify_domain_text(question or '')
    # Discard only explicitly declined REQUESTS, not negative observations
    # such as 我没有工作 or 财星不透. Keep both halves of actual comparisons.
    # “是不是说…”/“要不要看…”/“看不看…” are QUESTIONS, not a
    # withdrawal of their subject. Do not swallow the actual comparison.
    return re.sub(r'(?<![是要说谈看问讲])(?:不是(?:在)?问|不(?:要|再|是)?(?:说|谈|看|问|讲)|先不(?:说|谈|看|问))[^，,；;。？?！!\n]*?(?=(?:[，,；;。？?！!\n]|而是|只问|改问|想问|$))', '', q)


def _aspect_text(key, result, q):
    lead = result.get('analysis')
    sections = [r for r in result.get('reading_sections', []) if isinstance(r,dict) and r.get('text')]
    if key == 'marriage' and re.search('相冲|六冲|相合|六合|哪一柱|哪一支|冲合', q):
        subset = [r for r in sections if r.get('title') == '宫位的关系']
        if subset: sections = subset
    elif key == 'career' and re.search('哪一柱|哪一支|职责|位置', q):
        subset = [r for r in sections if r.get('title') == '月令与位置']
        if subset: sections = subset
    elif not re.search(r'今年|当年|流年|大运|岁运|\d{4}年', q):
        sections = [r for r in sections if '岁运' not in r.get('title','')]
    return '\n\n'.join([*([lead] if isinstance(lead,str) and lead else []),
                          *[r.get('title','')+'：'+r['text'] for r in sections]])


def _qimen_topics(q):
    from models.qimen import _PURPOSE_ALIASES
    # Match the engine's actual purposes. “能否” by itself isn't a change of purpose.
    hits = [(min(q.index(s) for s in (k,*v) if s != '能否' and s in q), k)
            for k,v in _PURPOSE_ALIASES.items() if any(s in q for s in (k,*v) if s != '能否')]
    return [k for _,k in sorted(hits)]


def _same_plate(a, b):
    keys = ('ju_type','ju_number','day_gan','day_zhi','hour_gan','hour_dizhi')
    layers = ('position','palace_name','star','door','deity','tian_pan','di_pan','is_zhifu','is_zhishi')
    def frame(x):
        return sorted(tuple(str(p.get(k,'')) for k in layers) for p in x.get('palaces',[]))
    return (all(a.get(k) is not None and a[k] == b.get(k) for k in keys)
            and len(a.get('palaces',[])) == len(b.get('palaces',[])) == 9 and frame(a) == frame(b))


def bind_result_question(module, question, chart, calculation):
    from .evidence import chart_facts
    origin = calculation.get('origin')
    local = {'question_bindings': [], 'facts': []}
    if calculation.get('status') != 'done' or not isinstance(chart,dict) or not chart:
        return local
    typed = calculation.get('reading_request') != 'overview'
    q = positive_subjects(question) if typed else ''
    definition_only = bool(re.search('怎么定义|通用含义|这个术语是什么意思|什么叫',q) and not re.search('本盘|这张|我的|我这|我盘',q))
    title = calculation.get('section_title','') if calculation.get('reading_scope') == 'section' else ''
    dates = asked_calendar_dates(question,chart,calculation.get('selected_date')) if module=='date' else []
    trusted = origin in ('server_calculation','server_recalculation')
    topics = [k for k,(_,aliases) in ASPECTS.items() if any(s in q for s in aliases)] if module=='bazi' and not definition_only else []
    natal = (chart.get('_reading_variant') or calculation.get('variant') or 'chart') == 'chart'
    working = chart
    focuses = []
    if trusted and natal and topics:
        aspects = dict(chart.get('life_aspects') or {})
        if any(key not in aspects for key in topics) and all(isinstance(chart.get(k+'_pillar'),dict) for k in ('year','month','day','hour')):
            # A direct consultation can have just the verified base chart.
            # Use the very same builders as /bazi/chart; no substitute rules.
            from core.bazi import applications
            for key in topics:
                if key in aspects or key=='marriage' and chart.get('_gender') not in ('male','female','男','女'): continue
                fn = getattr(applications, key+'_analysis')
                aspects[key] = fn(chart,chart['_gender']) if key=='marriage' else fn(chart)
        working = {**chart,'life_aspects':aspects}
        for key in topics:
            source = aspects.get(key) or {}
            text = _aspect_text(key, source, q)
            anchors=[]
            if key=='marriage' and re.search('相冲|六冲|哪一柱|哪一支',q):
                anchors = list(dict.fromkeys(str(item[k])[-1] for item in (source.get('conditional_analysis') or {}).get('palace_relations',[])
                    if item.get('type')=='六冲' for k in ('from','to') if item.get(k)))
            if text: focuses.append((key, ASPECTS[key][0], text, anchors))
    directions = _qimen_topics(q) if module=='qimen' and trusted and not definition_only else []
    if module=='qimen' and q and not directions and not definition_only and re.search('用神.*(?:哪|落)|取哪一门',q):
        topic=(chart.get('yong_shen') or {}).get('topic')
        if topic: directions=[topic]
    if directions:
        from .scene_results import BoundRecords, qimen_application
        original_topic = (chart.get('yong_shen') or {}).get('topic')
        snapshot = chart.get('calculation_input') or {}
        different = any(t != original_topic for t in directions)
        if different:
            # Never present the previous purpose's assessments as evidence for a new one.
            working = {k:chart[k] for k in ('ju_type','ju_number','day_gan','day_zhi','hour_gan','hour_dizhi','jieqi','yuan','palaces','patterns','methodology','calendar_trace') if k in chart}
        for topic in directions:
            plate = chart
            if topic != original_topic:
                if (snapshot.get('module')!='qimen' or snapshot.get('variant')!='standard'
                        or not isinstance(snapshot.get('values'),dict)): continue
                from api.qimen import build_layout_result
                from models.qimen import QimenRequest
                plate = build_layout_result(QimenRequest(**{**snapshot['values'],'purpose':topic,'question':''})).data
                if not _same_plate(chart,plate): continue
                if len(directions)==1: working=plate
            evidence = module_facts('qimen',plate,origin)
            rows = qimen_application(BoundRecords({'calculation':calculation,'facts':evidence}, []))
            pick = plate.get('yong_shen') or {}
            if rows and pick.get('topic')==topic:
                focuses.append((topic,topic,'\n\n'.join(rows),[pick['marker'],pick['palace'].removesuffix('宫')]))
            elif pick.get('topic')==topic and pick.get('participants'):
                people=[v for v in pick['participants'] if v.get('role') and v.get('palace') and v.get('marker')]
                if len(people)==len(pick['participants']):
                    lines=[v['role']+'取'+v['marker']+'，落'+v['palace']+'。'+(v.get('plate') or '') for v in people]
                    focuses.append((topic,topic,'本局所问为'+topic+'，按原盘分别定位：\n'+'\n'.join(lines),
                                    list(dict.fromkeys(v['palace'].removesuffix('宫') for v in people))))
        if len(focuses) != len(directions):
            missing='、'.join(t for t in directions if t not in {f[0] for f in focuses})
            local['focus_notice']='尚缺「'+missing+'」的同盘取用结果。请在奇门页以原起局时刻和方法选择该用事，再核对其用神与落宫。'
    if module=='bazi' and topics and natal and len(focuses)!=len(topics):
        missing='、'.join(ASPECTS[k][0] for k in topics if k not in {f[0] for f in focuses})
        local['focus_notice']='尚缺「'+missing+'」的专项盘面依据。可在八字页打开相应分项，用同一出生资料复算后继续解读。'
    if module=='liuyao' and not definition_only and re.search('改问|转问|换问|现在问|我问的是',q):
        from core.liuyao.interpreter import _match_topic
        target=_match_topic(q); former=chart.get('topic') or (chart.get('topic_analysis') or {}).get('topic')
        if target!='综合' and former and target!=former:
            local['focus_notice']='原卦所记事项为'+former+'，这次问的是'+target+'。请先确认是继续问原事的一个环节，还是另占新事；前一事项的用神不直接移用。'
    labels = ' '.join(ASPECTS[key][0] for key in topics)
    reserve = {'reserve':len(focuses), 'reserve_chars':sum(len(f[2]) for f in focuses)}
    facts = (chart_facts(working, origin, focus=(title+' '+labels).strip(), **reserve) if module=='bazi' else
             module_facts(module, working, origin, selected_date=dates[0] if len(dates)==1 else None, **reserve))
    for key,label,value,anchors in focuses:
        fid = 'F'+str(len(facts)+1)
        path = 'question_result.'+module+'.'+key
        facts.append({'id':fid,'path':path,'label':label+' · 本盘对应结果','origin':origin,'kind':'model_assessment',
                      'value':value,'text':label+' · 本盘对应结果：'+value})
        if module=='bazi': terms=ASPECTS[key][1]
        else:
            from models.qimen import _PURPOSE_ALIASES
            terms=(key,*(s for s in _PURPOSE_ALIASES.get(key,()) if s!='能否'))
        local['question_bindings'].append({'topic':key,'label':label,'fact_id':fid,'path':path,'anchors':anchors,'terms':list(terms)})
    local['facts'] = facts
    if q and trusted and not local.get('focus_notice'):
        from .focused_records import add_native_focus
        add_native_focus(module,q,working,calculation,local,dates)
        # No model: user-entered questions must not silently become a full chart
        # report. Verified records and the book reader remain independently available.
        broad = bool(re.search('完整(?:的)?(?:命盘|排盘|解读|报告)|全盘(?:解读|分析)|整[体张](?:结果|命盘|解读)|综合解释|全部结果|这些结果意味着什么|用白话说明结果',q))
        if calculation.get('reading_request')=='explicit' and not broad and not focuses and not local.get('local_readings'):
            local['local_result_mode']='records_only'
    return local


def check_result_bindings(claims, view):
    """Do not let an answer reference the right source only in its appendix."""
    from .evidence import AnswerRejected
    rows = [c for c in claims if c.get('kind')=='explanation' and c.get('section')=='answer']
    for b in view.get('question_bindings',[]):
        if not any(b['fact_id'] in c.get('fact_ids',[]) and all(a in c['text'] for a in b['anchors']) for c in rows):
            raise AnswerRejected('answer 节：请直接回答'+b['label']+'，绑定本次相应记录 '+b['fact_id']+' 并说明实际结果，不用其他用事或整盘总论替代。')
    from .focused_records import target_supported
    for t in view.get('record_targets',[]):
        if not any(target_supported(t,c['text'],c.get('fact_ids',[])) for c in rows):
            raise AnswerRejected('answer 节：请在直接回答中解释所问的'+t['label']+'，并绑定该对象本身的证据：'+'、'.join(t['fact_ids']))

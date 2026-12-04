"""Deterministic locators for common follow-ups. Values come from the same verified run."""
import json
import re


def asked_hours(q):
    hits=[(m.start(),m[1]) for m in re.finditer(r'([子丑寅卯辰巳午未申酉戌亥])时',q)]
    for m in re.finditer(r'(凌晨|上午|中午|下午|晚上)?\s*(?<!\d)([0-2]?\d)(?:点(?:钟)?|:[0-5]\d)(?!\d)',q):
        n=int(m[2])
        if n>23: continue
        if m[1] in ('下午','晚上') and 1<=n<12: n+=12
        if m[1] in ('晚上','凌晨') and n==12: n=0
        hits.append((m.start(),'子丑寅卯辰巳午未申酉戌亥'[((n+1)//2)%12]))
    return list(dict.fromkeys(v for _,v in sorted(hits)))


def asked_directions(q):
    return list(dict.fromkeys(m[1].removeprefix('正') for m in re.finditer(
        r'(东北|东南|西北|西南|正东|正西|正南|正北|[北南东西](?=方|角|侧|边|卧|房|的(?:房|书房|卧室)|宫位))',q)))


def add_native_focus(module,q,chart,calc,local,dates):
    """Only bind a local answer when a particular record can actually be found."""
    from .scene_results import BoundRecords
    facts=local['facts']
    refs=[]; r=BoundRecords({'facts':facts,'calculation':calc},refs)
    rows=[]; targets=[]
    def emit(label, text, essential, groups=()):
        ids=list(dict.fromkeys(refs)); refs.clear()
        if not text or not essential or not set(essential)<=set(ids): return
        rows.append({'text':text,'fact_ids':ids})
        targets.append({'label':label,'fact_ids':list(essential),'groups':[list(g) for g in groups]})
    def one(path,kind='calculation'):
        refs.clear()
        value=r.read(path,kind)
        return value,refs.copy()
    if module=='bazi' and not local.get('question_bindings') and (chart.get('_reading_variant') or calc.get('variant') or 'chart')=='chart':
        from .scene_results import natal_structure
        for label,pattern,prefix in [('日主根气','有根|根气|通根|哪.*根','strength_info.root_checks'),
                                    ('调候','调候|寒暖|燥湿','tiaohou'),
                                    ('月令取格','格局|取格|成格|破格','pattern')]:
            if not re.search(pattern,q):continue
            scoped=BoundRecords({'facts':[f for f in facts if f['path'].startswith(prefix) or
                       label=='月令取格' and f['path'].startswith('geju_cheng_bai.')],'calculation':calc},refs)
            refs.clear(); paragraphs=natal_structure(scoped)
            if paragraphs: emit(label,'\n'.join(paragraphs),refs[:1])
        if '四柱' in q or '日主' in q:
            refs.clear()
            cols=[r.read(p+'_pillar','calculation') for p in ('year','month','day','hour')]
            day=r.read('day_master','calculation')
            if day and all(isinstance(x,str) for x in cols):
                emit('四柱日主','年、月、日、时依次为'+'、'.join(cols)+'；日主为'+day+'。',refs.copy())
    elif module=='liuyao' and re.search('取用|用神|哪一爻|两现|取哪|求职|面试',q):
        from .scene_results import liuyao_application
        refs.clear(); parts=liuyao_application(r)
        if parts:
            key=r.rows.get('zonghe_duan.yong_shen')
            emit('本卦取用','\n\n'.join(parts),[key['id']] if key and key['id'] in refs else refs[:1])
    elif module=='ziwei':
        from core.ziwei.palace_reading import ziwei_focus,assemble_palace_readings
        names=ziwei_focus(q,default=False)
        if names and len(names)<=4 and not re.search('流年|大限|小限|流月',q):
            palaces=[dict(json.loads(f['value']),index=int(f['path'].split('.')[1])) for f in facts
                     if re.fullmatch(r'palaces\.\d+',f['path'])]
            for row in assemble_palace_readings({'palaces':palaces})['by_palace'].values():
                if row['name'] not in names: continue
                refs.clear()
                for path in row['fact_paths']: r.read(path,'calculation')
                if not refs:continue
                more='；'.join(x['role']+x['name']+'（'+x['branch']+'）'+x['stars'] for x in row['peers'])
                emit(row['name'],row['name']+'：'+row['plain']+(' 会照：'+more+'。' if more else ''),refs[:1],[(row['name'],)])
        if '身宫' in q:
            val,ids=one('metadata.earthly_body')
            if val: emit('身宫','身宫在'+val+'。',ids,[('身宫',),(val,)])
    elif module=='daily':
        for h in asked_hours(q):
            v,ids=one('hours.'+h,'model_assessment')
            if isinstance(v,dict) and v.get('ganzhi'):
                content='；'.join(n+'：'+'、'.join(v[k]) for k,n in [('yi','时宜'),('ji','时忌')] if v.get(k))
                emit(h+'时',h+'时（'+str(v.get('hours',''))+'），干支为'+v['ganzhi']+'。'+(content+'。' if content else ''),ids,[(h+'时',v['ganzhi'])])
        for k,n in (('yi','日宜'),('ji','日忌')):
            if n in q or ('日宜忌' in q or '今日宜忌' in q):
                v,ids=one(k,'model_assessment')
                if isinstance(v,list) and v: emit(n,'本日历注所列'+n+'：'+'、'.join(v)+'。',ids)
        if '读章' in q or ('读' in q and ('哪篇' in q or '哪一篇' in q)):
            v,ids=one('classical_reading.chapter','project_selection')
            if v:emit('今日读章','今日安排读'+v+'。这是项目的读书次序，不是当天起出的卦。',ids)
        if '干支' in q or '日期' in q:
            date,ids=one('date'); day=r.read('day_gz','calculation')
            if date and day: emit('本日干支',date+'为'+day+'日。',refs.copy(),[(day,)])
    elif module=='date':
        for d in dates:
            v,ids=one('day_decisions.'+d,'model_assessment')
            if not isinstance(v,dict) or not (v.get('selection_decision') or {}).get('reason'): continue
            reason=v['selection_decision']['reason'].rstrip('。')+'。'
            extra=''.join(n+'：'+'、'.join(v[k])+'。' for k,n in [('support_names','所见支持'),('against_names','同日制约')] if v.get(k))
            emit(d,d+'：'+reason+extra,ids,[(d,str(int(d[5:7]))+'月'+str(int(d[8:]))+'日')])
        # Outside dates must remain visible even when one of two dates exists.
        for d in dates:
            if any(t['label']==d for t in targets):continue
            year,ids=one('inputs.year'); month=r.read('inputs.month','calculation')
            if year and month and (int(year),int(month))!=(int(d[:4]),int(d[5:7])):
                emit(d,d+'：此次'+str(year)+'年'+str(month)+'月的月表中没有该日，请切换到该月份。',refs.copy(),[(d,str(int(d[5:7]))+'月'+str(int(d[8:]))+'日')])
    elif module=='fengshui':
        personal={'shengqi':'生气','tianyi':'天医','niannian':'延年','fuwei':'伏位','jueming':'绝命','wugui':'五鬼','liusha':'六煞','huohai':'祸害'}
        for d in asked_directions(q):
            star,ids=one('all_sectors.'+d)
            if not star:continue
            names=[]
            for k,name in personal.items():
                f=r.rows.get('personal_directions.'+k)
                if f and f['value']==d and r.read('personal_directions.'+k,'calculation')==d:names.append(name)
            emit(d+'方',d+'方：按住宅坐向起宅卦，属'+star+'。'+('按个人命卦，同一方位属'+'、'.join(names)+'。' if names else ''),refs.copy(),[(d,),(star,)])
    elif module=='xuankong':
        for d in asked_directions(q):
            for i in range(1,10):
                direction,ids=one(f'palace_judgments.{i}.direction','model_assessment')
                if direction!=d: continue
                mountain=r.read('mountain_chart','calculation') or {}; facing=r.read('direction_chart','calculation') or {}
                if str(i) in mountain and str(i) in facing:
                    emit(d+'方',f'{d}方宅盘：山星{mountain[str(i)]}、向星{facing[str(i)]}。',refs.copy(),[(d,)])
        if re.search('立春|立冬|交节|流月|月星|月份',q):
            for f in facts:
                if re.fullmatch(r'monthly_calendar\.segments\.\d+',f['path']):
                    v,ids=one(f['path'])
                    if isinstance(v,dict) and all(k in v for k in ('start_inclusive','end_exclusive','month_ganzhi','annual_center','monthly_center')):
                        emit(v['month_ganzhi']+'月',f"{v['start_inclusive']} 至 {v['end_exclusive']}（含起不含止）：{v['month_ganzhi']}月，年星{v['annual_center']}入中、月星{v['monthly_center']}入中。",ids,[(v['month_ganzhi'],)])
    elif module=='yangzhai':
        for k,a,b in [('men_zhu','门','主'),('men_zao','门','灶'),('zhu_zao','主','灶')]:
            if not re.search(a+'[与和、配]?'+b+'|'+b+'[与和、配]?'+a,q) and not all(s in q for s in ('门','主','灶')):continue
            v,ids=one('relations.'+k,'model_assessment')
            if isinstance(v,dict) and all(v.get(f) for f in ('from','to','younian','wuxing_relation')):
                emit(a+'与'+b,a+'与'+b+'：'+v['from']+'配'+v['to']+'，游年为'+v['younian']+'，五行关系为'+v['wuxing_relation']+'。',ids)
        if len(rows)>1 or any(s in q for s in ('专条','相生','通关','相克')):
            v,ids=one('decision.classical_case','model_assessment')
            if isinstance(v,dict) and v.get('layout_matched') and v.get('reason'):
                emit('本组专条','本组对应的专条（引擎归纳）：'+v['reason']+' '+(v.get('source_limit') or ''),ids)
    if rows:
        local['local_readings']=rows
        local['record_targets']=targets


def target_supported(target, text, ref_ids):
    return set(target['fact_ids'])<=set(ref_ids) and all(any(a in text for a in group) for group in target['groups'])

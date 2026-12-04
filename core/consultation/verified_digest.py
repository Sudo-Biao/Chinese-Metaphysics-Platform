"""Small, module-specific *computed* result if AI prose cannot be published.

Only use allowlisted fields already compared on the server. No second model,
client-provided narrative, life-event inference or guessed missing values.
"""
import json
import re


def verified_digest(packet):
    calc = packet.get('calculation') or {}
    origin = calc.get('origin')
    if calc.get('status') != 'done' or origin not in ('server_recalculation', 'server_calculation'):
        return None
    if packet.get('focus_notice') and not packet.get('question_bindings'):
        return None
    if packet.get('local_readings') or packet.get('question_bindings'):
        verified={f['id']:f for f in packet.get('facts',[]) if f.get('origin')==origin and f.get('kind')!='system_boundary'}
        items=[]
        for link in packet.get('question_bindings',[]):
            f=verified.get(link['fact_id'])
            if not f or f['kind']!='model_assessment' or f['path']!=link['path'] or not isinstance(f['value'],str):return None
            items.append({'text':f['value'],'fact_ids':[f['id']]})
        items.extend(packet.get('local_readings',[]))
        ids=list(dict.fromkeys(fid for row in items for fid in row['fact_ids']))
        if not ids or not set(ids)<=verified.keys():return None
        return {'text':'\n\n'.join(row['text'] for row in items),'fact_ids':ids,'origin':origin,
                **({'coverage':'partial'} if packet.get('focus_notice') else {})}
    if packet.get('local_result_mode')=='records_only':
        return None
    facts = {f['path']: f for f in packet.get('facts', []) if f.get('path') and
             f.get('origin') == origin and f.get('kind') == 'calculation'}
    ids = []

    def decoded(f):
        val = f['value']
        if isinstance(val, str) and val.startswith(('[', '{')):
            val = json.loads(val)
        return val

    def get(path, field=None):
        f = facts[path]
        val = decoded(f)
        if field:
            val = val[field]
        if f['id'] not in ids:
            ids.append(f['id'])
        return val

    def scalar(path, field=None):
        val = get(path, field)
        if not isinstance(val, (int, str)) or not str(val).strip() or len(str(val)) > 48:
            raise ValueError('not a displayable chart scalar')
        return str(val)

    def engine_value(path, kind):
        # Assessments, transcribed sources and calculated positions stay distinct.
        f=next((f for f in packet.get('facts', []) if f.get('origin')==origin and
                f.get('kind')==kind and f.get('path')==path),None)
        if f is None:
            return None
        val=decoded(f)
        if f['id'] not in ids:
            ids.append(f['id'])
        return val

    module = packet.get('module')
    from .scene_results import BoundRecords, feature_reading, natal_structure, liuyao_application, qimen_application
    reader = BoundRecords(packet, ids)
    try:
        selected = feature_reading(module, calc.get('variant'), reader)
        if selected is not None:
            # Never substitute the natal chart for a two-person, transit or folk result.
            return {'text':selected,'fact_ids':ids,'origin':origin} if selected else None
        if module == 'bazi':
            pillars = '、'.join(scalar(p + '_pillar') for p in ('year','month','day','hour'))
            text = f'年、月、日、时依次为{pillars}。日主是{scalar("day_master")}，十神均以这个日干为参照。'
            if 'pillar_relationships' in facts:
                rel=get('pillar_relationships')
                rows=[]
                for col in rel.get('各柱',[]) if isinstance(rel,dict) else []:
                    if not col.get('位置') or not col.get('干支'): continue
                    hidden='、'.join(s['stem']+'（'+s['shishen']+'）' for s in col.get('藏干十神',[])
                                    if s.get('stem') and s.get('shishen'))
                    detail='日干是参照点' if col['位置']=='日柱' else '透'+str(col.get('天干十神') or '干')
                    rows.append(col['位置']+col['干支']+'，'+detail+('；支藏'+hidden if hidden else '')+'。')
                if rows: text+='\n\n'+'\n'.join(rows)
            seasonal=engine_value('strength_info.monthly_basis','model_assessment')
            if isinstance(seasonal,dict) and seasonal.get('season') and seasonal.get('status'):
                text+='\n\n月令背景：按四时五行表，当令季节为'+seasonal['season']+'，日主五行列为“'+seasonal['status']+'”。这是季节层；透干和支中根气仍须分开看。'
            temp=engine_value('tiaohou.verdict','model_assessment')
            if isinstance(temp,str) and temp.strip():
                text+='\n\n本盘调候（引擎按所选方法归纳）：'+temp
            for paragraph in natal_structure(reader):
                text+='\n\n'+paragraph
        elif module == 'ziwei':
            text = f'命宫在{scalar("metadata.earthly_soul")}，身宫在{scalar("metadata.earthly_body")}，五行局为{scalar("metadata.five_elements")}。'
            from core.ziwei.palace_reading import assemble_palace_readings
            palaces = [dict(decoded(f),index=int(path.split('.')[1])) for path,f in facts.items() if re.fullmatch(r'palaces\.\d+',path)]
            readings=assemble_palace_readings({'palaces':palaces})['by_palace']
            body=next((p for p in palaces if p.get('is_body') is True),None)
            if body and body.get('earthly_branch')==scalar('metadata.earthly_body'):
                get('palaces.'+str(body['index']))
                text+=' 身宫与'+body['name']+'同宫。'
                host_reading=readings.get(str(body['index']),{})
                if host_reading.get('plain') and body['name'] not in (packet.get('ziwei_focus') or ['命宫']):
                    text+='\n\n身宫所在的'+body['name']+'：'+host_reading['plain']
                    for path in host_reading.get('fact_paths',[]):get(path)
            for name in packet.get('ziwei_focus') or ['命宫']:
                p=next((p for p in palaces if p.get('name')==name),None)
                if not p: continue
                row=readings[str(p['index'])]
                text+='\n\n'+name+'：'+row['plain']
                if row['peers']:
                    text+=' 会照：'+'；'.join(x['role']+x['name']+'（'+x['branch']+'）'+x['stars'] for x in row['peers'])+'。'
                for path in row['fact_paths']:
                    get(path)
        elif module == 'liuyao':
            name = scalar('original','name')
            lines = get('changing_lines') if 'changing_lines' in facts else ([] if scalar('changing_line_count')=='0' else None)
            if not isinstance(lines,list): return None
            text = f'本卦为{name}。' + (f'第{"、".join(str(n) for n in lines)}爻动，变卦为{scalar("changed","name")}。' if lines else '六爻皆静。')
            if all(k in facts for k in ('month_zhi','day_gan','day_zhi')):
                text+=' 月建'+scalar('month_zhi')+'，当日为'+scalar('day_gan')+scalar('day_zhi')+'日。'
            noted=[]
            for n in range(1,7):
                key=f'yaos.{n}'; f=facts.get(key)
                if not f: continue
                line=decoded(f)
                if not isinstance(line,dict): continue
                marks=[tag for prop,tag in (('世爻','世爻'),('应爻','应爻'),('动爻','动爻')) if line.get(prop)=='是']
                if not marks: continue
                get(key)
                changed=(line.get('本位变爻干支') or line.get('本位变爻纳支')) if line.get('动爻')=='是' else None
                noted.append('第'+str(n)+'爻（'+'、'.join(marks)+'）：'+''.join(line.get(x,'') for x in ('六亲','纳干','纳支'))
                             +('，临'+line['六神'] if line.get('六神') else '')+('，动化'+changed if changed else '')+'。')
            if noted:text+='\n\n'+'\n'.join(noted)
            for paragraph in liuyao_application(reader): text+='\n\n'+paragraph
        elif module == 'qimen':
            text = f'{scalar("jieqi")}、{scalar("yuan")}，此盘为{scalar("ju_type")}{scalar("ju_number")}局。日柱{scalar("day_ganzhi")}，时柱{scalar("hour_ganzhi")}。'
            roles=[]
            for i in range(1,10):
                key=f'palaces.{i}';f=facts.get(key)
                if not f: continue
                pal=decoded(f)
                if not isinstance(pal,dict): continue
                for flag,field,title in (('is_zhifu','star','值符星'),('is_zhishi','door','值使门')):
                    if pal.get(flag) is True and pal.get(field):
                        get(key);roles.append(f'{title}为{pal[field]}，落{i}宫'+
                            (f'，天盘{pal["tian_pan"]}、地盘{pal["di_pan"]}' if pal.get('tian_pan') and pal.get('di_pan') else '')+'。')
            if roles:text+='\n\n'+'\n'.join(roles)
            for paragraph in qimen_application(reader): text+='\n\n'+paragraph
        elif module == 'daily':
            text = f'{scalar("date")}，农历{scalar("lunar")}，{scalar("day_gz")}日，建除为{scalar("officer.name")}。'
            if 'jieqi.prev' in facts and 'jieqi.next' in facts:
                text+=' 前一节气为'+scalar('jieqi.prev','name')+'（'+scalar('jieqi.prev','date')+'），下一节气为'+scalar('jieqi.next','name')+'（'+scalar('jieqi.next','date')+'）。'
            for key,label in (('yi','宜'),('ji','忌')):
                activities=engine_value(key,'model_assessment')
                if isinstance(activities,list) and all(isinstance(x,str) for x in activities) and activities:
                    text+='\n\n项目历法所列日'+label+'：'+'、'.join(activities)+'。'
            chapter=reader.read('classical_reading.chapter','project_selection')
            if chapter:text+='\n\n今日读章：'+chapter+'。这是本项目安排的经传阅读，不是今日占得的卦。'
            for branch in packet.get('asked_hours', []):
                hour=reader.read('hours.'+branch)
                if isinstance(hour,dict) and hour.get('ganzhi'):
                    terms=[label+'：'+'、'.join(hour[k]) for k,label in [('yi','时宜'),('ji','时忌')] if hour.get(k)]
                    text+='\n\n'+branch+'时（'+str(hour.get('hours',''))+'），'+hour['ganzhi']+'。'+'；'.join(terms)+'。时栏和整日宜忌分开取读。'
        elif module == 'date':
            text = f'{scalar("inputs.year")}年{scalar("inputs.month")}月，所选用事为{scalar("purpose")}。'
            if 'selected_day.date' in facts:
                dates=[scalar('selected_day.date')]
                text+=' 你查看的是'+dates[0]+'。'
            elif packet.get('date_focus'):
                dates=packet['date_focus']
                text+=' 你询问的是'+'、'.join(dates)+'。'
            else:
                candidates=engine_value('best_days','model_assessment')
                dates=[row['date'] for row in (candidates or [])[:3] if isinstance(row,dict) and row.get('date')]
                if candidates is not None:
                    text+=(' 引擎列出的候选包括'+'、'.join(dates)+'；这是按条件初筛的日期，不是已核准用日。' if dates else ' 引擎未列出优先候选日。')
            for day in dates:
                decision=engine_value('day_decisions.'+day,'model_assessment')
                if not isinstance(decision,dict):
                    if packet.get('date_focus'):text+='\n\n'+day+'：本次月表中没有该日的已核条件，请切换到对应月份查看。'
                    continue
                clause=(decision.get('selection_decision') or {}).get('reason')
                cues=['、'.join(decision.get(k,[])) for k in ('support_names','against_names')]
                if clause:
                    text+='\n\n'+day+'：'+clause.rstrip('。')+'。'+('所见支持：'+cues[0]+'。' if cues[0] else '')+('同日制约：'+cues[1]+'。' if cues[1] else '')
        elif module == 'fengshui':
            text = f'本次为{scalar("ming_gua_name")}命、{scalar("house_gua_name")}宅，住宅坐{scalar("house_sitting")}向{scalar("house_facing")}。命卦描述所选人的分组，宅卦取房屋坐方。'
            if 'ming_gua_group' in facts and 'house_group' in facts:
                text += f' 所属组分别是{scalar("ming_gua_group")}和{scalar("house_group")}。'
            boundary = next((f for f in packet.get('facts', []) if f.get('origin')==origin
                             and f.get('kind')=='engine_method' and f.get('path')=='birth_boundary'),None)
            if boundary:
                basis = decoded(boundary)
                if isinstance(basis,dict) and isinstance(basis.get('effective_year'),int):
                    text += f' 命卦取{basis["effective_year"]}年。'
                    if basis.get('method')=='year_only':
                        text += '若出生在立春前后，补入生日、时刻与时区可核定采用年。'
                    ids.append(boundary['id'])
            directions = ('北','东北','东','东南','南','西南','西','西北')
            rows = [d+'：'+scalar('all_sectors.'+d) for d in directions if 'all_sectors.'+d in facts]
            if rows:
                text += '\n\n宅卦方位（按坐山起伏位）：'+'；'.join(rows)+'。'
            personal = (('shengqi','生气'),('tianyi','天医'),('niannian','延年'),('fuwei','伏位'),
                        ('jueming','绝命'),('wugui','五鬼'),('liusha','六煞'),('huohai','祸害'))
            rows = [n+'在'+scalar('personal_directions.'+k) for k,n in personal if 'personal_directions.'+k in facts]
            if rows:
                text += '\n\n命卦方位（以个人命卦为起点）：'+'；'.join(rows)+'。'
            if rows or any('all_sectors.'+d in facts for d in directions):
                text += '\n同一方向在这两张表中可有不同星名；表中列的是位置关系，不是对居住者健康、财务的观测。'
            focussed=[]
            for d in packet.get('asked_directions',[]):
                d=d.removeprefix('正')
                star=reader.read('all_sectors.'+d,'calculation')
                person=next((n for k,n in personal if reader.read('personal_directions.'+k,'calculation')==d),None)
                if star and person:focussed.append(f'你问的{d}方：按宅为{star}，按命为{person}。')
            if focussed:text='\n'.join(focussed)+'\n\n'+text
        elif module == 'xuankong':
            text = f'此宅坐{scalar("sitting_mountain")}山、向{scalar("facing_mountain")}，建造年取{scalar("year")}；本次所看年层为{scalar("analysis_year")}年。宅盘与年盘分列。'
            if 'yun' in facts:
                period = decoded(facts['yun'])
                if not isinstance(period, dict) or 'yun' in period:
                    text += ' 建宅时段为'+scalar('yun', 'yun' if isinstance(period,dict) else None)+'运。'
            charts=[reader.read(k,'calculation') for k in ('yun_chart','mountain_chart','direction_chart')]
            if all(isinstance(c,dict) for c in charts):
                where=[('中宫','5')]
                desired={x.removeprefix('正') for x in packet.get('asked_directions',[])}
                if desired:
                    for i in range(1,10):
                        label=reader.read(f'palace_judgments.{i}.direction')
                        if label in desired:where.append((label+'方',str(i)))
                for loc,i in where:
                    if all(i in c for c in charts):
                        text+=f'\n\n{loc}宅盘：运星{charts[0][i]}、山星{charts[1][i]}、向星{charts[2][i]}。'
            segments = sorted((k for k in facts if re.fullmatch(r'monthly_calendar\.segments\.\d+', k)),
                              key=lambda k:int(k.rsplit('.',1)[-1]))
            if segments:
                lines = []
                for path in segments:
                    s = get(path)
                    lines.append(f"{s['start_inclusive']} 至 {s['end_exclusive']}：{s['month_ganzhi']}月，"
                                 f"年星{s['annual_center']}入中，月星{s['monthly_center']}入中。")
                text+='\n\n按交节分段（北京时间，含起点、不含终点）：\n'+'\n'.join(lines)
                text+='\n年月星随时间更替，不改变这座住宅的建宅运和山向盘。'
            observation=reader.read('luantou_summary')
            if isinstance(observation,dict):
                heard=observation.get('observed_directions')
                if isinstance(heard,list):
                    text+='\n\n'+('已有现场自述：'+'、'.join(heard)+'。' if heard else '本次没有输入各方形势。')+'如要对读某个房间，请标出方位、实际用途、门窗开口及外部高低或水路，再与该宫山、向两星对照。'
        elif module == 'yangzhai':
            text = f'门在{scalar("men","gua")}，主在{scalar("zhu","gua")}，灶在{scalar("zao","gua")}。门主、门灶、主灶三组关系均由这三个实际输入而来。'
            rel=engine_value('relations','model_assessment')
            if isinstance(rel,dict):
                rows=[]
                for key,label in (('men_zhu','门与主'),('men_zao','门与灶'),('zhu_zao','主与灶')):
                    r=rel.get(key)
                    if isinstance(r,dict) and all(r.get(x) for x in ('from','to','younian','wuxing_relation')):
                        rows.append(f'{label}：{r["from"]}配{r["to"]}，游年为{r["younian"]}，卦五行关系为{r["wuxing_relation"]}。')
                if rows:text+='\n\n按门、主、灶配局分别取用：\n'+'\n'.join(rows)
            matched=reader.read('decision.classical_case')
            if isinstance(matched,dict) and matched.get('layout_matched') is True and matched.get('reason'):
                text+='\n\n本组卦位对应的专条：'+matched['reason']
                if matched.get('source_limit'):text+=' '+matched['source_limit']
        else:
            return None
    except (KeyError, TypeError, ValueError, AttributeError, StopIteration):
        return None
    return {'text':text,'fact_ids':ids,'origin':origin}

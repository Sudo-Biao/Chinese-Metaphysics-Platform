"""Present the selected engine's own evidence; no inferred personal history and no new verdict."""
import json
import re


class BoundRecords:
    def __init__(self, packet, ids):
        origin = packet['calculation'].get('origin')
        self.rows = {r['path']: r for r in packet.get('facts', []) if r.get('origin') == origin and r.get('path')}
        self.ids = ids

    def read(self, path, kind='model_assessment'):
        """A record might have been split for the prompt. Bind its actual supporting ID."""
        parts = path.split('.')
        for n in range(len(parts), 0, -1):
            row = self.rows.get('.'.join(parts[:n]))
            if not row or row.get('kind') != kind:
                continue
            value = row['value']
            if isinstance(value, str) and value.startswith(('[','{')):
                try: value = json.loads(value)
                except ValueError: continue
            for k in parts[n:]:
                value = value.get(k) if isinstance(value, dict) else None
            if value is not None:
                if row['id'] not in self.ids: self.ids.append(row['id'])
                return value
        return None

    def entries(self, path):
        direct = self.read(path)
        if isinstance(direct, list):
            return direct
        # Preserve engine order, never call a bounded subset "all".
        keys = [(int(m[1]), k) for k in self.rows
                if (m := re.fullmatch(re.escape(path) + r'(?:\[|\.)(\d+)\]?', k))]
        return [self.read(k) for _, k in sorted(keys)]


def feature_reading(module, variant, r):
    if module != 'bazi' or variant not in ('career','marriage','wealth','health','fortune','compatibility','chenggu'):
        return None
    if variant in ('career','marriage','wealth','health'):
        lead = r.read('analysis_result.analysis')
        sections = [v['title']+'：'+v['text'] for v in r.entries('analysis_result.reading_sections')
                    if isinstance(v,dict) and isinstance(v.get('title'),str) and isinstance(v.get('text'),str)]
        return '\n\n'.join(x for x in [lead,*sections] if isinstance(x,str) and x)
    if variant == 'compatibility':
        a,b = (r.read('analysis_result.person_'+i+'.day_master') for i in ('a','b'))
        lines = [v['detail'] for v in r.entries('analysis_result.factors') if isinstance(v,dict) and v.get('detail')]
        return '\n\n'.join(([f'甲方日主{a}，乙方日主{b}。这里比较的是两张盘，不是单方命盘。'] if a and b else []) + lines)
    if variant == 'chenggu':
        detail = r.read('analysis_result.breakdown')
        return ('本次民俗表的称量：'+detail+'。各分量来自所用表，和子平格局是两种方法。') if detail else ''
    parts = []
    counts = r.read('period_inventory.counts', 'calculation')
    selected = r.read('period_query', 'calculation') or {}
    year = selected.get('year')
    annual = r.read('period_query.annual', 'calculation') or {}
    decade = r.read('period_query.decade', 'calculation') or {}
    if year and annual.get('tiangan') and annual.get('dizhi'):
        line = f'所查{year}年，流年为{annual["tiangan"]}{annual["dizhi"]}'
        if decade.get('tiangan') and decade.get('dizhi'):
            line+=f'，在{decade["tiangan"]}{decade["dizhi"]}大运内（{decade["start_year"]}年至{decade["end_year"]-1}年，按此盘年表）'
        parts.append(line+'。')
    day = r.read('period_query.civil_day', 'calculation')
    if day and day.get('segments'):
        parts.append(day['date']+'为'+day['ganzhi']+'日。按北京时间划分：'+'；'.join(
            s['start_inclusive'][11:]+'至'+('次日零时' if s['end_exclusive'][11:]=='00:00:00' else s['end_exclusive'][11:])+'属'+s['parent_month']+'月'
            for s in day['segments'])+'。')
    if counts: parts.append('本次年表收录：'+'、'.join(f'{k}{counts[k]}项' for k in ('大运','流年','流月','流日','流时') if k in counts)+'；十二节月以交节为界。')
    return '\n\n'.join(parts)


def natal_structure(r):
    out = []
    roots = [v for v in r.entries('strength_info.root_checks') if isinstance(v,dict) and v.get('location') and v.get('stem')]
    details = []
    for v in roots:
        conflicts = '、'.join(t['pillar']+'支'+t['branch'] for t in v.get('clashed_by',[]) if t.get('pillar') and t.get('branch'))
        details.append(v['location']+'藏'+v['stem']+'（'+v.get('root_level','藏气')+'）'+('，受'+conflicts+'相冲' if conflicts else ''))
    if details: out.append('日主同类根气：'+'；'.join(details)+'。根的位置与根受冲是两个条件，遇冲不直接作根已拔。')
    pattern = r.read('pattern')
    act = r.read('geju_cheng_bai.condition_evaluation.interaction')
    if pattern: out.append('按月令起查的格局候选：'+pattern+'。'+(act or '此为取格起点，成格与破格要另看各柱配合。'))
    primary, secondary = r.read('tiaohou.primary'), r.read('tiaohou.secondary')
    placed=[]
    for label, stem in (('主用',primary),('辅用',secondary)):
        if not isinstance(stem,str) or len(stem)!=1:continue
        row=r.read('tiaohou.stem_locations.'+stem)
        if isinstance(row,dict) and isinstance(row.get('present'),bool):
            where=['透于'+'、'.join(row['exposed'])] if row.get('exposed') else []
            if row.get('hidden'):where.append('藏于'+'、'.join(row['hidden']))
            if where or not row['present']:placed.append(label+stem+'：'+('，'.join(where) if where else '四柱透藏未见'))
    if placed:out.append('调候取干的位置：'+'；'.join(placed)+'。')
    return out


def qimen_application(r):
    base='yong_shen.'
    marker, palace, topic=(r.read(base+k) for k in ('marker','palace','topic'))
    if not (marker and palace and topic):return []
    result=[f'本盘所问为{topic}，取{marker}为用，落{palace}。']
    layers_read=[]
    # Identify the actual host, never use the 值使宫 as a substitute for 用神宫.
    for i in range(1,10):
        row=r.rows.get(f'palaces.{i}')
        if not row or not row.get('label','').endswith('·'+palace): continue
        p=r.read(f'palaces.{i}','calculation')
        if not isinstance(p,dict):continue
        things=[p[k] for k in ('door','star','deity') if p.get(k) and p[k]!='——']
        if things:result.append('同宫见'+'、'.join(things)+'。')
        if p.get('tian_pan') and p.get('di_pan'):result.append(f'天盘{p["tian_pan"]}加地盘{p["di_pan"]}。')
        layer=p.get('layers') or {}
        if layer.get('door_vs_gong')=='比和' and p.get('door') and layer.get('gong_wx'):
            layers_read.append(f'门和落宫这一层：{p["door"]}与{palace}同属{layer["gong_wx"]}，即门宫比和。')
        if layer.get('sd_tag') in ('上生下','下生上') and p.get('tian_pan') and p.get('di_pan'):
            upper,lower=p['tian_pan'],p['di_pan']
            layers_read.append('干仪这一层：'+(f'天盘{upper}生地盘{lower}' if layer['sd_tag']=='上生下' else f'地盘{lower}生天盘{upper}')+'，说的是这两个干之间生助的方向。')
        season=layer.get('star_season') or {}
        variants=season.get('variants') or []
        if season.get('available') and season.get('star')==p.get('star') and season.get('month_branch') and variants:
            branches=[v['source']+'作'+v['state'] for v in variants if v.get('source') and v.get('state')]
            if branches:layers_read.append(f'星与月令这一层：同宫{p["star"]}在{season["month_branch"]}月，'+'，'.join(branches)+'。')
    conditions=[]
    for key,label in (('supporting_conditions','已见条件'),('opposing_conditions','具体制约'),('unresolved_conditions','待分辨的条件')):
        vals=r.read(base+'decision_model.'+key)
        if isinstance(vals,list) and vals:conditions.append(label+'：'+'；'.join(vals)+'。')
    return [s for s in [result[0],''.join(result[1:]),'\n'.join(layers_read),'\n'.join(conditions)] if s]


def liuyao_application(r):
    title=r.read('zonghe_duan.yong_shen')
    candidates=[v for v in r.entries('zonghe_duan.yong_candidates') if isinstance(v,dict) and v.get('position') and v.get('branch')]
    if not title or not candidates:return []
    out=[]
    for v in candidates:
        eff=v.get('effect') or {}
        role=eff.get('liu_qin') or ''
        reasons=eff.get('reasons') or []
        context=eff.get('current_conditions') or []
        brief=list(dict.fromkeys([x for x in reasons if x not in context]+(v.get('adverse') or [])))
        motion='动爻' if v.get('is_dong') is True else '静爻' if v.get('is_dong') is False else ''
        line=f'第{v["position"]}爻{role}{v["branch"]}'+('（'+motion+'）' if motion else '')+'：'+'、'.join(brief)+'。'
        if eff.get('status_label'):line+='按日月这一层，'+eff['status_label']+'。'
        if context:line+='\n'+'；'.join(context)+'。'
        if eff.get('waiting'):line+='\n这条爻另需核对：'+'；'.join(eff['waiting'])+'。'
        out.append(line)
    lead='所问取'+title+'。'
    if len(candidates)>1:
        primary=r.read('zonghe_duan.roles.用神')
        if isinstance(primary,dict) and primary.get('position') and primary.get('branch'):
            lead+=f'按本盘采用的取舍次序，先看第{primary["position"]}爻{primary["branch"]}。'
        lead+='两现并不表示另爻可以删去；主候选只说明先核哪一爻，以下分别列出扶助、空破与动变。'
    return [lead+'对应爻位分列：',*out]


def scene_binding_map(view):
    """Ask author and reviewer to use this feature's actual inputs; NOT a new source."""
    module=view.get('module')
    if module=='ziwei':return {}  # Palace-by-palace review has its own source and binding contract.
    variant=view.get('calculation',{}).get('variant')
    paths={
       'bazi': [('月令与根气',('strength_info.monthly_basis','strength_info.root_checks')),('取格和调候分开',('pattern_info','geju_cheng_bai.condition_evaluation','tiaohou.stem_locations'))],
       'qimen':[('所问事项的取用、支持与制约',('yong_shen',)),('排局和实际宫位，和用神分列',('day_ganzhi','hour_ganzhi','palaces.'))],
       'liuyao':[('按所占事项取用、比较各候选与扶克',('zonghe_duan.yong_shen','zonghe_duan.yong_candidates','zonghe_duan.decision_model.use_root_condition')),('世应动变与月日',('yaos.','month_zhi','day_zhi'))],
       'date':[('所问日期逐一对读其支持、否决及条件',tuple('day_decisions.'+d for d in view.get('date_focus',[])) or ('best_days','selected_day.'))],
       'daily':[('整日历注与所问时辰、项目读章分别解释',('yi','ji','classical_reading.chapter',*('hours.'+h for h in view.get('asked_hours',[]))))],
       'fengshui':[('房屋和个人两张方位表',('all_sectors.','personal_directions.'))],
       'xuankong':[('宅盘的山向星与变动时间层',('mountain_chart','direction_chart','monthly_calendar.segments','luantou_summary'))],
       'yangzhai':[('门主、门灶、主灶与本组专条',('relations','decision.classical_case','decision.pending'))],
    }
    if module=='bazi' and variant not in (None,'chart'):
        paths['bazi']=[('当前子功能本身的结果，不以本命总论代答',
            ('period_query','analysis_result.analysis','analysis_result.reading_sections','analysis_result.factors','analysis_result.breakdown','period_inventory.counts'))]
    result={}
    for label, prefixes in paths.get(module,[]):
        ids=[f['id'] for f in view.get('facts',[]) if f.get('kind')!='system_boundary' and any(
            f.get('path')==s or f.get('path','').startswith(s if s.endswith('.') else s+'.') or f.get('path','').startswith(s+'[') for s in prefixes)]
        if ids:result[label]=ids
    return result


def check_selected_scene(claims, view):
    """A date or subfeature selected by the user cannot disappear after intake."""
    from .evidence import AnswerRejected
    if view.get('calculation',{}).get('status')!='done':return
    rows=view.get('facts',[])
    sections=[c for c in claims if c.get('kind')=='explanation' and c.get('section') in ('answer','reasoning')]
    used={fid for c in sections for fid in c.get('fact_ids',[])}
    if view.get('module')=='date':
        for d in view.get('date_focus',[]):
            choices={r['id'] for r in rows if r.get('path','').startswith('day_decisions.'+d)}
            if not choices:continue
            if len(view['date_focus'])==1:
                choices.update(r['id'] for r in rows if r.get('path','').startswith(('selected_day.selection_decision','selected_day.conditions','selected_day.reasons')))
            if used.isdisjoint(choices):
                raise AnswerRejected(d+' 是用户所问的日期；直接回答或关键依据须绑定该日的用事裁定或条件，不能用月内其他候选替代。')
    elif view.get('module')=='bazi' and view.get('calculation',{}).get('reading_scope')!='section':
        variants={'compatibility':('analysis_result.factors','analysis_result.day_branch_relation','analysis_result.element_relation'),
                  'chenggu':('analysis_result.breakdown','analysis_result.total_weight'),'career':('analysis_result.analysis','analysis_result.reading_sections','analysis_result.conditional_analysis'),
                  'wealth':('analysis_result.analysis','analysis_result.reading_sections','analysis_result.conditional_analysis'),
                  'marriage':('analysis_result.analysis','analysis_result.spouse_palace','analysis_result.reading_sections','analysis_result.conditional_analysis'),
                  'health':('analysis_result.analysis','analysis_result.reading_sections','analysis_result.wx_distribution','analysis_result.cultural_correspondences')}
        prefixes=variants.get(view['calculation'].get('variant'))
        if prefixes:
            choices={r['id'] for r in rows if r.get('path','').startswith(prefixes)}
            if choices and used.isdisjoint(choices):
                raise AnswerRejected('请在直接回答或关键依据中使用所选八字子功能本身的计算记录；单人四柱或通论不能替代这个结果。')

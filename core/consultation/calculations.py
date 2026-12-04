"""Replay existing module engines, never a second/simplified divination model.

Only validated replay inputs and an allowlist of server result fields are used.
Client narratives, quotes and assessments never become verified chart facts.
"""
from __future__ import annotations

import asyncio
import json
import re

from .modules import profile


def asked_calendar_dates(question, chart, selected=None):
    """Dates identify rows in a supplied month, not permission to substitute its best days."""
    from datetime import date
    year = ((chart.get('calculation_input') or {}).get('values') or {}).get('year')
    pattern = r'(?<!\d)(?:(\d{4})\s*(?:年|[-/])\s*)?(\d{1,2})\s*(?:月\s*(\d{1,2})\s*[日号]|[-/](\d{1,2})(?!\d))'
    dates=[]
    for y,m,d,d2 in re.findall(pattern,question or ''):
        # A year-month fragment such as 2026-11 is not a month/day.
        if not (y or year):continue
        try:value=date(int(y or year),int(m),int(d or d2)).isoformat()
        except ValueError:continue
        if value not in dates:dates.append(value)
    # A selected row resolves “这一天”; it does not supersede dates typed by the reader.
    return dates or ([str(selected)] if selected else [])


def attach_calculation(data: dict, module: str, request, *, replay: dict | None = None, variant: str = "standard") -> dict:
    values = replay if replay is not None else request.model_dump(mode="json", exclude_none=True)
    # Names are not needed for recalculation and never copied into evidence prompts.
    values = {k: v for k, v in values.items() if k != "name"}
    data["calculation_input"] = {"module": module, "schema_version": 1, "variant": variant, "values": values}
    if module == 'ziwei':
        data['time_basis'] = request.time_basis()
    return data


def module_facts(module: str, data: dict, origin: str, *, selected_date: str | None = None, reserve=0, reserve_chars=0) -> list[dict]:
    module = profile(module)["id"]
    if not isinstance(data, dict) or not data:
        return []
    facts = []
    omitted = []
    shared_date_decision = {}
    # Natal conditions plus two complete twelve-palace overlays exceed the old
    # 80-record budget. Reserve one record to disclose any bounded omissions.
    limit = 240 - reserve
    text_budget = 80000 - reserve_chars
    used_chars = 0

    def add(path, label, value, kind="calculation"):
        nonlocal used_chars
        if value is None or value == "" or value == [] or value == {}:
            return
        value = ('是' if value else '否') if type(value) is bool else value
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        record_limit = 4000 if module == 'date' and path.startswith(('day_conditions.', 'day_decisions.', 'best_days.')) else 1600
        if len(text) > record_limit:
            # 分块保留完整字段，不因一个对象较长而把整条判断及其反证丢掉。
            if isinstance(value, dict):
                for key, item in value.items():
                    add(f"{path}.{key}", f"{label}·{key}", item, kind)
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    add(f"{path}.{index}", f"{label}·第{index + 1}项", item, kind)
            else:
                for index in range(0, len(text), 1500):
                    add(f"{path}.part{index // 1500 + 1}", f"{label}·续段{index // 1500 + 1}",
                        text[index:index + 1500], kind)
            return
        if len(facts) >= limit - 1 or used_chars + len(text) > text_budget:
            omitted.append(path + "（" + label + "）")
            return
        used_chars += len(text)
        facts.append({"id": f"F{len(facts) + 1}", "path": path, "label": label,
            "value": text, "text": label + "：" + text, "origin": origin, "kind": kind})

    def fields(container, mapping, prefix="", kind="calculation"):
        if isinstance(container, dict):
            for key, label in mapping.items():
                add(prefix + key, label, container.get(key), kind)

    # Bind the UI date to a verified engine row before the month uses the evidence budget.
    if module == 'date' and selected_date:
        chosen = next((d for d in data.get('all_days', []) if d.get('date') == selected_date), None)
        if chosen is not None:
            add('selected_day.date', '本题明确所指的已复算公历日期', selected_date)
            add('selected_day.calendar', '所选日历法与建除', {k: chosen[k] for k in
                ('ganzhi', 'lunar', 'officer', 'month_zhi', 'jie_qi') if k in chosen})
            fields(chosen, {'selection_decision':'当日裁定与理由','yi':'当日宜','ji':'当日忌',
                'officer_condition':'建除用事条件','reasons':'当日支持及限制'}, 'selected_day.', 'model_assessment')
            clause = chosen.get('shensha_purpose') or {}
            add('selected_day.conditions', '所选日用事专条与反证', {k:clause[k] for k in
                ('purpose','level','verdict','support','against') if k in clause}, 'model_assessment')
    # 将各模块的取用、条件冲突与前提置于优先区。它们是后端模型评估，
    # 不冒充经典引文；原始盘面及所选方法仍在下方独立列出。
    if module in ('fengshui', 'xuankong', 'yangzhai'):
        add('birth_boundary', '命卦采用年与立春年界核算', data.get('birth_boundary'), 'engine_method')
    # Complete time segments are reserved before verbose condition fields.
    if module in ('xuankong', 'yangzhai') and data.get('monthly_calendar'):
        calendar = data['monthly_calendar']
        add('annual_reference', '年号参照盘的有效区间（不是公历整年）',
            data.get('annual_reference') or calendar.get('annual_reference'), 'engine_method')
        add('monthly_calendar.method', '独立紫白时间层历法与适用范围',
            {k: calendar[k] for k in ('available', 'calendar', 'year', 'month', 'timezone',
                'basis', 'range_semantics', 'scope', 'verification', 'method_sources', 'astronomy') if k in calendar}, 'engine_method')
        for index, segment in enumerate(calendar.get('segments', [])):
            add(f'monthly_calendar.segments.{index}', '交节分段的完整年月九宫星位',
                {k: v for k, v in segment.items() if k != 'positions'})
            add(f'monthly_calendar.positions.{index}', '同段星位方位补充（不是吉凶结论）', segment.get('positions'))
        for index, segment in enumerate(calendar.get('annual_segments', [])):
            add(f'monthly_calendar.annual_segments.{index}', '查询时段实际采用的流年与完整九宫',
                {k: v for k, v in segment.items() if k != 'positions'})
            add(f'monthly_calendar.annual_positions.{index}', '查询时段实际流年方位', segment.get('positions'))
    if module == 'liuyao':
        add('method_boundaries', '六爻采用方法与学说取舍（非原文引句）', data.get('method_boundaries'), 'engine_method')
        fields((data.get('zonghe_duan') or {}).get('decision_model'), {
            'use_root_condition': '用神独立根气依据（不得由通关倒推）',
            'bridge_paths': '同对象的忌生元、元生用路径及未满足条件',
            'bridge_transmission_checked': '是否已核实际两段传递（不是仅看角色同动）',
            'current_conditions': '当前已见的转接与扶救（不是未来必等条件）',
        }, 'zonghe_duan.decision_model.', kind='model_assessment')
        for index, row in enumerate(data.get('line_interactions', [])):
            add(f'line_interactions.{index}', '逐爻生克、作用来源和动变制约', row, 'model_assessment')
    condition_fields = {
        "liuyao": {"zonghe_duan": "用元忌定位与条件", "fu_shen": "飞伏条件", "yingqi": "应期条件",
                   "hua_bian": "动化关系", "sanhe_sanhui": "合会结构", "hua_he_chong": "动化结构与同源条件作用"},
        "qimen": {"yong_shen": "所问事项取用对象", "yongshen_judgment": "用神宫逐层条件",
                  "layer_summary": "门迫击刑入墓空亡记录", "yingqi": "应期条件"},
        "xuankong": {"chengmen": "城门条件", "special_patterns": "飞星特殊结构",
                     "luantou_summary": "理气与形势范围", "palace_judgments": "逐宫分析",
                     "analysis_period": "宅盘元运与分析元运分列", "site_observations": "用户提供的现场观察（非专业勘测）",
                     "luantou": "逐方星气、实测输入与形理条件核对"},
        "yangzhai": {"relations": "门主灶生克", "menzhu_ju": "门主配局", "zao_ju": "灶位配局",
                     "six_matters": "六事布置", "liushi": "六事布置条件", "mingua_match": "人宅配合",
                     "chuangong": "院落层进与逐进排星（非现代楼层）", "floor": "现代楼层数配（非院落贯井）"},
        "fengshui": {"directions": "八方游年", "methodology": "命卦与宅卦方法"},
        "date": {"personalization": "个人条件筛选"},
    }
    condition_data = data
    if module == 'liuyao' and data.get('yingqi'):
        # Repeated daily calendar cells are a UI projection, not extra facts.
        # Preserve every candidate's full conditions and dated rule candidates
        # without letting 60 repeated day cells crowd out the original six lines.
        timing = data['yingqi']
        timing = {k: v for k, v in timing.items() if k not in ('calendar', 'calendar_hits', 'candidate_readings')}
        if data['yingqi'].get('candidate_readings'):
            timing['candidate_readings'] = [{k: v for k, v in row.items() if k not in ('calendar', 'calendar_hits')}
                                           for row in data['yingqi']['candidate_readings']]
        condition_data = {**data, 'yingqi': timing}
    if module == 'liuyao' and data.get('line_interactions'):
        # Publish each new relation once; duplicate copies in final roles and
        # timing must not evict actual line identities from the finite budget.
        def without_repeated_links(value):
            if isinstance(value, dict):
                return {k: without_repeated_links(v) for k, v in value.items() if k != 'moving_relations'}
            if isinstance(value, list):
                return [without_repeated_links(v) for v in value]
            return value
        condition_data = without_repeated_links(condition_data)
        decision = (condition_data.get('zonghe_duan') or {}).get('decision_model')
        if isinstance(decision, dict):
            for reserved in ('use_root_condition', 'bridge_paths', 'bridge_transmission_checked', 'current_conditions'):
                decision.pop(reserved, None)  # already reserved above, without mutating the engine result
    fields(condition_data, condition_fields.get(module, {}), kind="model_assessment")

    if module == "ziwei":
        fields(data.get('time_basis'), {'original': '输入钟表时刻', 'corrected': '所选口径排盘时刻',
               'method': '时间校正方法', 'date_rollover_days': '校正跨日数', 'note': '校时适用边界'}, 'time_basis.')
        fields(data.get("metadata"), {"solar_date": "输入公历", "birth_hour_name": "排盘时辰", "gender": "排盘性别",
            "chinese_date": "本排盘库原记录干支（沿用该库换年换月口径）", "lunar_date": "本排盘库农历日期",
            "five_elements": "五行局", "earthly_soul": "命宫地支", "earthly_body": "身宫地支"}, "metadata.")
        fields(data.get('year_basis'), {'reference_year':'分析农历年号','virtual_age':'该年虚岁','convention':'虚岁换年口径'}, 'year_basis.')
        for palace in data.get("palaces", []):
            if not isinstance(palace, dict): continue
            value = {key: palace[key] for key in ('name','heavenly_stem','earthly_branch','is_soul','is_body','decadal_range','ages','changsheng12','boshi12','jiangqian12','suiqian12') if key in palace}
            for group in ("major_stars", "minor_stars", "adj_stars"):
                value[group] = [{k: star.get(k) for k in ("name", "brightness", "mutagen")} for star in palace.get(group, []) if isinstance(star, dict)]
            add(f"palaces.{palace.get('index')}", "宫位排布·" + str(palace.get("name", "")), value)
        # The module's own deterministic conditions must reach its Agent, not
        # only a list of star names. These are engine candidates, NOT quotations
        # or proof of a traditional final grade. Keep premises and objections.
        synthesis = data.get("mingge_synthesis") or {}
        analysis = synthesis.get("condition_analysis") or {}
        for index, clause in enumerate((analysis.get("star_clause_conditions") or {}).get("rules") or []):
            add(f"mingge_synthesis.star_clause_conditions.{index}", "星宫条文条件·" + clause.get("name", ""),
                clause, "model_assessment")
        for index, step in enumerate(analysis.get("steps") or []):
            add(f"mingge_synthesis.condition_analysis.steps.{index}", "本盘合参·" + step.get("title", ""),
                step.get("description"), "model_assessment")
        fields(synthesis.get("decision_model"), {"status_label": "本盘条件状态", "unresolved_conditions": "未完成的制化条件"},
               "mingge_synthesis.decision_model.", kind="engine_method")
        fields(data.get("birth_sihua"), {"year_stem": "本次生年四化所用年干", "sihua": "本次生年四化星曜与落宫"}, "birth_sihua.")
        for index, candidate in enumerate(analysis.get("pattern_checks") or []):
            add(f"mingge_synthesis.pattern_checks.{index}", "格局候选·" + candidate.get("name", ""),
                {"核对状态": candidate.get("status_label"), "成立依据": candidate.get("evidence"),
                 "制约条件": candidate.get("break_conditions"), "条件未齐": candidate.get("is_partial")}, "model_assessment")
        fortune = data.get("current_fortune") or {}
        fields(fortune, {"current_year": "当前运限分析年", "age": "当前运限采用虚岁", "daxian": "当前大限宫位", "liunian": "当年太岁宫位", "xiaoxian": "小限宫位"}, "current_fortune.")
        fields(fortune.get("methodology"), {"age_convention": "当前运限年龄口径", "limitations": "运限方法限制"}, "current_fortune.methodology.", kind="engine_method")
        for key, label in (("decade_sihua", "大限四化"), ("annual_sihua", "流年四化")):
            fields(fortune, {key: label}, "current_fortune.")
        for key, label in (("daxian_decision", "大限合参"), ("liunian_decision", "流年合参")):
            for index, condition in enumerate((fortune.get(key) or {}).get("conditions") or []):
                add(f"current_fortune.{key}.conditions.{index}", label + "·" + condition.get("factor", ""),
                    condition.get("description"), "model_assessment")
        for index, relation in enumerate(fortune.get("layer_relations") or []):
            add(f"current_fortune.layer_relations.{index}", "大小限与太岁位置关系", relation.get("description"))
        overlay = data.get("_overlay") or {}
        layer = overlay.get("layer")
        if layer in ("decade", "triple"):
            add("_overlay.layer", "当前叠盘层", layer)
            attached = overlay.get(layer) or {}
            inputs = (attached.get("calculation_input") or {}).get("values") or {}
            fields(inputs, {"age": "大限输入年龄", "current_year": "流年年份"}, "_overlay.inputs.")
            layers = (attached.get("overlay_insights") or {})
            observed = attached.get('subperiods') or {}
            fields(attached, {'ji_layer_hosts':'生年、大限、流年各自的化忌星与实际落宫'}, '_overlay.')
            fields(attached.get('selected_fortune'), {'current_year':'所选层农历年号','age':'所选层虚岁','daxian':'所选层大限','liunian':'所选层太岁','xiaoxian':'所选层小限'}, '_overlay.selected_fortune.')
            fields(observed, {'solar_date':'所选月日时的公历日期','month':'所选农历月（负数为闰月）','day':'所选农历日','hour_index':'所选时辰序（子为零）'}, '_overlay.subperiods.')
            for i, row in enumerate(observed.get('layers') or []):
                add(f'_overlay.subperiods.layers.{i}', row['layer']+'命宫与本层四化', row)
            for key in ("decade", "annual"):
                detail = layers.get(key) or {}
                fields(detail, {"stem": "叠盘宫干", "palace_name": "叠盘宫名", "palace_idx": "叠盘宫序"}, f"_overlay.{key}.")
                layout = detail.get("palaces_layout") or {}
                layout_items = layout.items() if isinstance(layout, dict) else enumerate(layout)
                for index, palace in layout_items:
                    if isinstance(palace, dict):
                        placement = {k: palace[k] for k in
                            ("index", "name", "palace_name", "heavenly_stem", "earthly_branch", "is_soul", "is_body", "offset") if k in palace}
                        placement.setdefault("index", int(index))
                        add(f"_overlay.{key}.palaces.{index}", "叠盘宫位", placement)
                for index, change in enumerate(detail.get("transformations") or []):
                    if isinstance(change, dict):
                        add(f"_overlay.{key}.changes.{index}", "叠盘四化落点", {k: change[k] for k in
                            ("hua_type", "target_star", "target_palace_name", "target_palace_idx", "fh_type") if k in change})
        # 先保留本盘/四化/岁限及叠盘计算，再装入较长的篇章；不让原文挤掉实际排盘。
        for palace in (analysis.get('palace_text_contexts') or {}).get('palaces') or []:
            add('palace_text_contexts.' + str(palace.get('palace_idx')), '本宫整条上下文·' + palace['palace'],
                {'宫位':palace['palace'],'支位':palace['branch'], '白话盘面':palace['modern_reading'],
                 '本宫主星完整条文':palace['star_contexts'],'未定位主条':palace['unmatched_star_texts'],
                 '版本':palace['source'],'边界':palace['note']}, 'model_assessment')
    elif module == "qimen":
        fields(data, {"datetime": "起局时刻", "ju_type": "阴阳遁", "ju_number": "局数", "yuan": "三元", "jieqi": "节气",
                      "day_gan": "日干", "day_zhi": "日支", "hour_gan": "时干", "hour_dizhi": "时支", "futou": "符头",
                      "day_ju": "日盘局数", "hour_ju": "时盘局数", "method": "排局方法",
                      "futou_date": "本元符头日期", "upper_futou_date": "上元符头日期",
                      "solar_term_time": "定局所用节气时刻", "chaojie": "引擎超接记录",
                      "futou_term_delta_days": "上元符头与节气相差日数", "is_intercalary": "本日是否处于闰奇"})
        trace = data.get('calendar_trace') or {}
        if trace:
            fields(trace, {'method_id': '连续历序方法', 'day_boundary': '历序日界',
                          'anchor_start': '本段二至上元锚点', 'next_anchor_start': '下一二至上元锚点',
                          'intercalary_days': '本半岁闰奇日数', 'selected_block': '本日所属历序序号（从零起）'}, 'calendar_trace.')
            for index, block in enumerate(trace.get('sequence', [])):
                add(f'calendar_trace.sequence.{index}', '连续三元记录', block)
        # Serialize the engine's paired fields, not a fresh calendar calculation.
        # A stem/branch stored separately still needs one citable combined value.
        valid_ganzhi = {'甲乙丙丁戊己庚辛壬癸'[i % 10] + '子丑寅卯辰巳午未申酉戌亥'[i % 12] for i in range(60)}
        for prefix, branch_key, label in (('day', 'day_zhi', '日干支'), ('hour', 'hour_dizhi', '时干支')):
            pair = str(data.get(prefix + '_gan', '')) + str(data.get(branch_key, ''))
            if pair in valid_ganzhi:
                add(prefix + '_ganzhi', label, pair)
        for palace in data.get("palaces", []):
            if not isinstance(palace, dict): continue
            recorded_palace = {k: palace[k] for k in ("position", "star", "door", "deity", "tian_pan", "di_pan", "is_zhifu", "is_zhishi", "layers") if k in palace}
            roles = [name for key, name in (('is_zhifu', '值符宫'), ('is_zhishi', '值使宫'))
                     if palace.get(key) is True]
            if roles:
                # Human-readable names of already calculated Boolean flags,
                # not another role-selection algorithm. False flags do not
                # create positive labels or license a different palace.
                recorded_palace['盘面角色'] = roles
            add(f"palaces.{palace.get('position')}", "宫位排布·" + str(palace.get("palace_name", "")),
                recorded_palace)
        # Original deterministic detections, NOT a second AI pattern engine.
        # Reserve space for methodology below; disclose the bounded selection.
        patterns = [p for p in data.get('patterns', []) if isinstance(p, dict)]
        for index, pattern in enumerate(patterns[:20]):
            add(f'patterns.{index}', '原引擎格局对应·' + str(pattern.get('name', '')),
                {k: pattern[k] for k in ('name', 'position', 'direction', 'desc', 'severity', 'level',
                    'states', 'interpretation_scope', 'source', 'source_url', 'source_note',
                    'rule_variant', 'application_status') if k in pattern},
                'model_assessment')
        if len(patterns) > 20:
            add('patterns.selection', '本次格局读取范围', f'原引擎共 {len(patterns)} 条，本次仅传入前 20 条；未列条目不构成本次已读依据。', 'engine_method')
    elif module == "liuyao":
        fields(data, {"divine_date": "起卦时刻", "month_zhi": "月建", "day_gan": "日干", "day_zhi": "日支", "changing_lines": "动爻位置"})
        if data.get('changing_lines') == []:
            add('changing_line_count','原盘动爻数',0)
        fields(data, {'casting': '后端起卦取数记录与方法限制'}, kind='engine_method')
        for key, label in (("original", "本卦"), ("changed", "变卦")):
            if isinstance(data.get(key), dict):
                add(key, label, {k: data[key][k] for k in ("number", "name") if k in data[key]})
        for line in data.get("yaos", []):
            if not isinstance(line, dict): continue
            labels = {"position": "爻位", "yao_type": "爻值类型", "line": "爻画", "is_changing": "动爻",
                      "tiangan": "纳干", "dizhi": "纳支", "wuxing": "五行", "liu_qin": "六亲",
                      "stem":"纳干","branch":"纳支","element":"五行","kong_wang":"旬空",
                      "liu_shen": "六神", "is_world": "世爻", "is_application": "应爻", "changed_branch": "本位变爻纳支",
                      "changed_ganzhi":"本位变爻干支","changed_liu_qin":"本位变爻六亲"}
            add(f"yaos.{line.get('position')}", "爻位·" + str(line.get("position", "")),
                {labels[k]: ("是" if line[k] else "否") if type(line[k]) is bool else line[k] for k in labels if k in line})
    elif module == "fengshui":
        fields(data, {"ming_gua": "命卦数", "ming_gua_name": "命卦", "house_gua": "宅卦数", "house_gua_name": "宅卦",
                      "house_sitting": "坐方", "house_facing": "向方", "ming_gua_group":"命卦所属组",
                      "house_group":"宅卦所属组"})
        for row in data.get("all_sectors", []):
            if isinstance(row, dict) and row.get("direction") and row.get("star"):
                add("all_sectors."+row["direction"], "坐山定宅·"+row["direction"]+"方游年", row["star"])
        personal = data.get("personal_directions") or {}
        for key, name in (("shengqi","生气"),("tianyi","天医"),("niannian","延年"),("fuwei","伏位"),
                          ("jueming","绝命"),("wugui","五鬼"),("liusha","六煞"),("huohai","祸害")):
            row = personal.get(key)
            if isinstance(row, dict) and row.get("direction"):
                add("personal_directions."+key, "个人命卦·"+name+"方", row["direction"])
    elif module == "xuankong":
        fields(data, {"year": "建宅或入伙年", "analysis_year": "分析流年", "analysis_month": "分析流月", "yun": "宅运",
            "sitting_mountain": "坐山", "facing_mountain": "朝向", "sitting_degree": "坐向度数", "chart_type": "排盘方法",
            "yun_chart": "运盘", "mountain_chart": "山盘", "direction_chart": "向盘"})
    elif module == "yangzhai":
        for key, label in (("men", "门卦"), ("zhu", "主卦"), ("zao", "灶卦")):
            if isinstance(data.get(key), dict):
                add(key, label, {k: data[key][k] for k in ("gua", "direction", "wuxing", "group") if k in data[key]})
        fields(data, {"analysis_year": "分析流年", "analysis_month": "分析流月"})
        fields(data, {'decision': '三关系与完整专条合参裁决'}, kind='model_assessment')
    elif module == "daily":
        fields(data, {"date": "所选公历日", "weekday": "星期", "lunar": "农历月日",
                      "year_gz": "历法年干支", "month_gz": "历法月干支", "day_gz": "历法日干支"})
        fields(data.get("jieqi"), {"current": "当天节气", "prev": "前一节气", "next": "后一节气"}, "jieqi.")
        fields(data.get("officer"), {"name": "本地历法建除记录", "month_branch":"建除采样月建",
                                   "sample_time":"建除采样时刻", "scope":"建除取用范围"}, "officer.")
        fields(data, {'annual_star':'年飞星记录', 'annual_star_year':'年飞星采用的节令年'}, kind='model_assessment')
        fields(data, {'annual_star_basis':'年飞星年界口径'}, kind='engine_method')
        # These tables are reproduced engine outputs, not independently proven
        # classical rules, nor claims about what will happen on that date.
        fields(data, {"yi": "历法引擎日宜", "ji": "历法引擎日忌", "tianshen": "历法引擎天神记录",
                      "jishen": "历法引擎吉神记录", "xiongsha": "历法引擎神煞记录"}, kind="model_assessment")
        for hour in data.get("hours", []):
            if isinstance(hour, dict):
                add("hours." + str(hour.get("shichen")), "历法引擎时辰记录",
                    {k: hour[k] for k in ("shichen", "hours", "ganzhi", "sample_hour", "tianshen", "luck", "yi", "ji") if k in hour},
                    "model_assessment")
        reading = data.get("classical_reading") or {}
        fields(reading, {"chapter": "项目所选读章", "edition_id": "读章版本标识", "unit_key": "读章篇目标识",
                        "schedule_index": "项目读章序号", "schedule_length": "读章循环篇数", "note": "项目读章安排说明"},
               "classical_reading.", kind="project_selection")
    elif module == "date":
        decisions = [d['selection_decision'] for d in data.get('all_days', [])
                     if isinstance(d, dict) and isinstance(d.get('selection_decision'), dict)]
        if decisions:
            for key in ('model', 'canonical_single_standard', 'year_break_filter_is_project_policy', 'evidence_rule_ids'):
                if key in decisions[0] and all(d.get(key) == decisions[0][key] for d in decisions):
                    shared_date_decision[key] = decisions[0][key]
            add('methodology.shared_day_decision', '逐日裁决共同方法字段（仅存一份）', shared_date_decision, 'engine_method')
        officer_sources = (data.get('methodology') or {}).get('officers') or {}
        first_officer = next(iter(officer_sources.values()), {})
        if first_officer:
            add('methodology.officer_rule_basis', '建除专条取用口径（非通用吉凶简表）', {
                'source': first_officer.get('source'),
                'method': '按卷十一具体用事及卷十同日异名匹配，再按卷十同临制化；建除名称不作独立硬否决。实际命中见逐日条件。',
            }, 'engine_method')
        fields((data.get("calculation_input") or {}).get("values"), {"year": "择日输入年", "month": "择日输入月"}, "inputs.")
        fields(data, {"year": "择日年", "month": "择日月", "purpose": "用事"})
        add('methodology.decision_rank_meaning', '候选等级代码与日期名次的区别',
            'selection_decision.rank 是候选状态的内部等级代码，同等级多日共享，绝非本日第几名。'
            '日期首选顺序只来自实际 best_days 列表；不在该列表的日期没有首选名次。', 'engine_method')
        # Reserve a lossless decision index for EVERY day before verbose rule
        # contexts consume the budget. Missing expanded prose is not a missing
        # date or missing decision. Do not recompute or re-rank in this adapter.
        for day in data.get('all_days', []):
            if not isinstance(day, dict) or not day.get('selection_decision'):
                continue
            decision = day['selection_decision']
            clause = day.get('shensha_purpose') or {}
            grade = day.get('grade_conditions') or {}
            add('day_decisions.' + str(day.get('date')), '逐日决策索引（展开明细另列）', {
                'date':day.get('date'), 'ganzhi':day.get('ganzhi'), 'officer':day.get('officer'),
                'selection_decision':{k:decision[k] for k in ('eligibility','rank','reason') if k in decision},
                'support_names':[r['name'] for r in clause.get('support',[])],
                'against_names':[r['name'] for r in clause.get('against',[])],
                'grade_columns':[{k:r[k] for k in ('name','grade_label','mode_label','matched_deities','exception_for_purpose','requires_de_to_follow_yi') if k in r}
                                 for r in grade.get('conditions',[])],
                'special_month_days':[r['name'] for r in (grade.get('special_month_days') or {}).get('conditions',[])],
                'calendar_rule_names':[r['name'] for r in (day.get('calendar_conditions') or {}).get('rules',[])],
            }, 'model_assessment')
        for day in data.get("all_days", []):
            if not isinstance(day, dict): continue
            label = "历日·" + str(day.get("day", day.get("date")))
            if day.get("month_zhi"):
                label += "（month_zhi 为采样点月支，即节气月建；非月建日神煞）"
            add("all_days." + str(day.get("day", day.get("date"))), label,
                {k: day[k] for k in ("date", "day", "ganzhi", "lunar", "officer", "nayin", "jie_qi", "month_zhi", "month_sample_time", "year_zhi", "solar_year") if k in day})
            de = day.get('four_de') or {}
            if de.get('available'):
                add('four_de.' + str(day.get('date')), '月家四德独立复算（方卦不作日支）', {
                    'date': day.get('date'), 'month_branch': de.get('month_branch'), 'day_ganzhi': de.get('day_ganzhi'),
                    'day_matches': de.get('day_matches'), 'confirmed': de.get('confirmed'),
                    'rules': [{k: row[k] for k in ('name', 'target', 'kind', 'matched')} for row in de.get('items', [])],
                    'calendar_comparison': de.get('calendar_comparison'),
                })
        fields(data.get('methodology'), {'year_boundary':'本项目择日年界口径'}, 'methodology.', kind='engine_method')
        add('year_zhi_segments', '年支与年三煞逐日采样分段（非整天范围）', data.get('year_zhi_segments'), 'engine_method')
        de_source = (data.get('methodology') or {}).get('four_de')
        if de_source:
            add('methodology.four_de', '四德起例依据与校读口径（不是古籍引文）',
                {k: de_source[k] for k in ('work', 'chapter', 'edition', 'volume_sha256', 'status', 'reading_notes', 'scope') if k in de_source},
                'engine_method')
        # A repeated range claim used to require dozens of IDs in every section.
        # Supply citable lossless groupings of the SAME recorded samples, with
        # their parent IDs and exact times; never infer a new term/month boundary.
        from .method_checks import date_record_relations
        relations = date_record_relations(facts)
        for index, segment in enumerate(relations['month_segments_at_sample_time']):
            add(f'calendar_samples.month_segments.{index}', '逐日采样月支分段（非整天范围）', {
                **segment, 'sample_count': len(segment['fact_ids']),
                'scope': '起止日期均包含，但只代表列明的采样时刻；不代表交节时刻或整天。',
            })
        for index, unchanged in enumerate(relations['term_dates_without_recorded_month_change']):
            add(f'calendar_samples.unchanged_terms.{index}', '节气日前后三个采样点月支相同', {
                **unchanged, 'scope': '只汇总原引擎前、中、后三个相邻日期的采样记录，不另算历法。',
            })

    # Engine-owned method declarations travel with the results, never as
    # ancient evidence. Especially keep strict_classical=False and limitations.
    fields(data.get('methodology'), {'school': '原引擎方法归属', 'calendar': '原引擎历法依据',
        'inputs': '原引擎方法输入', 'ju_method': '原引擎定局步骤', 'zhifu_method': '原引擎值符步骤',
        'plate_method_id': '原引擎盘层方法标识', 'plate_source': '原引擎盘层对读篇目',
        'ju_method_id': '原引擎定局方法标识', 'intercalation_implemented': '所选定气连续置闰是否实现',
        'star_method': '原引擎九星排法', 'deity_method': '原引擎八神排法',
        'zhishi_method': '原引擎值使步骤', 'strict_classical': '原引擎自述严格古法完成状态',
        'strict_cross_school_consensus': '原引擎是否宣称跨派一致', 'limitations': '原引擎方法限制',
        'layer_rule_basis': '宫层规则所据版本范围', 'purpose_scope': '用事与山方条件的适用范围'}, 'methodology.', kind='engine_method')
    # Assessments are separately labelled, even when reproduced by the server.
    fields(data, {"verdict": "现有引擎评估", "grade": "现有引擎评级", "pattern": "现有引擎格局候选"}, kind="model_assessment")
    if module == "date":
        # Repeated bibliographic/astronomical metadata is stored once, not thirty
        # times. This preserves space for the later dates' actual conditions.
        sample = next((d for d in data.get('all_days', []) if d.get('calendar_conditions')), {})
        calendar = sample.get('calendar_conditions') or {}
        add('methodology.calendar_conditions', '历日专条计算与来源范围',
            {k:calendar[k] for k in ('timezone','astronomy','source') if k in calendar}, 'engine_method')
        grade = sample.get('grade_conditions') or {}
        add('methodology.grade_table', '六等表计算与原刻对应范围',
            {k:grade[k] for k in ('source','calculation','scope') if k in grade}, 'engine_method')
        if data.get('all_days'):
            add('methodology.context_layers', '决策索引与展开条件的区别',
                '逐日决策索引保存每一天的等级、理由和条件名称；展开明细按同一日期补充前提，不重复索引已含字段。共同方法字段、四德来源均只存一份；展开明细缺项不等于没有本日判断。', 'engine_method')
        add("best_days", "现有引擎候选日期", [{k: day[k] for k in ("day", "date") if k in day}
            for day in data.get("best_days", []) if isinstance(day, dict)], "model_assessment")
        for day in data.get("best_days", [])[:3]:
            if isinstance(day, dict):
                # Preserve purpose-specific evidence already produced by the
                # original selector; the Agent neither recalculates nor re-ranks.
                add('best_days.' + str(day.get('date')), '引擎候选日·建除与宜忌明细',
                    {k: day[k] for k in ('date', 'ganzhi', 'officer', 'star', 'star_nature', 'day_god',
                        'day_god_type', 'yi', 'ji', 'ji_shen', 'xiong_sha', 'tiande', 'yuede',
                        'is_year_breaker', 'is_month_breaker', 'selection_decision') if k in day}, 'model_assessment')
        # The question may concern an excluded/review date. Passing only the
        # best three omits precisely the counter-evidence the Agent must use.
        # These are engine matches, not server-certified ancient quotations.
        priority_dates = {d.get('date') for d in data.get('best_days', []) if isinstance(d, dict)}
        detail_days = sorted(data.get('all_days', []), key=lambda d: (bool(selected_date and d.get('date') != selected_date), d.get('date') not in priority_dates, d.get('date','')))
        for day in detail_days:
            if not isinstance(day, dict):
                continue
            clause = day.get('shensha_purpose') or {}
            if day.get('selection_decision'):
                decision = {k: v for k, v in day['selection_decision'].items()
                            if k not in shared_date_decision and k not in ('eligibility', 'rank', 'reason')}
                if decision.get('month_break_condition'):
                    decision['month_break_condition'] = {k:v for k,v in decision['month_break_condition'].items() if k != 'source'}
                calendar = day.get('calendar_conditions') or {}
                add('day_conditions.' + str(day.get('date')), '逐日用事判断与反对条件', {
                    'date': day.get('date'), 'decision_index_path': 'day_decisions.' + str(day.get('date')),
                    'selection_decision': decision,
                    'activity_clause': {'canonical':clause.get('canonical'), 'level':clause.get('level'),
                        'support':[r['name'] for r in clause.get('support',[])],
                        'against':[{k:r[k] for k in ('name','resolved_by_grade') if k in r} for r in clause.get('against',[])],
                        'diagnostic_only':clause.get('diagnostic_only')},
                    'calendar_conditions': {k:v for k,v in calendar.items() if k not in ('source','astronomy','purpose','timezone')},
                    'grade_conditions': [{k:v for k,v in row.items() if k not in ('original','explanation','month_branch','day_branch','officer','unverified_deities')}
                        for row in (day.get('grade_conditions') or {}).get('conditions',[])],
                    'special_month_days': (day.get('grade_conditions') or {}).get('special_month_days',{}).get('conditions',[]),
                }, 'model_assessment')
    audit = data.get("consistency_audit") or {}
    for index, finding in enumerate(audit.get("findings", [])[:12]):
        if isinstance(finding, dict):
            add(f"consistency_audit.findings.{index}", "现有引擎一致性提示", finding, "model_assessment")
    if omitted:
        labels = "、".join(omitted[:12])
        message = f"本次受上下文长度限制，未传入 {len(omitted)} 项完整字段：{labels}。不得声称已经读取这些明细；需要时须缩小问题范围重新核对。"
        facts.append({"id": f"F{len(facts) + 1}", "path": "context.selection", "label": "本次上下文读取范围",
                      "value": message, "text": message, "origin": origin, "kind": "engine_method"})
    return facts


def _adapter(module, variant="standard"):
    # Lazy imports avoid a cycle with the ordinary calculation endpoints.
    if variant not in ("standard", "hour") or (variant == "hour" and module != "qimen"):
        raise ValueError("不支持的排盘方法")
    if module == "ziwei":
        from api.ziwei import ZiWeiRequest, ziwei_chart
        return ZiWeiRequest, ziwei_chart
    if module == "qimen":
        from models.qimen import QimenRequest
        from api.qimen import get_layout, get_hour_layout
        return QimenRequest, get_hour_layout if variant == "hour" else get_layout
    if module == "liuyao":
        from models.liuyao import DivinationRequest
        from api.liuyao import divine
        return DivinationRequest, divine
    if module == "date":
        from models.fengshui import DateSelectionRequest
        from api.date_selection import select_auspicious_dates
        return DateSelectionRequest, select_auspicious_dates
    if module in ("fengshui", "xuankong", "yangzhai"):
        from models.fengshui import FengShuiRequest, XuankongRequest, YangzhaiSanyaoRequest
        from api.fengshui import feng_shui_analysis, xuankong_chart, yangzhai_sanyao
        return {"fengshui": (FengShuiRequest, feng_shui_analysis), "xuankong": (XuankongRequest, xuankong_chart),
                "yangzhai": (YangzhaiSanyaoRequest, yangzhai_sanyao)}[module]
    raise ValueError("此模块不使用个人排盘")


def recompute_context(module: str, supplied: dict) -> tuple[dict, dict]:
    """Called in a worker thread. No HTTP request, random re-cast, or AI call."""
    canonical = profile(module)["id"]
    if canonical == "daily":
        return _recompute_daily(supplied)
    if canonical in ("knowledge", "yijing", "sanqing", "agent"):
        return {}, {"origin": "none", "status": "not_requested", "note": "本次讨论典籍；未把界面专题、每日选章或现代仪式当作计算事实。"}
    snapshot = supplied.get("calculation_input")
    if not isinstance(snapshot, dict) or snapshot.get("module") != canonical or snapshot.get("schema_version") != 1:
        return {}, {"origin": "client_context", "status": "unverified", "note": "所附结果缺少可复算的输入快照。本次只查典籍，不据此作个人断语；重新排盘后即可核对。"}
    try:
        model, calculate = _adapter(canonical, snapshot.get("variant", "standard"))
        values = snapshot.get("values")
        if not isinstance(values, dict): raise ValueError("invalid input")
        if canonical == "liuyao" and (values.get("method") not in ('manual', 'number', 'time') or not values.get("query_time")):
            raise ValueError("必须重放已经取得的六爻值与时刻，不能重新随机起卦")
        request = model(**values)
        result = asyncio.run(calculate(request))
        if not result.success or not isinstance(result.data, dict): raise ValueError("calculation failed")
        chart = result.data
        if canonical == "ziwei" and supplied.get("_overlay"):
            overlay = supplied["_overlay"]
            layer = overlay.get("layer")
            if layer not in ("decade", "triple"): raise ValueError("invalid layer")
            overlay_snapshot = (overlay.get(layer) or {}).get("calculation_input") or {}
            if (overlay_snapshot.get("module") != "ziwei" or overlay_snapshot.get("schema_version") != 1
                    or overlay_snapshot.get("variant") != layer):
                raise ValueError("missing overlay snapshot")
            from api.ziwei import ZiWeiOverlayRequest, decade_feihua, triple_chart
            layer_request = ZiWeiOverlayRequest(**overlay_snapshot["values"])
            # A different birth record must not be silently combined with this natal chart.
            base_values = request.model_dump(exclude={'name', 'reference_year'})
            layer_values = layer_request.model_dump(exclude={'name', 'reference_year', 'age', 'current_year', 'observation'})
            if base_values != layer_values: raise ValueError("overlay birth mismatch")
            if layer == "triple" and not layer_request.current_year: raise ValueError("missing fixed year")
            layer_result = asyncio.run((decade_feihua if layer == "decade" else triple_chart)(layer_request))
            if not layer_result.success: raise ValueError("overlay failed")
            chart["_overlay"] = {"layer": layer, layer: layer_result.data}
        before = {f["path"]: f["value"] for f in module_facts(canonical, supplied, "client") if f["kind"] == "calculation"}
        after = {f["path"]: f["value"] for f in module_facts(canonical, chart, "server") if f["kind"] == "calculation"}
        differences = sorted(key for key in before.keys() | after.keys() if before.get(key) != after.get(key))
        # Old saved Ziwei snapshots predate the explicit reference year. New
        # display-only fact families were not present to compare. Keep all old
        # placements, supplied new fields and materially corrected ages subject
        # to the original comparison; only publish the server's recomputation.
        if canonical == 'ziwei' and 'reference_year' not in values:
            differences = [k for k in differences if not (k not in before and
                           k.startswith(('year_basis.', '_overlay.selected_fortune.','_overlay.ji_layer_hosts')))]
        if not after: raise ValueError("no verified placement")
        if (chart.get("completeness") or {}).get("status") not in (None, "complete"):
            return {}, {"origin": "server_recalculation", "status": "failed", "note": "复算引擎存在缺失组件，未发布完整解读。"}
        return chart, {"origin": "server_recalculation", "status": "mismatch" if differences else "done", "differences": differences,
            "note": "前端排盘字段与本次复算不一致，请重新排盘。" if differences else "已按输入快照复算主要盘面字段。引擎评估另列，不代表古籍规则已校定或输入真实性已核实。"}
    except Exception:
        return {}, {"origin": "client_context", "status": "failed", "note": "输入快照无效或复算失败，请回到本模块重新计算。未使用前端自带断语替代事实。"}


def _recompute_daily(supplied: dict) -> tuple[dict, dict]:
    """Rebuild this page's selected day; never replace it with today's web data."""
    from datetime import date
    from core.daily_guardian import generate_daily_report
    snapshot = supplied.get("calculation_input")
    if snapshot is None:
        return {}, {"origin": "none", "status": "unverified" if supplied.get("date") else "not_requested",
            "note": "本次未附可重放的日课日期；可讨论经典，不能声称已分析当前日课。请刷新所选日期后重试。"}
    try:
        if (not isinstance(snapshot, dict) or snapshot.get("module") != "daily"
                or snapshot.get("schema_version") != 1 or snapshot.get("variant") != "local_schedule"
                or not isinstance(snapshot.get("values"), dict) or set(snapshot["values"]) != {"date"}):
            raise ValueError("invalid daily snapshot")
        selected_date = date.fromisoformat(snapshot["values"]["date"])
        chart = generate_daily_report(selected_date)
        # Include the schedule and engine tables in comparison. Narratives and
        # client-provided original quotations are ignored, not promoted to facts.
        before = {f["path"]: f["value"] for f in module_facts("daily", supplied, "client")}
        after = {f["path"]: f["value"] for f in module_facts("daily", chart, "server")}
        differences = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
        return chart, {"origin": "server_recalculation", "status": "mismatch" if differences else "done",
            "differences": differences, "note": "日课记录与本地复算不一致，请刷新该日期。" if differences else
            "已按所选公历日重放项目本地历法与读章安排。日宜日忌为引擎记录；选章是项目编排，不是个人占卜。"}
    except Exception:
        return {}, {"origin": "client_context", "status": "failed", "note": "日课日期快照无效或本地重放失败，请重新加载日课。"}

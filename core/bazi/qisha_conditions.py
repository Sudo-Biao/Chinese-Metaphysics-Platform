"""Source-specific 七杀 candidate routes, not a ten-god-presence verdict.

1926 子平真诠: complete 论用神 / 成败救应 / 偏官格. Preserve the
opposite roles of 印 in different conditional routes. No count or existing
strength score certifies 杀旺食强身健 / 太过 / 有情 here.
"""
from core.constants import CANGGAN, SHISHEN


SOURCE_IDS = ['ziping-yongshen-1926', 'ziping-chengbai-1926', 'ziping-pianguan-1926']


def analyze_qisha_conditions(chart):
    dm = chart.get('day_master')
    pillars = [chart.get(key) or {} for key in ('year_pillar', 'month_pillar', 'day_pillar', 'hour_pillar')]
    if dm not in tuple('甲乙丙丁戊己庚辛壬癸') or any(
        p.get('tiangan') not in tuple('甲乙丙丁戊己庚辛壬癸') or p.get('dizhi') not in CANGGAN for p in pillars
    ):
        return {'available': False, 'status': '缺少完整四柱，未执行条件检查'}
    exposed, hidden = set(), set()
    for index, pillar in enumerate(pillars):
        if index != 2:  # 日主不是一个外来比肩
            exposed.add(SHISHEN[(dm, pillar['tiangan'])])
        hidden.update(SHISHEN[(dm, stem)] for stem in CANGGAN[pillar['dizhi']])
    seal = {'正印', '偏印'}
    wealth = {'正财', '偏财'}
    inputs = {
        '月支主气为七杀': SHISHEN[(dm, CANGGAN[pillars[1]['dizhi']][0])] == '七杀',
        '食神透干': '食神' in exposed,
        '食神藏支': '食神' in hidden,
        '印星透干': bool(seal & exposed),
        '印星藏支': bool(seal & hidden),
        '财星透干': bool(wealth & exposed),
    }
    # These are observable configurations, NEVER successful traditional routes.
    routes = [
        {'route': '食神制杀', 'structural_candidate': '食神' in exposed | hidden,
         'requires': '杀旺、食强、身健与制伏有效须分别核定，不能以食神存在替代。',
         'constraint': '用食制而露财透印须核党杀、去食护杀；财先食后、食太重用印损过是本篇另列条件，不可一刀切。'},
        {'route': '七杀用印', 'structural_candidate': bool(seal & (exposed | hidden)),
         'requires': '另核杀印有情，或杀重身轻而用食不能当、转而就印；不能与食制并加为两个利好。',
         'constraint': '杀强食浅而印露可破食制一路。仅藏印不能改写成印已透，也不能因此保证印无作用。'},
        {'route': '财去印存食', 'structural_candidate': inputs['食神透干'] and inputs['印星透干'] and inputs['财星透干'],
         'requires': '须先证食被印制不能伏杀，再核财能去印存食及其位置轻重。',
         'constraint': '财本可党杀；只有财、印、食共存不能直接视为救应。'},
    ]
    interaction = ('食神与印星同透，须优先核去食护杀与制杀太过的相反条件。'
                   if inputs['食神透干'] and inputs['印星透干'] else
                   '有食神透干且印仅藏支，未命中露印这一结构；藏印作用仍须合参，不能直接判杀印相生成格。'
                   if inputs['食神透干'] and inputs['印星藏支'] else
                   '当前只核各星透藏；未满足某项透干结构不等于该星全无作用。')
    return {'available': True, 'method_id': 'ziping-1926-qisha-conditional-routes-v1',
            'source_chapter_ids': SOURCE_IDS.copy(), 'reader_href': '/knowledge?reviewed=ziping-pianguan-1926',
            'status': '已核结构·成败未裁决', 'observed_inputs': inputs,
            'route_checks': routes, 'interaction': interaction, 'established': False,
            'limitations': ['本项以既有月令格局候选为入口，月支主气对照不是重新认证取格。',
                            '已有旺衰分数不是原典身健、杀食轻重和有情的独立证明；位置、制化有效性和救应尚待合参。']}

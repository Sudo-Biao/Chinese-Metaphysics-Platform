"""岁运实际干支与四柱的作用记录，不从一个合冲跳到人生事件。

体系依据：《三命通会》卷二论太岁、总论岁运、十干合、支元三合、三刑。
合支齐、合化成立、现实应事三者分层；原文仍由完整卷章检索提供。
"""
from core.constants import TIANGAN_WUXING as WX, WUXING_SHENG as SHENG, WUXING_KE as KE, CANGGAN
from .analyzer import get_shishen

CLASH = dict(zip('子丑寅卯辰巳午未申酉戌亥', '午未申酉戌亥子丑寅卯辰巳'))
COMBINE = dict(zip('子丑寅卯辰巳午未申酉戌亥','丑子亥戌酉申未午巳辰卯寅'))
STEM_HE = dict(zip('甲乙丙丁戊己庚辛壬癸','己庚辛壬癸甲乙丙丁戊'))
STEM_CHONG = dict(zip('甲乙丙丁庚辛壬癸','庚辛壬癸甲乙丙丁'))
SOURCE = 'https://zh.wikisource.org/zh-hant/三命通會/卷二'


def read_transit(chart, gan, branch, layer, interactions):
    """Explain this specific pillar against the natal chart, not its stem alone.

    《子平真诠·论行运》：1926 年本卷二，影印第 43–44 页。月令、干支、
    原局并读；位置和组合可核，合化或人生事件不由合冲名称推定。
    """
    dm = chart['day_master']
    month = chart['month_pillar']['dizhi']
    head = CANGGAN[month][0]
    god = get_shishen(dm, gan)
    base = interactions['hidden_ten_gods'][0]
    wx, month_wx = WX[gan], WX[head]
    cycle = ('与月令本气同类' if wx == month_wx else '生月令本气' if SHENG[wx] == month_wx else
             '得月令本气所生' if SHENG[month_wx] == wx else '克月令本气' if KE[wx] == month_wx else '受月令本气所克')
    lead = f"{layer}{gan}{branch}：{gan}{wx}为{god}，{branch}中本气{base['stem']}为{base['ten_god']}。"
    month_text = f"{month}月本气{head}{month_wx}，{gan}{wx}{cycle}。"
    names = (('month_pillar','月支'), ('day_pillar','日支'), ('year_pillar','年支'), ('hour_pillar','时支'))
    roots = [pn+chart[pk]['dizhi'] for pk,pn in names if gan in CANGGAN[chart[pk]['dizhi']]]
    same_in_transit = gan in CANGGAN[branch]
    root_text = (f"{gan}在原局的{'、'.join(roots)}有同干根" if roots else f"原局四支未藏同一个{gan}干")
    if same_in_transit: root_text += f"，本期{branch}支也藏{gan}" if roots else f"，这一步由{branch}支带来{gan}根"
    root_text += "。"
    rows = interactions['relations']
    ordered = sorted(rows, key=lambda r: (not r['to'].startswith(('月','日')), not r['to'].startswith('月')))
    clashes = [r for r in ordered if r['type'] in ('六冲','天干冲')]
    meets = [r for r in ordered if r['type'] in ('六合','天干合')]
    whole = [r for r in rows if r['type'].endswith('支齐')]
    effects = []
    # A natal stem clash must never crowd a separate branch clash out of the
    # answer. Gather targets per kind, and distinguish pre-existing triples.
    for kind, subject in [('六冲','支'+branch),('六合','支'+branch),('天干冲','干'+gan),('天干合','干'+gan)]:
        targets = [r['to'] for r in ordered if r['type']==kind]
        if targets: effects.append(subject+'与'+'、'.join(targets)+kind)
    natal_branches = {chart[pk]['dizhi'] for pk,_ in names}
    for r in whole:
        effects.append(r['to']+('在原局已齐，本期复临其中一支' if set(r['to'])<=natal_branches else '由本期补齐三支'))
    if not effects:
        other = next((r for r in ordered if not r['type'].endswith('二支')),None)
        if other: effects.append(f"与{other['to']}见{other['type']}")
    interaction_text = '；'.join(effects) + '。' if effects else ''
    if clashes and meets:
        effect_label = '合冲并见'
        plain = '这一期同时牵动合与冲，盘中既有联系，也有变动的条件。'
    elif clashes:
        effect_label = '冲动原局'
        plain = '这一期受冲的位置是'+'、'.join(dict.fromkeys(r['to'] for r in clashes))+'。'
    elif meets or whole:
        effect_label = '原局会合' if whole else '与原局相合'
        plain = '盘中的联系表现在合会位置；这里记录组合，合化另论。'
    else:
        effect_label = '干支同参'
        plain = f"本期明处是{god}，地支{'延续同一十神' if god==base['ten_god'] else '另带'+base['ten_god']}。"
    return {'heading': effect_label, 'lead': lead, 'month': month_text, 'roots': root_text,
            'interaction': interaction_text, 'plain': plain, 'natal_roots': roots,
            'source_url': 'https://upload.wikimedia.org/wikipedia/commons/d/d5/NLC416-13jh002326-46443_淵海子平_子平真詮_第2卷.pdf#page=43',
            'reason': lead + month_text + root_text + interaction_text + plain}


def analyze_transit_relations(chart, gan, branch, label):
    rows, warnings, favorable, tags = [], [], [], []
    natal = [(pn,chart[pk]) for pk,pn in [('year_pillar','年支'),('month_pillar','月支'),
                                       ('day_pillar','日支'),('hour_pillar','时支')]]
    def add(kind, target, text, category='structure'):
        row = {'type':kind, 'from':label+gan+branch, 'to':target, 'text':text,
               'effect_established':None, 'category':category}
        rows.append(row)
        (favorable if category == 'support' else warnings).append(text)
        tags.append(kind+'（'+target+'）')
    for name,p in natal:
        ng,nb = p['tiangan'],p['dizhi']
        target = name+nb
        if CLASH.get(branch)==nb:
            add('六冲',target,f'{label}支{branch}冲{name}{nb}；冲的方向已核，须看旺衰、会合及制化')
        if COMBINE.get(branch)==nb:
            add('六合',target,f'{label}支{branch}与{name}{nb}六合；是否化、绊或解冲另核','support')
        if STEM_HE.get(gan)==ng:
            add('天干合',name.replace('支','干')+ng,f'{label}{gan}合{name.replace("支","干")}{ng}；合的对象与位置保留，不径断合化','support')
        if STEM_CHONG.get(gan)==ng:
            add('天干冲',name.replace('支','干')+ng,f'{label}{gan}冲{name.replace("支","干")}{ng}；须核本命根气及制化')
        if gan==ng and branch==nb:
            add('伏吟',target,f'{label}与{name.replace("支","柱")}{ng}{nb}干支相同；不是仅地支相同')
        if STEM_CHONG.get(gan)==ng and CLASH.get(branch)==nb:
            add('反吟',target,f'{label}{gan}{branch}与{name.replace("支","柱")}{ng}{nb}干支双冲')
        if branch==nb and branch in '辰午酉亥':
            add('自刑',target,f'{label}支{branch}与{name}{nb}相见；记录本法自刑结构，不推定损伤事件')
        if {branch,nb}=={'子','卯'}:
            add('子卯刑',target,f'{label}支{branch}与{name}{nb}构成子卯刑关系')
    branches = {p['dizhi'] for _,p in natal}
    for sequence, kind in [('申子辰','三合水'),('亥卯未','三合木'),('寅午戌','三合火'),('巳酉丑','三合金'),
                           ('寅卯辰','三会木'),('巳午未','三会火'),('申酉戌','三会金'),('亥子丑','三会水'),
                           ('寅巳申','寅巳申刑'),('丑戌未','丑戌未刑')]:
        group = set(sequence)
        if branch not in group:
            continue
        observed = group & (branches | {branch})
        if observed == group:
            add(kind+'支齐',''.join(sequence),f'{label}支与本命具{sequence}全组；支齐不等于合化或刑伤应事成立')
        elif len(observed)==2:
            add(kind+'二支',''.join(z for z in sequence if z in observed),
                f'{label}支与本命仅见{"".join(z for z in sequence if z in observed)}两支；缺{"".join(z for z in sequence if z not in observed)}，不标完整三支组')
    wx, dmwx = WX[gan], WX[chart['day_master']]
    relation = '比和' if wx==dmwx else '生身' if SHENG.get(wx)==dmwx else '克身' if KE.get(wx)==dmwx else '泄身' if SHENG.get(dmwx)==wx else '日主克运干'
    hidden = [{'stem':s, 'ten_god':get_shishen(chart['day_master'],s)} for s in CANGGAN.get(branch,[])]
    return {'relations':rows, 'warnings':list(dict.fromkeys(warnings)), 'auspicious':list(dict.fromkeys(favorable)),
            'tags':list(dict.fromkeys(tags)), 'stem_relation':relation, 'hidden_ten_gods':hidden,
            'clash_day_zhi':CLASH.get(branch)==chart['day_pillar']['dizhi'],
            'is_benming_chong':CLASH.get(branch)==chart['day_pillar']['dizhi'],
            'is_benming_year':branch==chart['year_pillar']['dizhi'],
            'source_url':SOURCE, 'scope':'岁运结构作用方向，非事件吉凶判决'}

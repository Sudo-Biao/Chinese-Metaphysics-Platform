"""卷十六等表的月令/建除格点，按1741武英殿本第7册PDF67—68逐格对读。

只实现表中十一列及其连续条文，不将六等误作星数评分。
遇德适用名单按各条取舍，月厌子午须天赦，不能借普通月德解。
"""
from functools import lru_cache
from hashlib import sha256
from knowledge.corpus.import_books import reading_projection
from .calendar_conditions import VOLUME, TEXT_SHA
from .four_de import calculate_four_de
from .pardon_wish import calculate_pardon_wish, source_context as pardon_source

MONTHS = '寅卯辰巳午未申酉戌亥子丑'
BRANCHES = '子丑寅卯辰巳午未申酉戌亥'
OFFICERS = '建除满平定执破危成收开闭'
LABELS = ('上','上次','中','中次','下','下下')
FOUR = ('天德','月德','天德合','月德合')
SOURCE = {'work':'钦定协纪辨方书','chapter':'卷十·宜忌等第表及各条按语',
    'source_id':'xieji-wuyingdian-1741-book7','file_key':'book-7','pdf_pages':[67,68],
    'sha256':'6c5f975f26bbf2d0a48567db2f74881dae935b2e651e72373c298ed67080c4a1',
    'scan_href':'/api/v1/knowledge/corpus/scans/xieji-wuyingdian-1741-book7/files/book-7#page=67',
    'scope':'十一列表格目视对读；相邻电子原文保留版本，不宣称全书校勘'}
# 每行按节气月支，不按公历/农历月号。等级只指本列，不是整日等级。
GRADES = {
    '平日': {'亥':0,'巳':1,'申':2,**dict.fromkeys('寅卯午酉',3),**dict.fromkeys('辰戌丑未子',4)},
    '收日': {**dict.fromkeys('寅申',0),**dict.fromkeys('巳亥辰未',2),**dict.fromkeys('子午酉丑戌',3),'卯':4},
    '闭日': {**dict.fromkeys('子午卯酉辰戌丑未',3),**dict.fromkeys('寅申巳亥',4)},
    '劫煞': {**dict.fromkeys('寅申',0),**dict.fromkeys('辰戌丑未',1),**dict.fromkeys('巳亥',2),**dict.fromkeys('子午卯酉',3)},
    '灾煞': {**dict.fromkeys('寅申巳亥',1),**dict.fromkeys('辰戌丑未',2),**dict.fromkeys('子午',4),**dict.fromkeys('卯酉',5)},
    '月煞': {**dict.fromkeys('卯酉',1),**dict.fromkeys('子午',3),**dict.fromkeys('寅申巳亥辰戌丑未',4)},
    '月刑': {'巳':1,**dict.fromkeys('寅辰酉亥丑戌',3),**dict.fromkeys('子卯未申午',4)},
    '月害': {**dict.fromkeys('卯酉丑未巳亥申',2),**dict.fromkeys('子午辰戌寅',3)},
    '月厌': {**dict.fromkeys('寅申丑未',2),**dict.fromkeys('辰戌巳亥',3),**dict.fromkeys('子午',4),**dict.fromkeys('卯酉',5)},
    '大时': {**dict.fromkeys('寅申巳亥辰戌',0),**dict.fromkeys('丑未',2),**dict.fromkeys('子午酉',3),'卯':4},
    '天吏': {**dict.fromkeys('寅申巳亥',2),**dict.fromkeys('辰戌丑未卯午酉',3),'子':4},
}
# 表含平收闭三建除列及劫灾月煞刑害厌大时天吏八列，共十一列。
XING = dict(zip(BRANCHES,'卯戌巳子辰申午丑寅酉未亥'))
HAI = dict(zip(BRANCHES,'未午巳辰卯寅丑子亥戌酉申'))
YAN = dict(zip(MONTHS,'戌酉申未午巳辰卯寅丑子亥'))
ALIASES = {'刼煞':'劫煞','月虚':'月煞','天火':'灾煞','地火':'月厌','致死':'天吏','大败':'大时','咸池':'大时'}


@lru_cache(maxsize=1)
def source_sections():
    from knowledge.corpus.public_seed import source_bytes
    raw = source_bytes(VOLUME, TEXT_SHA)
    if sha256(raw).hexdigest() != TEXT_SHA:
        raise ValueError('协纪卷十版本变化，不使用旧等第绑定')
    text,_ = reading_projection(raw.decode('utf-8'))
    def section(start,end):
        a = text.rfind('\n'+start)
        b = text.find('\n'+end,a+1)
        if a < 0 or b < a: raise ValueError('协纪等第篇界缺失')
        return text[a+1:b]
    markers = [('平日','收日'),('收日','滿日'),('閉日','刼煞'),('刼煞','災煞'),
               ('災煞','月煞'),('月煞','月刑'),('月刑','月害'),('月害','月厭'),
               ('月厭','厭對'),('大時','遊禍'),('天吏','死氣')]
    originals = {}
    for name,(begin,end) in zip(GRADES,markers):
        originals[name] = section(begin,end)
    return {'source':SOURCE,'originals':originals,
        'policy':'建破及专忌另论；多项同临从相应条文核对，不加总成一个吉凶分。'}


def _active(month,day_branch):
    offset = (BRANCHES.index(day_branch)-BRANCHES.index(month))%12
    officer = OFFICERS[offset]
    meng,ji = month in '寅申巳亥',month in '辰戌丑未'
    pairs = {'平日':officer=='平','收日':officer=='收','闭日':officer=='闭',
        '劫煞':offset==(9 if meng else 1 if ji else 5),
        '灾煞':offset==(10 if meng else 2 if ji else 6),
        '月煞':offset==(11 if meng else 3 if ji else 7),
        '月刑':day_branch==XING[month],'月害':day_branch==HAI[month],
        '月厌':day_branch==YAN[month],'大时':offset==(1 if meng else 5 if ji else 9),
        '天吏':offset==(7 if meng else 11 if ji else 3)}
    return officer,[name for name,matched in pairs.items() if matched]


def _allowed_de(name,month):
    # “从某条论”继承该条的救应范围，而不是默认全部德赦愿都有效。
    delegates = {
        '平日': '月刑' if month in '寅巳子' else '月煞' if month in '辰戌丑未' else None,
        '收日': '劫煞' if month in '寅申巳亥' else '月刑' if month in '卯丑戌' else None,
        '闭日': '月煞' if month in '寅申巳亥' else None,
        '月害': '月煞' if month in '子午' else '劫煞' if month in '巳亥' else '月刑' if month == '寅' else '平日' if month == '申' else None,
        '大时': '月刑' if month == '卯' else None,
        '天吏': '平日' if month in '午卯酉' else '月刑' if month == '子' else None,
    }
    if delegates.get(name): return _allowed_de(delegates[name],month)
    if (name == '月厌' and month in '子午') or (name == '月刑' and month == '午'): return ('天赦',)
    if name == '平日' and month == '申': return ('天德','月德合')
    if name == '平日' and month in '卯酉': return ('月德',)
    if name == '平日' and month == '午': return ('月德合',)
    if name == '劫煞' and month in '巳亥': return ('月德','天德合')
    if name == '劫煞' and month in '子午卯酉': return ('月德','月德合')
    if name == '大时' and month in '丑未': return ('天德','月德')
    if name == '月害' and month in '卯酉丑未': return ('天德','月德')
    if name == '月害' and month in '辰戌': return ('天德合','月德合')
    if name == '月煞' and month in '卯酉': return ('月德','天愿')
    if name in ('月煞','大时','收日') and month in '子午': return ('月德合',)
    if name in ('大时','收日') and month == '酉': return ('月德',)
    if name == '月刑' and month == '巳': return ('月德','天德合','天愿')
    if name == '月厌' and month in '寅申丑未': return ('月德','天德合','月德合')
    if name == '月厌' and month in '辰戌巳亥': return ('天德','月德','月德合')
    if name == '闭日' or (name == '天吏' and month in '辰戌丑未'): return FOUR + ('天赦','天愿')
    return FOUR


def evaluate_grade_conditions(day,purpose):
    from .selector import PURPOSE_ALIASES
    from .month_aversion_dates import special_month_days
    month,gz = day['month_zhi'],day['ganzhi']
    if month not in MONTHS or len(month)!=1: raise ValueError('等第须实际月建')
    de = calculate_four_de(month,gz)
    pardon = calculate_pardon_wish(month,gz,day.get('ji_shen',[]))
    officer,names = _active(month,gz[1])
    canonical = PURPOSE_ALIASES.get(purpose,purpose)
    originals = source_sections()['originals']
    rows = []
    for name in names:
        grade = GRADES[name][month]
        allowed = _allowed_de(name,month)
        found = [n for n in de['day_matches'] + pardon['day_matches'] if n in allowed]
        has_de = bool(found)
        mode = ('follow_yi' if grade==0 or (grade in (1,2) and has_de) else
                'balance' if (grade==1 and not has_de) or (grade==3 and has_de) else
                'all_avoid' if grade==5 or (grade==4 and not has_de) else 'follow_ji')
        # “遇德犹忌”须先于表中从宜。这里仅列当前产品用途涉及的各条明确例外。
        exceptions = {'求医'} if name != '大时' else set()
        if name == '月厌': exceptions |= {'出行','上任','婚嫁','订婚','搬家','入宅'}
        # 六等是通则，不能把未禁祭祀等事项据一个列的 all_avoid 判断为现实禁令。
        exception = canonical in exceptions
        label = {'follow_yi':'从宜不从忌','balance':'宜忌相抵·不注宜亦不注忌',
                 'follow_ji':'从忌不从宜','all_avoid':'原条诸事皆忌','pending':'德赦愿条件待复算'}[mode]
        rows.append({'name':name,'grade':grade,'grade_label':LABELS[grade],
            'month_branch':month,'day_branch':gz[1],'officer':officer,
            'allowed_deities':list(allowed),'matched_deities':found,'unverified_deities':[],
            'mode':mode,'mode_label':label,'exception_for_purpose':exception,
            'requires_de_to_follow_yi': grade != 0,
            'original':originals[name],
            'explanation':f'{month}月{gz}日，本列为{LABELS[grade]}；'+
                ('原条此月分支不以先遇德神为前提' if grade == 0 else
                 '独立复算遇'+ '、'.join(found) if found else '未命中本条已复算的德日')+'，'+label+'。'+
                ('本事仍属本条例外，不从通则解除。' if exception else '仍与本事专条及其他同临逐项合参。')})
    return {'available':True,'conditions':rows,'source':SOURCE,'purpose':canonical,'pardon_wish':pardon,
        'special_month_days':special_month_days(month,gz),
        'calculation':'按实际节气月建与日支重算十一列表位；四德、天赦和校正本天愿独立复算，按本条与从重条分别取用',
        'scope':'表位与明确条件已实现；非全书用事、山方、朔气或所有神煞制化完成。'}


def reconcile_grade_conditions(result):
    """先应用逐列条件，再检查其他专忌；保留原决策用于复核，不覆盖未知制化。"""
    for day in result.get('all_days',[]):
        grade = evaluate_grade_conditions(day,result['purpose'])
        day['grade_conditions'] = grade
        rows = grade['conditions']
        special = grade['special_month_days']['conditions']
        resolved = {row['name'] for row in rows if row['mode']=='follow_yi' and not row['exception_for_purpose']}
        if any(r['disallows_de_rescue'] for r in special):
            resolved.discard('月厌')
            resolved.discard('月建')
        # 将已逐条处理的同名忌项从“未核”清单移出；原文及原判断不删除。
        clause = day.get('shensha_purpose') or {}
        for item in clause.get('against',[]):
            canonical = ALIASES.get(item['name'],item['name'])
            if canonical in resolved:
                item['resolved_by_grade'] = True
            applied = next((r for r in rows if r['name'] == canonical), None)
            if applied:
                item['grade_adjudication'] = {
                    'mode': applied['mode'], 'mode_label': applied['mode_label'],
                    'exception_for_purpose': applied['exception_for_purpose'],
                    'explanation': applied['explanation'],
                }
        decision = day.get('selection_decision') or {}
        if decision.get('eligibility')=='reject': continue
        forbid = [r for r in rows + special if r['mode']=='all_avoid' and grade['purpose'] != '求医']
        if forbid:
            decision.setdefault('pre_grade_eligibility',decision.get('eligibility'))
            from .reading import distinct_explanations
            decision.update(eligibility='avoid',rank=0,reason=distinct_explanations(r['explanation'] for r in forbid))
        elif (special or any((r.get('grade_adjudication') or {}).get('mode') in ('balance','follow_ji')
                             for r in clause.get('against', []))) and decision.get('eligibility') in ('candidate','preferred'):
            decision.setdefault('pre_grade_eligibility',decision.get('eligibility'))
            decision.update(eligibility='review',rank=1,reason='本事专忌命中同临等第或特定月日，须按对应条文取舍；不由其他用事的忌项推成全日禁忌。')
    result.setdefault('methodology',{})['grade_table'] = source_sections()
    result['methodology']['pardon_wish'] = pardon_source()


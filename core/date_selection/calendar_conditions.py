"""卷十历日专条：实际朔弦望/晦日、四离四绝、二分二至，不猜固定农历日期。"""
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from importlib.metadata import version

from knowledge.corpus.import_books import reading_projection

TEXT_SHA = '48327766b9f9b1acaaac986e7f86a653d06a15e532d835dce9316ef40d8acdd5'
VOLUME = Path(__file__).resolve().parents[2] / 'knowledge/corpus/data/books/KR3g0051/KR3g0051_010.txt'
CST = timezone(timedelta(hours=8))


@lru_cache(maxsize=1)
def source_context():
    from knowledge.corpus.public_seed import source_bytes
    raw = source_bytes(VOLUME, TEXT_SHA)
    if sha256(raw).hexdigest() != TEXT_SHA:
        raise ValueError('协纪卷十摘要不符，不继续用专条裁决')
    text, metadata = reading_projection(raw.decode('utf-8'))
    start = text.rfind('上朔　四離　四絶　晦日')
    end = text.rfind('欽定協紀辨方書卷十')
    if start < 0 or end <= start:
        raise ValueError('卷十历日与铺注篇界不符')
    return {'work':'钦定协纪辨方书','chapter':'卷十·历日专忌及铺注条例',
        'original':text[start:end], 'sha256':TEXT_SHA,'source_unit':'KR3g0051_010',
        'start_offset':start,'end_offset':end,
        'url':'https://zh.wikisource.org/zh-hant/欽定協紀辨方書_(四庫全書本)/卷10',
        'status':'完整相邻条文电子本对读；影印表格另核，未宣称全卷校勘'}


@lru_cache(maxsize=256)
def month_phases(year, month):
    import ephem
    begin = datetime(year,month,1,tzinfo=CST)
    end = datetime(year+1,1,1,tzinfo=CST) if month == 12 else datetime(year,month+1,1,tzinfo=CST)
    rows = []
    for label, function in (('朔',ephem.next_new_moon),('上弦',ephem.next_first_quarter_moon),
                            ('望',ephem.next_full_moon),('下弦',ephem.next_last_quarter_moon)):
        cursor = ephem.Date(begin.astimezone(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1))
        for _ in range(3):
            event = function(cursor)
            instant = event.datetime().replace(tzinfo=timezone.utc).astimezone(CST)
            if instant >= end:
                break
            if instant >= begin:
                rows.append({'phase':label,'date':instant.date().isoformat(),
                    'instant':instant.isoformat(timespec='seconds')})
            cursor = ephem.Date(float(event) + 1 / 86400)
    return tuple(sorted(rows,key=lambda row:row['instant']))


@lru_cache(maxsize=128)
def term_days(year):
    from core.calendar.solar_terms import SOLAR_TERM_NAMES, _get_solarterm_dt
    result = {}
    for y in (year,year+1):
        for name in SOLAR_TERM_NAMES:
            instant = _get_solarterm_dt(y,name)
            if instant is None:
                raise ValueError('节气时刻缺失，不补造四离四绝日期')
            result[instant.date()] = (name, instant.isoformat(timespec='seconds') + '+08:00')
    return result


def day_conditions(day, purpose):
    from lunar_python import Solar
    from .selector import PURPOSE_ALIASES
    canonical = PURPOSE_ALIASES.get(purpose,purpose)
    d = date.fromisoformat(day['date'])
    solar = Solar.fromYmd(d.year,d.month,d.day)
    lunar_day = solar.getLunar().getDay()
    tomorrow = d + timedelta(days=1)
    last_day = Solar.fromYmd(tomorrow.year,tomorrow.month,tomorrow.day).getLunar().getDay() == 1
    phases = [dict(r) for r in month_phases(d.year,d.month) if r['date'] == d.isoformat()]
    terms = term_days(d.year)
    term = terms.get(d)
    next_term = terms.get(tomorrow)
    separation = next_term is not None and next_term[0] in ('春分','夏至','秋分','冬至')
    ending = next_term is not None and next_term[0] in ('立春','立夏','立秋','立冬')
    rules = []
    def add(name, effect, original, explanation):
        if original not in ''.join(source_context()['original'].split()):
            raise ValueError('历日条文与固定正文不符：' + name)
        rules.append({'name':name,'effect':effect,'original':original,'explanation':explanation})
    for label,matched in (('四离',separation),('四绝',ending),('晦日',last_day)):
        if not matched:
            continue
        exempt = canonical in ('祭祀','剃胎发')
        effect = ('no_override' if exempt else 'historical_only' if canonical == '求医'
                  else 'do_not_promote' if label == '晦日' else 'avoid')
        add(label, effect, '餘事雖不忌亦不註宜也' if label == '晦日' else '餘事皆忌',
            f'本日按UTC+8历日核为{label}。' +
            ('本事属于条中例外，仍保留其他宜忌条件，不由本条直接升级推荐。' if exempt else
             '晦日按语区分于四离四绝：其他用事不注宜，不改写为全都禁止。' if label == '晦日' else
             '卷十专条须单列，不由四德或宜项数量冲销。'))
    if term and term[0] in ('春分','夏至','秋分','冬至') and canonical in ('婚嫁','订婚','开业','签约','交易','搬家','入宅','出行','上任'):
        add('二分二至不注宜','do_not_promote','雖吉日亦不註此數事',
            f'本日{term[0]}在{term[1]}交节，本事属于此条所列范围；不注宜与禁行不是一回事。')
    if canonical == '求医' and (phases or lunar_day == 15):
        add('朔弦望及十五日历史条目','historical_only','忌求醫療病',
            '本日' + ('、'.join(r['phase'] for r in phases) if phases else '农历十五') +
            '；朔弦望由天文时刻求出，十五日另列。这里只呈现古书记载，不能延误就医、手术、用药或急救。')
    ganzhi = day.get('ganzhi','')
    special = {'祭祀':('寅','寅日忌祭祀'),'婚嫁':('亥','亥日忌嫁娶'),
               '出行':('巳','巳日忌出行'),'安床':('申','申日忌安牀'),
               '剃胎发':('丁','丁日忌剃頭'),'求医':('未','未日忌求醫療病')}
    target = special.get(canonical)
    if target and target[0] in ganzhi:
        add('本事日干支专条','historical_only' if canonical == '求医' else 'avoid',target[1],
            f'本日{ganzhi}命中本事百忌/铺注条目；不借通用黄道或总分抵消。')
    if day.get('officer') == '开' and canonical in ('破土','安葬'):
        add('开日造葬铺注','do_not_promote','凡開日不註宜破土安葬啟攢亦不註忌遇忌則註',
            '开日本身不注此事宜，也不单凭开日注忌；别项遇忌仍须保留。')
    return {'available':True,'lunar_day':lunar_day,'is_lunar_month_end':last_day,
        'moon_phases':phases,'four_separation':separation,'four_endings':ending,'solar_term':term,
        'rules':rules,'purpose':canonical,'timezone':'UTC+08:00',
        'astronomy':{'library':'ephem','version':version('ephem'),
            'documentation':'https://rhodesmill.org/pyephem/quick.html#phases-of-the-moon',
            'scope':'现代天文月相定时，秒显示不是精度保证；不是古代平朔法复原'},
        'source':{k:v for k,v in source_context().items() if k != 'original'}}


def apply_calendar_conditions(day, purpose):
    result = day_conditions(day,purpose)
    day['calendar_conditions'] = result
    decision = day.setdefault('selection_decision',{})
    blockers = [r for r in result['rules'] if r['effect'] == 'avoid']
    unpromoted = [r for r in result['rules'] if r['effect'] == 'do_not_promote']
    if blockers and decision.get('eligibility') != 'reject':
        decision.update(eligibility='avoid',rank=0,calendar_conditions=[r['name'] for r in blockers],
                        reason='；'.join(r['explanation'] for r in blockers))
    elif unpromoted and decision.get('eligibility') in ('preferred','candidate'):
        decision.update(eligibility='review',rank=1,calendar_conditions=[r['name'] for r in unpromoted],
                        reason='；'.join(r['explanation'] for r in unpromoted))
    return result

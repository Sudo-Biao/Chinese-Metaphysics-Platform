"""Edition-bound propositions for close reading, not a bank of canned answers.

Only the source supplies quotable bytes. Labels, speaker/role and use limits
are editorial navigation. Never search raw OCR or substitute another edition.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Witness:
    module: str
    work: str
    unit: str
    edition: str = ''       # empty: hash-pinned, visually checked scan transcription
    chapter: str = ''       # electronic witness: explicit chapter, or whole short unit


@dataclass(frozen=True)
class Reading:
    source: Witness
    label: str
    voice: str
    first: str
    last: str
    gloss: str
    limit: str


WANLI = Witness('bazi', 'sanming-tonghui', 'sanming-renyuan-wanli')
SIKU = Witness('bazi','sanming-tonghui','KR3g0042_002.txt','sanming-tonghui-kanripo-kr3g0042','論人元司事')
HOUSE = Witness('fengshui', 'bazhai-mingjing', 'bazhai-ming-shan-dialogue')
STARS = Witness('fengshui', 'bazhai-mingjing', 'bazhai-four-star-headwords')
BRANCH = Witness('liuyao', 'bushi-zhengzong', 'bushi-shishen-refutation-1889')
QIMEN = Witness('qimen', 'xieji-bianfang', 'xieji-qimen-commentary-1741')
YARD = Witness('yangzhai', 'yangzhai-sanyao', 'yangzhai-layer-scope')
ZHOU = Witness('yijing', 'zhouyi', 'KR1a0001_065.txt', 'zhouyi-kanripo-kr1a0001')
CLEAR = Witness('sanqing', 'qingjing-jing', 'KR5c0001_000.txt', 'qingjing-jing-kanripo-kr5c0001')
PALACE = Witness('ziwei', 'ziwei-quanshu', 'juan-2.txt', 'ziwei-quanshu-wikisource-three-juan-20261117', '四子女')
MONTH_BREAK = Witness('date','xingli-kaoyuan','KR3g0050_004.txt','xingli-kaoyuan-kanripo-kr3g0050')
YEAR_STAR = Witness('xuankong','xingli-kaoyuan','KR3g0050_002.txt','xingli-kaoyuan-kanripo-kr3g0050','三元年九星')

READINGS = {
    'month-table': Reading(WANLI, '月内分日的算法', '本篇首表，以首行作证', '如正月建寅', '甲木二十日',
        '篇首先逐月分列，一月之内也有不同的用事时段。因此月份一样，并不等于在这张表上取同一项。',
        '要套到某人，另核交节时刻、月支和所用表。此处没有个人升迁、财富等结论。'),
    'month-other-table': Reading(WANLI, '同篇另列的玉井表', '本篇引玉井另表', '再考玉井', '十二丑 小寒 大寒 己十八日 癸七日 辛五日',
        '这是另列的一表，未月一行写的是己十八日、乙五日、丁七日；不能把乙、甲互换，或把两表拼成一表。',
        '照原表并列，不替原书补天数或认定表项的排列就是交节后的先后。'),
    'month-dissent': Reading(WANLI, '固定日数是否为共识', '篇内所引醉醒子的异议', '醉醒子曰', '又豈可以三五七日爲限哉',
        '醉醒子承认月内主气有初、中、末的深浅；他质疑的是用固定几天截断这种变化。篇中列有分日表，不表示各家一致。',
        '不能把质疑写成赞成定日，也不能反过来说他否认有深浅。'),
    'house-priority': Reading(HOUSE, '修造先从命还是从山', '卷下第一问与师答', '或人問曰', '則當從命爲吉。',
        '有人问修造是否舍人的命卦而只从坐山。答者以宅可改、命不可改为由，在这个取舍上主张先从命。',
        '这是书中对取舍次序的回答，不是要求每户改变朝向。'),
    'house-fixed': Reading(HOUSE, '屋基不能改变坐向时怎么办', '卷下追问与师举例', '又問屋基難更山向', '自不安牀亦可。',
        '追问已经假定屋基不能改。答者以艮山坤向、东命宅主为例，转而谈怎样安排居住：举了住左厢傍厅小屋、或把厅留作客座而自己不在那里安床等办法。',
        '地点和宅主是原例的条件，不是对所有老屋的施工指令。'),
    'body-old': Reading(BRANCH, '世身替世的旧说', '作者引述的旧说，不是作者结论', '其註云持世之辰', '身爻凶則言凶。',
        '旧注主张世爻逢空破刑冲时察身爻代世。这里是在引述争论对象。', '必须连读作者随后的反驳。'),
    'body-rebuttal': Reading(BRANCH, '作者是否主张以身爻代世', '作者对旧注的反驳', '今人宗之大誤于事。', '諸謬甚矣。',
        '作者反对以上述世身替代世爻；占自己时仍以世为我，再看生克、空破和动静。', '本段批评世身替世，不等于连另一篇的月卦身也一起否定。'),
    'body-month': Reading(Witness('liuyao','bushi-zhengzong','bushi-yueguashen-1889'), '月卦身在另一篇的用法', '卷一起法与主事之说',
        '陰世則從五月起', '其事難成矣。', '卷一另列月卦身的起法，并称卦身为所占事之主。', '这是月卦身，不是卷三所驳的世身替世。'),
    'qimen-near-before': Reading(QIMEN, '符首节前近、节后远', '编者按语中的定气比较', '如前之符首在節前七日', '前近後遠則當仍用超神',
        '在按语的定气例中，前一个符首在节前七日，后一个在节后八日，前近后远，仍用超神。', '只解此例，区别平气口径；不能当成已经为某一日期定局。'),
    'qimen-near-after': Reading(QIMEN, '符首节前远、节后近', '同一按语紧接的相反条件', '若前之符首在節前八日', '前遠後近則當置閏可也',
        '同段把距离对调：节前八日、节后七日，前远后近，按语说可置闰。', '不能把前一例的超神移到此例。'),
    'yard-count': Reading(YARD, '按宅院的重数辨静、动、变宅', '原书分别立例', '一院爲靜宅。', '變宅至十層而止。',
        '书中先举一院为静宅，二至五院列为动宅，再讲六至十层的变宅。这里要先辨宅院结构。', '传统院层与现代住宅的楼层数不能直接等同。'),
    'way-vessel': Reading(ZHOU, '道与器是怎样的区分', '系辞上传的对举及下文', '是故形而上者謂之道，', '舉而錯之天下之民謂之事業。',
        '这段先把形而上与形而下对举为道与器，接着讲变化、推行。说的是道理与成形事物的区分，不是在给器物排高低。', '这是传文，不是某卦的卦辞或个人占断。'),
    'clear-mind': Reading(CLEAR, '心被欲念牵扰时怎样读遣欲澄心', '经文的前因与次第', '夫人神好清而心擾之', '心而神自清',
        '经文先说心受欲望牵引，再说遣欲使心静，澄心使神清。它谈的是静心的工夫。', '此段没有许诺点香后的效果，也没有规定电子礼敬次数。'),
    'palace-empty': Reading(PALACE, '子女宫本宫无星时看哪里', '卷二子女专章的条件分支', '如本宫无星曜专看对宫', '星宿主有几子。',
        '此篇的条件是子女宫本宫无星曜，原文在这个条件下转看对宫。', '这是该篇的传统取象。无星曜不等于仅无主星；不能把对宫星写成本宫实坐，也不是对现实生育的判断。'),
    'palace-no-major': Reading(PALACE, '只说没有主星，是否就是原文的无星曜', '同一原句的适用边界', '如本宫无星曜专看对宫', '星宿主有几子。',
        '只知道没有主星，还不能把这一宫视作该句的「本宫无星曜」。若仍列有辅星，便不能说本宫一星皆无；先分清本宫实列的星和对宫的星。',
        '此句没有另立「凡无主星即无星曜」一条。这里只核对子女专章的措辞，不代其他流派下定义。'),
    'calendar-month-break': Reading(MONTH_BREAK, '月破这个日名怎样来', '卷四月破条的定义', '月破者月建所衝之日也', '與歳破義同',
        '这一条用日支和月建相冲来定义月破。它解释的是日名从何而来。', '这条定义不是逐项宜忌，不能拿它代替具体用事及同临条件。'),
    'calendar-year-star': Reading(YEAR_STAR, '流年星入中之后怎样排', '三元年九星条的排布说明', '以其年所直星入中宫順行九宫', '九紫居巽也餘倣此',
        '先把当年轮值的星放入中宫，再顺行九宫；文中用一个甲子年举例，不是每年都把一白放在中宫。',
        '这是历法的年星层，不是住宅的山盘、向盘或宅断。'),
}
for key, name, line, gloss in (
    ('life','生气','生氣貪狼木','生气对应贪狼，表题列木。'), ('doctor','天医','天醫巨門土','天医对应巨门，表题列土。'),
    ('years','延年','延年武曲金','延年对应武曲，表题列金。'), ('rest','伏位','伏位輔弼無專主','伏位这一项印作辅弼无专主，没有像前三项那样在该题中列一种五行。')):
    READINGS['star-'+key] = Reading(STARS, name+'对应哪个星名', '卷上四吉星方的大字表项', line, line, gloss,
        '只证明本表的对应，不据星名推出某户的方位、疗效、财运或应期。')

# Locate the exact row instead of citing a different month's example. The
# numerical method remains in core.bazi.seasonal; do not make another engine.
MONTH_ROWS = (
    '如正月建寅寅中有艮土用事五日丙火長生五日甲木二十日','二月建卯卯中有甲木用事七日乙木二十三日',
    '三月建辰辰中有乙木用事七日壬水墓庫五日戊土一十八日','四月建巳巳中有戊土七日庚金長生五日丙火一十八日',
    '五月建午午中丙火用事七日丁火二十三日','六月建未未中有丁火用事七日甲木墓庫五日己土一十八日',
    '七月建申申中有坤土用事五日壬水長生五日庚金二十日','八月建酉酉中有庚金用事七日辛金二十三日',
    '九月建戌戌中有辛金用事七日丙火墓庫五日戊土一十八日','十月建亥亥中有戊土五日甲木長生五日壬水用事二十日',
    '十一月建子子中有壬水用事七日癸水二十三日','十二月建丑丑中有癸水用事七日庚金墓庫五日己土一十八日')
BRANCHES = '寅卯辰巳午未申酉戌亥子丑'
JIE = '立春 惊蛰 清明 立夏 芒种 小暑 立秋 白露 寒露 立冬 大雪 小寒'.split()
for branch,line in zip(BRANCHES, MONTH_ROWS, strict=True):
    READINGS['month-'+branch] = Reading(WANLI, branch+'月首表分日', '篇首该月本条', line, line,
        '此处应取首表的'+branch+'月这一行，依原列先后看节后的日数，不拿邻月或玉井另表替换。',
        '本条仅供月内分段，不单独据此推断整盘。')
READINGS['month-full-table'] = Reading(WANLI,'首表十二个月的全列','本篇首表全部十二行，不含后列玉井表',
    MONTH_ROWS[0],MONTH_ROWS[-1],'首表从寅月到丑月逐月列出，并非每月同一套天数；月内各项及天数已按原次序另排列示。',
    '艮土、坤土仍用原名，不换作某一天干；这不是全书唯一的分日说。')

# Keep the actual typesetting and the two different graphs. These are two
# independently located readings, not a search/replace "fix" to either work.
for b, electronic in (
    ('未','六月建未未中有丁火用事七日甲木墓庫五日巳\n土一十八日'),
    ('丑','十二月建丑丑中有癸\n\n水用事七日庚金墓庫五日巳土一十八日')):
    print_row = MONTH_ROWS[BRANCHES.index(b)]
    READINGS['glyph-wanli-'+b] = Reading(WANLI,b+'月末项：明万历刻本字形','对照底本的明刻本首表本行',
        print_row,print_row,'影印核录的明万历本在'+b+'月首表末项作「己土一十八日」。项目在具名首表换算中采用这一见证。',
        '这是此刻本本行的读法，不据此回改另一传本。')
    READINGS['glyph-siku-'+b] = Reading(SIKU,b+'月末项：四库电子录文字形','四库系电子转录的同章本行',
        electronic,electronic,'本平台固定的四库电子录文在'+b+'月这一行存作「巳土一十八日」。此处照录，不与「己」通换。',
        '这里只能证明这份电子录文怎样写；未经四库底本原页核对，不能断言原页也如此，或据此判断哪一传本有误。')


def catalog_for(module):
    shared = {'daily': {'calendar-month-break'}, 'knowledge': {'way-vessel'}, 'agent': {'way-vessel'}}
    return {key: r for key, r in READINGS.items() if r.source.module == module or key in shared.get(module,())}


def locate(source, key):
    """Locate literal endpoints in the correct checked witness, never in normalized text."""
    r = READINGS[key]
    w = r.source
    if (not source.get('integrity_checked') or source.get('work_id') != w.work
            or (w.edition and (source['edition_id'], source['unit_key']) != (w.edition, w.unit))
            or (not w.edition and source.get('reviewed_section_id') != w.unit)):
        raise ValueError('章义与这份校验底本不相符')
    raw = source['context_original']
    if raw.count(r.first) != 1:
        raise ValueError('章义起句不能唯一定位：'+r.label)
    a = raw.index(r.first)
    if raw.count(r.last, a) != 1:
        raise ValueError('章义止句不能唯一定位：'+r.label)
    b = raw.index(r.last, a) + len(r.last)
    from .annotation_boundaries import ancient_ranges
    if not any(i <= a < b <= j for i,j in ancient_ranges(source['edition_id'], raw)):
        raise ValueError('章义不能跨越后加按语')
    return {'key': key, 'label': r.label, 'voice': r.voice, 'start': a + source['context_start'],
            'end': b + source['context_start'], 'gloss': r.gloss, 'limit': r.limit}

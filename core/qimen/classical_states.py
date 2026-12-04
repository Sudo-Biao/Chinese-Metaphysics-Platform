"""Source-specific palace states, shared by both existing Qimen analyzers.

Scope: 《遁甲演义》门迫宫迫 / 六仪击刑. These predicates do not
certify the full chart, change 定局, or turn a state into an event prediction.
The adjacent 门迫 definitions are not entirely uniform; keep the direction
of control explicit instead of silently normalizing every usage of 迫.
"""
from core.constants import WUXING_KE

PALACE_NAMES = {1: '坎宫', 2: '坤宫', 3: '震宫', 4: '巽宫', 5: '中宫',
                6: '乾宫', 7: '兑宫', 8: '艮宫', 9: '离宫'}
PALACE_WX = {1: '水', 2: '土', 3: '木', 4: '木', 5: '土',
             6: '金', 7: '金', 8: '土', 9: '火'}
DOOR_WX = {'休门': '水', '生门': '土', '伤门': '木', '杜门': '木',
           '景门': '火', '死门': '土', '惊门': '金', '开门': '金'}
SIX_YI_XING = {'戊': 3, '己': 2, '庚': 8, '辛': 9, '壬': 4, '癸': 4}
SIX_JIA = {'戊': '甲子', '己': '甲戌', '庚': '甲申', '辛': '甲午', '壬': '甲辰', '癸': '甲寅'}
DOOR_SOURCE = 'https://www.shidianguji.com/zh/book/SK1616/chapter/1l9lopdno29ds'
XING_SOURCE = 'https://www.shidianguji.com/zh/book/SK1616/chapter/1l9lopdno17gg'
REPETITION_SOURCE = 'https://zh.wikisource.org/zh-hant/遁甲演義_(四庫全書本)/卷2'
SANQI_TOMBS = {'乙': 2, '丙': 6, '丁': 8}
HOUR_TOMBS = {'丙':'戌','壬':'辰','丁':'丑','癸':'未','戊':'戌','己':'丑'}


def hour_stem_tomb(stem, branch):
    """同篇明列六个时柱；时干坐墓不是天盘干落宫墓，不能相互冒充。"""
    valid = (stem in tuple('甲乙丙丁戊己庚辛壬癸') and branch in tuple('子丑寅卯辰巳午未申酉戌亥')
             and ('甲乙丙丁戊己庚辛壬癸'.index(stem)-'子丑寅卯辰巳午未申酉戌亥'.index(branch)) % 2 == 0)
    matched = HOUR_TOMBS.get(stem) == branch if valid else None
    return {'available':valid, 'matched':matched, 'hour_pillar':stem+branch,
            'type':'时干入墓', 'rule_id':'dunjiayanyi-six-hour-tombs',
            'status_label':'符合本篇时干入墓' if matched else '未入本篇所列六时墓' if valid else '时柱不足，未核时墓',
            'source':'《遁甲演义》卷二·三奇入墓末段', 'source_url':REPETITION_SOURCE,
            'source_unit':'KR3g0048_002', 'source_cases':['丙戌','壬辰','丁丑','癸未','戊戌','己丑'],
            'note':'按实际时柱核对；戊随丙墓戌、己随丁墓丑，不能把戊己都按土墓辰处理。此项不替代三奇落宫墓。'}


def sanqi_tomb(tian_stem, position):
    """《遁甲演义》卷二王璋所列三奇墓位，不以火墓统代阴阳干。"""
    if tian_stem not in SANQI_TOMBS or SANQI_TOMBS[tian_stem] != position:
        return None
    return {'type': '入墓', 'nature': '凶', 'rule_id': 'dunjiayanyi-wangzhang-sanqi-tomb',
            'desc': f'天盘{tian_stem}临{PALACE_NAMES[position]}，符合本篇王璋所列三奇入墓宫位；须再合门、用事及其他条件。',
            'source': '《遁甲演义》卷二·三奇入墓（王璋说）', 'source_url': REPETITION_SOURCE,
            'source_note': '采用乙二、丙六、丁八及篇内丁丑例；邻文亦有三奇临六宫的不同表述，未删改原文或宣称各说一致。'}


def door_control(door, position):
    """Distinguish the two control directions using the chapter's examples."""
    dw, pw = DOOR_WX.get(door), PALACE_WX.get(position)
    if not dw or not pw:
        return None
    name = PALACE_NAMES[position]
    if WUXING_KE.get(dw) == pw:
        return {'type': '门迫', 'nature': '凶', 'rule_id': 'dunjiayanyi-door-controls-palace',
                'desc': f'{door}（{dw}）克{name}（{pw}）：门克宫，按本篇所列门迫例判断；须合用事及其余条件，不能单项定成败。',
                'source': '《遁甲演义》门迫宫迫', 'source_url': DOOR_SOURCE,
                'source_note': '采用歌诀及开门临三宫等明确例子；邻文亦用吉迫、凶迫等称谓，保留差异，不称所有传承一致。'}
    if WUXING_KE.get(pw) == dw:
        return {'type': '宫克门', 'nature': '凶', 'rule_id': 'dunjiayanyi-palace-controls-door',
                'desc': f'{name}（{pw}）克{door}（{dw}）：宫克门，门受制；与门克宫的门迫分列，不倒置生克方向。',
                'source': '《遁甲演义》门迫宫迫', 'source_url': DOOR_SOURCE,
                'source_note': '该篇歌诀与邻文对迫的用语有差异，因此此处直接显示宫克门，不将术语差异抹平。'}
    return None


def six_yi_xing(tian_stem, position, is_zhifu=None):
    """Require the 六甲直符 premise; a ground-plate stem alone is insufficient."""
    if tian_stem not in SIX_YI_XING or SIX_YI_XING[tian_stem] != position:
        return None
    confirmed = is_zhifu is True
    return {'type': '击刑' if confirmed else '刑位待核', 'nature': '凶' if confirmed else '中',
            'confirmed': confirmed, 'rule_id': 'dunjiayanyi-chief-six-yi-xing',
            'desc': (f'天盘{SIX_JIA[tian_stem]}所遁{tian_stem}临{PALACE_NAMES[position]}，本宫为值符落宫，满足本篇六甲直符加所刑之地的条件。'
                     if confirmed else f'天盘{tian_stem}落{PALACE_NAMES[position]}，位置与六仪刑位表相合，但未满足本宫为值符的前提，不能据此认定本篇所说的六仪击刑。'),
            'source': '《遁甲演义》六仪击刑', 'source_url': XING_SOURCE,
            'source_note': '依据本篇六甲直符落宫条件及王璋所列三、二、八、九、四、四宫；不使用地盘六仪或另一套错误宫位表替代。'}


def plate_repetition(palaces):
    """Inspect actual layers, not a ju-number proxy for 伏吟/反吟.

    《遁甲演义》卷二 explicitly calls 阳一乙丑's 天蓬加离九
    直符反吟. That is not a claim that all nine flying stars are opposite.
    """
    stars = {'天蓬': 1, '天芮': 2, '天冲': 3, '天辅': 4, '天禽': 5,
             '天心': 6, '天柱': 7, '天任': 8, '天英': 9}
    doors = {'休门': 1, '死门': 2, '伤门': 3, '杜门': 4, '开门': 6, '惊门': 7, '生门': 8, '景门': 9}
    opposite = {1:9, 9:1, 2:8, 8:2, 3:7, 7:3, 4:6, 6:4}
    result = {'type': '待核', 'detected': False, 'available': False, 'is_fuyin': False, 'is_fanyin': False,
              'states': [], 'desc': '缺少完整九宫盘，不能仅凭局数判伏吟反吟。', 'severity': '平',
              'source': '《遁甲演义》卷二·伏吟格、反吟格', 'source_url': REPETITION_SOURCE}
    if (not isinstance(palaces, list) or len(palaces) != 9
            or any(not isinstance(p, dict) for p in palaces)
            or {p.get('position') for p in palaces} != set(range(1, 10))):
        return result
    if {p.get('star') for p in palaces} != set(stars): return result
    outer = [p for p in palaces if p['position'] != 5]
    if {p.get('door') for p in outer} != set(doors): return result
    states = []
    if all(stars[p['star']] == p['position'] for p in palaces):
        states.append('九星伏吟')
    if all(doors[p['door']] == p['position'] for p in outer):
        states.append('八门伏吟')
    chief = [p for p in palaces if p.get('is_zhifu') is True]
    if len(chief) == 1 and opposite.get(stars[chief[0]['star']]) == chief[0]['position']:
        states.append('直符反吟')
    if all(opposite.get(doors[p['door']]) == p['position'] for p in outer):
        states.append('八门反吟')
    fuyin, fanyin = any('伏吟' in s for s in states), any('反吟' in s for s in states)
    kind = '伏吟兼反吟' if fuyin and fanyin else '伏吟' if fuyin else '反吟' if fanyin else '无'
    return {**result, 'type': kind, 'available': True, 'detected': bool(states), 'states': states,
            'interpretation_scope': '九星、八门、直符的实测条件分别成立。仅八门伏吟不能冒充九星伏吟或甲子加甲子的前提，不能直接套该条收敛货财；反吟篇末另有门若遇此的条文，须连同完整原篇核对，现代合作建议另标。',
            'is_fuyin': fuyin, 'is_fanyin': fanyin, 'severity': '凶' if states else '平',
            'desc': ('本盘核得' + '、'.join(states) + '。星盘、门盘分列，不将值符一宫对冲扩写为全盘星门对冲；具体用事须再合参。') if states else '本盘未满足所查星、门伏吟及值符、门盘反吟条件。'}

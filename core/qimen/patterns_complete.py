"""Source-scoped Qimen pattern predicates; public entry names retained.

Primary witness: 《遁甲演义》卷二 (full local KR3g0048_002.txt).
三奇升殿 retains its separate 《奇门遁甲秘笈大全》 witness. A matched
formula is not unconditional suitability, full-book collation or a prediction.
No language model participates in these deterministic predicates.
"""
from .classical_states import door_control, six_yi_xing, sanqi_tomb, REPETITION_SOURCE, DOOR_WX

DIR = {1: '北', 2: '西南', 3: '东', 4: '东南', 5: '中', 6: '西北', 7: '西', 8: '东北', 9: '南'}
GOOD_DOORS = {'开门', '休门', '生门'}
QI = {'乙', '丙', '丁'}
YI = {'戊', '己', '庚', '辛', '壬', '癸'}
SHENGDIAN_SOURCE = 'https://www.shidianguji.com/book/SDZJ0630/chapter/1lx9g2dlhzvob'


def _row(p, name, desc, *, section=None, severity='auspicious', variant='', note='', source_url=REPETITION_SOURCE):
    return {'name': name, 'severity': severity, 'desc': desc,
            'position': p.get('palace'), 'direction': DIR.get(p.get('palace'), ''),
            'source': f'《遁甲演义》卷二·{section or name}', 'source_url': source_url,
            'source_note': note or '按所列篇章的盘层条件识别；不据单格推定现实事件必然成败。',
            'rule_variant': variant or '本篇明列条件', 'application_status': 'structural_match'}


def _chief_yi(palaces):
    chiefs = [p for p in palaces if p.get('is_zhifu') is True]
    if len(chiefs) == 1 and chiefs[0].get('天盘') in YI:
        return chiefs[0]['天盘']
    return None  # Never assume every 六甲 is 甲子戊.


def _classical_palace_patterns(p, direction, *, explicit_tian=True):
    states = [door_control(p.get('门'), p.get('palace'))]
    if explicit_tian and p.get('_explicit_tian', True):
        states.append(six_yi_xing(p.get('天盘'), p.get('palace'), p.get('is_zhifu')))
    return [{'name': f"{s['type']}（{p.get('门')}）" if s['type'] in ('门迫', '宫克门') else
                    '六仪击刑' if s['type'] == '击刑' else s['type'],
             'severity': 'inauspicious' if s['nature'] == '凶' else 'mixed',
             **{k: s[k] for k in ('desc', 'source', 'source_url', 'source_note', 'rule_id')},
             'position': p.get('palace'), 'direction': direction}
            for s in states if s]


def detect_sanqi_patterns(palaces, yang_dun):
    patterns = []
    deshi = {'乙': {'己', '辛'}, '丙': {'戊', '庚'}, '丁': {'壬', '癸'}}
    for p in palaces:
        t, d, pos = p.get('天盘'), p.get('地盘'), p.get('palace')
        if t in QI and d in deshi[t]:
            flawed = (t, d) in {('乙', '辛'), ('丙', '庚'), ('丁', '癸')}
            cured = flawed and p.get('is_zhifu') is True
            patterns.append(_row(p, f'{t}奇得使', f'天盘{t}加地盘{d}，符合本篇三奇得使的六甲配对。' +
                ('但此配对同时落入篇内所列微疵，须有本旬直符同临才按该段解救；当前盘面未满足该条件。' if flawed and not cured else '仍须合参门迫、奇墓与具体用事。'),
                section='三奇得使', severity='mixed' if flawed and not cured else 'auspicious',
                note='乙加甲戌己/甲午辛，丙加甲子戊/甲申庚，丁加甲辰壬/甲寅癸；篇末另列辛、庚、癸三项微疵，不以吉门替代此条件。'))
        if t in QI and pos == {'乙': 3, '丙': 9, '丁': 7}[t]:
            row = _row(p, f'{t}奇升殿', f'天盘{t}临{pos}宫，符合三奇升殿的位置条件；用事仍须另核吉星吉门及犯格。',
                       source_url=SHENGDIAN_SOURCE, note='保留《秘笈大全》升殿位置法；这是独立书证，不改写《遁甲演义》的得使、墓位或旬首定义。')
            row['source'] = '《奇门遁甲秘笈大全》三奇贵人升殿格'
            patterns.append(row)
        tomb = sanqi_tomb(t, pos)
        if tomb:
            patterns.append({'name': f'{t}奇入墓', 'severity': 'inauspicious', 'position': pos,
                             'direction': DIR.get(pos, ''), **{k: tomb[k] for k in ('desc', 'source', 'source_url', 'source_note', 'rule_id')}})
        # 卷二阳一庚午例: 值使休门临地盘丁七宫, not heavenly 乙 + any good door.
        if p.get('is_zhishi') is True and d == '丁' and p.get('门') in DOOR_WX:
            patterns.append(_row(p, '玉女守门', f'值使{p.get("门", "门")}临地盘丁奇，符合本篇阳一庚午例所说明的玉女守门条件。',
                                 note='采用值使加临地盘丁奇一法；不是乙奇遇开休生，也不借另书时干歌诀混算。'))
    return patterns


def detect_jiudun_patterns(palaces, yang_dun):
    """Nine named 遁, preserving only explicit and distinguishable variants."""
    out = []
    for p in palaces:
        t, d, door, god, pos = (p.get(k) for k in ('天盘', '地盘', '门', '神', 'palace'))
        # Alternatives correspond to explicit 又曰, not loosened conjunctions.
        rules = [
            ('天遁', t == '丙' and door == '生门' and d == '丁', '上丙·生门·下丁'),
            ('地遁', t == '乙' and door == '开门' and d == '己', '上乙·开门·下己'),
            ('人遁', t == '丁' and door == '休门' and god == '太阴', '丁·休门·太阴'),
            ('神遁', t == '丙' and door == '生门' and god == '九天', '丙·生门·九天'),
            ('鬼遁', t == '乙' and door == '杜门' and god == '九地', '歌诀：乙·杜门·九地'),
            ('鬼遁', t == '丁' and door == '休门' and god == '九地', '邻文：丁·休门·九地'),
            ('鬼遁', t == '乙' and door == '开门' and god == '九地', '又曰：乙·开门·九地'),
            ('风遁', t == '乙' and door in GOOD_DOORS and pos == 4, '歌诀：乙·三吉门之一·巽'),
            ('风遁', t == '丙' and door == '开门' and pos == 4, '又曰：丙·开门·巽，忌墓迫'),
            ('云遁', t == '乙' and door in GOOD_DOORS and d == '辛', '歌诀：乙·三吉门之一·下辛'),
            ('云遁', t == '乙' and door == '开门' and pos == 2, '又曰：乙·开门·坤，忌墓迫'),
            ('龙遁', t == '乙' and door == '休门' and pos == 1, '歌诀：乙·休门·坎'),
            ('虎遁', t == '乙' and door == '休门' and d == '辛' and pos == 8, '歌诀：乙·下辛·休门·艮'),
            ('虎遁', t == '乙' and door == '生门' and d == '辛', '又曰：乙·生门·下辛'),
            ('虎遁', t == '辛' and door == '生门' and pos == 8, '一云：辛·生门·艮'),
        ]
        for name, matched, variant in rules:
            if matched:
                control = door_control(door, pos)
                blocked = bool(sanqi_tomb(t, pos) or control and control['type'] == '门迫')
                out.append(_row(p, name, f'盘面对应{variant}。' + ('本宫另有奇墓或门迫，不可由组合成立直接判可用。' if blocked else '此为本篇所列组合，仍须按所占事情合参，不代表一切用事皆宜。'),
                    severity='mixed' if blocked else 'auspicious', variant=variant,
                    note='并列歌诀与明确又曰；复杂异说未穷尽，且不将结构匹配当作全部适用条件已满足。'))
    return out


def detect_xiongsha_patterns(palaces, yang_dun, shi_gan=None):
    out = []
    chief = _chief_yi(palaces)
    for p in palaces:
        t, d, pos = p.get('天盘'), p.get('地盘'), p.get('palace')
        pairs = [('大格', '庚', '癸'), ('小格', '庚', '壬'), ('刑格', '庚', '己')]
        for name, sky, ground in pairs:
            if (t, d) == (sky, ground):
                out.append(_row(p, name, f'天盘{t}加地盘{d}，符合本篇{name}的加临条件。', severity='inauspicious'))
        if t == '庚' and d == shi_gan and shi_gan in ('乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸'):
            out.append(_row(p, '时格（庚加时干）', f'天盘庚加地盘本时干{shi_gan}，为本篇时格；不能把时干误标成日干。', section='小隔并岁隔月隔日隔时隔', severity='inauspicious'))
        if chief:
            if t == '庚' and d == chief:
                out.append(_row(p, '伏宫格', f'天盘庚加地盘本旬六甲所遁{chief}，为庚加直符。', severity='inauspicious'))
            if t == chief and p.get('is_zhifu') is True and d == '庚':
                out.append(_row(p, '飞宫格', f'本旬天上直符所遁{chief}加地盘庚，为直符加庚；不是地盘戊离中五。', severity='inauspicious'))
        if t == '丙' and d == '庚':
            out.append(_row(p, '悖格', '采用本篇勃隔所列天丙加地庚一项；其他年月日時干条件需另有对应输入，不以己丙互加替代。', section='勃隔', severity='inauspicious'))
        # 天网 is a heaven-癸 layer, not a count of ominous corner doors.
        if t == '癸':
            out.append(_row(p, '天网四张', f'天盘癸临{pos}宫，依本篇记录天网所在。高低、用事及篇内异说另论，不能由四维凶门数量推出。',
                            section='天网四张格', severity='inauspicious', note='本篇先述天上六癸所加，后文另述六癸直符及高低；只记录所在宫，不混成癸加癸唯一条件或保证避险。'))
        out.extend(_classical_palace_patterns(p, DIR.get(pos, '')))
    return out


def detect_jiuxing_patterns(palaces, yang_dun):
    out, chief = [], _chief_yi(palaces)
    for p in palaces:
        t, d = p.get('天盘'), p.get('地盘')
        if chief and t == chief and p.get('is_zhifu') is True and d == '丙':
            out.append(_row(p, '青龙返首', f'本旬天上六甲所遁{chief}加地盘丙，为甲加丙；不是丙加甲。', section='青龙回首',
                            note='按《遁甲演义》的本时甲旬头判定，不把六甲恒等为戊；吉格仍须检查用事条件。'))
        if chief and t == '丙' and d == chief:
            out.append(_row(p, '飞鸟跌穴', f'天盘丙加地盘本时甲旬头所遁{chief}，为丙加甲；与值符值使同宫无等同关系。',
                            note='采用本篇本时甲旬头条件；不将其他书的戊丙简表扩为所有旬首。'))
        for name, sky, ground in [('青龙逃走', '乙', '辛'), ('白虎猖狂', '辛', '乙'),
                ('朱雀投江', '丁', '癸'), ('螣蛇妖娇', '癸', '丁'), ('太白入荧', '庚', '丙'), ('荧入太白', '丙', '庚')]:
            if (t, d) == (sky, ground):
                section = {'朱雀投江': '朱雀入江', '螣蛇妖娇': '螣蛇跃蹻', '太白入荧': '白入荧', '荧入太白': '荧入白'}.get(name, name)
                out.append(_row(p, name, f'天盘{t}加地盘{d}，符合本篇{section}的加临条件；不可仅凭星名代位成格。', section=section, severity='inauspicious'))
    return out


def detect_sanzha_wujia(palaces, yang_dun):
    out = []
    for p in palaces:
        t, door, god = p.get('天盘'), p.get('门'), p.get('神')
        if t in QI and door in GOOD_DOORS and god in ('太阴', '九地', '六合'):
            name = {'太阴': '真诈', '九地': '重诈', '六合': '休诈'}[god]
            out.append(_row(p, name, f'三吉门之一{door}合{t}奇、{god}，符合本篇{name}组合。', section='三诈五假'))
        for name, matched in [
            ('天假', door == '景门' and t in QI and god == '九天'),
            ('地假', door == '杜门' and t in ('丁', '己', '癸') and god == '九地'),
            ('神假', door == '伤门' and t in ('丁', '己', '癸') and god == '九地'),
            ('鬼假', door == '死门' and t in ('丁', '己', '癸') and god == '九地'),
        ]:
            if matched:
                out.append(_row(p, name, f'{door}合天盘{t}、{god}，符合本篇{name}组合。', section='三诈五假'))
        # 本篇人假谓惊门合六合下临九天；现有单一神盘不能同时验证两层。
        # Do not silently substitute a different book's 壬 + 惊门 + 九天.
    return out


def detect_all_patterns_complete(palaces, yang_dun, shi_gan=None):
    normalized = []
    for p in palaces:
        t = p.get('天盘', p.get('tian_pan', ''))
        normalized.append({'palace': p.get('palace', p.get('position', 0)), '天盘': t,
            '地盘': p.get('地盘', p.get('di_pan')) or p.get('stem', ''),
            '门': p.get('门', p.get('door', '')), '星': p.get('星', p.get('star', '')),
            '神': p.get('神', p.get('deity', '')), 'is_zhifu': p.get('is_zhifu'),
            'is_zhishi': p.get('is_zhishi'), '_explicit_tian': bool(t)})
    result = (detect_sanqi_patterns(normalized, yang_dun) + detect_jiudun_patterns(normalized, yang_dun)
              + detect_xiongsha_patterns(normalized, yang_dun, shi_gan)
              + detect_jiuxing_patterns(normalized, yang_dun) + detect_sanzha_wujia(normalized, yang_dun))
    # Keep each palace / explicit variant. Name-only dedup loses distinct witnesses.
    if len(normalized) == 9 and {p['palace'] for p in normalized} == set(range(1, 10)):
        if all(p['_explicit_tian'] and p['天盘'] == p['地盘'] for p in normalized):
            result.append(_row({}, '全盘伏吟', '九宫天盘奇仪均与地盘相同；此为奇仪层复位，门星是否伏吟另核。', section='伏吟格', severity='inauspicious'))
    return result


def _detect_xiongsha_single_stem(palaces):
    return [row for p in palaces for row in _classical_palace_patterns(p, DIR.get(p.get('palace'), ''), explicit_tian=False)]

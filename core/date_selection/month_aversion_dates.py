"""卷十月厌连续条文列出的特定月日，独立于十一列等第表。"""
# 固定条文的逐项映射，不将神煞字面或农历月号当作命中条件。
RULES = (
    ('阴阳大会', '寅甲戌 卯乙酉 午丙午 未丁巳 申庚辰 酉辛卯 子壬子 丑癸亥', 'all_avoid'),
    ('阴阳小会', '卯己卯 辰戊辰 巳己巳 午戊午 酉己酉 戌戊戌 亥己亥 子戊子', 'all_avoid'),
    ('阴位', '辰庚辰 戌甲戌', 'all_avoid'),
    ('阴阳交破', '巳癸亥 亥丁巳', 'all_avoid'),
    ('阴阳击冲', '午壬子 子丙午', 'all_avoid'),
    ('阳破阴冲', '未癸丑 丑丁未', 'all_avoid'),
    ('阴道冲阳', '卯己酉 酉己卯', 'all_avoid'),
    ('岁薄', '巳丙午 巳戊午 亥壬子 亥戊子', 'aversion_prohibitions'),
    ('逐阵', '未丙午 未戊午 丑壬子 丑戊子', 'aversion_prohibitions'),
    ('三阴', '寅辛酉 申乙卯', 'all_avoid'),
    ('阳错', '寅甲寅 卯乙卯 辰甲辰 巳丁巳 巳己巳 未丁未 未己未 申庚申 酉辛酉 戌庚戌 亥癸亥 丑癸丑', 'building_prohibitions'),
    ('阴错', '寅庚戌 卯辛酉 辰庚申 巳丁未 巳己未 未丁巳 未己巳 申甲辰 酉乙卯 戌甲寅 亥癸丑 丑癸亥', 'aversion_prohibitions'),
    ('阴阳俱错', '午丙午 子壬子', 'all_avoid'),
    ('绝阴', '巳戊辰', 'all_avoid'),
    ('绝阳', '亥戊戌', 'all_avoid'),
)
NO_DE_RESCUE = {'巳丙午', '未戊午', '未己未', '未己巳'}


def special_month_days(month, ganzhi):
    from .grade_conditions import source_sections
    # Version-check even when no date matches. The full passage remains available.
    original = source_sections()['originals']['月厌']
    key = month + ganzhi
    matches = []
    for name, entries, mode in RULES:
        if key not in entries.split():
            continue
        if name == '阳错' and key == '巳己巳': mode = 'all_avoid'
        if name == '阴错' and month in '卯酉未丑': mode = 'all_avoid'
        label = {'all_avoid':'原条诸事皆忌', 'aversion_prohibitions':'依月厌所列用事分别取舍',
                 'building_prohibitions':'依月建所列用事分别取舍'}[mode]
        matches.append({'name':name, 'month_branch':month, 'day_ganzhi':ganzhi, 'mode':mode,
            'mode_label':label, 'disallows_de_rescue':mode == 'all_avoid' or key in NO_DE_RESCUE,
            'explanation':f'{month}月{ganzhi}日命中{name}，{label}。' +
                ('本条明确不随普通德合改从宜。' if mode == 'all_avoid' or key in NO_DE_RESCUE else
                 '不是所有事情一概禁用；还须核具体用事与其余同临条件。')})
    return {'conditions':matches, 'original':original,
        'scope':'逐项核卷十月厌段特定月日；天文气序和山方条件另列。历史忌医不作为现实医疗建议。'}

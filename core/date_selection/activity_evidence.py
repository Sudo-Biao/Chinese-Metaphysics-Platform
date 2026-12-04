"""日课中的开市对读：显示两层材料各自记什么，不代替择日或推断编表原因。"""
from knowledge.corpus.reading_context import reader_link


XIEJI_EDITION = 'xieji-bianfang-kanripo-kr3g0051'
ACTIVITY, PURPOSE = '开市', '开业'
_LIMITS = {'馀事勿取', '余事勿取', '餘事勿取', '诸事不宜', '諸事不宜'}
_LIMITATION = '日宜忌是历表记录，建除和同临项来自用事条文的对读。两者并见不能证明历表因哪一项而列宜或忌，也不构成实际开业建议。'


def source_span(metadata, unit_key, start, end):
    """Pages of [start,end) in a fixed Xieji electronic volume, not PDF pages."""
    if start < 0 or end <= start:
        raise ValueError('无有效原文区间，不推定所在电子叶')
    pages = metadata['page_locators']
    preceding = [p['locator'] for p in pages if p['offset'] <= start]
    covered = preceding[-1:] + [p['locator'] for p in pages if start < p['offset'] < end]
    return {'start_offset': start, 'end_offset': end, 'unit_key': unit_key,
            'page_locators': list(dict.fromkeys(covered)),
            'reader_href': reader_link(XIEJI_EDITION, unit_key, start)}


def _calendar_record(yi, ji):
    from .selector import PURPOSE_YI_KEYWORDS, PURPOSE_JI_KEYWORDS
    # Exact whole items. Trading, receiving money, and hourly lists are not opening a market.
    yi_hits = [item for item in yi if item in PURPOSE_YI_KEYWORDS[PURPOSE]]
    ji_hits = [item for item in ji if item in PURPOSE_JI_KEYWORDS[PURPOSE]]
    restrictions = [{'column': column, 'text': item}
                    for column, rows in (('yi', yi), ('ji', ji)) for item in rows if item in _LIMITS]
    state = ('listed_both' if yi_hits and ji_hits else 'listed_yi' if yi_hits else
             'listed_ji' if ji_hits else 'restricted' if restrictions else 'not_listed')
    return {'state': state, 'yi_hits': yi_hits, 'ji_hits': ji_hits, 'restrictions': restrictions}


def _market_in_general_yi(officer, context):
    """Read the actual 卷十 affirmative list; a mention in notes or an 忌 list is not support."""
    heading = {'满': '滿日', '成': '成日', '开': '開日'}.get(officer)
    for section in context['sections']:
        if section['heading'].split('(', 1)[0].split('（', 1)[0] != heading:
            continue
        lines = []
        for line in section['original'].partition('\n')[2].splitlines():
            line = line.strip()
            if line.startswith(('忌', '又', '乂', '按')):
                break
            lines.append(line)
        positive = ''.join(lines)
        if positive.startswith('宜') and '開市' in positive.partition('忌')[0]:
            return True
    return False


def _reading(officer, officer_state, calendar, supports, opposes, context):
    state = calendar['state']
    headlines = {
        'listed_yi': '日宜明列开市，专条怎样记？', 'listed_ji': '日忌明列开市，专条怎样记？',
        'listed_both': '日宜、日忌都列开市，如何对读？',
        'restricted': '日历没有单列开市，怎样读限制语？',
        'not_listed': '日历未列开市，建除条文怎样记？',
    }
    headline = headlines[state]
    if state == 'listed_yi' and officer_state == 'opposes':
        headline = f'{officer}日为何仍列开市为宜？'
    entries = [label + '明列「' + '、'.join(calendar[key]) + '」'
               for key, label in (('yi_hits', '日宜'), ('ji_hits', '日忌')) if calendar[key]]
    record = ('，'.join(entries) if entries else '日宜和日忌均未单列开市') + '。'
    limits = ''
    if calendar['restrictions']:
        limits = '历表同时保留' + '、'.join(
            ('日宜' if row['column'] == 'yi' else '日忌') + '「' + row['text'] + '」'
            for row in calendar['restrictions']) + '的原话。'
    if (state == 'listed_ji' and '开市' in calendar['ji_hits'] and officer_state == 'supports'
            and _market_in_general_yi(officer, context)):
        headline = f'既是{officer}日，为什么又列「忌开市」？'
        return headline, (f'《协纪辨方书》卷十把「開市」列入{officer}日所宜；这一天的历表却在日忌中明列「开市」。'
                          '前者是建除通条，后者是当日记录，不能用日名替代当天的宜忌。' + limits)
    officer_items = [f'{label}项列「{"、".join(names)}」'
                     for label, names in (('宜', supports), ('忌', opposes)) if names]
    comparison = ('卷十一《开市》专条的' + '，'.join(officer_items) + '。' if officer_items
                  else f'卷十一《开市》专条没有明列{officer}日或它在卷十的同日名称。')
    return headline, record + limits + comparison + '建除只是一项条件。'


def market_comparison(date_iso, officer, month_branch, ganzhi, yi, ji, jishen, xiongsha,
                      officer_context):
    from .grade_conditions import GRADES, ALIASES
    from .officer_source import officer_condition
    from .pardon_wish import calculate_pardon_wish
    from .purpose_source import match_activity_clause

    identity = {'date': date_iso, 'activity': ACTIVITY, 'purpose': PURPOSE}
    unavailable = {**identity, 'available': False,
                   'limitation': '开市对读所需的固定版本、条文或日期条件未能核实；不据建除名称补断。'}
    if not officer_context or not officer_context.get('sections'):
        return unavailable
    try:
        condition = officer_condition(officer, PURPOSE)
        if not condition['available']:
            return unavailable
        from .twelve_officers import is_month_breaker_day
        # Opening's own clause lists 天愿, not generic 四德. Use the same independently
        # calculated 天愿 as the date selector; never promote a calendar label on its own.
        pardon = calculate_pardon_wish(month_branch, ganzhi, jishen)
        adjusted = [n for n in jishen if n not in ('天赦', '天愿')] + pardon['day_matches']
        day = {'month_zhi': month_branch, 'ganzhi': ganzhi, 'officer': officer,
               'is_month_breaker': is_month_breaker_day(ganzhi[1], month_branch)}
        match = match_activity_clause(adjusted, xiongsha, PURPOSE, day=day)
        if not match['available']:
            return unavailable
    except (OSError, ValueError):
        return unavailable

    supports, opposes = condition['support_names'], condition['against_names']
    officer_state = ('both' if supports and opposes else 'supports' if supports else
                     'opposes' if opposes else 'not_listed')
    own_names = set(supports) | set(opposes)

    def others(rows):
        answer = []
        for item in rows:
            name = item['name']
            if name in own_names:
                continue  # The same officer or alias is not a second concurrent factor.
            if name in GRADES or name in ALIASES:
                basis = '依节气月建与日支复算卷十列位'
            elif name in pardon['day_matches']:
                basis = '依卷五按节气月建、日干支复算'
            else:
                basis = '当日历表同名记录，未独立复算'
            answer.append({'name': name, 'basis': basis})
        return answer

    calendar = _calendar_record(yi, ji)
    headline, summary = _reading(officer, officer_state, calendar, supports, opposes, officer_context)
    return {**identity, 'available': True, 'headline': headline, 'summary': summary,
            'calendar': calendar,
            'officer': {'name': officer, 'state': officer_state,
                        'support_names': supports, 'against_names': opposes},
            'concurrent': {'support': others(match['support']), 'against': others(match['against']),
                           'scope': '这些是开市专条与本日同名的候选项，已单列的建除不重复计入；并非制化结果。'},
            'sources': {'officer': officer_context, 'activity': match['source']},
            'limitation': _LIMITATION}

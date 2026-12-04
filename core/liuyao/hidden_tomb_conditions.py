"""飞伏六用五不用、三墓及破墓：逐条件计算，不以吉凶票数表决。

1925年《增删卜易》影印PDF110—111、127—128页已逐列核读。
这是所列条文的实现，不宣称全书全部占例已经校勘。
"""
from core.constants import DIZHI_WUXING as WX, WUXING_SHENG as SHENG, WUXING_KE as KE

CHONG = dict(zip('子丑寅卯辰巳午未申酉戌亥', '午未申酉戌亥子丑寅卯辰巳'))
MU = {'木':'未', '火':'戌', '金':'丑', '水':'辰', '土':'辰'}
# 《增删》水土同宫；不能偷换为八字逐干阴阳顺逆十二长生。
JUE = {'木':'申', '火':'亥', '金':'寅', '水':'巳', '土':'巳'}
SUPPORT = {'临月建','月建生','月建比扶','临日辰','日辰生','日辰比扶'}
SOURCE = {'source_id':'zengshan-buyi-1925', 'file_key':'complete-file',
          'source_sha256':'caac111bc5c5b1c08fd27b3828e7cf6b5430503800f2427d8f2b28809022abaa',
          'source_scope':'影印逐条复核；非全书专业认证',
          'scan_href':'/api/v1/knowledge/corpus/scans/zengshan-buyi-1925/files/complete-file'}


def calendar_support(state):
    return [n for n in state.get('ws_notes', []) if n in SUPPORT]


def three_tombs(state, moving_states):
    """日墓、其他动爻墓、本人动化墓分开；旺扶/冲墓不被一票否决。"""
    branch, wx = state.get('branch'), state.get('wuxing') or WX.get(state.get('branch'))
    tomb = MU.get(wx)
    rows = []
    if not tomb:
        return {'available':False, 'conditions':[]}
    day, month = state.get('day_branch'), state.get('month_branch')
    candidates = []
    if day == tomb:
        candidates.append(('日墓', None))
    for other in moving_states:
        if (other.get('position') != state.get('position') and other.get('branch') == tomb
                and other.get('is_effectively_active') and not other.get('is_kong') and not other.get('yuepo')
                and '回头克' not in other.get('hua','')):
            candidates.append(('动墓', other.get('position')))
    if not state.get('hidden') and state.get('is_dong') and state.get('changed_branch') == tomb:
        candidates.append(('化墓', state.get('position')))
    opened_by = [name + b for name,b in [('月建',month),('日辰',day)] if CHONG.get(tomb) == b]
    opened_by += [f"第{s.get('position')}爻{s['branch']}发动冲墓" for s in moving_states
                  if s.get('is_effectively_active') and CHONG.get(tomb) == s.get('branch')
                  and not s.get('is_kong') and not s.get('yuepo')]
    support = calendar_support(state)
    for kind, position in candidates:
        rows.append({'type':kind, 'branch':tomb, 'position':position,
                     'opened_by':opened_by, 'support':support,
                     'effective_block':not bool(opened_by or support),
                     'status_label':'已见冲墓条件' if opened_by else '有扶有救，须合应期' if support else '休囚无扶，墓阻待解',
                     'release_branch':CHONG[tomb]})
    return {'available':True, 'use_branch':branch, 'conditions':rows,
            'blocked':any(r['effective_block'] for r in rows),
            'source':{**SOURCE,'pdf_pages':[127,128]},
            'note':'墓象、制约、救应分列；有扶或墓破不等于现实事情已经成功。'}


def hidden_emergence(hidden, flying, moving_states):
    """逐一返回六个有用条件、五个制约条件及实际参与的爻。"""
    wx, fwx = hidden.get('wuxing'), flying.get('wuxing')
    b, fb = hidden.get('branch'), flying.get('branch')
    if wx not in MU or fwx not in MU or b not in CHONG or fb not in CHONG:
        return {'status':'unresolved','status_label':'飞伏纳支资料不足',
            'positive_conditions':[], 'adverse_conditions':[], 'flying_state':flying,'hidden_state':hidden,
            'requires_void_timing':None,'source':{**SOURCE,'pdf_pages':[110,111]},'score_decides':False,
            'note':'飞伏五行或纳支缺失时不能把空值相等当成生扶命中。'}
    calendar = [('月建',hidden.get('month_branch')), ('日辰',hidden.get('day_branch'))]
    support = calendar_support(hidden)
    movers = [s for s in moving_states if s.get('is_effectively_active')
              and not s.get('is_kong') and not s.get('yuepo')
              and '回头克' not in s.get('hua','')]
    sources = calendar + [(f"第{s['position']}爻发动",s['branch']) for s in movers]
    flying_release = [name+sb for name,sb in sources if sb and (CHONG.get(fb)==sb or KE.get(WX.get(sb))==fwx)]
    moving_support = [f"第{s['position']}爻{s['branch']}" for s in movers if SHENG.get(s.get('wuxing'))==wx]
    fly_weak = not calendar_support(flying) and flying.get('wangshuai') in ('休囚','无气')
    fly_released = bool(flying.get('is_kong') or flying.get('yuepo') or flying.get('ripo') or fly_weak
                        or flying.get('entombed') or any(JUE.get(fwx)==sb for _,sb in calendar))
    hidden_weak = not support and hidden.get('wangshuai') in ('休囚','无气')
    calendar_harm = [name+sb for name,sb in calendar if sb and (CHONG.get(b)==sb or KE.get(WX.get(sb))==wx)]
    tomb_abs = [name+sb for name,sb in calendar+[('飞神',fb)] if sb and sb in (MU.get(wx),JUE.get(wx))]
    # Even an unmatched rule must describe the ACTUAL relation. A static
    # "飞水克伏木" explanation contradicts the recorded five-element relation.
    if SHENG.get(fwx) == wx:
        flying_relation = f'飞{fb}生伏{b}'
    elif KE.get(fwx) == wx:
        flying_relation = f'飞{fb}克伏{b}'
    elif SHENG.get(wx) == fwx:
        flying_relation = f'伏{b}生飞{fb}'
    elif KE.get(wx) == fwx:
        flying_relation = f'伏{b}克飞{fb}'
    else:
        flying_relation = f'飞{fb}与伏{b}五行比和'

    def row(identifier,label,matched,evidence):
        return {'rule_id':identifier,'label':label,'matched':bool(matched),'evidence':evidence}
    positive = [
        row('fu-use-1','伏神得日月生', any(SHENG.get(WX.get(sb))==wx for _,sb in calendar),
            [name+sb for name,sb in calendar if sb and SHENG.get(WX.get(sb))==wx]),
        row('fu-use-2','伏神旺相',bool(support),support),
        row('fu-use-3','飞来生伏',SHENG.get(fwx)==wx,[flying_relation]),
        row('fu-use-4','动爻生伏',bool(moving_support),moving_support),
        row('fu-use-5','日月动爻冲克飞神',bool(flying_release),flying_release),
        row('fu-use-6','飞神空破休囚墓绝',fly_released,
            flying.get('ws_notes',[])+[flying.get('void_status','')]),
    ]
    negative = [
        row('fu-block-1','伏神休囚无气',hidden_weak,hidden.get('ws_notes',[])),
        row('fu-block-2','日月冲克伏神',bool(calendar_harm),calendar_harm),
        row('fu-block-3','旺相飞神克伏',KE.get(fwx)==wx and bool(calendar_support(flying)) and not fly_released and not flying_release,
            [flying_relation]+calendar_support(flying)),
        row('fu-block-4','伏神墓绝于日月飞爻',bool(tomb_abs),tomb_abs),
        row('fu-block-5','休囚兼旬空月破',hidden_weak and (hidden.get('is_kong') or hidden.get('yuepo')),
            hidden.get('ws_notes',[])+[hidden.get('void_status','')]),
    ]
    favorable = any(r['matched'] for r in positive)
    adverse = any(r['matched'] for r in negative)
    status = 'mixed' if favorable and adverse else 'supported' if favorable else 'blocked' if adverse else 'unresolved'
    labels = {'mixed':'飞伏有扶亦有制，逐条核救应','supported':'具出伏扶助条件','blocked':'伏神受制，出伏条件受阻','unresolved':'飞伏条件不足'}
    return {'status':status,'status_label':labels[status], 'positive_conditions':positive,
            'adverse_conditions':negative, 'flying_state':flying, 'hidden_state':hidden,
            'requires_void_timing':bool(hidden.get('is_kong_raw')),
            'source':{**SOURCE,'pdf_pages':[110,111]}, 'score_decides':False,
            'note':'先核六用、五不用的实际条件，再合通关、空破应期；不是见飞生伏便断成，亦非必须等冲飞才可出。'}


def enrich_role_tombs(candidates, moving_states):
    for states in candidates.values():
        for state in states:
            state['tomb_conditions'] = three_tombs(state, moving_states)

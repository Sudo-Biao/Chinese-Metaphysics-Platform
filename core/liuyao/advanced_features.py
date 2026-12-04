"""
core/liuyao/advanced_features.py
================================
六爻高级特性补强模块

包含：
1. 月卦身（《卜筮正宗》所载，与《增删卜易》不用卦身之说分列）
2. 世身旧法定位（《卜筮正宗》引述并批评，不作为主判断）
3. 独发独静（动静格局识别）
4. 化合化冲（动爻所化与本爻的合冲关系）
5. 起卦法实操（铜钱起卦、梅花数字起卦）
"""
from __future__ import annotations
from typing import Dict, List, Any, Optional, Tuple
import random


# ─────────────────────────────────────────────────────────────
# 1. 月卦身：方法对读，不覆盖世应、用神及生克制化。
# ─────────────────────────────────────────────────────────────
# 《卜筮正宗》卷一安月卦身诀（1889本第一册PDF23页）：
#   卦身 = 世爻位序 + 该世爻为阳/阴对应的起点
#     阳世：从子开始（世初爻 = 子，二爻 = 丑，三爻 = 寅，四爻 = 卯，五爻 = 辰，上爻 = 巳）
#     阴世：从午开始（世初爻 = 午，二爻 = 未，三爻 = 申，四爻 = 酉，五爻 = 戌，上爻 = 亥）
# 所核本阴世录“五月起”（月建午），不静默改刻本文字为“午月起”。
# 《增删卜易》各门类题头总注明言卦身、世身“予试不验而不用”。

# 12 地支序
DIZHI_LIST = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]


def get_gua_shen(world_position: int, world_yin_yang: str) -> Dict[str, Any]:
    """
    计算卦身地支。
    
    Args:
        world_position: 世爻位置 (1-6，初爻为 1)
        world_yin_yang: 世爻阴阳 ('阳' 或 '阴')
    
    Returns:
        {"zhi": 卦身地支, "position": 卦身所在爻位, "source": 出处}
    """
    if type(world_position) is not int or not 1 <= world_position <= 6:
        raise ValueError('月卦身需要有效世爻位置1—6，不用取模掩盖无效输入')
    if world_yin_yang not in ('阳', '阳爻', 'yang', '阴', '阴爻', 'yin'):
        raise ValueError('月卦身需要明确世爻阴阳，不把未知值当阴爻')
    if world_yin_yang in ("阳", "阳爻", "yang"):
        # 阳世从子起：初爻=子(0), 二爻=丑(1), 三爻=寅(2), 四爻=卯(3), 五爻=辰(4), 上爻=巳(5)
        zhi_idx = world_position - 1
        start_label = "阳世从子起"
    else:
        # 阴世从午起：初爻=午(6), 二爻=未(7), 三爻=申(8), 四爻=酉(9), 五爻=戌(10), 上爻=亥(11)
        zhi_idx = (world_position - 1) + 6
        start_label = "阴世从午起"
    
    zhi = DIZHI_LIST[zhi_idx % 12]
    return {
        "zhi": zhi,
        "world_position": world_position,
        "world_yin_yang": world_yin_yang,
        "rule": start_label,
        "source": "《卜筮正宗》卷一·安月卦身诀（1889本第一册第23页）",
        "adopted_for_judgment": False,
        "method_scope": "旧法位置对读；本模块主分析不以卦身代替世爻或用神。",
        "school_difference": "《卜筮正宗》载月卦身诀；《增删卜易》各门类题头总注明言卦身、世身不用。两书不可混作同一断法。",
        "reader_href": "/knowledge?reviewed=bushi-yueguashen-1889",
        "desc": f"{start_label}，世爻在{world_position}爻（{world_yin_yang}），卦身 = {zhi}",
    }


def find_guashen_in_chart(yaos: List[Dict[str, Any]], gua_shen_zhi: str) -> Dict[str, Any]:
    """
    在六爻卦中找到卦身所在的爻。
    
    Args:
        yaos: 6 爻列表（含 zhi 字段）
        gua_shen_zhi: 卦身地支
    
    Returns:
        {"on_chart": 是否在卦中, "positions": 在卦中的爻位列表}
    """
    positions = []
    for i, y in enumerate(yaos):
        if y.get("branch", y.get("zhi", "")) == gua_shen_zhi:
            positions.append({
                "line": i + 1,
                "yao_name": ["初", "二", "三", "四", "五", "上"][i],
                "yao_data": y,
            })
    return {
        "on_chart": len(positions) > 0,
        "gua_shen_zhi": gua_shen_zhi,
        "positions": positions,
        "interpretation": _interpret_guashen(positions, gua_shen_zhi),
        "adopted_for_judgment": False,
    }


def _interpret_guashen(positions: List, gua_shen_zhi: str) -> str:
    location = '、'.join(str(p['line']) for p in positions)
    observed = f'在第{location}爻出现' if positions else '未在本卦六爻出现'
    return f'按月卦身位置法，{gua_shen_zhi}{observed}。这仅是定位记录；主分析依世应与用神条件，不从上卦与否单断事情成败。'


# ─────────────────────────────────────────────────────────────
# 2. 世身旧法：子午初、丑未二、寅申三、卯酉四、辰戌五、巳亥上。
# ─────────────────────────────────────────────────────────────
# 《卜筮正宗》卷三引《卜筮全书》此法并批评其代世爻断吉凶。
# 原函数的“六合之神”不是这条旧法，也不是《增删卜易》的原文。

def get_shi_shen(world_position: int, world_zhi: str,
                 yaos: list = None, month_zhi: str = "",
                 day_zhi: str = "") -> Dict[str, Any]:
    """Correctly locate the cited old method, while retaining the author's rejection."""
    if type(world_position) is not int or not 1 <= world_position <= 6 or world_zhi not in DIZHI_LIST:
        raise ValueError('世身旧法需要有效世爻位置和地支')
    position = DIZHI_LIST.index(world_zhi) % 6 + 1
    yao = yaos[position - 1] if yaos and len(yaos) == 6 else None
    return {'world_zhi': world_zhi, 'world_position': world_position,
        'position_in_chart': position, 'branch': (yao.get('branch', yao.get('zhi')) if yao else None),
        'on_chart': yao is not None, 'adopted_for_judgment': False,
        'method_scope': '被原书批评的旧法，仅作定位与学说对读，不替代世爻。',
        'desc': f'所引世身旧法按世爻支{world_zhi}定位到第{position}爻，不是寻找六合支。'
                '《卜筮正宗》本篇反对以身爻代世爻；本模块不据此另断心意、吉凶或旺衰。',
        'source': '《卜筮正宗》卷三·辟卜筮全书世身之谬所引旧法（1889本第二册第19页）',
        'reader_href': '/knowledge?reviewed=bushi-shishen-refutation-1889'}


# ─────────────────────────────────────────────────────────────
# 3. 独发独静识别
# ─────────────────────────────────────────────────────────────

def analyze_dong_jing(yaos: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    分析卦中动爻分布：独发、独静、多发、全静、全动。
    
    Args:
        yaos: 6 爻（含 dong 字段或 type='moving'）
    """
    if len(yaos) != 6:
        raise ValueError('动静分布需要完整六爻')
    moving_yaos = []
    for i, y in enumerate(yaos):
        is_moving = y.get("dong", False) or y.get("is_changing", False) or y.get("is_moving", False) or y.get("type") == "moving"
        if is_moving:
            moving_yaos.append({
                "line": i + 1,
                "yao_name": ["初", "二", "三", "四", "五", "上"][i],
                "data": y,
            })
    
    n = len(moving_yaos)
    
    name = {0: '全静卦', 1: '独发卦', 5: '独静卦', 6: '全动卦'}.get(n, f'多发卦（{n}爻动）')
    result = {'type': name, 'level': 'neutral', 'moving_count': n, 'moving_lines': moving_yaos,
        'desc': f'本卦明动{n}爻、静{6-n}爻。这是动静分布，不是独立吉凶等级。',
        'advice': '以所问事项取用，逐爻核日月、生克制化、空破墓绝与动变；独发独静不替代用神，六爻全动不等于只看变卦。',
        'source': '《增删卜易》独发章第三十一（1925本第130—134页）；题头总注第99—100页',
        'is_auspicious_by_count': False}
    if n == 5:
        result['static_line'] = next(i for i in range(1, 7) if i not in {y['line'] for y in moving_yaos})
    if n == 0:
        result['advice'] = '无明动仍须核日冲暗动与静爻生克，不能推成事情不变；应期仍以用神条件为依据。'
    return result


# ─────────────────────────────────────────────────────────────
# 4. 化合化冲（动爻所化与本爻的关系）
# ─────────────────────────────────────────────────────────────

LIU_HE = {"子":"丑", "丑":"子", "寅":"亥", "亥":"寅",
          "卯":"戌", "戌":"卯", "辰":"酉", "酉":"辰",
          "巳":"申", "申":"巳", "午":"未", "未":"午"}

LIU_CHONG = {"子":"午", "午":"子", "丑":"未", "未":"丑",
             "寅":"申", "申":"寅", "卯":"酉", "酉":"卯",
             "辰":"戌", "戌":"辰", "巳":"亥", "亥":"巳"}


def analyze_hua_he_chong(yaos: List[Dict[str, Any]], *, role_states=None) -> List[Dict[str, Any]]:
    """
    分析每个动爻"化"出来的爻与原爻是否构成化合、化冲。
    
    Args:
        yaos: 6 爻，每个动爻须含 'changed_zhi' 字段（化出的地支）
    """
    results = []
    for i, y in enumerate(yaos):
        is_moving = y.get("dong", False) or y.get("is_changing", False) or y.get("is_moving", False) or y.get("type") == "moving"
        if not is_moving:
            continue
        
        orig_zhi = y.get("branch", y.get("zhi", ""))
        changed_zhi = y.get("changed_branch") or y.get("changed_zhi") or y.get("hua_zhi") or y.get("bian_zhi", "")
        if not orig_zhi or not changed_zhi:
            continue
        
        line_label = f"第{i+1}爻（{['初','二','三','四','五','上'][i]}爻）"
        
        # 化合
        if LIU_HE.get(orig_zhi) == changed_zhi:
            results.append({
                "line": i + 1,
                "type": "化合",
                "orig_zhi": orig_zhi,
                "changed_zhi": changed_zhi,
                "level": "neutral",
                "desc": f"{line_label} {orig_zhi}动化{changed_zhi}，形成回头合。须核合扶、合绊与日月解合，不由六合径断谋事可成。",
                "source": "《增删卜易》六合章、各门类应期总注章",
            })
        # 化冲
        elif LIU_CHONG.get(orig_zhi) == changed_zhi:
            results.append({
                "line": i + 1,
                "type": "化冲",
                "orig_zhi": orig_zhi,
                "changed_zhi": changed_zhi,
                "level": "neutral",
                "desc": f"{line_label} {orig_zhi}动化{changed_zhi}，形成回头冲。须分别核是否兼克、日月扶助及冲中逢合，不把冲而不克等同回头克。",
                "source": "《增删卜易》六冲章第二十",
            })
        # 化进
        elif _is_jin_shen(orig_zhi, changed_zhi):
            results.append({
                "line": i + 1,
                "type": "化进神",
                "orig_zhi": orig_zhi,
                "changed_zhi": changed_zhi,
                "level": "neutral",
                "desc": f"{line_label} {orig_zhi}化{changed_zhi}，同五行进神。进的是用、元还是忌、仇须先分清，再核空破与待时；不能见进即吉。",
                "source": "《增删卜易》进神退神章第二十九",
            })
        # 化退
        elif _is_tui_shen(orig_zhi, changed_zhi):
            results.append({
                "line": i + 1,
                "type": "化退神",
                "orig_zhi": orig_zhi,
                "changed_zhi": changed_zhi,
                "level": "neutral",
                "desc": f"{line_label} {orig_zhi}化{changed_zhi}，同五行退神。所喜之爻与所忌之爻化退影响不同，须结合日月旺衰，不以退一概定凶。",
                "source": "《增删卜易》进神退神章第二十九",
            })
    # Reuse the same condition engine as the main interpretation: do not create
    # a second verdict from a relation name. Include every matching role candidate.
    from .conditional_decision import role_effect
    for item in results:
        item['role_conditions'] = [role_effect(state, role) for role, states in (role_states or {}).items()
            for state in (states if isinstance(states, list) else [states])
            if state.get('position') == item['line'] and state.get('branch') == item['orig_zhi']
            and not state.get('hidden')]
        item['scope'] = '化象结构与条件作用分开；最终判断须合参完整用元忌关系及所占事项。'
    return results


# 进神/退神（同五行同方向）
def _is_jin_shen(orig: str, changed: str) -> bool:
    from core.liuyao.progression import classify_progression
    return classify_progression(orig, changed) == '进'


def _is_tui_shen(orig: str, changed: str) -> bool:
    from core.liuyao.progression import classify_progression
    return classify_progression(orig, changed) == '退'


# ─────────────────────────────────────────────────────────────
# 5. 起卦法实操（铜钱起卦 + 数字起卦）
# ─────────────────────────────────────────────────────────────

def coin_divination() -> Dict[str, Any]:
    """
    铜钱起卦（三枚铜钱六次掷出）
    
    每次掷三枚铜钱，按正反面计：
      三背（一阴二阳？）— 老阳 9（动爻）
      三面 — 老阴 6（动爻）
      两背一面 — 少阳 7（静）
      两面一背 — 少阴 8（静）
    
    标准规则（《增删卜易》）：
      字（背、阴）= 2 分
      花（面、阳）= 3 分
      三枚总分 6/7/8/9 决定爻：
        6 = 老阴（动）
        7 = 少阳（静）
        8 = 少阴（静）
        9 = 老阳（动）
    
    从初爻开始掷 6 次。
    
    Returns:
        {"yaos": [...6 yaos...], "method": "铜钱起卦", "source": "《周易》《增删卜易》"}
    """
    yaos = []
    for line_idx in range(6):
        # 模拟三枚铜钱
        coins = [random.choice(["背", "面"]) for _ in range(3)]
        score = sum(2 if c == "背" else 3 for c in coins)
        
        if score == 6:
            yao = {"value": 6, "name": "老阴", "type": "moving", "yin_yang": "阴", "dong": True}
        elif score == 7:
            yao = {"value": 7, "name": "少阳", "type": "static", "yin_yang": "阳", "dong": False}
        elif score == 8:
            yao = {"value": 8, "name": "少阴", "type": "static", "yin_yang": "阴", "dong": False}
        else:  # 9
            yao = {"value": 9, "name": "老阳", "type": "moving", "yin_yang": "阳", "dong": True}
        yao["line"] = line_idx + 1
        yao["coins"] = coins
        yaos.append(yao)
    
    return {
        "method": "三钱掷六次（铜钱起卦法）",
        "yaos": yaos,
        "source": "《增删卜易·铜钱起卦法》",
        "explanation": "三钱掷六次，背=2分、面=3分，三钱合6/7/8/9定一爻；6 老阴、7 少阳、8 少阴、9 老阳。老阴老阳为动爻。",
    }


def number_divination(num1: int, num2: int, num3: int = None) -> Dict[str, Any]:
    """
    数字起卦（梅花易数）
    
    Args:
        num1: 第一个数（决定上卦）
        num2: 第二个数（决定下卦）
        num3: 可选第三个数（决定变爻）
    """
    BAGUA = ["乾", "兑", "离", "震", "巽", "坎", "艮", "坤"]
    
    upper_idx = (num1 - 1) % 8
    lower_idx = (num2 - 1) % 8
    upper_gua = BAGUA[upper_idx]
    lower_gua = BAGUA[lower_idx]
    
    if num3 is not None:
        bian_yao = ((num1 + num2 + num3 - 1) % 6) + 1
    else:
        bian_yao = ((num1 + num2 - 1) % 6) + 1
    
    return {
        "method": "梅花易数（数字起卦）",
        "upper_gua": upper_gua,
        "lower_gua": lower_gua,
        "hexagram_name": f"{upper_gua}{lower_gua}",
        "bian_yao": bian_yao,
        "source": "《梅花易数·数字起卦法》",
        "explanation": f"上卦 = {num1} ÷ 8 余数 → {upper_gua}；下卦 = {num2} ÷ 8 余数 → {lower_gua}；变爻 = 总和 ÷ 6 余数 → 第 {bian_yao} 爻。",
    }

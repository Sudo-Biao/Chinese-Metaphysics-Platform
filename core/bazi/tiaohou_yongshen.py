"""
core/bazi/tiaohou_yongshen.py
==============================
调候候选表 (10 干 × 12 月) + 子平真诠格局成败救应参考

源出处：
  - 《穷通宝鉴》：固定电子传本整季录文；1926文明书局本已复核月段另有 source_chapter_id，两版本不混称
  - 《子平真诠》（清·沈孝瞻）— 格局成败救应之根本
  - 任铁樵《滴天髓阐微》— 综合断验
"""
from __future__ import annotations
from typing import Dict, List, Any, Optional


# ─────────────────────────────────────────────────────────────
# 1. 调候用神表（《穷通宝鉴》核心）
# 日干 × 节气月的候选线索，不以表格命中代替原书条件和全盘裁决
# ─────────────────────────────────────────────────────────────

# 120项按整季正文重建，不再使用旧的“几字用神 + 断富贵”手写表。
from .tiaohou_context import STEMS, MONTHS, monthly_entry, analyze_month_context

TIAOHOU_TABLE = {dm:{month:monthly_entry(dm,month) for month in MONTHS} for dm in STEMS}

def get_tiaohou_yongshen(day_master: str, month_zhi: str) -> Dict[str, Any]:
    return {k:v for k,v in monthly_entry(day_master,month_zhi).items()
            if k not in ("secondary","secondary2") or v}

def analyze_tiaohou_in_chart(chart: Dict[str, Any]) -> Dict[str, Any]:
    return analyze_month_context(chart)


# ─────────────────────────────────────────────────────────────
# 2. 子平真诠 — 8 格局成败救应
# ─────────────────────────────────────────────────────────────
# 《子平真诠》核心理论：
#   - 每个正格都有"成格"条件 → 主贵
#   - "破格"条件 → 失败
#   - 破格时若有"救应"星 → 反败为贵（更高层次）
#
# 8 大正格：
#   正官、七杀、正印、偏印（枭印）、正财、偏财、食神、伤官
#   建禄格、月刃格 视为外格

GE_JU_CHENG_BAI: Dict[str, Dict[str, Any]] = {
    "正官格": {
        "成格": ["官星纯净不受冲克", "财生官", "印化官", "官不见伤"],
        "破格": ["官星受伤官见冲", "官星被合化", "印重官弱无生", "财官混杂"],
        "救应": [
            ("伤官见官", "印星制伤", "印化伤生身，反成贵格"),
            ("七杀混杂", "去杀留官（合杀）", "去杀留官，清纯之贵"),
            ("官弱无生", "财星生官", "财官两旺，富贵双全"),
        ],
        "desc": "官星为君，最忌伤官冲克。成格主贵，破格主祸，救应反贵。",
    },
    "七杀格": {
        "成格": ["食制一路须杀旺、食强且身健，不能以食神出现代替", "七杀用印须另核杀印有情，或杀重身轻而用食不能当；不与食制混算"],
        "破格": ["杀强食浅而印露，须核去食护杀", "七杀逢财而无制；不能省略无制前提"],
        "救应": [
            ("食被印制而不能伏杀", "核财去印存食", "先核轻重与位置；有财不等于救应有效"),
            ("食太重、制杀太过", "核印损其过", "与杀强食浅而印露破局的条件相反，不可拼接"),
        ],
        "desc": "依1926年本论用神、论用神成败救应及论偏官格分路合参。食制、用印、用财有相反前提，不能按十神有无计分判成败。",
    },
    "正印格": {
        "成格": ["印星纯净有官杀生", "印不见财破", "印有比劫保护"],
        "破格": ["财星坏印", "印星太过身弱", "印星受冲", "印无源（无官杀生）"],
        "救应": [
            ("财坏印", "比劫制财", "比劫护印，反成贵格"),
            ("印多身重", "财星制印（食伤生财）", "印太过反喜财来制"),
        ],
        "desc": "印星生身为母，最忌财来克。学者文官之命，破格则学业受阻。",
    },
    "偏印格": {
        "成格": ["枭印生身得食神不被夺", "偏印有官杀生", "偏印化为印绶"],
        "破格": ["枭神夺食", "偏印太过", "偏印受财克"],
        "救应": [
            ("枭夺食", "财星制枭", "财生官、官生印、印转化为正用"),
            ("偏印重", "食神有力", "食神泄秀，反成才子之命"),
        ],
        "desc": "枭神性偏，主孤、僧道、技艺。成格主偏门技艺有成。",
    },
    "正财格": {
        "成格": ["财星纯净有食伤生", "财官两旺", "财得比劫制夺"],
        "破格": ["比劫夺财", "财轻身重", "财星受冲", "印重克财"],
        "救应": [
            ("比劫夺财", "食伤通关", "食伤泄比生财，反成富贵"),
            ("印重克财", "官星制印", "官护财，反成贵格"),
        ],
        "desc": "正财为稳定之财，主婚姻、田产。成格主富，破格主婚姻不顺、财来财去。",
    },
    "偏财格": {
        "成格": ["偏财纯净有食伤生", "偏财有官星护", "偏财不被比劫夺"],
        "破格": ["比劫夺财", "偏财被合化", "偏财受冲"],
        "救应": [
            ("比劫夺偏财", "食伤通关", "食伤生财，化解夺财"),
            ("偏财受冲", "官星护财", "官护财，化险为夷"),
        ],
        "desc": "偏财主父亲、外财、偏门之财。成格主豪爽富贵。",
    },
    "食神格": {
        "成格": ["食神纯净有财", "食神生财", "食神制杀"],
        "破格": ["枭神夺食", "食神被合化", "食神受冲"],
        "救应": [
            ("枭神夺食", "财星制枭", "财制枭、食神得用，反成贵格"),
            ("食神制杀过度", "印星化杀", "印化杀转生身，化险为夷"),
        ],
        "desc": "食神温和秀气，主才华、口福。成格主聪慧富贵。",
    },
    "伤官格": {
        "成格": ["伤官佩印", "伤官生财", "伤官配杀（制服）"],
        "破格": ["伤官见官", "伤官无制无化", "伤官被合化"],
        "救应": [
            ("伤官见官", "印星化伤", "印化伤生身，反成贵格"),
            ("伤官无制", "财星泄秀", "财通气、伤化财、富贵双全"),
        ],
        "desc": "伤官聪明而桀骜，最忌见官。成格主才华显达，破格主官非。",
    },
}


def analyze_geju_cheng_bai(chart: Dict[str, Any], pattern_name: str) -> Dict[str, Any]:
    """
    分析格局的成败救应。
    """
    info = GE_JU_CHENG_BAI.get(pattern_name)
    if not info and pattern_name in ("建禄格", "月刃格", "月劫格"):
        info = {"成格": [], "破格": [], "救应": [], "desc": ""}
    if not info:
        return {"available": False, "pattern": pattern_name}
    
    result = {
        "available": True,
        "pattern": pattern_name,
        "成格条件": info["成格"],
        "破格条件": info["破格"],
        "救应模式": [{"破": b, "救": s, "desc": d} for b, s, d in info["救应"]],
        "总论": info["desc"],
        "source": "《子平真诠·成败救应》",
    }
    if pattern_name == '七杀格':
        from .qisha_conditions import analyze_qisha_conditions
        result['condition_evaluation'] = analyze_qisha_conditions(chart)
        result['source'] = '《子平真诠》论用神、论用神成败救应、论偏官格（1926年本）'
    else:
        from .geju_conditions import analyze_geju_conditions
        result['condition_evaluation'] = analyze_geju_conditions(chart, pattern_name)
        # 旧手写摘要存在生克方向错误（如官克印、印克财），不再作为本盘判断。
        evaluation = result['condition_evaluation']
        result['成格条件'] = [r['route'] for r in evaluation.get('route_checks', [])]
        result['破格条件'] = list(dict.fromkeys(
            c['condition'] for r in evaluation.get('route_checks', [])
            for c in r.get('counter_checks', []) if c['matched']))
        result['救应模式'] = []
        result['总论'] = evaluation.get('summary', '')
        result['source'] = '《子平真诠·论用神成败救应》（1926年本）逐路线结构核验'
    return result

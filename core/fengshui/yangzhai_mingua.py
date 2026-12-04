"""
core/fengshui/yangzhai_mingua.py
================================
阳宅·命卦匹配（人宅相配 — 八宅明镜之命根）。

原阳宅三要只断「门主灶」内部和谐与东西四纯度，却不问「此宅是否配主人命卦」。
然《八宅明镜》之核心正在「东四命住东四宅、西四命住西四宅」，及门、主、灶是否
落于主人之四吉方（生气·天医·延年·伏位）抑或四凶方（绝命·五鬼·六煞·祸害）。
本模块补此命根：据生年性别定主人命卦，配宅卦、并断门主灶各落主人游年之吉凶。
"""
from __future__ import annotations
from typing import Dict, Any, Optional

from core.fengshui.calculator import calculate_ming_gua, get_ming_gua_group
from core.fengshui.yangzhai_sanyao import _younian_between, YOUNIAN_STAR, JI_STARS, XIONG_STARS

# 命卦数字 → 卦名（5 寄坤/艮，依性别已在 calculate_ming_gua 处理，此处兜底寄坤）
_NUM_GUA = {1: "坎", 2: "坤", 3: "震", 4: "巽", 6: "乾", 7: "兑", 8: "艮", 9: "离"}
_EAST4 = {"坎", "离", "震", "巽"}


def _pos_younian(ming_gua_name: str, pos_gua: str) -> Dict[str, str]:
    if not pos_gua or not ming_gua_name:
        return {}
    star = _younian_between(ming_gua_name, pos_gua)
    info = YOUNIAN_STAR.get(star, {})
    return {
        "younian": star,
        "jiuxing": info.get("jiuxing", ""),
        "level": info.get("level", ""),
        "ji_xiong": "吉" if star in JI_STARS else ("凶" if star in XIONG_STARS else "平"),
    }


def analyze_mingua_match(men: Dict[str, Any], zhu: Dict[str, Any], zao: Dict[str, Any],
                         birth_year: Optional[int], gender: Optional[str]) -> Dict[str, Any]:
    if not birth_year:
        return {"available": False}

    g = (gender or "male").lower()
    g = "male" if g in ("male", "男", "m", "1") else "female"
    num = calculate_ming_gua(birth_year, g)
    ming_gua = _NUM_GUA.get(num, "坤")
    ming_group = get_ming_gua_group(num)            # 东四命/西四命
    ming_dong = ming_gua in _EAST4

    house_group = men.get("group", "")              # 东四卦/西四卦（以门卦定宅）
    house_dong = "东四" in house_group

    compatible = (ming_dong == house_dong)

    men_yn = _pos_younian(ming_gua, men.get("gua", ""))
    zhu_yn = _pos_younian(ming_gua, zhu.get("gua", ""))
    zao_yn = _pos_younian(ming_gua, zao.get("gua", ""))

    n_ji = sum(1 for x in (men_yn, zhu_yn, zao_yn) if x.get("ji_xiong") == "吉")
    n_xiong = sum(1 for x in (men_yn, zhu_yn, zao_yn) if x.get("ji_xiong") == "凶")

    # 同异组和三个实际游年分别保存，不允许“两吉抵一凶”的数量补偿。
    match_level, match_q = ("命与门卦同组" if compatible else "命与门卦异组"), "中"
    summary = (f"主人{ming_gua}命（{ming_group}）；门{men.get('gua', '')}、主{zhu.get('gua', '')}、灶{zao.get('gua', '')}。"
               f"命起游年：门为{men_yn.get('younian', '未定位')}，主为{zhu_yn.get('younian', '未定位')}，"
               f"灶为{zao_yn.get('younian', '未定位')}。{match_level}；"
               "命卦、门主灶与形势分别核验，不以方位标签数量判断是否应搬家。")

    return {
        "available": True,
        "ming_gua": ming_gua,
        "ming_num": num,
        "ming_group": ming_group,
        "house_group": house_group,
        "compatible": compatible,
        "match_level": match_level,
        "match_quality": match_q,
        "men_younian": men_yn,
        "zhu_younian": zhu_yn,
        "zao_younian": zao_yn,
        "ji_count": n_ji,
        "xiong_count": n_xiong,
        "summary": summary,
        "diagnostic_only": True,
        "methodology": {"year_boundary": "仅给出生年份；未核立春前后。结果以调用方提供的年为准。",
                        "source": "《八宅明镜》上卷生命福元；命起游年与门起游年分别计算",
                        "aggregation": "不计综合吉凶分，不用同组覆盖任何异位"},
        "classical": "传统生命福元与大游年之法的结构记录；此段为现代说明，不作古籍原文引句。",
    }

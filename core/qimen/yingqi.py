"""奇门应期条件：先定取用及盘层，逐支核冲、刑、合、旬空、墓。
《奇门法窍》卷二论应期、卷四论应远近断法的明列支例；
不把宫位吉凶分数改名为旺衰，也不将所有宫支都当作空亡或墓支。
"""
from __future__ import annotations
from typing import Dict, Any
from core.qimen.palace_layers import GONG_DIZHI
from core.qimen.classical_states import SIX_JIA

SOURCE = {
    "work": "奇门法窍", "chapter": "卷二·论应期；卷四·论应远近断法、论旬空法、论冲合断法",
    "url": "https://nhqhblog.tech/wp-content/uploads/2025/03/%E5%A5%87%E9%97%A8%E6%B3%95%E7%AA%8D-%E9%94%A1%E5%AD%9F%E7%88%B6%E5%AD%90.pdf",
    "printed_pages": [39, 68, 69],
    "verification": "公开全文电子转录对读；原刻影印、异文未完成校勘",
    "quote": "先定其支，后配其干",
    "plain": "先由实际刑冲合空等条件推支，再配干；事情远近和星门衰旺另核，不由吉凶标签决定近日或远年。",
}
# 六冲
_CHONG: Dict[str, str] = {
    "子": "午", "午": "子", "丑": "未", "未": "丑", "寅": "申", "申": "寅",
    "卯": "酉", "酉": "卯", "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳",
}
# 地支 → 农历月
ZHI_MONTH: Dict[str, str] = {
    "寅": "正月", "卯": "二月", "辰": "三月", "巳": "四月", "午": "五月", "未": "六月",
    "申": "七月", "酉": "八月", "戌": "九月", "亥": "十月", "子": "十一月", "丑": "十二月",
}
# 地支 → 时辰
ZHI_HOUR: Dict[str, str] = {
    "子": "子时(23-1)", "丑": "丑时(1-3)", "寅": "寅时(3-5)", "卯": "卯时(5-7)",
    "辰": "辰时(7-9)", "巳": "巳时(9-11)", "午": "午时(11-13)", "未": "未时(13-15)",
    "申": "申时(15-17)", "酉": "酉时(17-19)", "戌": "戌时(19-21)", "亥": "亥时(21-23)",
}


_HE = dict(zip("子丑寅亥卯戌辰酉巳申午未", "丑子亥寅戌卯酉辰申巳未午"))
# 本章明列相刑取合三例，不把所有刑位表自动当作应期完整方法。
_CHAPTER_XING = {"戌": "未", "子": "卯", "寅": "巳"}
_SANQI_MU = {"乙": "未", "丙": "戌", "丁": "丑"}


def _zhi_times(zhi):
    return f"{zhi}（月建{zhi}；{ZHI_HOUR.get(zhi, '')}）"


def _palace_yingqi(layout: Dict[str, Any], role: str, symbol: str, palace_name: str) -> Dict[str, Any]:
    palace = next((p for p in layout.get("palaces", []) if p.get("palace_name") == palace_name), None)
    if not palace:
        return {"role": role, "palace": palace_name, "yingqi": "用神未定位，不推定应期。",
                "far_near": "时限未定", "candidates": [], "established": False}
    zhis = GONG_DIZHI.get(palace_name, [])
    layer = palace.get("layers") or {}
    flags = {f.get("type") for f in layer.get("flags", [])}
    actual_void = [z for z in zhis if z in (layout.get("layer_summary") or {}).get("xunkong", [])]
    candidates, unresolved = [], ["配干、所问事情实际远近及星门时令尚须合参；不保证事件会发生"]
    def add(rule, branches, facts):
        if branches:
            candidates.append({"rule": rule, "branches": list(dict.fromkeys(branches)), "facts": facts,
                               "established": None, "source": SOURCE})
    # 空与墓并存时均保留，不能一个 elif 抹掉另一个条件。
    if "空亡" in flags:
        add("实际空支填实/出旬候选", actual_void, {"palace_branches": zhis, "void_branches": actual_void})
        if not actual_void:
            unresolved.append("只有空亡标签、没有实际旬空支，不能把本宫全部地支当作空")
    if "入墓" in flags:
        mu = _SANQI_MU.get(palace.get("tian_pan"))
        if mu and mu in zhis:
            add("三奇入墓冲墓开库候选", [_CHONG[mu]], {"stem": palace.get("tian_pan"), "tomb_branch": mu})
        else:
            unresolved.append("此项非已核三奇墓支，不借本宫另一个支生成冲墓日期")
    if role == "值符宫":
        jia = SIX_JIA.get(palace.get("tian_pan"))
        if jia:
            branch = jia[1]
            if _CHONG[branch] in zhis:
                add("本章值符相冲取合例", [_HE[branch]], {"six_jia": jia, "palace_branches": zhis})
            elif _CHAPTER_XING.get(branch) in zhis:
                add("本章值符相刑取合例", [_HE[branch]], {"six_jia": jia, "palace_branches": zhis})
            elif _HE[branch] in zhis:
                add("逢合寻冲候选", [_CHONG[branch]], {"six_jia": jia, "palace_branches": zhis})
            else:
                unresolved.append("未命中本章明列冲刑合例；须继续核星门生克，不以宫支直接定期")
        else:
            unresolved.append("值符所带六仪未定位，不能凭值符星名补造六甲")
    far = "时限未定——须合事情远近、星门奇仪衰旺，不能以吉宫定近日、凶宫定远年"
    text = "；".join(c["rule"] + "：" + "、".join(_zhi_times(z) for z in c["branches"]) for c in candidates)
    if not text:
        text = "本宫纳支" + "、".join(zhis) + "仅作位置记录，尚不足以落定应期"
    return {"role": role, "symbol": symbol, "palace": palace_name, "quality": "条件合参",
            "flags": sorted(f for f in flags if f), "far_near": far, "yingqi": text + "；" + far,
            "candidates": candidates, "unresolved_conditions": unresolved, "established": False,
            "source": SOURCE, "score_decides": False}


def analyze_yingqi(layout: Dict[str, Any]) -> Dict[str, Any]:
    ys = layout.get("yongshen_palaces") or {}
    if not ys.get("items"):
        from core.qimen.yongshen import analyze_yongshen_palaces
        ys = analyze_yongshen_palaces(layout)
    if not ys.get("items"):
        return {"success": False, "error": "用神宫未定，应期无从推算。", "rows": []}
    order = {"值符宫": 0, "值使宫": 1, "日干宫": 2, "时干宫": 3, "年命宫": 4}
    rows = [_palace_yingqi(layout, it["role"], it.get("symbol", ""), it["palace"])
            for it in sorted(ys["items"], key=lambda x: order.get(x["role"], 9))]
    method = "《奇门法窍》以符使分先后；本盘仅核明列支例与空墓条件，不冒称先后日期、年/月/日/时已经定准。"
    result = {"success": True, "rows": rows, "summary": method, "method": method, "source": SOURCE,
              "diagnostic_only": True, "established": False,
              "limitations": ["卷二与卷四措辞异文保留；飞盘与转盘用例需分法复核",
                             "未纳入完整问题时限与配干裁决，不输出某日必发生的结论"]}
    layout["yingqi"] = result
    return result

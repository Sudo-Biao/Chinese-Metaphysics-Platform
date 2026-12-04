"""《协纪辨方书》卷十月破条的用事及同临分支，不以分数抵消。

依据连续月破条及按语，兼核卷十一用事。公开电子本未作本轮影印校勘。
这里只判此条，不把“本条不忌”当作整日可用；德合输入也必须注明口径。
"""
from core.constants import LIUCHONG

SOURCE = {
    "work": "钦定协纪辨方书", "chapter": "卷十·月破（含按语）；卷十一·用事",
    "url": "https://zh.wikisource.org/zh-hant/欽定協紀辨方書_(四庫全書本)/卷10",
    "status": "electronic_full_section_not_scan_collated",
    "section_record": "knowledge/corpus/date_month_break_source.json",
}

# Exact project purposes, not keyword substrings. 祭祀、祈福以及破土、破屋
# are distinct activities in the source and must not be merged.
FORBIDDEN = {"婚嫁", "订婚", "开业", "动土", "搬家", "入宅", "出行", "签约",
             "安床", "剃胎发", "破土", "修造", "安葬", "祈福", "求嗣", "上任", "纳财", "交易"}
EXEMPT = {"祭祀", "求医", "解除", "沐浴", "扫舍宇", "平治道涂", "破屋坏垣",
          "入学", "覃恩", "肆赦", "施恩惠", "恤孤惸", "行惠爱", "雪冤枉", "缓刑狱",
          "捕捉", "畋猎", "取鱼"}
RESTRICTED_WITH_DE = {"求医", "解除", "破屋坏垣"}
FOUR_DE = {"天德", "月德", "天德合", "月德合"}


def month_break_condition(purpose, month_branch, day_ganzhi, deities=(), *, deities_confirmed=False):
    result = {"source": dict(SOURCE), "purpose": purpose, "month_branch": month_branch,
              "day_ganzhi": day_ganzhi, "status": "not_applicable", "rejects_purpose": False,
              "establishes_auspicious_day": False, "deities_confirmed": deities_confirmed,
              "deities_observed": sorted(FOUR_DE.intersection(deities)), "conditions": [],
              "note": "本条未见月破；不代表其他宜忌已解。"}
    if len(day_ganzhi) != 2 or month_branch not in LIUCHONG:
        result.update(status="unresolved", rejects_purpose=None, note="缺少有效月支或日干支，不能判断月破。")
        return result
    if LIUCHONG[month_branch] != day_ganzhi[-1]:
        return result
    special = {( "巳", "癸亥"), ("亥", "丁巳"), ("未", "癸丑"), ("丑", "丁未")}
    if month_branch in ("卯", "酉") or (month_branch, day_ganzhi) in special:
        condition = "月破兼灾煞月厌" if month_branch in ("卯", "酉") else "阴阳交破或阳破阴冲"
        result.update(status="reject", rejects_purpose=True, conditions=[condition],
                      note=condition + "：本条明确诸事皆忌，德合不能覆盖。")
    elif purpose in FORBIDDEN:
        result.update(status="reject", rejects_purpose=True, conditions=["月破明列本事忌项"],
                      note="月破条明列本事为忌，与天德、月德及德合并仍忌；不是所有用事一律忌。")
    elif purpose not in EXEMPT:
        result.update(status="unresolved", rejects_purpose=None,
                      note="尚未把该用事对应到月破条的专宜忌，不借相似活动替代。")
    elif month_branch in ("子", "午", "未", "申"):
        result["conditions"] = ["月破兼灾煞或月刑"]
        if purpose in RESTRICTED_WITH_DE:
            result.update(status="reject", rejects_purpose=True,
                          note="此同临分支即使有德合，仍忌解除、求医、破屋坏垣等所列事项。")
        elif not deities_confirmed:
            result.update(status="unresolved", rejects_purpose=None,
                          note="此同临分支须核确切德合；当前日历神煞表未独立按本条月令复算，不能自动视为已解。")
        elif set(result["deities_observed"]) & {"月德", "天德合", "月德合"}:
            result.update(status="not_vetoed_by_this_rule", rejects_purpose=False,
                          note="同临德合，本条不忌此事；仍须其他本事宜用条件，不等于已选成吉日。")
        else:
            result.update(status="reject", rejects_purpose=True,
                          note="此同临分支未见德合，本条仍列诸事皆忌。")
    else:
        result.update(status="not_vetoed_by_this_rule", rejects_purpose=False,
                      note="此事在月破条不忌范围；仍须有本事宜用之神及其余条件，不由不忌直接推宜。")
    return result

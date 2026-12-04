"""
core/date_selection/selector.py  — v3 powered by lunar-python (6tail)
=======================================================================
Uses lunar-python almanac records plus independently sourced condition rules:
  * 每日宜忌  (getDayYi / getDayJi)
  * 吉神/凶煞 (getDayJiShen / getDayXiongSha)
  * 黄道黑道  (getDayTianShen / getDayTianShenType)
  * 彭祖百忌  (getPengZuGan / getPengZuZhi)
  * 二十八宿  (getXiu / getXiuLuck)
  * 胎神方位  (getDayPositionTai)
  * 吉神方位  (喜/财/福/阳贵/阴贵)
  * 空亡      (getDayXunKong)
  * 节气      (getJieQi)

Frontend data contract (unchanged):
  day (int), officer, star, score (int), reasons (list[str]),
  ganzhi, weekday, huangdao, tiande, yuede,
  is_year_breaker, is_month_breaker, breaker_warning
"""
from __future__ import annotations
from datetime import date, datetime, timedelta
from typing import Dict, List, Any, Optional

from lunar_python import Solar, LunarYear
from core.date_selection.twelve_officers import (
    get_three_killings, OFFICER_DATA, get_day_officer,
)
from .officer_source import officer_condition, source_sections as officer_sources

WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

# ─────────────────────────────────────────────────────────────
# 1. Purpose × Yi/Ji mapping
#    We check if the purpose keyword appears in getDayYi/getDayJi
# ─────────────────────────────────────────────────────────────

PURPOSE_YI_KEYWORDS: Dict[str, List[str]] = {
    "婚嫁":  ["嫁娶", "婚嫁"],
    "开业":  ["开市", "开业"],
    "动土":  ["动土"],
    "搬家":  ["入宅", "移徙"],
    "出行":  ["出行", "远行"],
    "求医":  ["求医", "治病"],
    "祭祀":  ["祭祀"],
    "签约":  ["立券", "交易", "签约"],
    "安床":  ["安床"],
    "剃胎发": ["剃头"],
    "订婚":  ["纳采", "问名", "订盟"],
    "破土":  ["破土"],
    "修造":  ["修造", "动土"],
    "入宅":  ["入宅"],
    "安葬":  ["安葬"],
    "祈福":  ["祈福"],
    "求嗣":  ["求嗣"],
    "上任":  ["赴任", "上官"],
    "纳财":  ["纳财"],
    "交易":  ["交易", "立券"],
}

PURPOSE_JI_KEYWORDS: Dict[str, List[str]] = {
    "婚嫁":  ["嫁娶"],
    "开业":  ["开市"],
    "动土":  ["动土"],
    "搬家":  ["入宅"],
    "出行":  ["出行"],
    "求医":  ["求医"],
    "祭祀":  ["祭祀"],
    "签约":  ["立券", "交易"],
    "安床":  ["安床"],
    "剃胎发": ["剃头"],
    "订婚":  ["纳采", "问名", "订盟"],
    "破土":  ["破土"],
    "修造":  ["修造", "动土"],
    "入宅":  ["入宅", "移徙"],
    "安葬":  ["安葬"],
    "祈福":  ["祈福"],
    "求嗣":  ["求嗣"],
    "上任":  ["赴任", "上官"],
    "纳财":  ["纳财"],
    "交易":  ["交易", "立券"],
}

PURPOSE_ALIASES = {
    "结婚": "婚嫁", "嫁娶": "婚嫁", "婚礼": "婚嫁", "完婚": "婚嫁",
    "迎娶": "婚嫁", "出嫁": "婚嫁", "娶亲": "婚嫁",
    "提亲": "订婚", "定亲": "订婚", "订盟": "订婚",
    "开市": "开业", "开张": "开业", "开工": "开业", "开店": "开业", "营业": "开业",
    "乔迁": "搬家", "迁居": "搬家", "搬迁": "搬家", "移居": "搬家",
    "移徙": "搬家", "入伙": "入宅",
    "下葬": "安葬", "出殡": "安葬", "落葬": "安葬", "葬礼": "安葬",
    "远行": "出行", "旅行": "出行", "出差": "出行", "外出": "出行",
    "看病": "求医", "治病": "求医", "就医": "求医", "手术": "求医",
    "兴工": "动土", "盖房": "修造", "建房": "修造", "装修": "修造",
    "赴任": "上任", "履新": "上任", "就职": "上任",
    "求财": "纳财", "进财": "纳财", "买卖": "交易",
    "立券": "签约",
}

# ─────────────────────────────────────────────────────────────
# 2. Officer calculation via month branch
# ─────────────────────────────────────────────────────────────

_MONTH_TO_DIZHI = ["寅","卯","辰","巳","午","未","申","酉","戌","亥","子","丑"]
_TWELVE_OFFICERS = ["建","除","满","平","定","执","破","危","成","收","开","闭"]
_DIZHI_IDX = {z: i for i, z in enumerate(
    ["子","丑","寅","卯","辰","巳","午","未","申","酉","戌","亥"]
)}

def _get_officer(day_zhi: str, month_zhi: str) -> str:
    return get_day_officer(day_zhi, month_zhi)

def _get_year_zhi(year: int) -> str:
    from core.calendar.ganzhi import ganzhi_from_index
    _, y_zhi = ganzhi_from_index((year - 1984) % 60)
    return y_zhi


_DECISION_RANK = {
    "reject": -1, "avoid": 0, "review": 1, "mixed": 2,
    "candidate": 3, "preferred": 4,
}


def _selection_decision(*, officer_suit: str, in_yi: bool, in_ji: bool,
                        is_year_breaker: bool, is_month_breaker: bool,
                        is_huangdao: bool, xiu_luck: str,
                        has_tiande: bool, has_yuede: bool,
                        month_break_rule: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Build a precedence decision without averaging unlike rule systems.

    月破按卷十完整条的用事与同临条件判断。日支冲太岁的保守过滤仍是
    项目策略；卷三十三“例无制法”的山方段落不能冒充一切用事的日法。
    """
    supports: List[Dict[str, str]] = []
    opposes: List[Dict[str, str]] = []
    if officer_suit == "宜用":
        supports.append({"factor": "建除宜本事", "tier": "purpose_specific"})
    elif officer_suit == "忌用":
        opposes.append({"factor": "建除专条列忌，须核同临制化", "tier": "conditional_purpose_specific"})
    if in_yi:
        supports.append({"factor": "日宜明列本事", "tier": "purpose_specific"})
    if in_ji:
        opposes.append({"factor": "日忌明列本事", "tier": "purpose_specific"})
    if is_huangdao:
        supports.append({"factor": "黄道", "tier": "general"})
    else:
        opposes.append({"factor": "黑道", "tier": "general"})
    if xiu_luck == "吉":
        supports.append({"factor": "宿值吉", "tier": "general"})
    elif xiu_luck == "凶":
        opposes.append({"factor": "宿值凶", "tier": "general"})
    if has_tiande or has_yuede:
        supports.append({"factor": "天月德临值", "tier": "conditional_support"})
    month_veto = (month_break_rule or {}).get("rejects_purpose")
    if is_month_breaker and month_veto is not False:
        opposes.append({"factor": "月破", "tier": "purpose_specific" if month_veto else "major_caution_requires_context"})
    if is_year_breaker:
        opposes.append({"factor": "日支冲太岁", "tier": "engine_conservative_filter"})

    if is_year_breaker:
        eligibility, reason = "reject", "日支冲本年太岁：本引擎保守剔除；卷三十三山方岁破的无制说，不冒称所有用事日法的唯一标准"
    elif is_month_breaker and month_veto is True:
        eligibility, reason = "avoid", month_break_rule["note"]
    elif in_ji:
        eligibility, reason = "review", "原历表本事列忌，须核其采用的月令与具体规则；已核单项不能替代未给出的全套取舍依据"
    elif is_month_breaker and month_veto is not False:
        eligibility, reason = "review", (month_break_rule or {}).get("note", "月破用事、同临条件未提供，不足以等同岁破作无制铁律")
    elif in_yi and officer_suit == "宜用":
        eligibility, reason = "preferred", "建除与日宜对本事同向，且无高优先级否决"
    elif in_yi or officer_suit == "宜用":
        eligibility, reason = "candidate", "至少一项本事专属规则支持，仍须合参其余条件"
    else:
        eligibility, reason = "mixed", "只有通用吉凶或条件相杂，不能称本事专属吉日"
    return {
        "model": "precedence_rule_graph",
        "eligibility": eligibility,
        "rank": _DECISION_RANK[eligibility],
        "reason": reason,
        "supports": supports,
        "opposes": opposes,
        "canonical_single_standard": False,
        "month_break_condition": month_break_rule,
        "year_break_filter_is_project_policy": True,
        "evidence_rule_ids": [
            "date-xieji-reject-unconditional-formulas",
            "date-xieji-weigh-strength-and-interaction",
            "date-xieji-year-break-no-remedy",
        ],
    }

# ─────────────────────────────────────────────────────────────
# 3. Build a single day record
# ─────────────────────────────────────────────────────────────

def _build_day(
    d: date,
    purpose: str,
    month: int,
    month_zhi: str,
    year: int,
    year_zhi: str,
    birth_zhi: Optional[str],
) -> Dict[str, Any]:
    from lunar_python import Solar as LSolar
    from core.constants import LIUCHONG, LIUHE
    purpose_key = PURPOSE_ALIASES.get(purpose, purpose)

    sol = LSolar.fromYmd(d.year, d.month, d.day)
    lun = sol.getLunar()

    # ── GanZhi ─────────────────────────────────────────────
    ganzhi  = lun.getDayInGanZhi()
    day_gan = lun.getDayGan()
    day_zhi = lun.getDayZhi()

    # ── 天神 黄道/黑道 ─────────────────────────────────────
    tian_shen      = lun.getDayTianShen()
    tian_shen_type = lun.getDayTianShenType()   # "黄道" | "黑道"
    tian_shen_luck = lun.getDayTianShenLuck()   # "吉" | "凶"
    is_huangdao    = (tian_shen_type == "黄道")

    # ── 宜忌 ───────────────────────────────────────────────
    yi_list  = lun.getDayYi()    # list[str]
    ji_list  = lun.getDayJi()    # list[str]
    ji_shen  = lun.getDayJiShen()   # 吉神 list
    xiong_sha = lun.getDayXiongSha()  # 凶煞 list

    # ── 彭祖百忌 ───────────────────────────────────────────
    peng_zu_gan = lun.getPengZuGan()
    peng_zu_zhi = lun.getPengZuZhi()

    # ── 二十八宿 ───────────────────────────────────────────
    xiu        = lun.getXiu()
    xiu_luck   = lun.getXiuLuck()   # "吉" | "凶" | "平"

    # ── 胎神/吉神方位 ──────────────────────────────────────
    tai_shen    = lun.getDayPositionTai()
    xi_shen     = lun.getDayPositionXiDesc()
    cai_shen    = lun.getDayPositionCaiDesc()
    fu_shen     = lun.getDayPositionFuDesc()
    yang_gui    = lun.getDayPositionYangGuiDesc()

    # ── 空亡 冲 ────────────────────────────────────────────
    xun_kong    = lun.getDayXunKong()
    chong_desc  = lun.getDayChongDesc()
    jie_qi      = lun.getJieQi()

    # ── 纳音 ────────────────────────────────────────────────
    nayin = lun.getDayNaYin()

    # ── 建除十二神 ─────────────────────────────────────────
    officer = _get_officer(day_zhi, month_zhi)
    officer_data = OFFICER_DATA.get(officer, {})
    officer_nature = officer_data.get("nature", "中")
    officer_detail = officer_data.get("detail", "")

    # 从完整用事专条取同日条目；忌项继续交给制化层，绝非简表硬否决。
    officer_rule = officer_condition(officer, purpose_key)
    officer_suit = officer_rule['suitability']

    # ── 岁破/月破 ──────────────────────────────────────────
    year_break_zhi  = LIUCHONG.get(year_zhi, "")
    month_break_zhi = LIUCHONG.get(month_zhi, "")
    is_yb = (day_zhi == year_break_zhi)
    is_mb = (day_zhi == month_break_zhi)

    # 月家四德独立取节气月建，不将黄道天德或历表不同月令混入。
    from .four_de import calculate_four_de, reconcile_calendar_deities
    calendar_ji_shen = list(ji_shen)
    four_de = calculate_four_de(month_zhi, ganzhi, calendar_ji_shen)
    ji_shen = reconcile_calendar_deities(calendar_ji_shen, four_de)
    from .pardon_wish import calculate_pardon_wish
    pardon_wish = calculate_pardon_wish(month_zhi, ganzhi, calendar_ji_shen)
    ji_shen = list(dict.fromkeys([n for n in ji_shen if n not in ('天赦', '天愿')] + pardon_wish['day_matches']))
    has_tiande = '天德' in four_de['day_matches']
    has_yuede = '月德' in four_de['day_matches']

    # ── 生辰相冲/六合 ──────────────────────────────────────
    birth_clash = bool(birth_zhi and LIUCHONG.get(day_zhi) == birth_zhi)
    birth_he    = bool(birth_zhi and LIUHE.get(day_zhi)    == birth_zhi)

    # ── Purpose宜忌 from lunar-python data ─────────────────
    purpose_yi_kws = PURPOSE_YI_KEYWORDS.get(purpose_key, [])
    purpose_ji_kws = PURPOSE_JI_KEYWORDS.get(purpose_key, [])
    in_yi = any(kw in yi_list for kw in purpose_yi_kws)
    in_ji = any(kw in ji_list for kw in purpose_ji_kws)

    # ── Scoring ────────────────────────────────────────────
    score = 0

    # 建除神 (most important)
    if officer_suit == "宜用":   score += 3
    elif officer_suit == "忌用": score -= 3
    else:                        score += 0

    # 黄道黑道
    if is_huangdao:  score += 2
    else:            score -= 1

    # 天德/月德
    if has_tiande: score += 2
    if has_yuede:  score += 1

    # 老黄历宜忌
    if in_yi: score += 2
    if in_ji: score -= 2

    # 二十八宿
    if xiu_luck == "吉":   score += 1
    elif xiu_luck == "凶": score -= 1

    # 岁破/月破 (hard penalties)
    if is_yb: score -= 4
    if is_mb: score -= 3

    # 生辰
    if birth_clash: score -= 2
    if birth_he:    score += 1

    from core.date_selection.month_break import month_break_condition
    month_rule = month_break_condition(purpose_key, month_zhi, ganzhi, four_de['day_matches'],
                                      deities_confirmed=four_de['confirmed'])
    decision = _selection_decision(
        officer_suit=officer_suit, in_yi=in_yi, in_ji=in_ji,
        is_year_breaker=is_yb, is_month_breaker=is_mb,
        is_huangdao=is_huangdao, xiu_luck=xiu_luck,
        has_tiande=has_tiande, has_yuede=has_yuede,
        month_break_rule=month_rule,
    )

    # ── Reasons ────────────────────────────────────────────
    reasons: List[str] = []

    # 1. 建除神
    reasons.append(f"{officer}日 — {officer_rule['note']}")

    # 2. 黄道/黑道
    if is_huangdao:
        reasons.append(f"历表黄道「{tian_shen}」临，吉神记录（四德已独立复算）：{'、'.join(ji_shen) if ji_shen else '未列'}；本事宜忌另核")
    else:
        reasons.append(f"历表黑道「{tian_shen}」，凶煞记录：{'、'.join(xiong_sha) if xiong_sha else '未列'}；不以单一标签裁决本事")

    # 3. 老黄历宜忌
    if yi_list:
        reasons.append(f"老黄历宜：{'、'.join(yi_list[:5])}")
    if ji_list:
        reasons.append(f"老黄历忌：{'、'.join(ji_list[:4])}")

    # 4. 彭祖百忌
    reasons.append(f"彭祖百忌 — {peng_zu_gan}；{peng_zu_zhi}")

    # 5. 天德/月德
    if has_tiande and has_yuede:
        reasons.append("天德月德双贵临日，为条件性助力；仍须检查克冲刑破及本事专忌")
    elif has_tiande:
        reasons.append("天德贵神临日，为助吉条件，不单独覆盖本事专忌")
    elif has_yuede:
        reasons.append("月德贵神临日")

    # 6. 岁破/月破
    if is_yb:
        reasons.append(f"⚠ 日支冲太岁{year_zhi}，按项目保守策略剔除；不可用山方岁破原文直接证明全部用事的日法")
    if is_mb:
        reasons.append(f"月破（冲月建{month_zhi}）：{month_rule['note']}")

    # 7. 二十八宿
    reasons.append(f"{xiu_luck}宿「{xiu}」值日，冲{chong_desc}，空亡{xun_kong}")

    # 8. 节气提示
    if jie_qi:
        reasons.append(f"今日节气：{jie_qi}")

    # 9. 胎神 + 吉神方位
    reasons.append(f"喜神{xi_shen}，财神{cai_shen}，福神{fu_shen}，阳贵{yang_gui}")
    if tai_shen:
        reasons.append(f"历表民俗记录：胎神占{tai_shen}；不是孕期医疗或实际活动禁令")

    # 10. 生辰
    if birth_clash:
        reasons.append(f"日支{day_zhi}与所填生日支{birth_zhi}相冲，须合本事及完整命局；不是只按生日支判个人不宜")
    elif birth_he:
        reasons.append(f"日支{day_zhi}与所填生日支{birth_zhi}六合；合的实际作用另核，不自动升级本事推荐")

    breaker_warning = ""
    if is_yb or is_mb:
        parts = []
        if is_yb: parts.append("岁破，冲太岁")
        if is_mb: parts.append("月破，按本事及同临条件判断")
        breaker_warning = "⚠ " + "；".join(parts)

    return {
        "day":             d.day,
        "date":            d.isoformat(),
        "weekday":         WEEKDAYS[d.weekday()],
        "ganzhi":          ganzhi,
        "year_zhi":        year_zhi,
        "solar_year":      year,
        # Expose the existing _build_day input; this does not alter any rule,
        # score, selection decision, or candidate ordering.
        "month_zhi":       month_zhi,
        "month_sample_time": d.isoformat() + "T00:00:00+08:00",
        "nayin":           nayin,
        "officer":         officer,
        "officer_nature":  officer_nature,
        "officer_detail":  officer_detail,
        "officer_condition": officer_rule,
        "star":            xiu,
        "star_nature":     xiu_luck,
        "score":           score,
        "diagnostic_score": score,
        "selection_decision": decision,
        "reasons":         reasons,
        "huangdao":        is_huangdao,
        "day_god":         tian_shen,
        "day_god_type":    tian_shen_type,
        "ji_shen":         ji_shen,
        "calendar_ji_shen": calendar_ji_shen,
        "four_de":         four_de,
        "pardon_wish":     pardon_wish,
        "xiong_sha":       xiong_sha,
        "yi":              yi_list,
        "ji":              ji_list,
        "peng_zu_gan":     peng_zu_gan,
        "peng_zu_zhi":     peng_zu_zhi,
        "tai_shen":        tai_shen,
        "xi_shen":         xi_shen,
        "cai_shen":        cai_shen,
        "fu_shen":         fu_shen,
        "yang_gui":        yang_gui,
        "xun_kong":        xun_kong,
        "chong":           chong_desc,
        "jie_qi":          jie_qi,
        "tiande":          has_tiande,
        "yuede":           has_yuede,
        "is_year_breaker": is_yb,
        "is_month_breaker": is_mb,
        "breaker_warning": breaker_warning,
        "notes": (
            f"{ganzhi}日{tian_shen_type}"
            f"{'【天德】' if has_tiande else ''}"
            f"{'【月德】' if has_yuede else ''}"
            f"{'【岁破】' if is_yb else ''}"
            f"{'【月破】' if is_mb else ''}"
            f"{'（节气：'+jie_qi+'）' if jie_qi else ''}"
        ),
    }

# ─────────────────────────────────────────────────────────────
# 4. Public API
# ─────────────────────────────────────────────────────────────

def select_dates(
    purpose: str,
    year: int,
    month: int,
    birth_year: Optional[int] = None,
    birth_month: Optional[int] = None,
    birth_day: Optional[int] = None,
) -> Dict[str, Any]:
    # 月支（月建）一律走历法底座（节气月支），杜绝自造转换。
    # 旧法 _MONTH_TO_DIZHI[(month-1)%12] 以日历月号当农历月，于公历月则错。
    def _solar_month_zhi(dt) -> str:
        from core.calendar.solar_terms import month_dizhi_at
        from datetime import datetime as _dtm
        return month_dizhi_at(_dtm(dt.year, dt.month, dt.day))

    from core.calendar.ganzhi import solar_year_number_at, year_ganzhi_at

    birth_zhi: Optional[str] = None
    if birth_year and birth_month and birth_day:
        try:
            from core.calendar.ganzhi import ganzhi_from_index, _REF_DATE, _REF_DAY_IDX
            from datetime import date as _date
            bd = _date(birth_year, birth_month, birth_day)
            bd_delta = (bd - _REF_DATE).days
            _, birth_zhi = ganzhi_from_index((_REF_DAY_IDX + bd_delta) % 60)
        except Exception:
            pass

    start = date(year, month, 1)
    end   = date(year, month + 1, 1) if month < 12 else date(year + 1, 1, 1)

    # 代表月支（输出用）：取月中之日的节气月支
    mid = date(year, month, 15)
    month_zhi = _solar_month_zhi(mid)
    year_zhi = year_ganzhi_at(datetime(year, month, 15))[1]

    all_days: List[Dict[str, Any]] = []
    d = start
    while d < end:
        day_month_zhi = _solar_month_zhi(d)   # 逐日月建（节气处转）
        sample = datetime(d.year,d.month,d.day)
        day_solar_year = solar_year_number_at(sample)
        day_year_zhi = year_ganzhi_at(sample)[1]
        rec = _build_day(d, purpose, month, day_month_zhi, day_solar_year, day_year_zhi, birth_zhi)
        from .calendar_conditions import apply_calendar_conditions
        apply_calendar_conditions(rec,purpose)
        all_days.append(rec)
        d += timedelta(days=1)

    # 先走规则优先级，同级按日期展示；工程分不决定推荐顺序。
    auspicious = [
        x for x in all_days
        if x["selection_decision"]["eligibility"] in ("preferred", "candidate")
    ]
    inauspicious = [
        x for x in all_days
        if x["selection_decision"]["eligibility"] in ("reject", "avoid")
    ]
    best_days = sorted(
        auspicious,
        key=lambda x: (-x["selection_decision"]["rank"], x["date"]),
    )[:3]

    year_segments = []
    for day in all_days:
        if not year_segments or year_segments[-1]['solar_year'] != day['solar_year']:
            year_segments.append({'solar_year': day['solar_year'], 'year_zhi':day['year_zhi'],
                'start_date':day['date'], 'end_date':day['date'],
                'three_killings':get_three_killings(day['solar_year'])})
        else:
            year_segments[-1]['end_date'] = day['date']
    three_killings_str = '；'.join(
        f"{s['start_date']}—{s['end_date']}零点采样：{s['three_killings']['desc']}"
        for s in year_segments)

    # Get solar terms this month（节气名一律走历法底座 solar_term_on，杜绝自造索引对齐）
    try:
        from core.calendar.solar_terms import solar_term_on
        from datetime import date as _date2, timedelta as _td2, datetime as _dtm2
        month_jieqi = []
        dd = _date2(year, month, 1)
        _end = _date2(year, month + 1, 1) if month < 12 else _date2(year + 1, 1, 1)
        while dd < _end:
            jq = solar_term_on(_dtm2(dd.year, dd.month, dd.day))
            if jq:
                month_jieqi.append(f"{jq} {dd.isoformat()}")
            dd += _td2(days=1)
    except Exception:
        month_jieqi = []

    from .four_de import source_sections
    result = {
        "purpose":           purpose,
        "month_summary":     f"{year}年{month}月 · {purpose}择日（老黄历 lunar-python 驱动）",
        "auspicious_days":   auspicious,
        "best_days":         best_days,
        "inauspicious_days": inauspicious,
        "all_days":          all_days,
        "three_killings":    three_killings_str,
        "month_jieqi":       month_jieqi,
        "year_zhi":          year_zhi,
        "year_zhi_segments": year_segments,
        "month_zhi":         month_zhi,
        "methodology": {
            "officers": officer_sources(),
            "four_de": source_sections(),
            "calendar": "节气月支按实际交节时刻计算；本月日表逐日取UTC+8零点采样，不代表当天全部时段",
            "year_boundary": "本项目采用立春节令年。年支、日支冲太岁过滤与年三煞均按逐日采样重算；跨立春月份分段，不用公历年份覆盖整月。",
            "purpose_scope": {
                "requested": purpose, "canonical": PURPOSE_ALIASES.get(purpose, purpose),
                "directional_sha_is_separate": True,
                "note": "年三煞方位属于山方核查，涉及修造、动土、造葬等具体空间事项时另核；不能直接变成婚嫁等全部用事必须提交坐向的要求。月家择日神煞与年三煞山方不是同一层。",
            },
            "calendar_source": "lunar-python + 项目历法公共层",
            "ranking": "规则优先级：日支冲太岁保守过滤→月破具体分支及本事专忌→缺条件复核→本事专宜；同级按日期展示，不用工程分定优劣",
            "canonical_single_standard": False,
            "evidence_rule_ids": [
                "date-xieji-reject-unconditional-formulas",
                "date-xieji-weigh-strength-and-interaction",
                "date-xieji-year-break-no-remedy",
                "date-xieji-other-sha-control",
            ],
            "limitations": [
                "兼容分值只作旧数据诊断，不参与最终候选排序，不代表古法轻重制化",
                "山方制化只在涉及相应空间事项时另核，不向所有用事一律索要坐向",
                "天德、月德及德合已按节气月建独立复算；四仲月的天德是方卦，不冒充天德日。其他神煞仍含历表记录，全部情力制化尚未完成",
            ],
        },
    }
    # 所有消费者（含奇门联合择时）都拿同一完整裁决，不能只在 HTTP
    # 包装层补制化，让内部函数仍返回旧简化结果。
    from .shensha_meanings import synthesize_shensha_for_purpose
    from .grade_conditions import reconcile_grade_conditions
    from .purpose_source import reconcile_activity_conditions
    for day in all_days:
        clause = synthesize_shensha_for_purpose(day['ji_shen'], day['xiong_sha'], purpose, day=day)
        day['shensha_purpose'] = clause
        day['shensha_annotated'] = clause['shensha_annotated']
    reconcile_grade_conditions(result)
    reconcile_activity_conditions(result)
    return result

"""项目内日课聚合器。

历法事实只取自项目锁定的 lunar_python 依赖；规则说明只引用项目内规则库。
瑞兽和部分题签属于编辑设计层，会在返回值中明确披露，不能冒充古籍规则或
历法事实。
"""
from datetime import date
from typing import Dict, Any, Optional

# 地支→瑞兽属于项目编辑意象，不是传统历法规则。
EDITORIAL_RUISHOU = {
    "子":("玄武灵龟","ruishou_zi"),  "丑":("麒麟仁兽","ruishou_chou"),
    "寅":("白虎威兽","ruishou_yin"),  "卯":("青龙瑞兽","ruishou_mao"),
    "辰":("应龙云兽","ruishou_chen"), "巳":("腾蛇灵蛇","ruishou_si"),
    "午":("朱雀凤凰","ruishou_wu"),   "未":("獬豸正兽","ruishou_wei"),
    "申":("白猿智兽","ruishou_shen"), "酉":("金凤吉禽","ruishou_you"),
    "戌":("天狗守兽","ruishou_xu"),   "亥":("天猪福兽","ruishou_hai"),
}

# 日干题签：前两条为项目收录的《周易》原文，其余为项目编辑文案。
DAY_GAN_CAPTIONS = {
    "甲": {"text":"大哉乾元，万物资始", "source":"《周易·乾·彖传》", "status":"classical_quote"},
    "乙": {"text":"地势坤，君子以厚德载物", "source":"《周易·坤·象传》", "status":"classical_quote"},
    "丙": {"text":"日出东方，光照万里", "source":"项目编辑文案", "status":"editorial"},
    "丁": {"text":"灯烛辉映，温润如玉", "source":"项目编辑文案", "status":"editorial"},
    "戊": {"text":"大地承载，厚重安稳", "source":"项目编辑文案", "status":"editorial"},
    "己": {"text":"田园沃土，孕育万物", "source":"项目编辑文案", "status":"editorial"},
    "庚": {"text":"秋风肃杀，金石为开", "source":"项目编辑文案", "status":"editorial"},
    "辛": {"text":"珠玉含光，辛金清贵", "source":"项目编辑文案", "status":"editorial"},
    "壬": {"text":"江河奔流，浩荡无边", "source":"项目编辑文案", "status":"editorial"},
    "癸": {"text":"雨露滋润，润物无声", "source":"项目编辑文案", "status":"editorial"},
}

# 五行属性
WX_MAP = {"甲":"木","乙":"木","丙":"火","丁":"火","戊":"土","己":"土","庚":"金","辛":"金","壬":"水","癸":"水"}


def generate_daily_report(d: Optional[date] = None) -> Dict[str, Any]:
    """重放所选公历日的本地历法记录与项目读章安排，不生成个人占断。"""
    if d is None:
        d = date.today()

    from lunar_python import Solar as LSolar
    from core.constants import NAYIN

    sol = LSolar.fromYmd(d.year, d.month, d.day)
    lun = sol.getLunar()

    # ── 基础干支（每天变化）──
    year_gz = lun.getYearInGanZhi()
    month_gz = lun.getMonthInGanZhi()
    day_gz = lun.getDayInGanZhi()
    day_gan = lun.getDayGan()
    day_zhi = lun.getDayZhi()
    weekday = ["一","二","三","四","五","六","日"][d.weekday()]
    lunar_month = lun.getMonthInChinese()
    lunar_day = lun.getDayInChinese()

    # ── 纳音（按干支组合推算）──
    year_nayin = lun.getYearNaYin()
    month_nayin = lun.getMonthNaYin()
    day_nayin = lun.getDayNaYin()

    # ── 节气（天文推算）──
    current_jieqi = lun.getJieQi() or ""
    prev_jieqi = lun.getPrevJieQi()
    next_jieqi = lun.getNextJieQi()
    jieqi_info = {"current": current_jieqi}
    if prev_jieqi:
        jieqi_info["prev"] = {"name": prev_jieqi.getName(), "date": prev_jieqi.getSolar().toYmd()}
    if next_jieqi:
        jieqi_info["next"] = {"name": next_jieqi.getName(), "date": next_jieqi.getSolar().toYmd()}

    # ── 建除十二神（按月支+日支推算）──
    from datetime import datetime
    from core.calendar.solar_terms import month_dizhi_at
    month_zhi_str = month_dizhi_at(datetime(d.year, d.month, d.day))
    try:
        from core.date_selection.twelve_officers import get_day_officer, OFFICER_DATA
    except (OSError, ValueError):
        # The display matrix eagerly checks volume XI. Losing that file must not
        # lose the independent calendar record, or turn a missing clause into advice.
        from core.date_selection.grade_conditions import _active
        officer, _ = _active(month_zhi_str, day_zhi)
        officer_info = {}
    else:
        officer = get_day_officer(day_zhi, month_zhi_str)
        officer_info = OFFICER_DATA.get(officer, {})

    # ── 黄道黑道天神（按日推算）──
    tian_shen = lun.getDayTianShen()
    tian_shen_type = lun.getDayTianShenType()
    tian_shen_luck = lun.getDayTianShenLuck()

    # ── 二十八星宿（按日轮转）──
    xiu = lun.getXiu()
    xiu_luck = lun.getXiuLuck()
    xiu_song = ""
    try: xiu_song = lun.getXiuSong()
    except: pass

    # ── 日宜忌：保持项目历法引擎原始层级，绝不以时辰宜忌改写日宜忌 ──
    yi_raw = list(lun.getDayYi())
    ji_raw = list(lun.getDayJi())

    # ── 吉神凶煞（按日推算）──
    ji_shen = list(lun.getDayJiShen())
    xiong_sha = list(lun.getDayXiongSha())

    # ── 彭祖百忌（按日干+日支推算）──
    pengzu_gan = lun.getPengZuGan()
    pengzu_zhi = lun.getPengZuZhi()

    # ── 冲煞空亡（按日推算）──
    chong = lun.getDayChongDesc()
    xun_kong = lun.getDayXunKong()

    # ── 方位（按日推算）──
    positions = {
        "喜神": lun.getDayPositionXiDesc(),
        "财神": lun.getDayPositionCaiDesc(),
        "福神": lun.getDayPositionFuDesc(),
    }
    try: positions["胎神"] = lun.getDayPositionTai()
    except: pass

    # ── 十二时辰：直接使用同一项目历法引擎的逐时天神与宜忌 ──
    SHICHEN = ["子","丑","寅","卯","辰","巳","午","未","申","酉","戌","亥"]
    SHICHEN_HOURS = ["23-01","01-03","03-05","05-07","07-09","09-11",
                     "11-13","13-15","15-17","17-19","19-21","21-23"]
    hours = []
    representative_hours = [0,2,4,6,8,10,12,14,16,18,20,22]
    for i, sc in enumerate(SHICHEN):
        try:
            time_lun = LSolar.fromYmdHms(
                d.year, d.month, d.day, representative_hours[i], 0, 0
            ).getLunar()
            h_gz = time_lun.getTimeInGanZhi()
            hours.append({
                "shichen": sc,
                "hours": SHICHEN_HOURS[i],
                "ganzhi": h_gz,
                "nayin": NAYIN.get(h_gz, ""),
                "tianshen": time_lun.getTimeTianShen(),
                "tianshen_type": time_lun.getTimeTianShenType(),
                "luck": time_lun.getTimeTianShenLuck(),
                "yi": list(time_lun.getTimeYi()),
                "ji": list(time_lun.getTimeJi()),
                "sample_hour": representative_hours[i],
            })
        except Exception as exc:
            hours.append({
                "shichen": sc, "hours": SHICHEN_HOURS[i], "ganzhi": "",
                "nayin": "", "tianshen": "", "tianshen_type": "",
                "luck": "未决", "yi": [], "ji": [],
                "calculation_error": type(exc).__name__,
            })

    # ── 年飞星（按年推算）──
    try:
        from core.fengshui.flying_stars import get_annual_center_star
        from core.calendar.ganzhi import solar_year_number_at
        annual_star_year = solar_year_number_at(datetime(d.year,d.month,d.day))
        annual_star = get_annual_center_star(annual_star_year)
    except:
        annual_star = None
        annual_star_year = None

    # ── 瑞兽 + 图片（按日支推算）──
    rs_name, rs_img = EDITORIAL_RUISHOU.get(day_zhi, ("麒麟瑞兽","ruishou_chou"))

    # ── 非评分式合参摘要：项目规则禁止用无条件总分覆盖具体用事 ──
    officer_nature = officer_info.get("nature","")
    day_wx = WX_MAP.get(day_gan,"")
    assessment = {
        "model": "project_rule_summary_non_scoring",
        "label": "条件合参",
        "statement": "本日不设吉凶总分；须按具体用事比较日宜日忌、建除、神煞及制化条件。",
        "signals": [
            {"factor":"建除", "value":f"{officer}日", "reading":officer_nature, "tier":"general"},
            {"factor":"天神", "value":tian_shen, "reading":f"{tian_shen_type}·{tian_shen_luck}", "tier":"general"},
            {"factor":"星宿", "value":f"{xiu}宿", "reading":xiu_luck, "tier":"general"},
            {"factor":"日宜", "value":yi_raw, "tier":"purpose_specific_source_data"},
            {"factor":"日忌", "value":ji_raw, "tier":"purpose_specific_source_data"},
        ],
        "rule_ids": [
            "date-xieji-reject-unconditional-formulas",
            "date-xieji-weigh-strength-and-interaction",
        ],
        "requires_purpose": True,
    }

    caption = DAY_GAN_CAPTIONS.get(day_gan, {
        "text":"一阴一阳之谓道", "source":"《周易·系辞上传》", "status":"classical_quote"
    })

    from knowledge.corpus.book_library import BookLibrary
    classical_reading = BookLibrary().daily_reading(d.toordinal())
    from core.date_selection.officer_source import source_sections as officer_sources
    from core.date_selection.activity_evidence import market_comparison
    try:
        officer_context = officer_sources().get(officer)
    except (OSError, ValueError):
        officer_context = None
    comparison = market_comparison(d.isoformat(), officer, month_zhi_str, day_gz,
                                   yi_raw, ji_raw, ji_shen, xiong_sha, officer_context)

    return {
        "calculation_input": {"module": "daily", "schema_version": 1,
            "variant": "local_schedule", "values": {"date": d.isoformat()}},
        "date": d.isoformat(),
        "weekday": f"星期{weekday}",
        "lunar": f"{lunar_month}月{lunar_day}",
        "year_gz": year_gz, "month_gz": month_gz, "day_gz": day_gz,
        "day_gan": day_gan, "day_zhi": day_zhi, "day_wuxing": day_wx,
        "nayin": {"year": year_nayin, "month": month_nayin, "day": day_nayin},
        "jieqi": jieqi_info,
        "officer": {
            "name": officer, "nature": officer_nature, "detail": officer_info.get("detail","") if officer_context else "",
            "source_status": "electronic_full_volume_not_scan_collated" if officer_context else "unavailable",
            "month_branch": month_zhi_str, "sample_time": d.isoformat() + 'T00:00:00+08:00',
            "source_context": officer_context,
            "scope": "按实际交节求零点月建，与择日共用建除起例；本日整体取舍仍须输入具体用事。",
        },
        "tianshen": {"name": tian_shen, "type": tian_shen_type, "luck": tian_shen_luck},
        "xingxiu": {"name": xiu, "luck": xiu_luck, "song": xiu_song or ""},
        "yi": yi_raw, "ji": ji_raw,
        "jishen": ji_shen, "xiongsha": xiong_sha,
        "pengzu": f"{pengzu_gan}　{pengzu_zhi}",
        "chong": chong, "xunkong": xun_kong,
        "positions": positions, "hours": hours,
        "annual_star": annual_star,
        "annual_star_year": annual_star_year,
        "annual_star_basis": "年飞星按本项目立春节令年，UTC+8零点采样；与农历年干支标签分开。",
        "ruishou": rs_name, "ruishou_img": rs_img,
        "ruishou_status": "project_editorial_visual",
        "score": None,
        "assessment": assessment,
        "activity_comparison": comparison,
        "poem": caption["text"], "caption": caption,
        "classical_reading": classical_reading,
        "provenance": {
            "runtime_source": "project_local",
            "network_used": False,
            "calendar_engine": "lunar_python==1.4.8 (project dependency)",
            "knowledge_rule_file": "knowledge/corpus/date_rules.json",
            "source_catalog_file": "knowledge/corpus/source_catalog.json",
            "source_ids": ["xieji-wikisource-siku"],
            "source_status": "project_transcription_requires_scan_collation",
        },
    }

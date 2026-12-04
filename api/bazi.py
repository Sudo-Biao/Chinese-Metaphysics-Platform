"""
api/bazi.py
===========
FastAPI router for all BaZi (八字) endpoints.
"""
from fastapi import APIRouter, HTTPException
from importlib import import_module
from typing import Optional
from datetime import datetime, timedelta, timezone
from core.log import ensure_completeness, log_failure, mark_degraded

from models.common import ApiResponse, ContractRouter
from models.bazi import (
    BaziRequest, FortuneRequest, CompatibilityRequest,
    BaziChartResponse, FortuneResponse, CompatibilityResponse, ApplicationResponse,
)
from core.bazi.chart import build_chart
from core.bazi.analyzer import analyze_chart
from core.bazi.forecaster import calculate_dayun, calculate_liunian, calculate_liuyue
from core.bazi.applications import (
    career_analysis, marriage_analysis, health_analysis, wealth_analysis,
)
from core.bazi.day_master_profiles import get_day_master_profile, analyze_yong_shen
from lunar_python import Lunar, Solar

router = ContractRouter(prefix="/bazi", tags=["八字"])


def _lunar_to_solar(req: "BaziRequest") -> tuple[int, int, int]:
    """Convert lunar date to solar date using lunar_python.
    Returns (solar_year, solar_month, solar_day).
    If is_lunar=False, returns the original values unchanged.
    """
    if not req.is_lunar:
        return req.year, req.month, req.day
    # lunar_python: negative month = leap month
    lm = -req.month if req.is_leap_month else req.month
    try:
        lunar = Lunar.fromYmdHms(req.year, lm, req.day, req.hour, req.minute, 0)
        solar = lunar.getSolar()
        return solar.getYear(), solar.getMonth(), solar.getDay()
    except Exception as exc:
        label = f"{req.year}年{'闰' if req.is_leap_month else ''}{req.month}月{req.day}日"
        raise ValueError(f"农历转换失败：{label}不是有效日期，请核对闰月及本月天数。") from exc


def _location_context(req: "BaziRequest") -> str:
    """Build a location string for AI context injection."""
    parts = []
    if req.province:
        parts.append(req.province)
    if req.city:
        parts.append(req.city)
    if parts:
        return "出生地：" + "·".join(parts)
    return ""


def _build_and_analyze(req: BaziRequest) -> dict:
    """Build chart + run full static analysis. Shared by multiple endpoints."""
    sy, sm, sd = _lunar_to_solar(req)

    # ── True solar time: pass city/longitude to build_chart ──
    city_str = None
    longitude = None
    if req.use_true_solar_time:
        city_str = (req.city or "") + (req.province or "")
        from core.bazi.chart import longitude_from_city
        longitude = longitude_from_city(city_str) if city_str else None
        if longitude is None:
            raise ValueError('已选择真太阳时，但出生城市无法唯一定位；请填写支持的完整城市名，或明确关闭校正')

    chart = build_chart(sy, sm, sd, req.hour, req.minute,
                        longitude=longitude, city=city_str)
    analyze_chart(chart)
    chart["_gender"]   = req.gender
    chart["_is_lunar"] = req.is_lunar
    chart["_lunar_input"] = {
        "year": req.year, "month": req.month, "day": req.day,
        "is_leap": req.is_leap_month,
    } if req.is_lunar else None
    chart["_solar_birth"] = {"year": sy, "month": sm, "day": sd}
    loc = _location_context(req)
    if loc:
        chart["_location"] = loc
    return chart


def _attach_chart_section(chart: dict, section: str, module: str, function: str,
                          *args, require_available: bool = False) -> bool:
    """Assemble a declared section; never confuse missing data with success."""
    try:
        builder = getattr(import_module(module), function)
        piece = builder(*args)
    except Exception as exc:
        log_failure("bazi", section, exc)
        mark_degraded(chart, section, "component_exception")
        return False
    if not isinstance(piece, dict) or not piece:
        mark_degraded(chart, section, "invalid_component_result")
        return False
    if piece.get("available") is False or (require_available and not piece.get("available")):
        mark_degraded(chart, section, "component_unavailable")
        return False
    parent, separator, child = section.partition(".")
    if separator:
        chart.setdefault(parent, {})[child] = piece
    else:
        chart[section] = piece
    return True


@router.post("/chart", summary="排盘 — 生成四柱八字命盘", response_model=ApiResponse)
async def get_chart(req: BaziRequest):
    return build_chart_result(req)


def build_chart_result(req: BaziRequest):
    """Build the existing chart without treating incomplete analysis as complete."""
    try:
        # Freeze the query clock in the replay snapshot. Re-reading a result
        # later must not silently change its current-year or query-time layers.
        recorded_at = req.analysis_time or datetime.now(timezone(timedelta(hours=8))).replace(tzinfo=None).isoformat(timespec='minutes')
        req = req.model_copy(update={'analysis_time': recorded_at})
        chart = _build_and_analyze(req)
        chart['analysis_time'] = recorded_at
        chart["day_master_profile"] = get_day_master_profile(chart["day_master"])
        chart["yong_shen"] = analyze_yong_shen(chart)

        # Same domain builders, arguments and order as before; only assembly is changed.
        for section, module, function in (
            ("relations", "relations", "analyze_all_relations"),
            ("special_patterns", "special_patterns", "detect_all_special_patterns"),
            ("combos", "combos", "bazi_combos"),
        ):
            _attach_chart_section(chart, section, f"core.bazi.{module}", function, chart)

        sb = chart.get("_solar_birth", {}) or {}
        _attach_chart_section(
            chart, "current_fortune", "core.bazi.current_fortune", "build_current_fortune",
            chart, req.gender, sb.get("year") or req.year, datetime.fromisoformat(recorded_at).year,
            require_available=True,
        )
        for name, function in (("career", "career_analysis"), ("wealth", "wealth_analysis"),
                               ("health", "health_analysis"), ("marriage", "marriage_analysis")):
            args = (chart, req.gender) if name == "marriage" else (chart,)
            _attach_chart_section(chart, f"life_aspects.{name}", "core.bazi.applications",
                                  function, *args)

        # Until per-rule dependencies are modelled, conservatively withhold composite
        # claims after any missing analysis. Independent facts and quotations remain.
        def composite(section: str, module: str, function: str) -> None:
            if chart.get("completeness", {}).get("status", "complete") != "complete":
                mark_degraded(chart, section, "dependency_unavailable")
                return
            _attach_chart_section(chart, section, f"core.bazi.{module}", function,
                                  chart, require_available=True)

        for section, module, function in (
            ("overview", "overview", "synthesize_overview"),
            ("mingju_synthesis", "synthesis", "synthesize_mingju"),
            ("perspectives", "perspectives", "build_perspectives"),
            ("consistency_audit", "consistency_audit", "audit_consistency"),
        ):
            composite(section, module, function)

        _attach_chart_section(chart, "classical_statements", "core.bazi.classical",
                              "collect_classical_statements", chart, require_available=True)
        composite("master_synthesis", "master_synthesis", "build_master_synthesis")
        _attach_chart_section(chart, "natal_report", "core.bazi.natal_report", "build_natal_report", chart)
        from core.consultation.calculations import attach_calculation
        return ApiResponse(success=True, data=attach_calculation(ensure_completeness(chart), 'bazi', req, variant='chart'))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/fortune", summary="运势 — 大运流年流月流日流时预测")
async def get_fortune(req: FortuneRequest):
    """
    Calculate DaYun (10-year cycles), LiuNian (yearly), LiuYue (monthly),
    LiuRi (daily), and LiuShi (hourly) fortune.
    """
    try:
        birth = req.birth
        chart = _build_and_analyze(birth)

        # Lunar civil years can cross New Year. Use the same solar birth and
        # the same (possibly unresolved) useful-god assessment as the natal chart.
        birth_year = chart["_solar_birth"]["year"]
        chart["yong_shen"] = analyze_yong_shen(chart)
        dayun = calculate_dayun(chart, birth.gender, birth_year)

        from_yr = req.query_year or birth_year
        to_yr   = from_yr + 20
        liunian = calculate_liunian(chart, birth.gender, birth_year,
                                    from_yr, to_yr)

        # D: 岁运组合断 —— 为每个流年匹配其所属大运，析岁运并临/相战/引动
        try:
            from core.bazi.combos import analyze_suiyun
            def _dayun_of(year: int):
                for d in dayun:
                    if d.get("start_year", 0) <= year < d.get("end_year", 0):
                        return d
                return None
            for ly in liunian:
                d = _dayun_of(ly["year"])
                if d:
                    ly["suiyun"] = analyze_suiyun(
                        chart, d["tiangan"], d["dizhi"], ly["tiangan"], ly["dizhi"])
                    # 逐年组合断（完整十神+喜忌+应事+大运组合）
                    try:
                        from core.bazi.combos import analyze_liunian_combo
                        ly["liunian_combo"] = analyze_liunian_combo(
                            chart, d["tiangan"], d["dizhi"], ly["tiangan"], ly["dizhi"])
                        # 回填空的 shishen_zhi
                        if not ly.get("shishen_zhi") and ly["liunian_combo"].get("shishen_zhi"):
                            ly["shishen_zhi"] = ly["liunian_combo"]["shishen_zhi"]
                    except Exception:
                        pass
        except Exception as _e:
            from core.log import log_failure; log_failure("bazi", "装配六件套/总汇", _e)

        liuyue = None
        liuri = None
        liushi = None

        if req.query_year:
            from core.calendar.ganzhi import ganzhi_from_index
            ly_idx = (req.query_year - 1984) % 60
            ly_gan, ly_zhi = ganzhi_from_index(ly_idx)
            liuyue = calculate_liuyue(chart, req.query_year, ly_gan)

            # 流月逐期组合断（parent = 流年）
            try:
                from core.bazi.combos import analyze_period_combo
                for lm in (liuyue or []):
                    lm["combo"] = analyze_period_combo(
                        chart, ly_gan, ly_zhi, lm["tiangan"], lm["dizhi"],
                        label="流月", parent_label="流年")
                    if not lm.get("shishen_zhi") and lm["combo"].get("shishen_zhi"):
                        lm["shishen_zhi"] = lm["combo"]["shishen_zhi"]
            except Exception:
                pass

            if req.query_month:
                from core.bazi.forecaster import calculate_liuri, calculate_liushi
                liuri = calculate_liuri(chart, req.query_year, req.query_month, ly_gan)

                # 月序一是寅月，不是公历一月。交节日须保留两组上级月柱及各自作用。
                from core.calendar.solar_terms import civil_day_jie_months
                from core.bazi.combos import analyze_period_combo
                for ld in liuri or []:
                    segments = civil_day_jie_months(req.query_year, req.query_month, ld["day"])
                    ld["parent_months"] = [gz for _, _, gz in segments]
                    ld["jie_month_segments"] = []
                    for start, end, gz in segments:
                        combo = analyze_period_combo(chart, *gz, ld["tiangan"], ld["dizhi"], label="流日", parent_label="流月")
                        span = {"start_inclusive": start.isoformat(), "end_exclusive": end.isoformat(),
                                "parent_month": gz, "timezone": "UTC+08:00"}
                        if len(segments) > 1:
                            span["combo"] = combo
                        ld["jie_month_segments"].append(span)
                    ld["combo"] = combo if len(segments) == 1 else {
                        "label": "流日", "ganzhi": ld["tiangan"] + ld["dizhi"], "shishen_gan": ld["shishen_gan"],
                        "verdict": "本日交节，前后两个流月分别与同一日柱合参，详见分段。"}
                    if combo.get("shishen_zhi"):
                        ld["shishen_zhi"] = combo["shishen_zhi"]

                if req.query_day:
                    liushi = calculate_liushi(chart, req.query_year, req.query_month, req.query_day)
                    # 流时逐期组合断（parent = 该日流日）
                    try:
                        from core.bazi.combos import analyze_period_combo
                        pd = next((x for x in (liuri or [])
                                   if x.get("day") == req.query_day), None)
                        pd_gan = pd["tiangan"] if pd else None
                        pd_zhi = pd["dizhi"] if pd else None
                        for lh in (liushi or []):
                            lh["combo"] = analyze_period_combo(
                                chart, pd_gan, pd_zhi, lh["tiangan"], lh["dizhi"],
                                label="流时", parent_label="流日")
                            if not lh.get("shishen_zhi") and lh["combo"].get("shishen_zhi"):
                                lh["shishen_zhi"] = lh["combo"]["shishen_zhi"]
                    except Exception:
                        pass

        data = {
            "dayun":   dayun,
            "liunian": liunian,
            "liuyue":  liuyue,
            "liuri":   liuri,
            "liushi":  liushi,
        }
        from core.consultation.calculations import attach_calculation
        return ApiResponse(success=True, data=attach_calculation(data, 'bazi', req, variant='fortune'))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/career", summary="事业 — 职业方向分析")
async def get_career(req: BaziRequest):
    try:
        req, chart = _dated_topic_chart(req)
        result = career_analysis(chart)
        result["profile_career"] = {}
        result["personality_traits"] = []
        result["weaknesses"] = []
        from core.consultation.calculations import attach_calculation
        return ApiResponse(success=True, data=attach_calculation(result, 'bazi', req, variant='career'))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/marriage", summary="婚姻 — 感情婚姻分析")
async def get_marriage(req: BaziRequest):
    try:
        req, chart = _dated_topic_chart(req)
        result = marriage_analysis(chart, req.gender)
        from core.consultation.calculations import attach_calculation
        return ApiResponse(success=True, data=attach_calculation(result, 'bazi', req, variant='marriage'))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/health", summary="健康 — 身体健康分析")
async def get_health(req: BaziRequest):
    try:
        chart = _build_and_analyze(req)
        result = health_analysis(chart)
        result["profile_health"] = {}
        from core.consultation.calculations import attach_calculation
        return ApiResponse(success=True, data=attach_calculation(result, 'bazi', req, variant='health'))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/wealth", summary="财运 — 财富潜力分析")
async def get_wealth(req: BaziRequest):
    try:
        req, chart = _dated_topic_chart(req)
        result = wealth_analysis(chart)
        from core.consultation.calculations import attach_calculation
        return ApiResponse(success=True, data=attach_calculation(result, 'bazi', req, variant='wealth'))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


def _dated_topic_chart(req):
    """Share the natal result's date basis, including when a saved topic is replayed."""
    recorded = req.analysis_time or datetime.now(timezone(timedelta(hours=8))).replace(tzinfo=None).isoformat(timespec='minutes')
    req = req.model_copy(update={'analysis_time': recorded})
    chart = _build_and_analyze(req)
    chart['analysis_time'] = recorded
    chart['yong_shen'] = analyze_yong_shen(chart)
    from core.bazi.current_fortune import build_current_fortune
    chart['current_fortune'] = build_current_fortune(chart, req.gender, chart['_solar_birth']['year'], datetime.fromisoformat(recorded).year)
    return req, chart


@router.post("/compatibility", summary="合婚 — 八字合婚分析")
async def get_compatibility(req: CompatibilityRequest):
    """Compare two BaZi charts for relationship compatibility."""
    try:
        chart_a = _build_and_analyze(req.person_a)
        chart_b = _build_and_analyze(req.person_b)

        # 日主五行只是合婚的一项结构关系，不能换算成婚姻成功率。
        from core.constants import (
            WUXING_SHENG, WUXING_KE, TIANGAN_WUXING, LIUHE, LIUCHONG,
        )
        wx_a = TIANGAN_WUXING[chart_a["day_master"]]
        wx_b = TIANGAN_WUXING[chart_b["day_master"]]
        factors = []
        if WUXING_SHENG.get(wx_a) == wx_b or WUXING_SHENG.get(wx_b) == wx_a:
            element_relation = "相生"
            factors.append({"factor": "日主五行", "relation": "相生",
                            "detail": f"{wx_a}与{wx_b}构成相生；只表示五行路径，不等同相处结果"})
        elif wx_a == wx_b:
            element_relation = "比和"
            factors.append({"factor": "日主五行", "relation": "比和",
                            "detail": f"双方日主同属{wx_a}；同类不自动等同志趣一致"})
        elif WUXING_KE.get(wx_a) == wx_b or WUXING_KE.get(wx_b) == wx_a:
            element_relation = "相克"
            factors.append({"factor": "日主五行", "relation": "相克",
                            "detail": f"{wx_a}与{wx_b}构成相克；须结合双方格局承载，不能直接推为性格不合"})
        else:
            element_relation = "无直接生克"
            factors.append({"factor": "日主五行", "relation": "无直接生克",
                            "detail": "日主五行没有直接生克，不代表全盘五行平衡"})

        day_a = chart_a["day_pillar"]["dizhi"]
        day_b = chart_b["day_pillar"]["dizhi"]
        if LIUHE.get(day_a) == day_b:
            day_relation = "六合"
        elif LIUCHONG.get(day_a) == day_b:
            day_relation = "六冲"
        else:
            day_relation = "无直接六合六冲"
        factors.append({
            "factor": "双方日支", "relation": day_relation,
            "detail": f"{day_a}与{day_b}：{day_relation}；仍须检查刑害、合化条件、月令与全局喜忌",
        })

        # 兼容旧前端的 score，但明确它只表示已检查字段覆盖，不表示概率或婚姻质量。
        diagnostic_score = 25 + 15 * len(factors)
        summary = "已完成日主五行与双方日支的结构检查；资料不足以宣布婚配好坏。"

        result = {
            "score": diagnostic_score,
            "diagnostic_score": diagnostic_score,
            "score_scope": "coverage_only_not_compatibility_probability",
            "summary": summary,
            "conclusion_status": "insufficient_for_marriage_verdict",
            "factors": factors,
            "element_relation": element_relation,
            "day_branch_relation": day_relation,
            "required_checks": [
                "双方格局成败与用忌", "配偶星及夫妻宫承载", "干支刑冲合害与合化条件",
                "大运流年是否共同触发", "双方现实价值观、沟通、健康与经济资料",
            ],
            "source_status": "compatibility_rule_graph_not_yet_bound_to_classical_passages",
            "person_a": {"day_master": chart_a["day_master"],
                         "pattern":    chart_a.get("pattern", "")},
            "person_b": {"day_master": chart_b["day_master"],
                         "pattern":    chart_b.get("pattern", "")},
        }
        from core.consultation.calculations import attach_calculation
        return ApiResponse(success=True, data=attach_calculation(result, 'bazi', req, variant='compatibility'))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/chenggu", summary="称骨 — 袁天罡称骨算命")
async def get_chenggu(req: BaziRequest):
    """Calculate bone weight fortune using Yuan Tiangang method."""
    try:
        sy, sm, sd = _lunar_to_solar(req)
        chart = build_chart(sy, sm, sd, req.hour, req.minute)
        from core.bazi.chenggu import calculate_chenggu
        from core.constants import hour_to_dizhi
        year_gz = chart["year_pillar"]["tiangan"] + chart["year_pillar"]["dizhi"]
        h_zhi = hour_to_dizhi(req.hour)
        if req.is_lunar:
            lunar_month = req.month
            lunar_day = req.day
            lunar_year = req.year
            is_leap = req.is_leap_month
            conversion_method = "用户农历输入"
        else:
            lunar = Solar.fromYmdHms(sy, sm, sd, req.hour, req.minute, 0).getLunar()
            raw_month = lunar.getMonth()
            lunar_month = abs(raw_month)
            lunar_day = lunar.getDay()
            lunar_year = lunar.getYear()
            is_leap = raw_month < 0
            conversion_method = "lunar-python 公历转农历"
        result = calculate_chenggu(year_gz, lunar_month, lunar_day, h_zhi)
        result["calendar_basis"] = {
            "method": conversion_method,
            "solar_date": {"year": sy, "month": sm, "day": sd},
            "lunar_date": {"year": lunar_year, "month": lunar_month,
                           "day": lunar_day, "is_leap_month": is_leap},
            "limitation": "称骨歌诀属于独立民俗模型，不等同子平八字格局裁决",
        }
        from core.consultation.calculations import attach_calculation
        return ApiResponse(success=True, data=attach_calculation(result, 'bazi', req, variant='chenggu'))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/reverse", summary="反查 — 八字反查出生日期")
async def reverse_bazi(req: dict):
    """Find birth dates matching given GanZhi pillars."""
    try:
        from core.bazi.reverse_lookup import quick_reverse, reverse_lookup
        year_gz = req.get("year_gz", "")
        day_gz = req.get("day_gz", "")
        month_gz = req.get("month_gz")
        hour_gz = req.get("hour_gz")
        yr = (int(req.get("from_year", 1960)), int(req.get("to_year", 2030)))
        
        if day_gz and not month_gz and not hour_gz:
            results = quick_reverse(year_gz, day_gz, yr)
        else:
            results = reverse_lookup(year_gz, month_gz, day_gz, hour_gz, yr)
        return ApiResponse(success=True, data={"matches": results, "count": len(results),
            "truncated": False, "from_year": yr[0], "to_year": yr[1],
            "time_basis": "UTC+08:00钟表时、午夜换日；区间左闭右开，精度为分钟"})
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

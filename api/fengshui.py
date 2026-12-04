"""
api/fengshui.py
===============
FastAPI router for FengShui (风水) endpoints.
"""
from fastapi import APIRouter, HTTPException, Query
from models.common import ApiResponse, ContractRouter
from core.consultation.calculations import attach_calculation
from core.fengshui.birth_boundary import resolve_birth_year
from models.fengshui import (
    FengShuiRequest, HouseReportRequest, XuankongRequest,
    YangzhaiLiushiRequest, YangzhaiSanyaoRequest,
)
from core.fengshui.calculator import (
    calculate_ming_gua, get_ming_gua_group,
    get_house_gua, get_house_group,
    check_compatibility, get_sector_analysis,
)
from core.fengshui.flying_stars import (
    calculate_annual_flying_stars, get_personal_directions, comprehensive_fengshui_analysis,
)
from core.fengshui.xuankong import (
    calculate_xuankong_chart as calculate_xuankong_pro,
    get_yun, get_chengmen_jue, TWENTY_FOUR_MOUNTAINS,
)

router = ContractRouter(prefix="/fengshui", tags=["风水"])


@router.post("/analysis", summary="风水分析 — 命卦与宅卦", response_model=ApiResponse)
async def feng_shui_analysis(req: FengShuiRequest):
    """
    Calculate Ming Gua, House Gua, compatibility, and Eight-Mansion
    sector analysis.
    """
    try:
        birth_boundary = resolve_birth_year(req.birth_year, req.birth_datetime, req.birth_timezone)
        ming_gua    = calculate_ming_gua(birth_boundary["effective_year"], req.gender)
        ming_group  = get_ming_gua_group(ming_gua)
        house_gua   = get_house_gua(req.house_facing)
        house_group = get_house_group(house_gua)
        compat      = check_compatibility(ming_gua, house_gua)
        sectors     = get_sector_analysis(house_gua)

        auspicious   = [s for s in sectors if s["quality"] == "吉"]
        inauspicious = [s for s in sectors if s["quality"] in ("凶", "大凶")]
        neutral = [s for s in sectors if s["quality"] not in ("吉", "凶", "大凶")]

        from datetime import datetime
        year = datetime.now().year
        flying = comprehensive_fengshui_analysis(ming_gua, house_gua, year, req.house_facing)

        # 解析 compatibility 字符串首部判断相配/不相配
        is_compatible = compat.startswith("相配")

        return ApiResponse(success=True, data=attach_calculation({
            "completeness": {
                "status": "complete",
                "missing_sections": [],
                "failures": [],
            },
            "ming_gua":           ming_gua,
            "birth_boundary": birth_boundary,
            "ming_gua_group":     ming_group,
            "ming_gua_name":      {1:"坎",2:"坤",3:"震",4:"巽",6:"乾",7:"兑",8:"艮",9:"离"}.get(ming_gua, ""),
            "house_gua":          house_gua,
            "house_group":        house_group,
            "house_gua_name":     {1:"坎",2:"坤",3:"震",4:"巽",6:"乾",7:"兑",8:"艮",9:"离"}.get(house_gua, ""),
            "compatibility":      compat,        # 完整中文描述
            "is_compatible":      is_compatible, # 布尔，给前端用
            "house_facing":       req.house_facing,    # 用户输入的朝向
            "house_sitting": {                          # 计算出的坐山
                "南":"北","北":"南","东":"西","西":"东",
                "东南":"西北","西北":"东南","东北":"西南","西南":"东北",
            }.get(req.house_facing, ""),
            "auspicious_sectors": auspicious,
            "inauspicious_sectors": inauspicious,
            # Do not discard e.g. 伏位 because it is outside the two filtered lists.
            # Preserve the calculator's wording/classification without reinterpreting it.
            "all_sectors": sectors,
            "neutral_sectors": neutral,
            "overall_advice": compat,
            "annual_flying_stars": flying["annual_chart"],
            "personal_directions": flying["personal_directions"],
            "combined_advice":     flying["combined_advice"],
        }, "fengshui", req))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/xuankong", summary="玄空飞星专业排盘 — 运盘+山盘+向盘三盘合参")
async def xuankong_chart(req: XuankongRequest):
    """
    完整玄空飞星排盘（《沈氏玄空学》专业版）
    
    请求: { "sitting_mountain": "子", "year": 2026 } 
       或: { "sitting_degree": 5.2, "year": 2026 }   # 精确度数 → 自动判定下卦/起星
    year 为建宅/入伙年（定运·本盘静态）；analysis_year 为分析流年（流年叠加·动态，缺省当前年）。
    """
    try:
        from datetime import datetime as _dtn
        sitting = req.sitting_mountain
        degree = req.sitting_degree
        year = req.year
        analysis_year = req.analysis_year
        analysis_month = req.analysis_month
        
        if degree is not None:
            result = calculate_xuankong_pro(year, sitting_mountain=sitting,
                                            sitting_degree=float(degree), analysis_year=analysis_year, chart_method=req.chart_method)
        else:
            result = calculate_xuankong_pro(year, sitting_mountain=sitting or "子",
                                            analysis_year=analysis_year, chart_method=req.chart_method)
        
        result["chengmen"] = get_chengmen_jue(result["sitting_mountain"], result["yun"]["yun"])
        result["analysis_month"] = analysis_month   # 流月方位辅参用
        from core.fengshui.monthly_calendar import monthly_calendar
        result['monthly_calendar'] = monthly_calendar(analysis_year, analysis_month)
        result['annual_reference'] = result['monthly_calendar']['annual_reference']
        result["methodology"] = {
            "school": "玄空飞星项目实现",
            "inputs": "建宅/入伙年定运，精确坐向定盘，分析年作动态叠加",
            "strict_cross_school_consensus": False,
            "limitations": ["未结合现场砂水、道路、地势与建筑结构时，只能作理气层文化参考"],
        }
        # 多层级峦头形理（每宫砂水宜忌 + 流年催动）
        try:
            from core.fengshui.xuankong_luantou import enrich_xuankong_luantou
            enrich_xuankong_luantou(result, [r.model_dump() for r in req.site_observations])
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "峦头形理", _e); mark_degraded(result, "luantou", "component_exception")
        # 命卦人盘（玄空纳命卦 — 理气×命卦，主人宜居用之方）
        try:
            from core.fengshui.xuankong_mingua import analyze_xuankong_mingua
            birth_boundary = resolve_birth_year(req.birth_year, req.birth_datetime, req.birth_timezone)
            result["birth_boundary"] = birth_boundary
            mm = analyze_xuankong_mingua(result, birth_boundary["effective_year"] if birth_boundary else None, req.gender)
            if mm.get("available"):
                result["mingua_renpan"] = mm
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "命卦人盘", _e); mark_degraded(result, "mingua_renpan", "component_exception")
        # 宅运总论合成（综合总论层：坐向×山向格局×特殊格局×正零城门×峦头）
        try:
            from core.fengshui.xuankong_overview import synthesize_overview
            ov = synthesize_overview(result)
            if ov.get("available"):
                result["overview"] = ov
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "宅运总论", _e); mark_degraded(result, "overview", "component_exception")
        # 宅运力量推理链（子模块互助：山向格局×特殊格局×城门×峦头×反伏吟）
        try:
            from core.fengshui.xuankong_synthesis import synthesize_zhaiyun
            mg = synthesize_zhaiyun(result)
            if mg.get("available"):
                result["zhaiyun_synthesis"] = mg
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "宅运推理链", _e); mark_degraded(result, "zhaiyun_synthesis", "component_exception")
        # 多视角整合
        try:
            from core.fengshui.xuankong_perspectives import build_perspectives
            pv = build_perspectives(result)
            if pv.get("available"):
                result["perspectives"] = pv
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "多视角整合", _e); mark_degraded(result, "perspectives", "component_exception")
        # 宅运一致性审核
        try:
            from core.fengshui.xuankong_audit import audit_consistency
            ca = audit_consistency(result)
            if ca.get("available"):
                result["consistency_audit"] = ca
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "一致性审核", _e); mark_degraded(result, "consistency_audit", "component_exception")
        # 综合宅论（总汇合参 — 山向格局×特殊格局×旺衰方×命卦宜居×化解）
        try:
            from core.fengshui.xuankong_master import build_xuankong_master_synthesis
            ms = build_xuankong_master_synthesis(result)
            if ms.get("available"):
                result["master_synthesis"] = ms
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "综合宅论", _e); mark_degraded(result, "master_synthesis", "component_exception")
        from core.log import ensure_completeness
        return ApiResponse(success=True, data=attach_calculation(ensure_completeness(result), "xuankong", req))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/twenty_four_mountains", summary="24 山方位列表")
async def twenty_four_mountains():
    """返回 24 山方位列表，供前端下拉选择。"""
    return ApiResponse(success=True, data={
        "mountains": [
            {"name": m["name"], "gua": m["gua"], "yin_yang": m["yin_yang"], "start": m["start"], "end": m["end"]}
            for m in TWENTY_FOUR_MOUNTAINS
        ],
    })


@router.get("/monthly_flying", summary="流月紫白飞星")
async def monthly_flying(
    year: int | None = Query(None, ge=1900, le=2100),
    month: int | None = Query(None, ge=1, le=12),
):
    """
    返回所选公历月份中各交节分段的年月紫白。旧式单月序调用请显式使用底层节月计算函数。
    """
    from core.fengshui.monthly_calendar import monthly_calendar
    from datetime import datetime
    now = datetime.now()
    year = year or now.year
    month = month or now.month
    return ApiResponse(success=True, data=monthly_calendar(year, month))


@router.post("/house_report", summary="同宅条件对照 — 玄空飞星与门主灶分别合参")
async def house_report(req: HouseReportRequest):
    """
    一栋房理气形法合断。

    Body: {
      "sitting_mountain": "子",   坐山（玄空理气）
      "year": 2026,
      "men": "坎", "zhu": "巽", "zao": "震",   门主灶（阳宅形法）
      "zao_facing": "南",         (可选)
      "birth_year": 1990, "gender": "male"   (可选，主人命卦)
    }
    """
    try:
        from datetime import datetime as _nowdt
        from core.fengshui.house_report import build_unified_house_report
        result = build_unified_house_report(
            sitting_mountain=req.sitting_mountain,
            year=req.year,
            men=req.men, zhu=req.zhu, zao=req.zao,
            zao_facing=req.zao_facing,
            birth_year=req.birth_year, gender=req.gender,
            birth_datetime=req.birth_datetime, birth_timezone=req.birth_timezone,
            analysis_year=req.analysis_year,
            site_observations=[r.model_dump() for r in req.site_observations],
        )
        if not result.get("available"):
            raise HTTPException(status_code=400, detail=result.get("error", "参数有误"))
        return ApiResponse(success=True, data=result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/yangzhai_sanyao", summary="阳宅三要 — 门主灶大游年断")
async def yangzhai_sanyao(req: YangzhaiSanyaoRequest):
    """
    《阳宅三要》门、主、灶三要断法。

    Body:
      {
        "men":  "坎" | "北" | 1 …  (大门卦位/方位)
        "zhu":  "巽" | "东南" …      (主房卦位/方位)
        "zao":  "震" | "东" …        (灶位卦位/方位)
        "zao_facing": "南"           (可选，灶口所向)
      }
    """
    try:
        from core.fengshui.yangzhai_sanyao import synthesize_full_judgment
        result = synthesize_full_judgment(
            men=req.men,
            zhu=req.zhu,
            zao=req.zao,
            zao_facing=req.zao_facing,
            floor=req.floor,
            jin=req.jin,
            first_star=req.first_star,
            liushi=req.liushi,
        )
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error", "参数有误"))
        result["methodology"] = {
            "school": "阳宅三要/八宅结构化规则",
            "strict_cross_school_consensus": False,
            "limitations": ["方位须现场测量；门主灶规则不能替代建筑、消防、通风和结构安全标准"],
        }

        # 命卦匹配（人宅相配 — 八宅明镜之命根）：据生年性别断主人命卦配宅
        try:
            from core.fengshui.yangzhai_mingua import analyze_mingua_match
            birth_boundary = resolve_birth_year(req.birth_year, req.birth_datetime, req.birth_timezone)
            result["birth_boundary"] = birth_boundary
            mm = analyze_mingua_match(result.get("men", {}), result.get("zhu", {}),
                                      result.get("zao", {}),
                                      birth_boundary["effective_year"] if birth_boundary else None, req.gender)
            if mm.get("available"):
                mm["methodology"]["year_boundary"] = birth_boundary["label"]
                mm["birth_boundary"] = birth_boundary
                result["mingua_match"] = mm
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "人宅命卦匹配", _e); mark_degraded(result, "mingua_match", "component_exception")

        # 六件套：① 宅相总论 ② 推理链 ③ 多视角 ④ 一致性审核
        try:
            from core.fengshui.yangzhai_overview import synthesize_overview
            ov = synthesize_overview(result)
            if ov.get("available"):
                result["overview"] = ov
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "宅相总论", _e); mark_degraded(result, "overview", "component_exception")
        try:
            from core.fengshui.yangzhai_synthesis import synthesize_zhaixiang
            mg = synthesize_zhaixiang(result)
            if mg.get("available"):
                result["zhaixiang_synthesis"] = mg
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "宅相推理链", _e); mark_degraded(result, "zhaixiang_synthesis", "component_exception")
        try:
            from core.fengshui.yangzhai_perspectives import build_perspectives
            pv = build_perspectives(result)
            if pv.get("available"):
                result["perspectives"] = pv
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "多视角整合", _e); mark_degraded(result, "perspectives", "component_exception")
        try:
            from core.fengshui.yangzhai_audit import audit_consistency
            ca = audit_consistency(result)
            if ca.get("available"):
                result["consistency_audit"] = ca
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "一致性审核", _e); mark_degraded(result, "consistency_audit", "component_exception")

        # 综合宅论（总汇合参 — 宅型纯净×门主局×灶局×命卦相配×六事）
        try:
            result["analysis_year"] = req.analysis_year  # 流年方位辅参用
            result["analysis_month"] = req.analysis_month  # 流月方位辅参用
            from core.fengshui.monthly_calendar import monthly_calendar
            result['monthly_calendar'] = monthly_calendar(req.analysis_year, req.analysis_month)
            result['annual_reference'] = result['monthly_calendar']['annual_reference']
            from core.fengshui.yangzhai_master import build_yangzhai_master_synthesis
            ms = build_yangzhai_master_synthesis(result)
            if ms.get("available"):
                result["master_synthesis"] = ms
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("fengshui", "综合宅论", _e); mark_degraded(result, "master_synthesis", "component_exception")

        from core.log import ensure_completeness
        return ApiResponse(success=True, data=attach_calculation(ensure_completeness(result), "yangzhai", req))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/yangzhai_layout", summary="阳宅三要 — 门卦八方游年布局表")
async def yangzhai_layout(men: str = Query("坎", min_length=1, max_length=8)):
    """给定门卦，返回该门八方游年，供布主、布灶择吉。"""
    try:
        from core.fengshui.yangzhai_sanyao import get_best_layout
        result = get_best_layout(men)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error", "参数有误"))
        return ApiResponse(success=True, data=result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/yangzhai_liushi", summary="阳宅六事 — 路井灶厕碓磨畜栏安置断")
async def yangzhai_liushi(req: YangzhaiLiushiRequest):
    """
    《阳宅十书·论六事》安置吉凶断（净者居吉方·秽者镇凶方）。

    Body:
      {
        "men": "坎" | "北" | 1 …,           (大门卦位/方位)
        "placements": { "井":"巽", "厕":"艮", "碓磨":"坤", "路":"震" }
                                            (各事安置方位；方位可为卦/八方/二十四山/洛书数，或"中宫")
      }
    """
    try:
        from core.fengshui.yangzhai_liushi import analyze_liushi
        result = analyze_liushi(
            men_gua=req.men,
            placements=req.placements,
        )
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error", "参数有误"))
        return ApiResponse(success=True, data=result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/yangzhai_liushi_guide", summary="阳宅六事 — 门卦六事宜方/忌方表")
async def yangzhai_liushi_guide(men: str = Query("坎", min_length=1, max_length=8)):
    """给定门卦，返回六事各自的宜方（净物吉方/秽物凶方）与忌方。"""
    try:
        from core.fengshui.yangzhai_liushi import liushi_best_positions
        result = liushi_best_positions(men)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error", "参数有误"))
        return ApiResponse(success=True, data=result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

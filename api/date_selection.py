"""
api/date_selection.py
=====================
FastAPI router for DateSelection (择日) endpoints.
"""
from fastapi import APIRouter, HTTPException
from models.common import ApiResponse, ContractRouter
from core.consultation.calculations import attach_calculation
from models.fengshui import DateSelectionRequest
from core.date_selection.selector import select_dates

router = ContractRouter(prefix="/date-selection", tags=["择日"])


@router.post("/select", summary="择日 — 选取吉日", response_model=ApiResponse)
async def select_auspicious_dates(req: DateSelectionRequest):
    """
    Return auspicious days for the given purpose in a month.
    """
    try:
        result = select_dates(
            purpose=req.purpose,
            year=req.year,
            month=req.month,
            birth_year=req.birth_year,
            birth_month=req.birth_month,
            birth_day=req.birth_day,
        )
        # 用事专条与同临制化已在共享引擎完成，HTTP 层不另算另一套结果。
        # 八字个性化（吉日按本人用神/冲克过滤 — 真个性化）
        try:
            if req.birth_year and req.birth_month and req.birth_day:
                from core.date_selection.personalize import personalize_days
                pz = personalize_days(result.get("all_days", []),
                                      req.birth_year, req.birth_month, req.birth_day,
                                      req.birth_hour if req.birth_hour is not None else 12,
                                      gender=req.gender or "male",
                                      eligible_dates={d.get("date") for d in result.get("auspicious_days", [])})
                if pz.get("available"):
                    result["personalization"] = pz
        except Exception as _e:
            from core.log import log_failure; log_failure("date_selection", "装配六件套/总汇", _e)

        # 选期总论合成（综合总论层：月令×首选吉日×次吉×忌避×三煞）
        try:
            from core.date_selection.overview import synthesize_overview
            ov = synthesize_overview(result)
            if ov.get("available"):
                result["overview"] = ov
        except Exception as _e:
            from core.log import log_failure; log_failure("date_selection", "装配六件套/总汇", _e)
        # 吉日力量推理链
        try:
            from core.date_selection.synthesis import synthesize_zeri
            mg = synthesize_zeri(result)
            if mg.get("available"):
                result["zeri_synthesis"] = mg
        except Exception as _e:
            from core.log import log_failure; log_failure("date_selection", "装配六件套/总汇", _e)
        # 多视角整合
        try:
            from core.date_selection.perspectives import build_perspectives
            pv = build_perspectives(result)
            if pv.get("available"):
                result["perspectives"] = pv
        except Exception as _e:
            from core.log import log_failure; log_failure("date_selection", "装配六件套/总汇", _e)
        # 一致性审核
        try:
            from core.date_selection.consistency_audit import audit_consistency
            ca = audit_consistency(result)
            if ca.get("available"):
                result["consistency_audit"] = ca
        except Exception as _e:
            from core.log import log_failure; log_failure("date_selection", "装配六件套/总汇", _e)
        # 综合总论（总汇合参 — 月令×通用首选×个人首选×忌避）
        try:
            from core.date_selection.master_synthesis import build_date_master_synthesis
            ms = build_date_master_synthesis(result)
            if ms.get("available"):
                result["master_synthesis"] = ms
        except Exception as _e:
            from core.log import log_failure; log_failure("date_selection", "装配六件套/总汇", _e)
        from core.log import ensure_completeness
        return ApiResponse(success=True, data=attach_calculation(ensure_completeness(result), "date", req))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

"""
api/liuyao.py
=============
FastAPI router for LiuYao (六爻) divination endpoints.
"""
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone, timedelta
from typing import Optional, List

from models.common import ApiResponse, ContractRouter
from core.consultation.calculations import attach_calculation
from models.liuyao import DivinationRequest
from core.liuyao.divination import (
    coin_divination, yarrow_divination, time_divination, number_divination, manual_divination,
)
from core.liuyao.interpreter import interpret
from core.liuyao.najia import annotate_with_najia, HEXAGRAM_PALACE

router = ContractRouter(prefix="/liuyao", tags=["六爻"])


@router.post("/divine", summary="占卜 — 起卦", response_model=ApiResponse)
async def divine(req: DivinationRequest):
    """
    Perform a LiuYao divination using the specified method.
    Methods: coin | yarrow | time | number | manual
    """
    try:
        method = req.method.lower()
        # Capture one UTC+8 instant for casting, Najia and later date candidates.
        now = (datetime.fromisoformat(req.query_time) if req.query_time else
               datetime.now(timezone(timedelta(hours=8))).replace(tzinfo=None))

        if method == "coin":
            result = coin_divination(req.yao_values)
        elif method == "yarrow":
            result = yarrow_divination()
        elif method == "time":
            result = time_divination(now)
        elif method == 'number':
            result = number_divination(req.numbers)
        elif method == "manual":
            if not req.yao_values or len(req.yao_values) != 6:
                raise ValueError("manual方法需要提供6个爻值 (6/7/8/9)")
            result = manual_divination(req.yao_values)
        else:
            raise ValueError(f"不支持的占卜方法: {method}")

        # Step 1: annotate with Najia (sets is_world, is_application, liu_qin, liu_shen, etc.)
        from core.calendar.ganzhi import ganzhi_from_index, _REF_DATE, _REF_DAY_IDX
        from core.calendar.solar_terms import day_ganzhi_at, month_dizhi_at
        # 占卦时刻：任何起卦皆有时间影响（月令定用神旺衰、日辰定应期），
        # 故所有方法（含手动/铜钱）均尊重 query_time；未给则取当前。
        # najia 日辰月令与应期推算基准共用此时刻，保证一致。
        # 日干支与月令一律走历法底座（节气月支、节气日干支），杜绝自造转换。
        _dgz = day_ganzhi_at(now)
        day_gan, day_zhi = _dgz[0], _dgz[1]
        month_zhi = month_dizhi_at(now)            # 节气月支（月建）
        # day_idx 仍据连续六十甲子推（najia 起伏神等需序号）
        day_delta = (now.date() - _REF_DATE).days
        day_idx = (_REF_DAY_IDX + day_delta) % 60
        hex_num    = result["original"]["number"]
        lower_name = result["original"]["lower"]["name"]
        upper_name = result["original"]["upper"]["name"]
        try:
            annotate_with_najia(
                result, hex_num, lower_name, upper_name,
                day_gan, day_idx, month_zhi,   # 第7参为 month_zhi（月令）：六爻旺衰严格按月令，非日支
            )
        except Exception as exc:
            from core.log import log_failure, mark_degraded
            log_failure("liuyao", "纳甲装配", exc)
            mark_degraded(result, "najia", "najia_annotation_failed", required=True)

        # 注入月日地支让 interpret 用（L-1 关系深度分析需要）
        result["month_zhi"] = month_zhi
        result["day_zhi"] = day_zhi
        result["day_gan"] = day_gan
        # 记录占卦时刻 —— 应期精算需以此为基准向后推日
        result["divine_date"] = now.isoformat()

        # Step 2: apply classical interpretation (now has is_world, liu_qin, etc.)
        interpreted = interpret(
            result, req.question,
            gender=getattr(req, "gender", "male"),
            is_proxy=getattr(req, "is_proxy", False),
            explicit_topic=getattr(req, "topic", None),
        )
        interpreted["methodology"] = {
            "school": "京房纳甲框架 + 项目用神七维合参",
            "calendar": "节气月建与日辰共用历法公共层",
            "strict_cross_school_consensus": False,
            "limitations": ["用神合参按作用条件分支裁决，不设加权成败净分；一卦只对应本次明确问题与起卦时刻"],
        }
        if interpreted.get('casting'):
            interpreted['methodology']['casting_method'] = interpreted['casting']['label']
            interpreted['methodology']['limitations'].append(interpreted['casting']['note'])

        # Full chapters replace client-side invented "iron rules". Navigation
        # remains distinct from the actually selected AI evidence packet.
        from core.liuyao.method_readings import chapter_readings
        interpreted['method_readings'] = chapter_readings()

        # 用神落爻多维断语：现伏×旺衰×动静化象×空破墓×元神×忌神×世应 → 综合成败
        try:
            from core.liuyao.yongshen_judgment import synthesize_yongshen_judgment
            yj = synthesize_yongshen_judgment(interpreted)
            if not yj.get('available'):
                raise ValueError('最终用神条件未完成')
            if yj.get("available"):
                interpreted["yongshen_judgment"] = yj
                # 伏神定位与三墓细分可能替换了前一阶段的候选和结论；
                # 展示总览、占事提示和力量面板必须读取同一份最终状态。
                from core.liuyao.duan_overview import build_duan_overview
                from core.liuyao.topic_templates import build_topic_verdict
                resolved = interpreted['zonghe_duan']
                from core.liuyao.yingqi_calculator import resolved_yingqi
                interpreted['yingqi'] = resolved_yingqi(interpreted)
                topic = interpreted.get('topic') or (interpreted.get('topic_analysis') or {}).get('topic', '')
                interpreted['duan_overview'] = build_duan_overview(resolved, interpreted.get('yingqi', {}), topic, req.question)
                interpreted['topic_verdict'] = build_topic_verdict(topic, resolved, interpreted.get('yaos', []))
                if isinstance(interpreted.get('topic_analysis'), dict):
                    interpreted['topic_analysis']['verdict'] = interpreted['topic_verdict'].get('verdict', '')
                    from core.liuyao.resolved_reading import timing_panel
                    interpreted['topic_analysis']['timing'] = timing_panel(interpreted)
                from core.liuyao.yongshen_synthesis import synthesize_yongshen_strength
                interpreted['yongshen_strength'] = synthesize_yongshen_strength(interpreted)
        except Exception as _e:
            from core.log import log_failure, mark_degraded
            log_failure("liuyao", "最终用神与应期同步", _e)
            interpreted['yingqi'] = {'available': False, 'reason': '最终用神与应期同步未完成，未沿用旧候选日期。'}
            if isinstance(interpreted.get('topic_analysis'), dict):
                from core.liuyao.resolved_reading import timing_panel
                interpreted['topic_analysis']['timing'] = timing_panel(interpreted)
            interpreted.pop('duan_overview', None)
            mark_degraded(interpreted, 'resolved_yingqi', 'final_use_timing_sync_failed', required=True)

        # 完整断卦合成：以所问为纲，织全卦信号成篇（置顶呈现 / 入 AI）
        try:
            from core.liuyao.full_reading import build_full_reading
            fr = build_full_reading(interpreted)
            if fr.get("available"):
                interpreted["full_reading"] = fr
        except Exception as _e:
            from core.log import log_failure; log_failure("liuyao", "装配六件套/总汇", _e)

        # 断卦一致性审核（确定性层）：核查跨模块矛盾，AI 审定层在前端按需调用
        try:
            from core.liuyao.consistency_audit import audit_consistency
            ca = audit_consistency(interpreted)
            if ca.get("available"):
                interpreted["consistency_audit"] = ca
        except Exception as _e:
            from core.log import log_failure; log_failure("liuyao", "装配六件套/总汇", _e)

        # 多视角整合解读：把全部子模块编为六视角，确保尽其用、无孤儿
        try:
            from core.liuyao.perspectives import build_perspectives
            pv = build_perspectives(interpreted)
            if pv.get("available"):
                interpreted["perspectives"] = pv
        except Exception as _e:
            from core.log import log_failure; log_failure("liuyao", "装配六件套/总汇", _e)

        # 综合总断（总汇合参 — 用神×世应×动爻×卦型×应期 → 成败+应期+提示）
        try:
            from core.liuyao.master_synthesis import build_liuyao_master_synthesis
            ms = build_liuyao_master_synthesis(interpreted)
            if ms.get("available"):
                interpreted["master_synthesis"] = ms
        except Exception as _e:
            from core.log import log_failure; log_failure("liuyao", "装配六件套/总汇", _e)

        from core.log import ensure_completeness
        # Replay obtained lines; later interpretation must not randomly cast again.
        values = {"老阴": 6, "少阳": 7, "少阴": 8, "老阳": 9}
        replay = {**req.model_dump(mode="json", exclude_none=True), 'query_time': now.isoformat()}
        if method not in ('number', 'time'):
            replay.update(method='manual', yao_values=[values[line['yao_type']] for line in interpreted['yaos']])
        return ApiResponse(success=True, data=attach_calculation(ensure_completeness(interpreted), "liuyao", req, replay=replay))

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/hexagram/{number}", summary="查卦 — 查询指定卦象")
async def get_hexagram(number: int):
    """Get full data for a specific hexagram by King-Wen number (1-64)."""
    try:
        from core.liuyao.hexagram_data import HEXAGRAM_DATA, HEXAGRAM_TRIGRAM_MAPPING
        from core.constants import TRIGRAMS
        if number < 1 or number > 64:
            raise ValueError("卦序必须在1-64之间")
        data    = HEXAGRAM_DATA[number]
        lower_n, upper_n = HEXAGRAM_TRIGRAM_MAPPING[number]
        return ApiResponse(success=True, data={
            "number":   number,
            "name":     data["name"],
            "upper":    {**TRIGRAMS[upper_n], "name": upper_n},
            "lower":    {**TRIGRAMS[lower_n], "name": lower_n},
            "judgment": data["judgment"],
            "image":    data.get("image", ""),
            "lines":    data.get("lines", {}),
            "interpretation": data.get("interpretation", ""),
        })
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/hexagrams", summary="列卦 — 获取所有64卦列表")
async def list_hexagrams():
    """Return a compact list of all 64 hexagrams."""
    from core.liuyao.hexagram_data import HEXAGRAM_DATA
    items = [
        {"number": n, "name": d["name"], "element": d.get("element", "")}
        for n, d in sorted(HEXAGRAM_DATA.items())
    ]
    return ApiResponse(success=True, data=items)


@router.get("/gua_static/{number}", summary="卦定式 — 装卦/持世/六爻应事静态断")
async def gua_static(number: int, gender: str = "male"):
    """
    某卦的静态断语三件套（不依赖摇卦日辰）：
      · 装卦定式（六爻纳甲地支/五行/六亲/世应）
      · 世爻六亲持世断
      · 384 爻六亲分类应事断（本卦六爻部分）
    gender: male/female，影响婚姻类用神取法。
    """
    try:
        if number < 1 or number > 64:
            raise ValueError("卦序必须在1-64之间")
        from core.liuyao.zhuang_gua import analyze_gua_static
        result = analyze_gua_static(number, gender=gender)
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error", "参数有误"))
        return ApiResponse(success=True, data=result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/gua_catalog", summary="卦目录 — 64卦世爻持世断速览")
async def gua_catalog():
    """返回 64 卦的世位/世爻六亲/持世口诀速览（供目录检索）。"""
    try:
        from core.liuyao.zhuang_gua import chi_shi_judgment, build_zhuang_gua
        items = []
        for n in range(1, 65):
            zg = build_zhuang_gua(n)
            cs = chi_shi_judgment(n)
            items.append({
                "number": n,
                "name": zg["gua_name"],
                "palace": zg["palace"],
                "gua_type": zg["gua_type"],
                "world_line": zg["world_line"],
                "world_liu_qin": cs["world_liu_qin"],
                "kou_jue": cs["kou_jue"],
            })
        return ApiResponse(success=True, data=items)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

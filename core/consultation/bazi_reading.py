"""Reproduce the selected BaZi feature through its existing endpoint function.

Never accept browser assessments as verified facts and never substitute a natal
chart for the fortune/compatibility/folk model the user is actually reading.
"""
from __future__ import annotations

import asyncio

LABELS = {'chart': '四柱全盘', 'fortune': '大运流年流月流日流时', 'career': '事业条件',
          'marriage': '婚姻条件', 'health': '传统养生文化', 'wealth': '财星条件',
          'compatibility': '双方结构比较', 'chenggu': '独立称骨民俗记录'}


def recompute_bazi_result(supplied):
    from api import bazi
    from models.bazi import BaziRequest, FortuneRequest, CompatibilityRequest
    snapshot = supplied.get('calculation_input') or {}
    try:
        if snapshot.get('module') != 'bazi' or snapshot.get('schema_version') != 1:
            raise ValueError('invalid snapshot')
        variant = snapshot.get('variant')
        if variant not in LABELS or not isinstance(snapshot.get('values'), dict):
            raise ValueError('invalid feature')
        schema = FortuneRequest if variant == 'fortune' else CompatibilityRequest if variant == 'compatibility' else BaziRequest
        request = schema(**snapshot['values'])
        endpoint = getattr(bazi, 'get_' + variant)
        result = asyncio.run(endpoint(request))
        if not result.success or not isinstance(result.data, dict):
            raise ValueError('calculation unavailable')
        actual = result.model_dump(mode='json')['data']
        if (actual.get('completeness') or {}).get('status') not in (None, 'complete'):
            raise ValueError('incomplete calculation')
        # Compare the displayed result, not just a handful of natal pillars.
        # Snapshot is validated above; original names are intentionally not read.
        differences = sorted(key for key in (supplied.keys() | actual.keys()) - {'calculation_input'}
                             if supplied.get(key) != actual.get(key))
        if variant == 'chart':
            chart = actual
        else:
            natal_request = request.birth if variant == 'fortune' else request.person_a if variant == 'compatibility' else request
            chart = bazi._build_and_analyze(natal_request) if variant not in ('compatibility', 'chenggu') else {}
            chart['_analysis_result'] = {key: value for key, value in actual.items() if key != 'calculation_input'}
            chart['_analysis_label'] = LABELS[variant]
        chart['_reading_variant'] = variant
        if variant == 'fortune':
            chart['_period_query'] = {k: v for k, v in (
                ('year', request.query_year), ('month', request.query_month), ('day', request.query_day)) if v is not None}
        note = f'已按原输入重放{LABELS[variant]}，使用该功能实际返回的结果；引擎候选不等于古籍定论。'
        if variant in ('compatibility', 'chenggu'):
            note += '本次只解释记录和能力边界，不借四柱通论为合婚或称骨补造传统方法。'
        return chart, {'origin': 'server_recalculation', 'status': 'mismatch' if differences else 'done',
                       'differences': differences, 'variant': variant,
                       'reading_limit': 'results_only' if variant in ('compatibility', 'chenggu') else None,
                       'note': '显示结果与原功能复算不一致，请重新计算。' if differences else note}
    except Exception:
        return {}, {'origin': 'client_context', 'status': 'failed',
                    'note': '该八字子功能的输入快照无效或原功能复算失败，请重新计算后再解读。'}

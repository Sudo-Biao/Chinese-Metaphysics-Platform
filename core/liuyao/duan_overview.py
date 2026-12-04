"""
core/liuyao/duan_overview.py
============================
六爻·断卦总览（综合断卦 × 应期联动）——「何事 · 吉凶 · 何时应」一体之断。

综合断卦（zonghe_duan）定吉凶之「然否」，应期（yingqi）定应验之「何时」，
二者本各自为政。本模块以吉凶之极性，重述应期落点之义：
  · 用神入墓，吉则「冲墓开库而事成」，凶则「墓开而祸发」；
  · 用神逢空，吉则「填实出空而事真」，凶则「出空之时凶显」；
  · 用神受引动之日，吉则吉事应此、凶则凶事应此。
合为一段总览，使占断有结论、有时点、有所循。

复用 zonghe_duan 之结论链与 yingqi 之 primary 落点，不另算用神。
"""
from __future__ import annotations
from typing import Dict, Any, Optional


def _polarity(conclusion: str) -> str:
    if "中" in conclusion:        # 「中（吉凶参半）」含吉凶二字，须先判
        return "中"
    if "吉" in conclusion:
        return "吉"
    if "凶" in conclusion:
        return "凶"
    return "中"


def _reframe_yingqi(primary: Optional[Dict[str, Any]], pol: str) -> str:
    """以吉凶极性重述应期落点。"""
    if not primary:
        return "本次无明确应期落点；这只表示现有条件未形成候选，不据此推定事态拖延或转为应月、应年。"
    date = primary.get("date", "")
    gz = primary.get("ganzhi", "")
    scope = primary.get("scope", "日")
    days = primary.get("days_ahead", "")
    typ = primary.get("type", "")
    when = f"{date}（{gz}{scope}，第{days}日）"

    # 据应期类型 + 吉凶极性 重述
    if "墓" in typ:
        if pol == "吉":
            return f"用神入墓、气闭未发，待{when}冲开墓库，用神出墓得用，吉事应此而成。"
        if pol == "凶":
            return f"用神入墓、气结难解，至{when}冲墓，墓开而患发，凶事应此而显。"
        return f"用神入墓，待{when}冲墓开库，事机始动。"
    if "空" in typ or "填实" in typ:
        if pol == "吉":
            return f"用神逢空、虚而未实，待{when}填实出空，事乃落实而成。"
        if pol == "凶":
            return f"用神逢空、凶暂未临，至{when}出空填实，凶事方真。"
        return f"用神逢空，待{when}填实出空，虚实方定。"
    if "合" in typ:
        if pol == "吉":
            return f"用神发动待合，至{when}合住用神，事机收束而成，吉应此时。"
        if pol == "凶":
            return f"本次综断偏凶，{when}逢合为待核应期；宜预作准备，复核合绊与制化条件，不以逢合保证转吉。"
        return f"用神发动待合，至{when}合而绊住，事于此时见分晓。"
    # 逢值/逢冲/回头 等：通用引动
    if pol == "吉":
        return f"至{when}用神得力引动（{typ}），吉事应此，可把握行事。"
    if pol == "凶":
        return f"至{when}用神受引动（{typ}），凶事应此，宜预为之备、避其锋。"
    return f"应期落于{when}（{typ}），吉凶于此时见分晓。"


def build_duan_overview(zonghe: Dict[str, Any], yingqi: Dict[str, Any],
                        topic: str = "", question: str = "") -> Dict[str, Any]:
    """合成「何事·吉凶·何时应」总览。"""
    if not zonghe or not zonghe.get("available"):
        return {"available": False}

    if zonghe.get('hidden_location_pending'):
        return {'available':True,'shi':topic or '所占之事','polarity':'待','conclusion':'待定位',
                'yingqi_text':'未定位飞伏，不推定出伏日期。', 'overview':zonghe['verdict']}
    # 已定位伏神，仍须按实际飞伏条件分析，不从未现直接推断现实隐伏。
    if zonghe.get("fu_shen"):
        return {
            "available": True,
            "shi": topic or "所占之事",
            "polarity": "待", "conclusion": zonghe.get('conclusion') or "待时",
            "yingqi_text": "伏神已定位；出伏与应期须核飞神、日月、动爻及空破墓绝，不预设只有一种出伏路径。",
            "overview": f"【{topic or '所占'}】" + (zonghe.get('verdict') or '用神伏藏，具体飞伏作用待核。'),
        }

    decision = zonghe.get('decision_model') or {}
    if decision:
        # 条件裁决不是旧模板的吉/凶/中三级。未裁决也不是吉凶参半，
        # 应期候选不因一句总断而升级为必然发生的日期。
        primary = (yingqi or {}).get('primary') or {}
        timing = (f"候选核查点：{primary.get('date', '')}（{primary.get('ganzhi', '')}，"
                  f"{primary.get('type', '')}）；须核该条件届时是否实际生效，不表示事情必在此日发生。"
                  if primary else '当前没有形成明确应期候选；不据此推定现实拖延或失败。')
        if (yingqi or {}).get('selection_pending'):
            timing = yingqi['state_summary'] + yingqi['verdict']
        return {'available':True, 'shi':topic or '所占之事', 'polarity':'待',
                'conclusion':decision.get('conclusion', '条件待核'),
                'status_label':decision.get('status_label', '条件待核'),
                'yong_liuqin':zonghe.get('yong_liuqin') or zonghe.get('yong_shen', ''),
                'yingqi_text':timing, 'primary_date':primary.get('date',''),
                'primary_ganzhi':primary.get('ganzhi',''), 'diagnostic_only':True,
                'overview':f"【{topic or '所占'}】" + decision.get('verdict', zonghe.get('verdict','')) + timing}

    conclusion = zonghe.get("conclusion", "中")
    conf = zonghe.get("confidence", "中")
    pol = _polarity(conclusion)
    yong_liuqin = zonghe.get("yong_liuqin", "") or zonghe.get("yong_shen", "")
    reasons = zonghe.get("reasoning", [])
    key_reason = reasons[0] if reasons else ""

    primary = (yingqi or {}).get("primary")
    yingqi_text = _reframe_yingqi(primary, pol)
    tempo = (yingqi or {}).get("tempo", "")

    # ── 总览成段 ──
    shi = topic or "所占之事"
    overview = (
        f"【{shi}】以{yong_liuqin or '用神'}为用神。{key_reason}"
        f"综断为【{conclusion}】（信心{conf}）。{yingqi_text}"
        + (f"（{tempo}）" if tempo else "")
    )

    return {
        "available": True,
        "shi": shi,
        "yong_liuqin": yong_liuqin,
        "polarity": pol,
        "conclusion": conclusion,
        "confidence": conf,
        "key_reason": key_reason,
        "yingqi_text": yingqi_text,
        "primary_date": (primary or {}).get("date", ""),
        "primary_ganzhi": (primary or {}).get("ganzhi", ""),
        "overview": overview,
    }

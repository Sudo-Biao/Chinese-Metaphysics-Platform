"""宅盘时间层：保留实际排布与历法口径，不能由星名推出灾病或投资建议。"""
from datetime import datetime
from core.calendar.reading_context import moment_context


def temporal_dimensions(data, module):
    from .xuankong_advanced import get_daily_directions, get_hourly_directions
    from .flying_stars import NINE_STARS
    now = datetime.now()
    year, month = data.get("analysis_year") or now.year, data.get("analysis_month") or now.month
    suffix = "方位" if module == "yangzhai" else ""
    dims = []
    rows = [("流日", f"当日 {now:%Y-%m-%d}；不是所选流年的同日", get_daily_directions, (now,)),
            ("流时", f"当下 {now:%Y-%m-%d %H:%M}；不是所选流年的同刻", get_hourly_directions, (now,))]
    for name, basis, fn, args in rows:
        try:
            positions = fn(*args)
            parts = [f"{label}在{positions[key]['dir']}" for key, label in
                     (("wenchang", "四绿文昌"), ("caiwei", "所选财星"), ("wuhuang", "五黄"),
                      ("bingfu", "二黑（传统称病符）"), ("taisui", "太岁"), ("sansha", "三煞"))
                     if isinstance(positions.get(key), dict) and positions[key].get("dir")]
            lead = f"{name}（{basis}）："
            text = lead + "、".join(parts) + "。这里只记录所选方法的星位，须与原盘及现场砂水分层对照；星名不等于实际灾病或财务结果。"
            dims.append({"dim": name + suffix, "domain": name + "辅参", "quality": "中",
                         "verdict": text, "time_basis": basis, "positions": positions})
        except (ValueError, KeyError, TypeError) as exc:
            dims.append({"dim": name + suffix, "domain": name + "辅参", "quality": "中",
                         "verdict": f"{name}未完成计算：{exc}", "available": False})
    from .monthly_calendar import monthly_calendar
    try:
        monthly = data.get('monthly_calendar') or monthly_calendar(year, month)
        if not monthly.get('available'):
            raise ValueError('本次流月历法未完成')
        descriptions = [
            f"{r['start_inclusive']}至{r['end_exclusive']}前：{r['month_ganzhi']}月，"
            f"月{r['monthly_center']}入中、年{r['annual_center']}入中"
            for r in monthly['segments']]
        annual = monthly['annual_segments']
        annual_text = []
        for segment in annual:
            positions = segment['positions']
            parts = [f"{label}在{positions[key]['dir']}" for key, label in
                (("wenchang", "四绿"), ("wuhuang", "五黄"), ("bingfu", "二黑"), ("taisui", "太岁"), ("sansha", "三煞"))]
            annual_text.append(f"{segment['start_inclusive']}至{segment['end_exclusive']}前，采用{segment['solar_year']}立春年、"
                               f"年{segment['annual_center']}（{NINE_STARS[segment['annual_center']]['name']}）入中：" + '、'.join(parts))
        house_basis = ''
        if module == 'xuankong' and data.get('year') is not None:
            yun = (data.get('yun') or {}).get('yun')
            house_basis = (f"本盘建宅／入伙年按输入{data['year']}年" + (f"，宅盘为第{yun}运" if yun else '')
                           + '；下列查询流年另按立春分段，不改写本盘定运。')
        dims.insert(0, {'dim': '流年' + suffix, 'domain': '流年辅参', 'quality': '中',
            'verdict': house_basis + f'所选公历{year}年{month}月的实际流年层（UTC+08:00）：' + '；'.join(annual_text) + '。' + monthly['scope'],
            'time_basis': monthly['basis'], 'segments': annual})
        dims.insert(1, {'dim': '流月' + suffix, 'domain': '流月辅参', 'quality': '中',
            'verdict': f'公历{year}年{month}月按交节分段（UTC+08:00）：' + '；'.join(descriptions) + '。' + monthly['scope'],
            'time_basis': monthly['basis'], 'segments': monthly['segments']})
    except (ValueError, KeyError, TypeError, RuntimeError):
        dims.insert(0, {'dim': '流年' + suffix, 'domain': '流年辅参', 'quality': '中',
            'available': False, 'verdict': '查询时段的流年历法未完成；不能把公历年号冒作立春年。'})
        dims.insert(1, {'dim': '流月' + suffix, 'domain': '流月辅参', 'quality': '中',
            'available': False, 'verdict': '流月历法未完成；不按公历月份冒算整月星位。'})
    current, _ = moment_context()
    dims.append(current)
    return dims

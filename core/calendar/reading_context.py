"""仅组织时间记录；不据当下五行生成吉凶，不替代各模块的时间推理。"""
from datetime import datetime, timedelta
from .current_moment import current_sizhu, moment_brief


def moment_context(value=None, *, recorded_query=False):
    when = datetime.fromisoformat(str(value).replace("/", "-")) if value else datetime.now()
    moment = current_sizhu(when)
    basis = "这是本次查询记录时点，不改写出生时刻或本命盘。" if value and recorded_query else (
        "这是输入的起盘时点，不是服务器现在。" if value else "这是查询时的历法背景，不改写本命盘或宅盘。")
    text = "当下时间层：" + moment_brief(moment) + basis
    text += "时点记录不等于事件应期或行动吉凶。"
    return {"dim": "当下", "domain": "当下", "quality": "中", "verdict": text}, moment


def shichen_window(value):
    when = datetime.fromisoformat(str(value).replace("/", "-"))
    index = ((when.hour + 1) // 2) % 12
    hour = (index * 2 - 1) % 24
    start = when.replace(hour=hour, minute=0, second=0, microsecond=0)
    if start > when:
        start -= timedelta(days=1)
    end = start + timedelta(hours=2)
    return (f"起局时辰窗口：此局取{'子丑寅卯辰巳午未申酉戌亥'[index]}时"
            f"（{start:%Y-%m-%d %H:%M}–{end:%Y-%m-%d %H:%M}"
            f"{'，次日' if end.date() > start.date() else ''}，UTC+08:00）。"
            "这是时盘的时辰归属，不是事情发生的期限；应期须按所问远近、用神及具体条件另论。")

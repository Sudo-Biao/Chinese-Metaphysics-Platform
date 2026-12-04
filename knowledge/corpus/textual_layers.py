"""Lossless navigation of explicit markers in two fixed electronic editions.

This is structural segmentation, not authorship attribution or scan collation.
Every range is a Unicode-code-point slice of the unchanged reading projection.
Unknown revisions and ambiguous boundaries never receive guessed layer labels.
"""
from __future__ import annotations

import re

ZHOUYI_EDITION = "zhouyi-kanripo-kr1a0001"
ZHOUYI_REVISION = "8284adbf9e3435d713180e24f05bf75f8b7d1d96"
QINGJING_EDITION = "qingjing-jing-kanripo-kr5c0001"
QINGJING_REVISION = "cf731b3a131bb5c39c68ca940c050578d564410a"
NOTE = "按该固定电子版本的显式题头分层；不改原字，不代表作者考定、异文裁决或影印逐页校勘。"


def _ranges(text, marks):
    marks = sorted(marks, key=lambda item: item[0])
    if not marks or marks[0][0] != 0 or len({m[0] for m in marks}) != len(marks):
        raise ValueError("层次边界重复或缺少起点")
    return [{"start": start, "end": marks[i + 1][0] if i + 1 < len(marks) else len(text),
             "kind": kind, "label": label}
            for i, (start, kind, label) in enumerate(marks)]


def _zhouyi(text, number):
    if number >= 65:
        names = ["繫辭上", "繫辭下", "說卦", "序卦", "雜卦"]
        name = names[number - 65]
        match = re.search(r"^《" + name + r"》", text, re.M)
        if not match:
            raise ValueError("传文题头不符")
        return _ranges(text, [(0, "transmission", name + "传")]), {"line_statements": 0}
    heading = re.search(r"^《(.+?)第[^》]+》", text, re.M)
    if not heading or chr(0x4DC0 + number - 1) not in text:
        raise ValueError("卦题或卦序不符")
    wenyan = list(re.finditer(r"^《文言》", text, re.M))
    if len(wenyan) != (1 if number <= 2 else 0):
        raise ValueError("文言标记不符")
    boundary = wenyan[0].start() if wenyan else len(text)
    main = text[:boundary]
    lines = list(re.finditer(r"^(初[九六]|[九六][二三四五]|上[九六])(?=[、：，。\s])", main, re.M))
    if len(lines) != 6 or [m[1].replace("九", "").replace("六", "") for m in lines] != ["初", "二", "三", "四", "五", "上"]:
        raise ValueError("六爻题头数量或次序不符")
    tuan = list(re.finditer(r"^《彖》", main, re.M))
    xiang = list(re.finditer(r"^《象》", main, re.M))
    first_commentary = min([m.start() for m in tuan + xiang] + [lines[0].start()])
    gua = list(re.finditer(r"^《" + re.escape(heading[1]) + r"》", main[:first_commentary], re.M))
    if len(gua) != 1 or len(tuan) != 1 or len(xiang) != (1 if number == 1 else 8 if number == 2 else 7):
        raise ValueError("卦辞或彖象题头数量不符")
    marks = [(0, "paratext", "题名与卦画"), (gua[0].start(), "jing", "经 · 卦辞")]
    marks += [(m.start(), "jing", "经 · " + m[1]) for m in lines]
    marks += [(m.start(), "transmission", "传 · 彖传") for m in tuan]
    marks += [(m.start(), "transmission", "传 · 象传（本篇合排）" if number == 1 else "传 · 象传") for m in xiang]
    extra = list(re.finditer(r"^用([九六])(?=[、：，。\s])", main, re.M))
    if len(extra) != (1 if number <= 2 else 0):
        raise ValueError("用九用六标记不符")
    marks += [(m.start(), "jing", "经 · 用" + m[1]) for m in extra]
    marks += [(m.start(), "transmission", "传 · 文言传") for m in wenyan]
    return _ranges(text, marks), {"line_statements": 6, "additional_yong_statements": len(extra),
                                 "tuan_present": True, "xiang_present": True, "wenyan_present": bool(wenyan)}


def _qingjing(text):
    body = list(re.finditer(r"^老君曰", text, re.M))
    if len(body) != 2:
        raise ValueError("经文起点不符")
    marks = [(0, "paratext", "同卷目录与题名")]
    marks += [(m.start(), "jing", "经文 · 老君曰" + ("（前段）" if i == 0 else "（后段）")) for i, m in enumerate(body)]
    for title, label in [("仙人葛仙翁曰", "附文 · 题葛仙翁曰"), ("左玄眞人曰", "附文 · 题左玄真人曰"),
                         ("正一眞人曰", "附文 · 题正一真人曰")]:
        matches = list(re.finditer(r"^[ \u3000]*" + title, text, re.M))
        if len(matches) != 1 or matches[0].start() <= body[-1].start():
            raise ValueError("附文边界不符")
        marks.append((matches[0].start(), "appendix", label))
    return _ranges(text, marks), {"body_blocks": 2, "attributed_appendices": 3}


def textual_structure(edition: str, key: str, revision: str, text: str) -> dict:
    base = {"note": NOTE, "collation_verified": False, "authorship_verified": False, "segments": []}
    known = (edition, revision) in ((ZHOUYI_EDITION, ZHOUYI_REVISION), (QINGJING_EDITION, QINGJING_REVISION))
    if not known:
        return {**base, "status": "not_indexed"}
    try:
        if edition == ZHOUYI_EDITION:
            match = re.fullmatch(r"KR1a0001_(\d{3})\.txt", key)
            if not match or not 1 <= int(match[1]) <= 69:
                raise ValueError("未登记的篇卷")
            segments, counts = _zhouyi(text, int(match[1]))
        elif key == "KR5c0001_000.txt":
            segments, counts = _qingjing(text)
        else:
            raise ValueError("未登记的篇卷")
        assert "".join(text[s["start"]:s["end"]] for s in segments) == text
        return {**base, "status": "explicit_markers_indexed", "segments": segments, "counts": counts}
    except (ValueError, AssertionError):
        return {**base, "status": "needs_review", "note": "篇卷显式标记与固定结构不符，停止自动分层，保留原文供核对。"}

"""1926年本《子平真诠·论用神成败救应》的逐路线结构核验。

原文保留在 reviewed_sections；这里是程序解释，不冒充古文。
透、藏、根、相合、所在柱位逐项核对；强弱轻重不以计数代替。
"""
from core.constants import CANGGAN, SHISHEN, TIANGAN_WUXING

PILLARS = (("year_pillar", "年"), ("month_pillar", "月"), ("day_pillar", "日"), ("hour_pillar", "时"))
PAIR = {"甲": "己", "己": "甲", "乙": "庚", "庚": "乙", "丙": "辛", "辛": "丙",
        "丁": "壬", "壬": "丁", "戊": "癸", "癸": "戊"}


def analyze_geju_conditions(chart, pattern):
    from .yongshen_conditions import stem_evidence
    records = stem_evidence(chart)
    groups = {"财": {"正财", "偏财"}, "印": {"正印", "偏印"}, "比劫": {"比肩", "劫财"},
              "食伤": {"食神", "伤官"}, "官杀": {"正官", "七杀"}}
    checks = []

    def seen(name, exposed=False):
        gods = groups.get(name, {name})
        return [r for r in records if r["ten_god"] in gods and (not exposed or r["exposure"] == "透")]

    def predicate(name):
        if name.endswith("不见"):
            god = name[:-2]
            hits = seen(god)
            return {"condition": name, "matched": not hits, "evidence": hits}
        if name.endswith("有根"):
            god = name[:-2]
            hits = [r for r in seen(god, exposed=True) if r.get("same_stem_roots")]
        else:
            exposed = name.endswith("透")
            god = name[:-1] if exposed else name
            hits = seen(god, exposed)
        return {"condition": name, "matched": bool(hits), "evidence": hits}

    def route(name, requires, needs, counters=()):
        premises = [predicate(x) for x in requires]
        constraints = [predicate(x) for x in counters]
        matched = all(c["matched"] for c in premises)
        opposed = [c for c in constraints if c["matched"]]
        status = ("premise_missing" if not matched else "opposed" if opposed else "structural_match")
        checks.append({"route": name, "structural_candidate": matched,
                       "status": status, "status_label": {"premise_missing": "前提未齐",
                         "opposed": "结构具备但有牵制", "structural_match": "结构具备·须核作用"}[status],
                       "premises": premises, "counter_checks": constraints,
                       "unresolved_conditions": needs if matched else [],
                       "established": False})

    if pattern == "正官格":
        route("官逢财印", ["正官", "财", "印"], ["核官根刑冲破害、财印位置及制化有效性"], ["伤官", "七杀"])
        route("伤官见官而透印解之", ["正官", "伤官", "印透"], ["须核印能制伤且不伤官，不能以印出现即作救应"], ["财透"])
    elif pattern in ("正财格", "偏财格"):
        route("财旺生官", ["财", "正官"], ["核财旺与官星承接、生官是否反泄财太过"], ["伤官", "七杀"])
        route("财逢食生", ["财", "食伤"], ["核身强带比、食财位置与实际生化"], ["七杀", "偏印"])
        route("财格透印", ["财", "印透"], ["财印位置安帖、两不相克须另核，不按两星共现判成"])
        route("财逢劫而透食化之", ["财", "比劫", "食伤透"], ["先核比劫夺财，再核食伤是否有效通关"], ["偏印"])
    elif pattern in ("正印格", "偏印格"):
        route("官印相生", ["正官", "印"], ["核官印承接及日主承受，勿与官格佩印混同"], ["财透"])
        route("印轻逢杀", ["印", "七杀"], ["核印轻与杀生印是否有情"], ["财透"])
        route("身印两旺用食伤泄气", ["印", "食伤透"], ["核身印两旺而可泄，不能见偏印食神即定夺食"], ["财透"])
        route("印多逢财", ["印", "财透"], ["核印多、财透根轻；不得把所有财印共存都判坏印"])
        route("财坏印以劫护印", ["印", "财", "比劫"], ["先证财确实坏印，再核比劫的制财位置及力量"])
    elif pattern == "食神格":
        route("食神生财", ["食神", "财"], ["核身能生食及食财实际承接"], ["偏印", "七杀"])
        route("食带杀而无财", ["食神", "七杀", "财不见"], ["核食制杀有效及身食杀轻重"])
        route("弃食就杀而透印", ["食神", "七杀", "印透"], ["与食神制杀分路核查，不可同时记成两个吉条件"])
    elif pattern == "伤官格":
        route("伤官生财", ["伤官", "财"], ["核财有根承泄及身之承受"], ["七杀", "正官"])
        route("伤官佩印", ["伤官", "印透", "印有根"], ["核伤官旺、日主需求及印制伤效力"], ["财透"])
        route("伤官带杀无财", ["伤官", "七杀", "财不见"], ["核制杀效力；金水见官为另条条件，不能泛化"])
    elif pattern == "月刃格":
        route("阳刃用官杀", ["比劫", "官杀透", "财透", "印透", "伤官不见"], ["另核阳刃位置、官杀制刃效力；官杀混杂须分清"])
    elif pattern in ("建禄格", "月劫格"):
        route("建禄用官", ["正官透", "财", "印"], ["核月令建禄及官星作用"], ["伤官"])
        route("月劫用财而透食", ["财透", "食伤透"], ["核食伤化劫生财的作用位置"], ["七杀"])

    combinations = []
    exposed = [(i, label, chart[key]["tiangan"]) for i, (key, label) in enumerate(PILLARS)]
    for i, label, stem in exposed:
        for j, other_label, other in exposed:
            if j > i and PAIR.get(stem) == other:
                combinations.append({"stems": stem + other, "pillars": [label, other_label],
                                     "adjacent": j - i == 1, "transformed": None,
                                     "note": "天干五合结构；非合化成立证明"})
    summary = "；".join(f"{r['route']}：{r['status_label']}" for r in checks)
    return {"available": bool(checks), "method_id": "ziping-1926-route-predicates-v2",
            "source_chapter_ids": ["ziping-yongshen-1926", "ziping-chengbai-1926"],
            "reader_href": "/knowledge?reviewed=ziping-chengbai-1926",
            "pattern": pattern, "status": "已核结构·逐路线合参", "route_checks": checks, "stem_evidence": records,
            "stem_combinations": combinations, "summary": summary, "established": False,
            "limitations": ["结构核验与有效生克分层；权轻权重及其他篇章例外不由有无计数代替"]}

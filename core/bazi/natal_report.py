"""面向读者的本命正文。只编排本盘已有规则输出，不将简断冒充古籍原话。"""
import hashlib
import json

from core.constants import CANGGAN, SHISHEN, TIANGAN_WUXING
from .application_readings import month_line, candidate_line
from .yongshen_conditions import PILLARS, stem_evidence


# 象义用于解释十神在这张盘中的角色，不把位置推成真实履历。
GLOSS = {
    "比肩": "自己能投入的力量，以及与同辈并行做事", "劫财": "与他人共同投入时如何分工、分配",
    "食神": "把所学慢慢做成可以交付的成果", "伤官": "表达见解、改进既有做法",
    "正财": "可支配的资源与日常安排", "偏财": "资源的流转与调配",
    "正官": "明确的职责、秩序与约定", "七杀": "外来的要求与应对压力的方式",
    "正印": "学习、凭据与持续的支持", "偏印": "专门知识与间接的支持",
}


def _section(key, title, brief, paragraphs, facts, sources=()):
    paragraphs = list(dict.fromkeys(p for p in paragraphs if p))
    facts = list(dict.fromkeys(f for f in facts if f))
    return {"id": key, "title": title, "brief": brief, "paragraphs": paragraphs,
            "facts": [{"id": f"{key}.{i}", "text": f} for i, f in enumerate(facts, 1)],
            "source_chapter_ids": list(dict.fromkeys(sources))}


def _branch_links(chart, label):
    # Only describe explicit pairs as pairs (a three-branch configuration or
    # a partial 刑 has different semantics). Never infer a real-life event.
    links = []
    relations = chart.get("relations") or {}
    for group in ("chong", "he", "hai", "po"):
        for row in relations.get(group, []):
            pillars, branches = row.get("pillars", []), row.get("branches", [])
            if len(pillars) == len(branches) == 2 and label + "柱" in pillars:
                links.append("与".join(p[0] + "支" + b for p, b in zip(pillars, branches)) + "构成" + row["type"])
    return list(dict.fromkeys(links))


def build_natal_report(chart):
    dm = chart["day_master"]
    element = TIANGAN_WUXING[dm]
    positions = stem_evidence(chart)
    pillars = [(k.split("_")[0], n, chart[k]["tiangan"], chart[k]["dizhi"]) for k, n in PILLARS]
    line = "、".join(n + "柱" + stem + branch for _, n, stem, branch in pillars)
    _, _, _, month = pillars[1]
    main = CANGGAN[month][0]
    month_god = SHISHEN[dm, main]
    roots = [r["location"] + "藏" + r["stem"] for r in positions if r["exposure"] == "藏" and r["element"] == element]
    root_text = "四支的同五行根落在" + "、".join(roots) + "。" if roots else f"四支藏干中没有{element}根。"
    visible = [r for r in positions if r["exposure"] == "透"]
    surface = "、".join(r["location"] + r["stem"] + "为" + r["ten_god"] for r in visible)
    sections = [_section("overview", "整盘先看什么", f"{dm}{element}生于{month}月，月令本气取{month_god}。",
        [f"这张盘是{line}。以日干{dm}{element}为中心，出生月的本气是{main}，在十神关系中为{month_god}。"
         f"它给全盘定下的起点，是{GLOSS[month_god]}。",
         surface + "。这是原局直接摆在天干上的三种位置；" + root_text.replace("。", "") + "，是另一层支撑。"],
        [line, month_line(chart), surface, root_text])]

    for key, label, stem, branch in pillars:
        god, hidden = SHISHEN[dm, stem], CANGGAN[branch]
        head_god = SHISHEN[dm, hidden[0]]
        hidden_text = "、".join(s + "（" + SHISHEN[dm, s] + "）" for s in hidden)
        basis = (f"日干{dm}{element}是全盘排十神的参照" if key == "day" else f"{label}干{stem}透{god}")
        plain = {"year": f"从年柱看，明处的{god}对应{GLOSS[god]}。",
                 "month": f"这一柱的分量和其他三柱不同：用月支{branch}定时令，再辨本气{hidden[0]}和透出的{stem}各自起什么作用。",
                 "day": f"日干{stem}代表这张盘的观察中心，坐下{branch}的本气是{hidden[0]}。换成十神语言，贴着日主的这一层是{head_god}，取象为{GLOSS[head_god]}。",
                 "hour": f"时柱为全盘补进的明线是{god}，取象为{GLOSS[god]}。"}[key]
        if key in ("year", "hour"):
            plain += (f"支中本气也是{god}，干支在同一条线上。" if god == head_god else
                      f"支中本气却是{head_god}，对应{GLOSS[head_god]}。同一柱的明处和底层各有侧重。")
        links = _branch_links(chart, label)
        echoes = [n + "干" + s for _, n, s, _ in pillars if n != label and s == stem]
        link_text = ("；".join(links[:2]) + "。" if links else "")
        if echoes:
            link_text += "同一个" + stem + "也出现在" + "、".join(echoes) + "，这几处可以对读。"
        sections.append(_section(key, label + "柱 · " + stem + branch, basis + f"，支以{hidden[0]}为本气。",
            [plain, f"{label}支{branch}所藏为{hidden_text}。" + link_text],
            [basis, f"{label}支{branch}藏{hidden_text}", *links[:2]]))

    strength = (chart.get("strength_info") or {}).get("monthly_status")
    checked = (chart.get("geju_cheng_bai") or {}).get("condition_evaluation") or {}
    pattern = chart.get("pattern")
    route = candidate_line({**checked, "pattern": pattern}) if pattern else ""
    roots_clashed = [r["location"] for r in (chart.get("strength_info") or {}).get("root_checks", []) if r.get("clashed_by")]
    structural = (f"{dm}{element}在{month}月的时令状态为「{strength}」。" if strength else month_line(chart)) + root_text
    if roots_clashed:
        structural += "其中" + "、".join(dict.fromkeys(roots_clashed)) + "又逢原局支冲，根气和牵制在同一处。"
    th = chart.get("tiaohou") or {}
    climate = []
    for s in dict.fromkeys(th.get(k) for k in ("primary", "secondary", "secondary2")):
        if not s:
            continue
        loc = (th.get("stem_locations") or {}).get(s) or {}
        where = (loc.get("exposed") or []) + (loc.get("hidden") or [])
        climate.append(f"{s}见于" + "、".join(where) if where else f"{s}在四柱透藏中未见")
    section_status = (f"按月令取{pattern}为候选" if pattern else "先辨月令与根气")
    sections.append(_section("structure", "格局、根气与调候", section_status + "，调候另论。",
        [structural, route or (f"取格线索落在{pattern}。这是月令一路；和天干上{surface}分别对读。" if pattern else ""),
         "另看季节寒暖燥湿，调候所列候选依次为：" + "；".join(climate) + "。这里说的是季节所需，不等同于全盘喜忌。" if climate else ""],
        [structural, route or section_status, *climate], checked.get("source_chapter_ids") or []))

    life = chart.get("life_aspects") or {}
    missing = []
    for key, engine, title, brief in (
        ("career", "career", "职事与做事方式", "职事之象，辨其所出，察其所承。"),
        ("wealth", "wealth", "财星与资源的来去", f"{dm}所克者为财，透藏各有其位。"),
        ("relationships", "marriage", "关系与配偶宫", f"日支{pillars[2][3]}为宫，星与宫参看。"),
        ("elements", "health", "五行在盘中如何分布", "察其透藏，再别时令。"),
    ):
        aspect = life.get(engine) or {}
        if not aspect.get("analysis"):
            missing.append(title)
            continue
        selected = [r["text"] for r in aspect.get("reading_sections", []) if r.get("title") in {
            "换成日常语言", "财的去向", "同场的牵制", "宫位的关系", "宫内本气", "日主所在"}]
        if key == "relationships":
            pal = pillars[2][3]
            if aspect.get("clash_present"):
                selected.append(f"就日支{pal}看，宫位与他柱有冲。用生活经验对读，重点是两套安排怎样协调，例如两人对时间或分工各有想法时如何商量；这与断定关系会分合是两回事。")
            elif aspect.get("harmony_present"):
                selected.append(f"日支{pal}与他柱相合。用日常关系作比，重点在双方的安排如何相互牵连、怎样议定共同的事。")
            else:
                selected.append(f"本盘的关系线索集中在{pal}宫内的藏干和配偶星的实际位置。宫内是{GLOSS[SHISHEN[dm, CANGGAN[pal][0]]]}这层取象。")
        sections.append(_section(key, title, brief, [aspect["analysis"], *selected], [aspect["analysis"], *selected[:2]]))

    fortune = chart.get("current_fortune") or {}
    if fortune.get("available"):
        year = fortune["current_year"]
        dy, ly = fortune.get("current_dayun") or {}, fortune.get("current_liunian") or {}
        if dy:
            window = f"{dy['start_year']}—{dy['end_year'] - 1}年的交运年份窗口为{dy['ganzhi']}大运"
            if year == dy["start_year"]:
                window += "；这一年正值换运，年内交接以交运时刻为界"
        elif fortune.get("pre_yun"):
            first = fortune.get("next_dayun") or {}
            window = f"按{year}年定位，首步大运尚未开始" + (f"，首个交运年份是{first['start_year']}年" if first.get("start_year") else "")
        else:
            window = f"{year}年在本盘已排大运窗口之外，本节只列可定位的流年"
        annual = f"{year}年按所选年份列{ly['ganzhi']}，岁干为{ly['shishen']}" if ly.get("ganzhi") else ""
        transit = [(v.get("transit_decision") or {}).get("pillar_reading") or {} for v in (dy, ly)]
        def period_text(reading):
            return "".join(reading.get(k, "") for k in ("lead", "interaction", "plain"))
        contacts = [v.get("interaction") for v in transit]
        sections.append(_section("cycles", "所选年份：大运与流年", window + "。",
            [window + "。" + period_text(transit[0]),
             annual + "。" + period_text(transit[1]) if annual else "",
             f"放回日常语言，大运的{dy['shishen']}侧重{GLOSS[dy['shishen']]}，流年的{ly['shishen']}侧重{GLOSS[ly['shishen']]}。前者是阶段背景，后者是这一年叠加的主题。"
             if dy.get("shishen") in GLOSS and ly.get("shishen") in GLOSS else ""],
            [window, annual, *(v.get("lead") for v in transit), *contacts]))
    else:
        missing.append("大运与流年")
    # Fingerprint the *actual edition of the reading*, not a name, birthday or account.
    report = {"schema_version": 1, "title": "本命四柱详解", "pillar_line": line, "sections": sections,
              "missing_sections": missing, "status": "partial" if missing or chart.get("completeness", {}).get("status", "complete") != "complete" else "complete"}
    wire = json.dumps(report, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    report["report_id"] = hashlib.sha256(wire).hexdigest()
    return report

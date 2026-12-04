"""把已核出的四柱位置整理成专题答文。以下为程序释义，不作古籍引文。"""
from core.constants import CANGGAN, TIANGAN_WUXING, SHISHEN, WUXING_KE
from .yongshen_conditions import PILLARS


def section(title, text):
    return {"title": title, "text": text}


def positions(records, gods):
    hits = [r for r in records if r["ten_god"] in gods]
    # 仅决定阅读顺序；不将位置排序当作旺衰评分。
    return sorted(hits, key=lambda r: (r["exposure"] != "透", r["pillar"] != "月",
                                        {"本气": 0, "中气": 1, "余气": 2}.get(r.get("root_level"), 0)))


def at(r):
    if r["exposure"] == "透":
        roots = r.get("same_stem_roots", [])
        return f"{r['location']}透{r['stem']}{r['ten_god']}" + ("，同干根见" + "、".join(roots) if roots else "")
    return f"{r['location']}{r['root_level']}藏{r['stem']}{r['ten_god']}"


def month_line(chart):
    dm, month = chart["day_master"], chart["month_pillar"]["dizhi"]
    head = CANGGAN[month][0]
    return f"{dm}{TIANGAN_WUXING[dm]}日主，{month}月本气为{head}{TIANGAN_WUXING[head]}，对日主是{SHISHEN[dm, head]}。"


def candidate_line(ctx):
    rows = [r for r in ctx.get("route_checks", []) if r.get("structural_candidate")]
    if not rows:
        return ""
    # 明列另一条受制的路线，而非一概把同时出现的结构判为成格。
    texts = []
    for row in rows[:2]:
        limits = [p["condition"] for p in row.get("counter_checks", []) if p.get("matched")]
        texts.append(row["route"] + ("有其组合，同时见" + "、".join(limits) if limits else "具备所列星位组合"))
    return f"以本盘{ctx['pattern']}候选分路看，" + "；".join(texts) + "。这里指组合已见，成格强弱另论。"


def career_reading(chart, ctx):
    all_rows = ctx["relevant_stems"]
    groups = [("官杀", {"正官", "七杀"}, "职责、规程与外部要求"),
              ("印", {"正印", "偏印"}, "学习、凭据与支持"),
              ("食伤", {"食神", "伤官"}, "表达、制作与交付成果"),
              ("财", {"正财", "偏财"}, "资源安排与成果的承接")]
    month_god = SHISHEN[chart["day_master"], CANGGAN[chart["month_pillar"]["dizhi"]][0]]
    pattern_god = (ctx.get("pattern") or "").removesuffix("格")
    ranked = []
    for name, gods, gloss in groups:
        hits = positions(all_rows, gods)
        if hits:
            if pattern_god in gods: hits.sort(key=lambda r: r["ten_god"] != pattern_god)
            ranked.append((name,hits,gloss,pattern_god in gods,month_god in gods))
    ranked.sort(key=lambda v: (not v[3], not v[4], v[1][0]["exposure"] != "透"))
    if not ranked:
        return month_line(chart) + "事业所看的官、印、食伤和财，在本命此层均未列出；明处是日主同类。", []
    name, hits, gloss, from_pattern, from_month = ranked[0]
    basis = f"本盘以{ctx['pattern']}为取格候选" if from_pattern else "从月令本气看" if from_month else "从四柱可见的星位看"
    lead = f"{basis}，{at(hits[0])}。放在职事上，这是{gloss}这一面。"
    # 同有一类财官，因有无食、印、财相接，白话落点也应有别。
    pairings = {
        "财": [("食伤","食伤生财，把做出的成果转为可使用的资源"),("官杀","财能生官杀，资源与所负职责连在一起")],
        "官杀": [("印","官杀生印，职责与学习、凭据或支持相连"),("财","财生官杀，资源的安排与责任相连")],
        "食伤": [("财","食伤生财，重点在把想法做成可交付的东西"),("印","印克食伤，技艺表达与规范约束同时出现")],
        "印": [("官杀","官杀生印，职责要求与学习、资质相连"),("财","财克印，资源安排与学习支持之间同时见到牵制")],
    }
    by_name = {v[0]:v for v in ranked}
    for other, gloss_pair in pairings.get(name,[]):
        if other in by_name:
            lead += f"{at(by_name[other][1][0])}；按生克取象，{gloss_pair}。"
            break
    facts = [section("月令与位置", month_line(chart) + (at(ranked[1][1][0])+"。" if len(ranked)>1 else at(hits[0])+"。"))]
    route = candidate_line(ctx)
    if route:
        facts.append(section("格局中的作用", route))
    if len(ranked) > 1:
        facts.append(section("换成日常语言", f"若拿工作经历对读，可对照两件具体事：哪一件需要{gloss}，哪一件更依赖{ranked[1][2]}。这是此盘两类职事象义的区别。"))
    return lead, facts


def wealth_reading(chart, ctx):
    rows = ctx["relevant_stems"]
    wealth = positions(rows, {"正财", "偏财"})
    food = positions(rows, {"食神", "伤官"})
    peers = positions(rows, {"比肩", "劫财"})
    officer = positions(rows, {"正官", "七杀"})
    el = WUXING_KE[TIANGAN_WUXING[chart["day_master"]]]
    shown = [r for r in wealth if r["exposure"] == "透"]
    where = "、".join(dict.fromkeys(r["location"] for r in wealth if r["exposure"] == "藏"))
    lead = (f"本盘以{el}为财。" + (at(shown[0]) + "，财星在明处。" if shown else
            f"财星藏在{where}，年、月、时干未透财；财的线索在地支。" if wealth else
            "三处客干及四支藏干均未见正偏财，财星要到带财的岁运再另看。"))
    if wealth and food:
        lead += f"{at(food[0])}，{food[0]['element']}生{el}，因此原局已有食伤生财的上下游。"
    elif wealth and peers:
        lead += f"{at(peers[0])}，日主同类与财同场，财的分配是本盘的另一条线索。"
    parts = [section("财从哪里来", month_line(chart) + (
        f"{at(food[0])}，其{food[0]['element']}生财星之{el}，盘中可见从食伤到财的生路。" if food and wealth else
        at(food[0]) + "，原局有生财的上游，财星本身未现。" if food else
        "原局未见食伤；本盘财的来路不取食伤生财。"))]
    if wealth and officer:
        parts.append(section("财的去向", f"{at(officer[0])}；财{el}生{officer[0]['element']}，这条线把资源与职责联系起来。"))
    if peers and wealth:
        parts.append(section("同场的牵制", at(peers[0]) + "，与日主同类，也能克财。财与比劫同在，是资源使用、分配的另一面。"))
    route = candidate_line(ctx)
    if route:
        parts.append(section("月令格局", route))
    return lead, parts


def marriage_reading(chart, ctx, relations):
    palace = chart["day_pillar"]["dizhi"]
    hits = positions(ctx["relevant_stems"], {"正财","偏财","正官","七杀"})
    in_palace = next((r for r in hits if r["location"] == "日支"+palace), None)
    lead = f"日支{palace}是此法的配偶宫。" + (at(in_palace)+"，配偶星就在本宫。" if in_palace else
           at(hits[0]) + "，配偶星与宫位分处。" if hits else "配偶宫的位置明确，本命四柱透藏未列出该法所取的配偶星。")
    links = "；".join(r["from"]+"与"+r["to"]+r["type"] for r in relations)
    return lead, [section("宫位的关系", links+"。" if links else f"年、月、时三支逐一对照，均与日支{palace}无六合、六冲。"),
                  section("宫内本气", f"{palace}的本气是{CANGGAN[palace][0]}，对日主为{SHISHEN[chart['day_master'], CANGGAN[palace][0]]}。")]


def element_reading(chart, counts):
    dm = chart["day_master"]
    visible = {e: [] for e in counts}
    hidden = {e: [] for e in counts}
    for key, label in PILLARS:
        p = chart[key]
        visible[TIANGAN_WUXING[p["tiangan"]]].append(label+"干"+p["tiangan"])
        for stem in CANGGAN[p["dizhi"]]:
            hidden[TIANGAN_WUXING[stem]].append(label+"支"+p["dizhi"]+"藏"+stem)
    latent = [e for e in counts if hidden[e] and not visible[e]]
    absent = [e for e in counts if not visible[e] and not hidden[e]]
    lead = month_line(chart) + "四柱天干可直接看到" + "、".join(e for e in counts if visible[e]) + "。"
    if latent: lead += "另有" + "、".join(latent) + "只见于地支藏干。"
    if absent: lead += "按此次四干与藏干口径，未见" + "、".join(absent) + "。"
    return lead, [section("日主所在", "、".join(visible[TIANGAN_WUXING[dm]])+"属"+TIANGAN_WUXING[dm]+"。"),
                  section("计数口径", "四柱各记一个天干，每支的藏干逐个记入；月令旺衰另列，不在这里加权。")]

"""《穷通宝鉴》整季上下文、月序与分支事实，不能由三个候选字代替整篇。

固定电子传本单独署源，绝不冒充1926影印已校版本。正文不改字；
程序所做的是条件定位与盘面计算，原书历史断语不等于个案事实。
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re

from core.constants import CANGGAN, LIUCHONG

MONTHS = "寅卯辰巳午未申酉戌亥子丑"
STEMS = "甲乙丙丁戊己庚辛壬癸"
PILLARS = (("year_pillar","年"),("month_pillar","月"),("day_pillar","日"),("hour_pillar","时"))
SOURCE_ID = "qiongtong-wikisource-2294674"
SOURCE_SHA = "e78684ffec25c2c38573aacb24d48fa9d457519b0bc62b82b328ccd01eb9599e"
SOURCE_PATH = Path(__file__).resolve().parents[2] / "knowledge/corpus/data/research_texts" / SOURCE_ID / "reading.txt"
# 次序只表示通论起点，不将“或”“无某用某”压成一个无条件用神名单。
ORDERS = {
    "甲":"丙癸 庚丁戊 庚壬 癸丁庚 癸丁庚 丁庚 丁庚 丁丙庚 丁癸 庚丁丙 丁庚丙 庚丁",
    "乙":"丙癸 丙癸 癸丙 癸辛 癸丙 癸丙 丙癸己 癸丙 癸辛 丙戊 丙 丙",
    "丙":"壬庚 壬 壬甲 壬庚 壬庚 壬庚 壬 壬 甲壬 甲戊庚 壬戊 壬甲",
    "丁":"庚甲 庚甲 甲庚 甲庚 甲庚 甲壬庚 甲丙庚 甲丙庚 甲庚 甲庚 甲庚 甲庚",
    "戊":"丙甲癸 丙甲癸 甲丙癸 甲丙癸 壬甲 癸丙甲 丙癸甲 丙癸 甲癸 甲丙 丙甲 丙甲",
    "己":"丙 甲癸丙 丙癸甲 癸丙辛 癸丙辛 癸丙辛 癸丙辛 癸丙辛 癸丙甲 丙甲 丙甲 丙甲",
    "庚":"丙甲 丁甲 甲丁 壬戊丙 壬癸 丁甲 丁甲 丁甲丙 甲壬 丁甲丙 丁甲丙 丙丁甲",
    "辛":"己壬庚 壬甲 壬甲 壬癸甲 壬己癸 壬庚 壬 壬 壬甲 壬丙 壬丙 丙壬",
    "壬":"庚丙 戊辛庚 甲庚 壬辛庚 癸庚辛 辛甲癸 戊丁 甲庚 甲丙 戊丙庚 戊丙 丙丁甲",
    "癸":"辛丙庚 庚辛 丙辛甲 辛庚壬 庚辛壬 庚辛 丁甲 辛丙 辛甲 庚辛 丙辛 丙",
}
MONTH_NOTES = {
    "甲卯":"庚与丁、戊分路；不是丙火固定列为次用。",
    "甲午":"通论先癸；原篇另有乏癸用丁、向北运的分支，不能输出缺癸必贫。",
    "甲未":"先丁后庚，原文明确无癸亦可，不沿用旧表癸居首。",
    "甲申":"先丁后庚，不将庚或壬自动排在丁前。",
    "甲酉":"丁、丙、庚并论；木局、比劫等分支可另取庚，不能把通论顺序等同唯一用神。",
    "甲戌":"通论丁癸，另论丁壬癸配戊己及庚得所；木多才另论庚。",
    "甲子":"丁先庚后、丙次；须另核癸伤丁、戊己制水等分支。",
    "甲丑":"先庚劈甲，丁次之，不沿用丁丙庚旧表。",
    "乙辰":"癸先丙后；戊仅在水局等分支出现，不是土厚再用戊。",
    "乙午":"夏至前后取用不同，金水多又反取丙；未核节令时刻不得以农历半月代替。",
    "乙未":"金水多时丙为尊，其余分路合参；不能仅以一字存在就认定金水多。",
    "乙酉":"白露后秋分前取癸，秋分后丙癸并用；不是整个酉月一律先丙。",
    "乙丑":"固定电子本三冬篇未清楚列出独立十二月段，暂只用冬篇共论，不冒称十二月专条已校。",
    "丙卯":"己是无壬时的替代分支，不与壬无条件并列。",
    "丙午":"炎上另格与常规壬庚取法分开，不能说壬是所有盘的唯一用神。",
    "丙亥":"木、水、火分势另用庚、戊、壬，先按全盘展开，而非固定甲戊壬。",
    "丙子":"原篇壬、戊分述，壬多再核戊与甲；不是把壬列首后又一概标为忌。",
    "丁午":"有火局与无火局两路不同；前者论庚壬癸，后者水透时需甲，不能乱用甲。",
    "戊午":"先壬次甲，丙酌用；原篇以癸力微另论，不等同壬。",
    "己戌":"秋篇先癸后丙；九月土盛另取甲疏，不能漏掉此支。",
    "庚巳":"壬、丙、戊须分病用药，原篇明确不是拘执先后。",
    "庚未":"丁甲通论；支土局先甲后丁，癸伤丁不是次辅用。",
    "庚戌":"甲疏、壬洗，忌己浊壬；不是固定列丁次用。",
    "辛申":"壬为尊，甲戊酌用；癸不可泛作壬的替代。",
    "辛午":"壬己兼用，原篇又明言壬癸己三者皆用；无壬以癸代用是另一分支，不等于有壬禁止用癸。透藏、不冲、得地分别核查。",
    "辛酉":"壬为通论；无戊不宜用甲，金局无壬另用丁。",
    "辛未":"壬庚通论；戊出才分论甲制，须核隔位、甲己合、庚制甲；只有未中一己见壬反忌甲。",
    "壬寅":"无比肩羊刃不必用戊；必须排除日干自身被误计为比肩。",
    "壬卯":"先戊后辛、庚次；旧表先庚次戊顺序有误。",
    "壬巳":"壬比肩、辛发源、庚佐；日干壬不是额外的壬比肩。",
    "壬未":"辛、甲、癸分述，不将庚冒充原篇次用。",
    "壬申":"戊根在辰戌与申中受病之戊须分开，不能只问盘中有没有戊。",
    "癸辰":"清明、谷雨分段；谷雨后辛甲酌用，不从公历月号或农历十五推定。",
    "癸未":"原篇上、下半月气序不同，尚须核分界方法，不以农历半月硬切。",
    "癸酉":"丙辛隔位同透为专门条件，不能丙辛同在就当有用。",
    "癸丑":"丙为通论；壬戊、丁火夜生、比肩与子丑、金水木火局另路，不是丙丁两字齐见即贵。",
}

@lru_cache(maxsize=1)
def full_season_contexts():
    raw = SOURCE_PATH.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("调候电子传本校验失败，不沿用旧摘句")
    text = raw.decode("utf-8")
    heading = re.compile(r"(?m)^三[春夏秋冬][甲乙丙丁戊己庚辛壬癸][木火土金水]\s*$")
    found = list(heading.finditer(text))
    if len(found) != 40:
        raise ValueError("调候整季目录不齐")
    sections = {}
    for index,match in enumerate(found):
        stop = found[index+1].start() if index+1 < len(found) else len(text)
        # 下一日干/五行总论不能混入本季。
        following = text[match.end():stop]
        next_heading = re.search(r"(?m)^论[甲乙丙丁戊己庚辛壬癸木火土金水]+\s*$",following)
        if next_heading:
            following = following[:next_heading.start()]
        title = match.group().strip()
        sections[(title[2],title[1])] = {"title":title,"text":following.strip(),
            "start_line":text[:match.start()].count("\n")+1}
    return sections

def monthly_entry(dm, month):
    if dm not in ORDERS or month not in MONTHS:
        return {"primary":"","desc":"无对应日干节气月","advice":""}
    index = MONTHS.index(month)
    order = ORDERS[dm].split()[index]
    season = "春夏秋冬"[index//3]
    note = MONTH_NOTES.get(dm+month,"按本季全篇核透藏、通根、克合及例外；通论次序并非最终取用。")
    return {"primary":order[0],"secondary":order[1:2],"secondary2":order[2:3],
        "desc":note,"advice":"古文在完整上下文内保留；先核前提、再核牵制和救应，不由候选干的有无预测个人际遇。",
        "source_chapter_id":({"巳":"qiongtong-xin-si-1926","午":"qiongtong-xin-wu-1926",
                               "未":"qiongtong-xin-wei-1926"}.get(month,"") if dm=="辛" else ""),
        "context_key":(dm,season)}

def analyze_month_context(chart):
    dm, month = chart["day_master"],chart["month_pillar"]["dizhi"]
    entry = monthly_entry(dm,month)
    if not entry["primary"]:
        return {"available":False,**entry}
    # 日主不是“另一重比肩”，透与藏、正气与余气亦不能互换。
    locations = {s:{"exposed":[],"hidden":[],"roots":[],"present":False} for s in STEMS}
    stems, branches = [],[]
    for index,(key,label) in enumerate(PILLARS):
        p = chart[key]
        gan,zhi = p["tiangan"],p["dizhi"]
        stems.append(gan)
        branches.append(zhi)
        if key != "day_pillar":
            locations[gan]["exposed"].append(label+"干")
        for order,hidden in enumerate(CANGGAN[zhi]):
            locations[hidden]["hidden"].append(label+"支"+zhi)
            locations[hidden]["roots"].append({"pillar":label,"branch":zhi,"level":("本气","中气","余气")[order]})
    for value in locations.values():
        value["present"] = bool(value["exposed"] or value["hidden"])
        for root in value['roots']:
            root['clashed_by'] = [{'pillar':PILLARS[i][1], 'branch':b}
                                  for i,b in enumerate(branches) if LIUCHONG.get(root['branch']) == b]
            root['effective'] = None
            root['scope'] = '同干藏支与受冲位置分别记录；有冲不等于拔根，无冲也不等于根气已有效。'
    exposed = lambda s: bool(locations[s]["exposed"])
    present = lambda s: locations[s]["present"]
    groups = []
    for name,required in (("三合木","亥卯未"),("三合火","寅午戌"),("三合金","巳酉丑"),("三合水","申子辰"),
                          ("三会木","寅卯辰"),("三会火","巳午未"),("三会金","申酉戌"),("三会水","亥子丑"),
                          ("四库","辰戌丑未")):
        missing = [b for b in required if b not in branches]
        groups.append({"name":name,"branches":list(required),"missing":missing,"complete":not missing,
                       "transformed":None,"note":"支齐是结构，不自动等于合化或从格成立"})
    combinations = []
    for i,s in enumerate(stems):
        for j in range(i+1,4):
            if s+stems[j] in ("甲己","己甲","乙庚","庚乙","丙辛","辛丙","丁壬","壬丁","戊癸","癸戊"):
                combinations.append({"stems":s+stems[j],"pillars":[PILLARS[i][1],PILLARS[j][1]],
                                     "adjacent":j-i==1,"transformed":None})
    checks = []
    for stem in entry["primary"]+entry["secondary"]+entry["secondary2"]:
        loc = locations[stem]
        checks.extend([
            {"condition":stem+"透干","matched":bool(loc["exposed"]),"evidence":loc["exposed"],"scope":"日干自身不作另透一干"},
            {"condition":stem+"藏支","matched":bool(loc["hidden"]),"evidence":loc["roots"],"scope":"本中余气逐柱列，不与透干混算"},
            {"condition":stem+"透而通同干根","matched":bool(loc["exposed"] and loc["hidden"]),
             "evidence":loc["roots"],"scope":"有根与根是否受冲合另核，不用根数代替力度"},
        ])
    branches_out = []
    def route(name, matched, order, original, interpretation, unresolved=()):
        branches_out.append({"name":name,"matched":matched,"candidate_stems":list(order),
            "original":original,"interpretation":interpretation,
            "unresolved_conditions":list(unresolved),"established":False})
    key = dm+month
    if key=="甲午":
        route("乏癸用丁",not present("癸") and present("丁"),"丁",
              "或五月乏癸，用丁亦可，要运行北地为隹。",
              "无癸不自动判贫；丁的所在、北方岁运与全盘另核。",["丁火实际作用","岁运是否符合"])
    if key=="甲未":
        route("丁庚一路",present("丁") and present("庚"),"丁庚","先丁后庚，无癸亦可。",
              "原篇不要求此路必须有癸，缺癸不作一票否决。",["丁庚得用与其他克合"])
    if dm in ("甲","乙","丙","庚","辛","壬","癸"):
        # 这些月段明分缺主用时替代之干，替代并非完全等价。
        alternatives = {"丙卯":("壬","己"),"丙巳":("壬","癸"),
                        "丙酉":("壬","癸"),"庚卯":("丁","丙"),"庚午":("壬","癸"),
                        "辛午":("壬","癸"),"癸巳":("辛","庚")}
        if key in alternatives:
            preferred,fallback = alternatives[key]
            route("缺"+preferred+"时另论"+fallback,not present(preferred) and present(fallback),fallback,"",
                  "此为所据月段的替代候选；保留本季全篇及差等条件，不把替代干等同首用。",["替代干得地、克合与原篇其余前提"])
    if key=="壬寅":
        extra_water = exposed("壬") or exposed("癸")
        blade = "子" in branches
        route("无比肩羊刃不必用戊",not extra_water and not blade,"庚丙",
              "凡壬日无比肩羊刃者，不必用戊，专用庚金，以丙为佐。",
              "先核除日主外比劫与子刃，再决定戊是否进入本路。",["庚丙实际承接"])
    if key=="壬申":
        checks.append({"condition":"辰戌中戊根","matched":any(b in ("辰","戌") for b in branches),
                       "evidence":[r for r in locations["戊"]["roots"] if r["branch"] in ("辰","戌")],
                       "scope":"本篇分辰戌戊与申中戊，不以申中藏戊代替"})
    if key=="辛午":
        route("壬癸己并论",all(present(s) for s in '壬癸己'),"壬癸己",
              "五月辛金，壬、癸、己、三者皆用。",
              "三者均须按本篇合参；缺壬以癸替代的一支不排斥有壬时癸也参与。不是三字一见便已得调。",
              ["各干透藏与得地","不冲与受制","水土轻重及原篇分支"])
        checks.extend([
            {"condition":"壬己两透","matched":exposed("壬") and exposed("己"),"scope":"己藏支不代替己透干"},
            {"condition":"己藏支","matched":bool(locations["己"]["hidden"]),"scope":"与己透另列"},
            {"condition":"支见癸水","matched":bool(locations["癸"]["hidden"]),"scope":"癸透干不能代替支见癸"},
            {"condition":"壬透","matched":exposed("壬"),"scope":"另核壬得地、受制及火局"},
            {"condition":"寅午戌三支齐备","matched":set("寅午戌").issubset(branches),
             "scope":"仅为三合支齐，不等同火局合化有效；缺支不证明火不旺，三会和季节火势另核"},
        ])
    if key=="辛未":
        only_wei_ji = len(locations["己"]["hidden"])==1 and locations["己"]["hidden"][0].endswith("未") and not exposed("己")
        route("只有未中一己而见壬",only_wei_ji and present("壬"),"壬庚",
              "或只有未中一己，见了壬水，又为湿泥。不可见甲，甲出，反作平人。",
              "此路不因土月便机械添加甲。",["其余土干与支局","壬水实际作用"])
        route("戊出分论甲制",exposed("戊"),"壬庚甲","但忌戊出，得甲制之，方吉。",
              "须再看甲是否存在、甲己隔位、庚是否制甲，不能只见戊就宣布已救。",
              ["甲制戊效力","甲己合绊","庚制甲"])
    if key=="辛酉":
        route("无戊不宜用甲",not present("戊"),"壬","无戊、不宜用甲。",
              "旧表固定列甲次用不适用于此路。")
    if key=="癸酉":
        pairs = [(i,j) for i,a in enumerate(stems) for j,b in enumerate(stems) if a=="丙" and b=="辛"]
        checks.append({"condition":"丙辛隔位同透","matched":any(abs(i-j)>1 for i,j in pairs),
            "evidence":[[PILLARS[i][1],PILLARS[j][1]] for i,j in pairs],
            "scope":"隔位与合绊分开核；仅同透不能代替隔位"})
    # 节内分段所需输入不得凭农历十五补造，候选两路均返回供条件核验。
    divisions = {"乙午":("夏至","癸","丙癸"),"乙酉":("秋分","癸","丙癸"),
                 "癸辰":("谷雨","丙","丙辛甲"),"癸未":("原篇月内气序分界","庚辛壬","庚辛")}
    if key in divisions:
        boundary,before,after = divisions[key]
        from datetime import datetime, timezone, timedelta
        from core.calendar.solar_terms import _get_solarterm_dt
        cst = timezone(timedelta(hours=8))
        supplied = chart.get('birth_clock_dt') or (chart.get('true_solar_time') or {}).get('original') or chart.get('birth_dt')
        instant = datetime.fromisoformat(supplied) if supplied else None
        if instant and instant.tzinfo:
            instant = instant.astimezone(cst).replace(tzinfo=None)
        split = _get_solarterm_dt(instant.year,boundary) if instant and key != '癸未' else None
        matched = instant < split if split is not None else None
        note = (f'出生钟表时刻{instant.isoformat()}，{boundary}{split.isoformat()}，均为UTC+8；真太阳时不与钟表节气混比。'
                if split is not None else '原篇未明写节名的半月分法不猜定大暑或农历十五；保留分支待核。')
        route(boundary+"前",matched,before,"",note,[] if split else [boundary+"分界与出生时刻"])
        route(boundary+"后",not matched if matched is not None else None,after,"",note,[] if split else [boundary+"分界与出生时刻"])
        for row in branches_out[-2:]:
            row['time_basis'] = {'birth':instant.isoformat() if instant else None,
                'boundary':split.isoformat() if split else None,'timezone':'UTC+08:00','equality':'交节瞬间归后段'}
    context = full_season_contexts()[entry["context_key"]]
    # 手录分支的引文必须存在于固定全文；失配不把改写句当原文。
    for row in branches_out:
        original = row["original"]
        if original and original not in context["text"]:
            row["original"] = ""
            row["quotation_status"] = "改写说明，原文请见完整篇章"
    primary = entry["primary"]
    loc = locations[primary]
    verdict = (f"{dm}日{month}月先列{primary}："
               + ("透于"+"、".join(loc["exposed"]) if loc["exposed"] else
                  "仅藏于"+"、".join(loc["hidden"]) if loc["hidden"] else "本盘未见")
               + f"；已核{len(checks)}项透藏与结构，分支另列，不据一字直接定成败。")
    return {"available":True,**{k:v for k,v in entry.items() if k!="context_key"},
        "day_master":dm,"month_zhi":month,"grade":"整篇条件对读","level":"neutral","verdict":verdict,
        "primary_in_chart":loc["present"],
        "secondary_in_chart":locations[entry["secondary"]]["present"] if entry["secondary"] else None,
        "secondary2_in_chart":locations[entry["secondary2"]]["present"] if entry["secondary2"] else None,
        "source":"《穷通宝鉴》固定电子传本；已校影印月段另链，不混称同一版本",
        "stem_locations":locations,"condition_checks":checks,"branch_routes":branches_out,
        "branch_groups":groups,"stem_combinations":combinations,
        "chapter_context":{**context,"research_id":SOURCE_ID,"sha256":SOURCE_SHA,
            "url":"https://zh.wikisource.org/w/index.php?title=穷通宝鉴&oldid=2294674",
            "license":"CC-BY-SA-4.0","attribution":"维基文库贡献者；固定修订2294674",
            "eligible_for_rag":False,"collation_complete":False,
            "status_label":"整季电子录文对读·尚未全篇影印校勘"},
        "assessment_scope":"通论与分支分开，实际透藏、通根、合干、支局逐项计算",
        "limitations":["完整电子录文仍含待校字形和命例表格，不能宣称全书原刻逐字校勘完成",
                        "合化、从格及作用轻重需全盘分法合参，不能用出现次数代替"],
    }

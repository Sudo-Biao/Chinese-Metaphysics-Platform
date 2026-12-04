"""特殊结构逐项核验：先月令，再透藏、根、刑冲与成败路线。

三命外格与子平月令法分别署源，不把共现算成吉格数量；
保留所有检测函数名以兼容调用方，不吞掉执行失败。
"""
from __future__ import annotations
from core.constants import CANGGAN, SHENSHA, SHISHEN, TIANGAN_WUXING, WUXING_KE, WUXING_SHENG
from .yongshen_conditions import stem_evidence, PILLARS
from .geju_conditions import analyze_geju_conditions
from .qisha_conditions import analyze_qisha_conditions
from .relations import LIU_CHONG, LIU_HAI, LIU_PO, HU_XING, ZI_XING, SAN_XING_GROUPS

LUWEI = dict(zip("甲乙丙丁戊己庚辛壬癸","寅卯巳午巳午申酉亥子"))
YANGREN = dict(zip("甲丙戊庚壬","卯午午酉子"))
TIANYI_GUI = SHENSHA.get("天乙贵人",{})
ZAQI = set("辰戌丑未")
KUI_GANG = {("庚","辰"),("庚","戌"),("壬","辰"),("戊","戌")}
SOURCE6 = {"work":"三命通会","edition":"四库全书本电子录文","chapter":"卷六",
           "url":"https://zh.wikisource.org/wiki/三命通會_(四庫全書本)/卷06",
           "collation_complete":False}
GONG = {
    ("癸亥","癸丑"):("拱禄","子"),("癸丑","癸亥"):("拱禄","子"),
    ("丁巳","丁未"):("拱禄","午"),("己未","己巳"):("拱禄","午"),("戊辰","戊午"):("拱禄","巳"),
    ("甲申","甲戌"):("拱贵","酉"),("乙未","乙酉"):("拱贵","申"),("甲寅","甲子"):("拱贵","丑"),
    ("戊申","戊午"):("拱贵","未"),("辛丑","辛卯"):("拱贵","寅"),
}

def _valid(chart):
    return chart.get("day_master") in LUWEI and all(
        (chart.get(k) or {}).get("tiangan") in LUWEI and
        (chart.get(k) or {}).get("dizhi") in CANGGAN for k,_ in PILLARS)

def _records(chart):
    return stem_evidence(chart)

def _seen(chart,*gods):
    return [r for r in _records(chart) if r["ten_god"] in gods]

def _branches(chart):
    return [(label,chart[key]["dizhi"]) for key,label in PILLARS]

def _harms(chart,targets):
    """逐柱记录所涉刑冲害破；重复一支不伪作三刑两支。"""
    output = []
    branches = _branches(chart)
    for i,(a,x) in enumerate(branches):
        for j,(b,y) in enumerate(branches):
            if j<=i or not ({x,y}&set(targets)):
                continue
            pair = frozenset((x,y))
            names = [name for name,table in (("冲",LIU_CHONG),("害",LIU_HAI),("破",LIU_PO),("刑",HU_XING)) if pair in table]
            if x==y and x in ZI_XING:
                names.append("自刑")
            if x!=y and any({x,y}<=group for group,_ in SAN_XING_GROUPS):
                names.append("刑支相见")
            for name in names:
                output.append({"type":name,"pillars":[a,b],"branches":[x,y]})
    return output

def _void(chart):
    from core.calendar.ganzhi import ganzhi_index
    day = chart["day_pillar"]
    try:
        group = ganzhi_index(day["tiangan"],day["dizhi"])//10
    except ValueError:
        return None
    return list(("戌亥","申酉","午未","辰巳","寅卯","子丑")[group])

def _links(records):
    """实际露干之间的五行关系，列明隔位，不当成有效生克强度。"""
    rows = []
    shown = [r for r in records if r["exposure"]=="透"]
    order = {"年":0,"月":1,"日":2,"时":3}
    for a in shown:
        for b in shown:
            if a is b:
                continue
            x,y = a["element"],b["element"]
            relation = "生" if WUXING_SHENG[x]==y else "克" if WUXING_KE[x]==y else None
            if relation:
                rows.append({"from":a["location"]+a["stem"]+a["ten_god"],
                             "to":b["location"]+b["stem"]+b["ten_god"],
                             "relation":relation,"adjacent":abs(order[a["pillar"]]-order[b["pillar"]])==1,
                             "effective":None})
    return rows

def _result(name,matched,condition="",records=(),checks=(),evaluation=None,source=None,unresolved=()):
    records = list(records)
    exposed = [r for r in records if isinstance(r,dict) and r.get("exposure")=="透"]
    hidden = [r for r in records if isinstance(r,dict) and r.get("exposure")=="藏"]
    evidence = [r["location"]+r["stem"]+"（"+r["ten_god"]+"）" for r in records if isinstance(r,dict)]
    return {"name":name,"matched":bool(matched),"auspicious":None,"established":False,
        "condition":condition,"evidence":evidence,"stem_evidence":records,
        "exposed_evidence":exposed,"hidden_evidence":hidden,"interaction_links":_links(records) if records else [],
        "condition_checks":list(checks),"evaluation":evaluation or {},"source":source or
            {"work":"子平真诠","chapter":"论用神成败救应","reader_href":"/knowledge?reviewed=ziping-chengbai-1926"},
        "unresolved_conditions":list(unresolved),
        "interpretation":condition+"。透藏、位置、牵制与救应如下分列；命中结构不是格局已成或个人吉凶结论。" if matched else "未命中此项结构。",
        "assessment_label":"结构核对·分路合参" if matched else "前提未齐"}

def detect_rilu_guishi(chart):
    dm = chart["day_master"]
    hour = chart["hour_pillar"]["dizhi"]
    records = _seen(chart,"正官","七杀","比肩","劫财")
    harms = _harms(chart,[hour])
    voids = _void(chart)
    checks = [{"condition":"官杀透藏","matched":any(r["ten_god"] in ("正官","七杀") for r in records)},
              {"condition":"时禄受刑冲破害","matched":bool(harms),"evidence":harms},
              {"condition":"时禄旬空","matched":hour in voids if voids is not None else None},
              {"condition":"月禄重复","matched":chart["month_pillar"]["dizhi"]==hour}]
    return _result("日禄归时格",LUWEI[dm]==hour,f"{dm}禄在{hour}，核时支及月令另取",records,checks,
        source={**SOURCE6,"section":"归禄"},
        unresolved=["月令财官优先取法","身旺与岁运承接","三命归禄与子平月令法的分歧"])

def detect_guanyin_xiangsheng(chart):
    officials = _seen(chart,"正官")
    kills = _seen(chart,"七杀")
    seals = _seen(chart,"正印","偏印")
    evaluation = analyze_geju_conditions(chart,"正印格") if officials else analyze_qisha_conditions(chart)
    name = "官印相生" if officials else "七杀用印"
    checks = []
    for label, rows in (("正官", officials), ("七杀", kills), ("印星", seals),
                        ("财星", _seen(chart,"正财","偏财"))):
        for exposure in ("透", "藏"):
            hits = [r for r in rows if r['exposure'] == exposure]
            checks.append({'condition':label + ('透干' if exposure == '透' else '藏支'),
                           'matched':bool(hits), 'evidence':hits})
    checks.append({'condition':'官杀并见', 'matched':bool(officials and kills),
                   'evidence':officials + kills})
    for label, rows in (("官杀", officials + kills), ("印星", seals)):
        hits = [r for r in rows if r['exposure'] == '透' and r.get('same_stem_roots')]
        checks.append({'condition':label + '透而有同干根', 'matched':bool(hits), 'evidence':hits})
    return _result(name,bool((officials or kills) and seals),
        "官、杀分路，印星逐柱核透藏与通根",officials+kills+seals+_seen(chart,"正财","偏财"),
        checks=checks,evaluation=evaluation,unresolved=["官杀与印是否有情","财是否坏印或另作印多用财","日主承受"])

def detect_shishen_zhisha(chart):
    food,kills = _seen(chart,"食神"),_seen(chart,"七杀")
    return _result("食神制杀",bool(food and kills),"食神与七杀的实际透藏并见",
        food+kills+_seen(chart,"正印","偏印","正财","偏财"),
        evaluation=analyze_qisha_conditions(chart),
        unresolved=["身健、食强、杀旺分别核定","印制食与制杀太过用印的相反前提"])

def detect_shangguan_jianguan(chart):
    hurting,officials = _seen(chart,"伤官"),_seen(chart,"正官")
    return _result("伤官见官",bool(hurting and officials),"伤官、正官出现位置及财印救应分路",
        hurting+officials+_seen(chart,"正印","偏印","正财","偏财"),
        evaluation=analyze_geju_conditions(chart,"正官格"),
        unresolved=["伤官是否实际伤及所用官星","财通关、印制伤的位置与效力","金水调候等例外不混入通论"])

def detect_cai_guan_yin_quanju(chart):
    wealth,officials,seals = _seen(chart,"正财","偏财"),_seen(chart,"正官"),_seen(chart,"正印","偏印")
    return _result("财官印三全",bool(wealth and officials and seals),
        "财、正官、印各自透藏核对；七杀不冒充正官",wealth+officials+seals,
        evaluation=analyze_geju_conditions(chart,"正官格"),
        source={**SOURCE6,"section":"三奇真贵"},
        unresolved=["财印是否相伤","官印承接及生旺得时","身是否承受，不以三类齐全断富贵"])

def detect_yangren_jiasha(chart):
    dm = chart["day_master"]
    blade = YANGREN.get(dm)
    positions = [p for p,z in _branches(chart) if z==blade]
    kills = _seen(chart,"七杀")
    checks = [{"condition":"阳刃在月令","matched":chart["month_pillar"]["dizhi"]==blade},
              {"condition":"七杀透干","matched":any(r["exposure"]=="透" for r in kills)},
              {"condition":"刃支刑冲破害","matched":bool(_harms(chart,[blade])),"evidence":_harms(chart,[blade])}]
    return _result("羊刃驾杀",bool(positions and kills),f"阳刃{blade or '未取'}所在：{'、'.join(positions) or '未见'}",
        kills+_seen(chart,"食神","伤官","正财","偏财","正印","偏印"),checks,
        evaluation=analyze_geju_conditions(chart,"月刃格"),
        unresolved=["非月刃不能冒称月刃格","刃杀轻重、制刃与制杀不可混称"])

def detect_zaqi_yueling(chart):
    month = chart["month_pillar"]["dizhi"]
    dm = chart["day_master"]
    rows = []
    exposed = {chart[k]["tiangan"] for k,_ in PILLARS if k!="day_pillar"}
    for stem in CANGGAN[month]:
        rows.append({"stem":stem,"ten_god":SHISHEN[(dm,stem)],"exposed":stem in exposed,
                     "month_root":month})
    checks = [{"condition":r["stem"]+"从月令透出","matched":r["exposed"],"evidence":r} for r in rows]
    result = _result("杂气月令格",month in ZAQI,f"月支{month}三干分别核透出与会支取用",
        [r for r in _records(chart) if r["pillar"]=="月"],checks,
        unresolved=["月令透干与会支取用","冲后各藏干受损与受助，不能一概当开库","行运须用实际岁运，不能固定30至40岁"])
    result["month_roots"] = rows
    return result

def detect_gonglu_gonggui(chart):
    day,hour = (chart[k]["tiangan"]+chart[k]["dizhi"] for k in ("day_pillar","hour_pillar"))
    spec = GONG.get((day,hour))
    if not spec:
        return _result("拱禄拱贵",False)
    kind,target = spec
    actual = [z for _,z in _branches(chart)]
    voids = _void(chart)
    harms = _harms(chart,[day[1],hour[1]])
    target_chong = [z for z in actual if frozenset((z,target)) in LIU_CHONG]
    officials = _seen(chart,"正官","七杀")
    checks = [{"condition":"所拱之支已填实","matched":target in actual},
              {"condition":"所拱之支旬空","matched":target in voids if voids is not None else None},
              {"condition":"他支冲所拱位","matched":bool(target_chong),"evidence":target_chong},
              {"condition":"日时刑冲破害","matched":bool(harms),"evidence":harms},
              {"condition":"已有财官，先论月令取用","matched":bool(_seen(chart,"正财","偏财","正官","七杀"))}]
    return _result("拱禄拱贵",True,f"日柱{day}、时柱{hour}为原篇列举的{kind}{target}组合",
        officials,checks,source={**SOURCE6,"section":"拱禄拱贵"},
        unresolved=["禄贵与月令通气","本局已有用神时是否另取","子平真诠论外格对这些外格持异议，不能混称一致"])

def detect_tianyi_dugui(chart):
    targets = set(TIANYI_GUI.get(chart["day_master"],[]))
    hits = [z for _,z in _branches(chart) if z in targets]
    harms = _harms(chart,targets)
    result = _result("天乙临支",bool(hits),"日干天乙查表，逐柱核刑冲害破，不凭命中改称独贵",
        checks=[{"condition":"实际贵人支受刑冲害破","matched":bool(harms),"evidence":harms}],
        source={"work":"三命通会","chapter":"卷三·论天乙贵人","scope":"本项仅日干查表，昼夜贵人及月令取格另论"},
        unresolved=["昼夜与所用贵人支法","生旺空亡及岁运，非见一支即终身逢凶化吉"])
    result["evidence"] = list(dict.fromkeys(hits))
    return result

def detect_kuigang_ge(chart):
    day = chart["day_pillar"]
    key = (day["tiangan"],day["dizhi"])
    count = sum((chart[k]["tiangan"],chart[k]["dizhi"]) in KUI_GANG for k,_ in PILLARS)
    officers,wealth = _seen(chart,"正官","七杀"),_seen(chart,"正财","偏财")
    checks = [{"condition":"四柱魁罡重见","matched":count>1,"count":count},
              {"condition":"日支刑冲害破","matched":bool(_harms(chart,[day["dizhi"]])),"evidence":_harms(chart,[day["dizhi"]])},
              {"condition":"财星透藏","matched":bool(wealth)},
              {"condition":"官杀透藏","matched":bool(officers)}]
    result = _result("魁罡格",key in KUI_GANG,"日柱"+"".join(key)+"核魁罡日，单见与重见分论",
        officers+wealth+_seen(chart,"正印","偏印"),checks,source={**SOURCE6,"section":"魁罡"},
        unresolved=["日主强弱及实际行运","原篇财官喜忌有分日异说，不取单条覆盖全篇"])
    result["method_branch"] = ("日主一位先核月令财官印食" if count==1 else "重见须另核有情与生旺")
    return result

def detect_all_special_patterns(chart):
    if not _valid(chart):
        return {"available":False,"matched":[],"all_checks":[],"total":0,"auspicious":[],"inauspicious":[],
                "total_aus":0,"total_inaus":0,"status":"四柱不全，未执行"}
    detectors = (detect_rilu_guishi,detect_guanyin_xiangsheng,detect_shishen_zhisha,
                 detect_shangguan_jianguan,detect_cai_guan_yin_quanju,detect_yangren_jiasha,
                 detect_zaqi_yueling,detect_gonglu_gonggui,detect_tianyi_dugui,detect_kuigang_ge)
    all_checks = [fn(chart) for fn in detectors]
    matched = [r for r in all_checks if r["matched"]]
    return {"available":True,"matched":matched,"all_checks":all_checks,"total":len(matched),
            "auspicious":[],"inauspicious":[],"total_aus":0,"total_inaus":0,
            "status":"结构已核·不按吉格凶格计数","method":"月令法与外格分列，不以外格覆盖原取用"}

def format_special_patterns_for_prompt(result):
    if not result or not result.get("total"):
        return ""
    import json
    return "【特殊结构条件核验】以下是实际透藏、位置和分路检查，不是成格结论：\n" + json.dumps(
        {"matched":result["matched"],"status":result["status"]},ensure_ascii=False)

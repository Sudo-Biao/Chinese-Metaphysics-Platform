"""玄空逐方形理合参：宅盘不变，分析元运另计，实地观察不由盘数代填。"""
from __future__ import annotations
from typing import Any, Dict

STAR_NAME = {1:"一白贪狼",2:"二黑巨门",3:"三碧禄存",4:"四绿文曲",5:"五黄廉贞",
             6:"六白武曲",7:"七赤破军",8:"八白左辅",9:"九紫右弼"}
# 名称属于传统术语，不是永久吉凶或医疗结论；调用方只取名称。
STAR_NATURE = {n:("随时位合参", name) for n,name in STAR_NAME.items()}
_FORM = {"unknown":"未填","mountain":"山体","building":"建筑","wall":"围墙",
         "water":"水体","road":"道路","open":"开敞空地","none":"未见"}
_SOURCE = {"work":"沈氏玄空学","chapter":"卷一·论向水",
           "scope":"先形势、再山向令星；建筑、道路与山水的类比须另核，不能以数字替代现场。",
           "verification":"已核章页的方法边界，非全部星象断语的原刻校勘"}

def _wangshuai(star: int, yun: int) -> Dict[str,str]:
    if star not in range(1,10) or yun not in range(1,10):
        raise ValueError("星数、元运必须为一至九")
    if star == yun:
        return {"level":"旺","tag":"当令","fortune":"吉"}
    if star == yun % 9 + 1:
        return {"level":"生","tag":"生气","fortune":"吉"}
    if star == (yun + 1) % 9 + 1:
        return {"level":"进","tag":"进气","fortune":"小吉"}
    if star == (yun - 2) % 9 + 1:
        return {"level":"退","tag":"退气","fortune":"小凶"}
    return {"level":"煞" if star == 5 else "死","tag":"失令","fortune":"凶"}

def _is_sheng(level: str) -> bool:
    return level in ("旺","生","进")

def _site_conditions(site, mountain_ws, facing_ws):
    """只比较输入确实给出的观察。远近没有已核阈值，不杜撰米数分界。"""
    rows = []
    for key,label,ws,true_form in (("solid_form","山星与实山",mountain_ws,"mountain"),
                                   ("water_form","向星与实水",facing_ws,"water")):
        form = site.get(key,"unknown")
        present = True if form == true_form else False if form == "none" else None
        preferred = _is_sheng(ws["level"])
        # 旺星向首见水与衰令星出水口不是同一个条件；没有水口/来去水形势，
        # 不能把“失令+无水”算成适宜、或把失令处一切水都算成不宜。
        matched = (present and preferred) if present is not None and preferred else None
        explanation = (f"实际填报{_FORM.get(form,form)}；本星{ws['tag']}，按所选形理法"
                       + ("先核山水得用。" if preferred else "先核退失令星与形势是否相违。"))
        if form not in ("unknown","none",true_form):
            explanation += "此为现代环境类比，尚不能直接等同实山或实水。"
        if key == 'water_form':
            explanation += '尚须分向首、来水、去水与水口，不据一处水体的有无定吉凶。'
        rows.append({"name":label,"observed":_FORM.get(form,form),"present":present,
                     "period_condition":ws["tag"],"matched":matched,"explanation":explanation})
    return rows

def analyze_palace_luantou(pal: Dict[str,Any], yun: int, observation=None) -> Dict[str,Any]:
    mountain, facing, annual = pal.get("mountain",0),pal.get("facing",0),pal.get("annual")
    direction = pal.get("direction","")
    site = dict(observation or {})
    m_ws,f_ws = _wangshuai(mountain,yun),_wangshuai(facing,yun)
    rows = _site_conditions(site,m_ws,f_ws)
    # 中宫无独立外方，不伪造中方水口记录。
    central = direction == "中"
    missing = [] if central else [label for key,label in
        (("solid_form","山体／建筑"),("water_form","水体／道路"),("use","用途"))
        if site.get(key) in (None,"","unknown")]
    if not central:
        missing += [label for key,label in (("solid_distance_m","山体距离"),
                    ("water_distance_m","水体距离"),("relative_height_m","相对高度"),("opening","开口"))
                    if site.get(key) is None]
    advice = [f"山星{STAR_NAME[mountain]}为{m_ws['tag']}，向星{STAR_NAME[facing]}为{f_ws['tag']}。"]
    if central:
        advice.append("中宫记录星盘与内部空间，不把中宫当作外方砂水。")
    else:
        advice.extend(row["explanation"] for row in rows)
    flags = []
    for star,who,ws in ((mountain,"山星",m_ws),(facing,"向星",f_ws)):
        if star in (2,5):
            flags.append({"type":f"{'五黄' if star==5 else '二黑'}到方","nature":"条件",
                "desc":f"{who}{STAR_NAME[star]}临{direction}，本运{ws['tag']}；不因星名直接断疾病、灾害或开列物件化解。",
                "out_of_season":not _is_sheng(ws["level"])})
    annual_note = ""
    if annual:
        a_ws = _wangshuai(annual,yun)
        annual_note = f"流年{STAR_NAME[annual]}到此方（{a_ws['tag']}），与宅盘山、向星分层核对。"
        if annual in (2,5):
            flags.append({"type":f"流年{'五黄' if annual==5 else '二黑'}","nature":"条件","desc":annual_note})
    # 星气分类只描述盘内时位，不将失令五黄盖过本宫其他生旺条件。
    if _is_sheng(m_ws["level"]) or _is_sheng(f_ws["level"]):
        quality = "旺方" if "旺" in (m_ws["level"],f_ws["level"]) else "进气方"
    else:
        quality = "煞方" if 5 in (mountain,facing) else "衰方"
    return {"direction":direction,"mountain_star":mountain,"facing_star":facing,"annual_star":annual,
            "mountain_ws":m_ws,"facing_ws":f_ws,"quality":quality,"quality_scope":"盘内星气·非居住评级",
            "site_verified":False,"site_provenance":"用户填报" if site else "未采集",
            "site_observation":site,"site_conditions":[] if central else rows,
            "missing_inputs":missing,"advice":advice,"flags":flags,"annual_note":annual_note,
            "source":_SOURCE,"summary":f"{direction}方【{quality}·盘内】："+" ".join(advice)+annual_note}

def enrich_xuankong_luantou(chart: Dict[str,Any], observations=None) -> Dict[str,Any]:
    from core.fengshui.xuankong import get_yun, _get_remedies
    from core.fengshui.xuankong_advanced import detect_qixing_dajie_precise, analyze_shoushan_chusha
    from core.fengshui.double_star_judgments import get_double_star_judgment,get_wuxing_interaction
    birth_yun = chart.get("yun",{})
    birth_yun = birth_yun.get("yun") if isinstance(birth_yun,dict) else birth_yun
    analysis_year = chart.get("analysis_year")
    # 缺分析年时仅按明确给出的宅运解释，不擅自补九运。
    yun = get_yun(analysis_year)["yun"] if analysis_year is not None else birth_yun
    if yun not in range(1,10):
        raise ValueError("缺少有效分析元运")
    by_direction = {r["direction"]:dict(r) for r in (observations or [])}
    src = chart.get("overlaid_with_annual") or chart.get("combined") or {}
    luantou,judgments = {},{}
    wang_dirs,shuai_dirs,sha_dirs = [],[],[]
    for pos,pal in src.items():
        if not isinstance(pal,dict):
            continue
        site = by_direction.get(pal["direction"],{})
        row = analyze_palace_luantou(pal,yun,site)
        luantou[pos] = row
        if pal["direction"] != "中":
            (wang_dirs if row["quality"] in ("旺方","进气方") else sha_dirs if row["quality"] == "煞方" else shuai_dirs).append(row["direction"])
        m,f = pal["mountain"],pal["facing"]
        context = {"palace":int(pos),"direction":pal["direction"],"time_layer":"宅盘与分析年",
                   "birth_period":birth_yun,"analysis_year":analysis_year,"annual_star":pal.get("annual"),
                   "site_observation":site,"site_conditions":row["site_conditions"],
                   "mountain_form":site.get("solid_form"),"water_form":site.get("water_form"),"use":site.get("use")}
        judgments[pos] = {**get_double_star_judgment(m,f,yun,context),
                          "mountain_star":m,"facing_star":f,"direction":pal["direction"],
                          "wuxing_interaction":get_wuxing_interaction(m,f)}
    chart["palace_judgments"] = judgments
    chart["site_observations"] = list(by_direction.values())
    combined = chart.get("combined") or {}
    if combined and chart.get("facing_gua") and chart.get("sitting_gua"):
        gua_pos = {"坎":1,"坤":2,"震":3,"巽":4,"乾":6,"兑":7,"艮":8,"离":9}
        chart["qixing_dajie_precise"] = detect_qixing_dajie_precise(
            combined,chart["facing_gua"],chart.get("sitting_mountain"),list(by_direction.values()))
        chart["shoushan_chusha"] = analyze_shoushan_chusha(
            combined,gua_pos[chart["sitting_gua"]],gua_pos[chart["facing_gua"]],yun,list(by_direction.values()))
        chart["remedies"] = _get_remedies(combined,yun,list(by_direction.values()))
    chart["analysis_period"] = {"year":analysis_year,"yun":yun,"birth_yun":birth_yun,
                                "note":"宅盘保留建宅元运；星气以分析年的元运另判，不能拿建宅运当现行运。"}
    chart["luantou"] = luantou
    chart["luantou_summary"] = {"yun":yun,"birth_yun":birth_yun,"analysis_year":analysis_year,
        "wang_directions":wang_dirs,"shuai_directions":shuai_dirs,"sha_directions":sha_dirs,
        "observed_directions":list(by_direction),"site_verified":False,
        "principle":"山向分职，先核时运，再合每方实际山水、开口、距离、高低及用途；不是依星名摆物或拆改。",
        "desc":f"宅盘第{birth_yun}运，分析年第{yun}运；已记录{len(by_direction)}个方位的用户观察。旺衰列表仅属盘内星气，不是现场居住评级。"}
    return chart

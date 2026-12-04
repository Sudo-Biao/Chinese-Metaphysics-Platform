"""《紫微斗数全书》卷三同垣篇的可执行结构条件。

只实现明文可定位的谓词，不将古籍关于富贵、病亡或品性的说法当作现实结论。
同宫、会照、夹宫、年干和庙陷分别求值，不能用通用吉煞数量代替。
电子校录逐条对读：2026-11-10；非原刻逐页校勘。
"""
from __future__ import annotations

SOURCE = {
    "edition_id": "ziwei-quanshu-wikisource",
    "chapter": "卷三·论诸星同垣各司所宜",
    "url": "https://zh.wikisource.org/zh-hans/紫微斗數全書/卷三",
    "verification": "电子全文对读；原刻影像待校勘",
}
FOUR_SHA = ("擎羊", "陀罗", "火星", "铃星")

# quote 是原文，explanation 是现代释义；两者不可混写。
CLAUSES = [
    dict(id="ziwe-wu", name="紫微午宫的年干与刑忌条件", anchor="紫微", branches="午",
         year_stems="甲丁己", absent=("擎羊", "化忌"),
         quote="紫微居午无刑忌甲丁己命至公卿",
         explanation="逐项核午位、年干与刑忌；庙旺本身不能代替这些条件。"),
    dict(id="zifu-yinshen", name="紫府同垣与无煞条件", anchor="紫微", branches="寅申",
         same=("天府",), year_stems="甲", absent=FOUR_SHA,
         quote="紫微天府同宫无杀凑甲人享幅终身",
         explanation="紫府须同宫，不能用三方相会冒充同宫；年干与煞曜另核。"),
    dict(id="tianfu-xu", name="天府戌宫条件", anchor="天府", branches="戌",
         year_stems="甲己", absent=FOUR_SHA, quote="天府戌宫无杀凑甲己人腰金又且富",
         explanation="核实戌宫、年干及四煞，不能只因天府属财库就下结论。"),
    dict(id="tianxiang-youbi", name="天相右弼同度的宫位例外", anchor="天相",
         same=("右弼",), excluded_branches="丑未亥卯酉",
         quote="右弼天相福来临", explanation="同篇对丑未亥及卯酉另有限制，保留同度和所在支位，不能泛化为处处同效。"),
    dict(id="tianliang-wu", name="天梁午宫年干条件", anchor="天梁", branches="午",
         year_stems="丁己癸", quote="天梁居午位官资清显朝堂",
         explanation="注文明列丁己癸生人；午位与出生年干必须同时核对。"),
    dict(id="tiantong-xu", name="天同戌宫反背例外", anchor="天同", branches="戌",
         year_stems="丁", quote="天同戌宫为反背丁人命遇反为佳",
         explanation="丁年是条文例外，不将反背一律判成不利。"),
    dict(id="jiyuetongliang", name="机月同梁的寅申前提", anchor="天机", branches="寅申",
         scope_all=("天机", "太阴", "天同", "天梁"),
         quote="机月同梁作吏人", explanation="注文明言命在寅申方论，并另分加吉、无吉无煞、煞忌；不由四星出现直接判断职业。"),
    dict(id="taiyang-chang", name="太阳文昌官禄同度", anchor="太阳", palace="官禄宫",
         same=("文昌",), quote="太阳文昌在官禄皇殿朝班",
         explanation="核官禄宫和同度；在别宫或仅远会不等同这一条。"),
    dict(id="taiyin-zi", name="太阴子宫的年干与夜生前提", anchor="太阴", branches="子",
         year_stems="丙丁", night_required=True, quote="太阴居子丙丁富贵忠良",
         explanation="注有夜生人合局。未提供经地点历法核实的昼夜资料时，不能跳过夜生条件。"),
    dict(id="wuqu-kuiyue", name="武曲魁钺庙旺条件", anchor="武曲",
         scope_all=("天魁", "天钺"), bright=True, quote="武曲魁钺居庙旺财赋之官",
         explanation="分别检查武曲亮度和魁钺实际宫位；职业不由单条象义推定。"),
    dict(id="tanlang-huoling", name="贪狼火铃四墓守照", anchor="贪狼", branches="辰戌丑未",
         scope_any=("火星", "铃星"), quote="贪狼遇铃火四墓宫豪富家资侯伯贵",
         explanation="条文分辰戌与丑未，并允许守照；记录实际位置，不把所有火铃均当减分项。"),
    dict(id="lianzhen-shenwei", name="廉贞申未无煞前提", anchor="廉贞", branches="申未",
         absent=FOUR_SHA, quote="廉贞申未宫无杀富贵声扬播远名",
         explanation="注有加煞平常；支位和煞曜不能省略。"),
    dict(id="jumen-tianji", name="巨机卯宫年干与擎羊例外", anchor="巨门", branches="卯",
         same=("天机",), year_stems="乙辛己丙", absent=("擎羊",),
         quote="巨机居卯乙辛己丙至公卿",
         explanation="注专论甲年因擎羊而破格；不把巨机同度视为无条件成立。"),
    dict(id="jumen-chenji", name="巨门辰宫化忌的辛年例外", anchor="巨门", branches="辰",
         year_stems="辛", own_hua="化忌", quote="巨门辰宫化忌辛人命遇反为奇",
         explanation="须是巨门本星化忌，并核辰宫与辛年，不能用别星化忌代替。"),
    dict(id="qisha-chaodou", name="七杀朝斗的宫位条件", anchor="七杀", branches="寅申子午",
         quote="七杀寅申子午一生爵禄荣昌",
         explanation="注名七杀朝斗；只核结构候选，仍须接续三方及限运制化。"),
    dict(id="pojun-ziwu", name="破军子午的年干与无煞条件", anchor="破军", branches="子午",
         year_stems="甲癸", absent=FOUR_SHA, quote="破军子午宫无杀官资清显至三公",
         explanation="本支专核甲癸；注中丁巳、丙戌另论，不能揉成一个吉凶标签。"),
]


def evaluate_star_clauses(chart):
    from .condition_analysis import stars
    by_index = {p.get("index"): p for p in chart.get("palaces", []) if isinstance(p, dict)}
    year_stem = (chart.get("birth_sihua") or {}).get("year_stem")
    rows = []
    for idx, palace in by_index.items():
        if type(idx) is not int or not 0 <= idx < 12:
            continue
        own = stars(palace)
        scope_indices = (idx, (idx + 4) % 12, (idx + 8) % 12, (idx + 6) % 12)
        scope = [s for i in scope_indices for s in stars(by_index.get(i, {}))]
        complete = all(i in by_index for i in scope_indices)
        own_names = {s["name"] for s in own}
        for clause in CLAUSES:
            if clause["anchor"] not in own_names:
                continue
            # 命格条文只在命宫核；原文明定官禄等宫的则核该宫。
            target = clause.get("palace", "命宫")
            if palace.get("name") != target:
                continue
            checks = []
            def add(name, observed, facts):
                checks.append({"condition": name, "observed": observed, "facts": facts})
            branch = palace.get("earthly_branch", "")
            add("主星坐守而非借照", True, [s for s in own if s["name"] == clause["anchor"]])
            if clause.get("branches"):
                add("支位在" + clause["branches"], branch in clause["branches"] if branch else None, branch)
            if clause.get("excluded_branches"):
                add("不在本条限制宫位", branch not in clause["excluded_branches"] if branch else None, branch)
            if clause.get("year_stems"):
                add("出生年干在" + clause["year_stems"], year_stem in clause["year_stems"] if year_stem else None, year_stem)
            for name in clause.get("same", ()):
                add(name + "同宫", name in own_names, [s for s in own if s["name"] == name])
            for name in clause.get("scope_all", ()):
                found = [s for s in scope if s["name"] == name]
                add(name + "守照", bool(found) if found or complete else None, found)
            if clause.get("scope_any"):
                found = [s for s in scope if s["name"] in clause["scope_any"]]
                add("所列星至少一曜守照", bool(found) if found or complete else None, found)
            for name in clause.get("absent", ()):
                found = [s for s in scope if s["name"] == name or s["mutagen"] == name]
                add("不见" + name + "守照", False if found else (True if complete else None), found)
            if clause.get("bright"):
                star = next(s for s in own if s["name"] == clause["anchor"])
                add("主星庙旺", star["brightness"] in ("庙", "旺") if star["brightness"] else None, star)
            if clause.get("own_hua"):
                star = next(s for s in own if s["name"] == clause["anchor"])
                add("本星" + clause["own_hua"], star["mutagen"] == clause["own_hua"], star)
            if clause.get("night_required"):
                add("经地点历法核实为夜生", None, "当前未返回可靠昼夜字段，不能由时辰名补猜")
            failed = [c for c in checks if c["observed"] is False]
            pending = [c for c in checks if c["observed"] is None]
            state = "条件不符" if failed else "条件资料不齐" if pending else "明列结构条件齐备"
            rows.append({"id": clause["id"], "name": clause["name"], "palace": palace["name"],
                         "status_label": state, "structural_match": not failed and not pending,
                         "checks": checks, "counterconditions": failed, "missing": pending,
                         "established": None, "source": {**SOURCE, "quote": clause["quote"]},
                         "modern_explanation": clause["explanation"],
                         "scope_note": "仅指本条明列结构；原文生克制化、其他同垣条文与限运尚须并读，不能直接转换为现实富贵灾祸。"})
    # 夹宫必须由左右相邻两宫分别夹持；三方相会不能冒充夹。
    for idx, palace in by_index.items():
        if palace.get("name") != "命宫" or type(idx) is not int:
            continue
        left, right = by_index.get((idx - 1) % 12), by_index.get((idx + 1) % 12)
        for pair in (("左辅", "右弼"), ("文昌", "文曲"), ("天魁", "天钺"), ("擎羊", "陀罗")):
            ls, rs = stars(left or {}), stars(right or {})
            ln, rn = {s["name"] for s in ls}, {s["name"] for s in rs}
            relevant = any(s["name"] in pair for s in ls + rs)
            if not relevant:
                continue
            match = None if left is None or right is None else (pair[0] in ln and pair[1] in rn) or (pair[1] in ln and pair[0] in rn)
            rows.append({"id": "jia-" + "-".join(pair), "name": "、".join(pair) + "夹命位置核对",
                         "palace": "命宫", "structural_match": match, "established": None,
                         "status_label": "相邻两宫夹持" if match else "夹持条件不齐",
                         "checks": [{"condition": "相邻两侧各有一星", "observed": match,
                                     "facts": {"left": ls, "right": rs}}],
                         "source": {**SOURCE, "quote": "羊陀夹忌为败局" if pair[0] == "擎羊" else ""},
                         "modern_explanation": "位置命中只确立夹持；羊陀还须核被夹之忌，昌曲等还须核化吉与同篇例外。",
                         "counterconditions": [], "missing": ["成破、化忌与同篇例外不得省略"]})
    return {"available": bool(rows), "rule_count": len(CLAUSES), "rules": rows,
            "coverage": "16条主星结构条件及4组夹宫位置；不是全书全部星宫裁决",
            "source": SOURCE}

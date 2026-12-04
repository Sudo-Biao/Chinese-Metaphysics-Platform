"""阳宅层进：区分现代楼层数配与原书院落贯井，不用单一八星循环冒充动变宅法。"""
from typing import Any, Dict, List, Optional
from core.fengshui.yangzhai_sanyao import GUA_WUXING, GUA_NAME_NUM
from core.constants import WUXING_SHENG, WUXING_KE

FLOOR_WUXING = {1: "水", 6: "水", 2: "火", 7: "火", 3: "木", 8: "木", 4: "金", 9: "金", 5: "土", 0: "土"}
_SOURCE = {"work": "阳宅三要", "scan_id": "yangzhai-sanyao-qianlong", "file_id": "volume-1",
           "pdf_pages": [42, 43, 44, 46, 50, 51, 161],
           "scope": "动宅、变宅番星贯井及八层图例；化宅采用同篇明文的周而复始延续法，不冒称全部河洛异法一致"}
_STAR_ELEMENT = {"贪狼": "木", "辅弼": "木", "廉贞": "火", "祸害": "土", "巨门": "土", "武曲": "金", "破军": "金", "文曲": "水"}
_NAMES = {"生气": "贪狼", "伏位": "辅弼", "五鬼": "廉贞", "祸害": "祸害", "天医": "巨门",
          "延年": "武曲", "绝命": "破军", "六煞": "文曲"}
_JI = {"贪狼", "辅弼", "巨门", "武曲"}

def _wx_relation(a, b):
    if a == b:
        return "比和"
    if WUXING_SHENG[a] == b:
        return "数配生宅"
    if WUXING_SHENG[b] == a:
        return "宅生数配"
    return "数配克宅" if WUXING_KE[a] == b else "宅克数配"

def analyze_floor(men_gua: str, floor: int) -> Dict[str, Any]:
    if men_gua not in GUA_WUXING or floor < 1:
        return {"success": False, "error": "门卦或楼层无效"}
    wx, house = FLOOR_WUXING[floor % 10], GUA_WUXING[men_gua]
    return {"success": True, "floor": floor, "floor_wuxing": wx, "house_gua": men_gua, "house_wuxing": house,
            "relation": _wx_relation(wx, house), "quality": "数配参考", "diagnostic_only": True,
            "method": "现代楼层河图数配演示（非原书院落贯井）", "source": _SOURCE,
            "desc": f"第{floor}层按河图数字映射为{wx}，与{men_gua}卦{house}为{_wx_relation(wx, house)}。"
                    "这是数字对应，不是原书动、变宅排法，也不据此决定宜居楼层。"}

def best_floors(men_gua: str, max_floor: int = 33) -> Dict[str, Any]:
    if men_gua not in GUA_WUXING or not 1 <= max_floor <= 200:
        return {"success": False, "error": "门卦或楼层范围无效"}
    return {"success": True, "house_gua": men_gua, "house_wuxing": GUA_WUXING[men_gua],
            "best_floors": [], "worst_floors": [], "diagnostic_only": True,
            "desc": "现代楼层不直接等于原书层进；不按尾数生成宜居、忌居排行。"}

def chuangong_jiuxing(men_gua: str, jin_count: int = 5, first_star: Optional[str] = None) -> Dict[str, Any]:
    if men_gua not in GUA_NAME_NUM or not 1 <= jin_count <= 15:
        return {"success": False, "error": "门卦或院落进数无效（1—15）"}
    kind = "静宅" if jin_count == 1 else "动宅" if jin_count <= 5 else "变宅" if jin_count <= 10 else "化宅"
    base = {"success": True, "men": men_gua, "jin_count": jin_count, "house_kind": kind,
            "source": _SOURCE, "diagnostic_only": True, "rows": [],
            "method": "《阳宅三要》动变宅番星贯井",
            "note": "先实测立极、房屋高低及三盘关系，再确定首层起星；门卦本身不足以推出首星。"}
    if kind == "静宅":
        return {**base, "status": "静宅按周围游年，非纵向串星"}
    first = _NAMES.get(first_star, first_star)
    if first not in _STAR_ELEMENT:
        return {**base, "status": "缺少首层起星", "missing_inputs": ["first_star"], "available": False}
    if kind == "化宅":
        # PDF43明言九、十层周而复始、“而化宅亦如是矣”；PDF50—51
        # 列11—15为化宅。依该篇排可复核星序，不拿现代楼层尾数冒充。
        base['method'] = '《阳宅三要》化宅贯井周而复始法'
        base['method_basis'] = {'reviewed_section_id':'yangzhai-bianzhai-shuangxing',
            'pdf_pages':[43,50,51], 'original':'而化宅亦如是矣',
            'interpretation':'以本篇双金、双木、双土及水火单星的贯井序列继续排至第十五进。',
            'boundary':'另篇概称河图洛书数，不能据此补造未写明的另一套数值公式；本次显式采用贯井篇延续法。'}
    stars = [first]
    if kind == "动宅":
        # 正五行生序，原书例：巨门→武曲→文曲→贪狼→廉贞。
        next_star = {"土": "武曲", "金": "文曲", "水": "贪狼", "木": "廉贞", "火": "巨门"}
        while len(stars) < jin_count:
            stars.append(next_star[_STAR_ELEMENT[stars[-1]]])
    else:
        # 变宅双金双木双土；六、七进分别双一、二组，八进双三组。
        groups = {"木": ["辅弼", "贪狼"], "火": ["廉贞"], "土": ["祸害", "巨门"],
                  "金": ["武曲", "破军"], "水": ["文曲"]}
        element = _STAR_ELEMENT[first]
        doubles = min(jin_count - 5, 3)
        used = set()
        if len(groups[element]) == 2 and doubles:
            stars.append(next(s for s in groups[element] if s != first))
            used.add(element)
        while len(stars) < jin_count:
            element = WUXING_SHENG[element]
            group = groups[element]
            # 九、十进“周而复始”：三组双星完成后仍须按双星序再排。
            # 旧 used 永不清空，贪狼起的第九、十进误成贪狼、廉贞；
            # 原篇明列文曲生辅弼，先辅弼次贪狼，不退回正五行单星。
            if doubles == 3 and len(used) == 3:
                used.clear()
            if len(group) == 2 and len(used) < doubles and element not in used:
                stars.extend(group)
                used.add(element)
            else:
                stars.append({"木": "贪狼", "土": "巨门", "金": "武曲"}.get(element, group[0]))
        stars = stars[:jin_count]
    rows = [{"jin": i + 1, "star": s, "wuxing": _STAR_ELEMENT[s], "is_auspicious": s in _JI,
             "quality": "传统吉星" if s in _JI else "传统凶星",
             "advice": f"第{i+1}进排{s}{_STAR_ELEMENT[s]}；须合此进实际高低和落宫生克，不直接作施工建议。"}
            for i, s in enumerate(stars)]
    return {**base, "available": True, "status": "层进序列已排·待核实际星宫", "first_star": first, "rows": rows}

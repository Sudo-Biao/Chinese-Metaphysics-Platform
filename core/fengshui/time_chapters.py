"""Editorial binding for calendar stars only, not the Shen natal house plate."""
from knowledge.corpus.normalization import normalize_search_text

WORK = "xingli-kaoyuan"
EDITION = "xingli-kaoyuan-kanripo-kr3g0050"
UNIT = "KR3g0050_002.txt"
XINGLI_REV = "4513fd5dcbca512fa59c30d723ee2fd5d3dcde08"


def time_scope(question):
    q = normalize_search_text(question)
    month = any(w in q for w in ("流月","月九星","月紫白","月入中","月盘","年月紫白","交节"))
    yearly_center = any(w in q for w in ("每年","年星","流年")) and "中宫" in q and any(
        w in q for w in ("星","顺飞","顺行九宫"))
    year = month or yearly_center or any(w in q for w in ("流年","年九星","年紫白","年入中","年盘"))
    # Only a specifically calendrical question can dispense with natal books.
    # A question that also asks what will happen in the house is never one.
    natal = any(w in q for w in ("沈氏","玄空学","天玉","宅盘","本盘","本命","山盘","向盘","山向","坐向","坐山","朝向",
                                "山星","向星","二十四山","元运","下卦","替星","上山下水","峦头","打劫","宅断",
                                "建造","建宅","房","宅","风水","吉凶","财运","事业","婚姻","健康","应期","运势","影响","宜忌",
                                "进财","买楼","应验","疾病","升职","发财","催财","得病","化解","置业","买卖","布局"))
    calendar_only = year and not natal and (yearly_center or any(w in q for w in ("九星","紫白","入中","交节","星位","飞布","年盘","月盘")))
    titles = (["三元年九星","三元年九星入中宫"] if year else []) + (["三元月九星","三元月九星入中宫"] if month else [])
    return titles, calendar_only


def chapter_requests(question):
    return [{"title":t,"edition_id":EDITION,"work_id":WORK,"unit_key":UNIT}
            for t in time_scope(question)[0]]

"""A reading of *this* palace. Never copy stars from the opposite palace into it."""
from functools import lru_cache
from pathlib import Path
from knowledge.corpus.pinned_ziwei import EDITION, REVISION, sections_for_text
from knowledge.corpus.reading_context import reader_link


BRANCHES = '子丑寅卯辰巳午未申酉戌亥'
# Modern reading aids, not quotations, diagnoses or a score for real people.
TOPICS = {
    '命宫': '处事时先顾什么、习惯怎样作决定', '兄弟宫': '同辈之间怎样分工与互助',
    '夫妻宫': '亲密关系中如何沟通、分配责任', '子女宫': '与晚辈相处时的照料与引导',
    '财帛宫': '取得、保管与使用资源的方式', '疾厄宫': '传统盘中身心负荷的象征；实际健康看症状和医学检查',
    '迁移宫': '换环境、对外活动时怎样应对', '交友宫': '合作对象与团队分工',
    '官禄宫': '承担任务、组织工作与交付成果的方式', '田宅宫': '居住空间、家内安排与长期积累',
    '福德宫': '休息、兴趣与精神调节', '父母宫': '与长辈、师长沟通和接受支持的方式',
}
MOTIFS = {'紫微':'统筹与担责','天机':'规划与调整','太阳':'公开表达与付出','武曲':'执行与资源管理',
          '天同':'协调与安顿','廉贞':'界限与取舍','天府':'守成与调配','太阴':'积累与细察',
          '贪狼':'交际与开拓','巨门':'辨析与言说','天相':'协调与权责','天梁':'照拂与原则',
          '七杀':'决断与应变','破军':'拆解与重整'}
MUTATIONS = {'禄':'资源与机会','权':'主动权与责任','科':'辨识、名声与表达','忌':'牵挂与阻力'}
CHAPTERS = dict(zip(('命宫','兄弟宫','夫妻宫','子女宫','财帛宫','疾厄宫','迁移宫','交友宫','官禄宫','田宅宫','福德宫','父母宫'),
                    ('一 命宫','二兄弟','三妻妾','四子女','五财帛','六疾厄','七迁移','八奴仆','九官禄','十田宅','十一福德','十二父母'), strict=True))


def ziwei_focus(question, *, default=True):
    """Map a requested topic to the original chapter without copying user text into facts."""
    from knowledge.corpus.normalization import normalize_search_text
    q=normalize_search_text(question or '')
    if any(w in q for w in ('逐宫','十二宫逐一','十二宫各','全部十二宫','完整命盘','全盘解读')):
        return list(CHAPTERS)
    topics={'官禄宫':('官禄','事业','工作','职场','职业','求职','升职'), '夫妻宫':('夫妻','妻妾','婚姻','感情','伴侣','配偶','亲密关系'),
            '财帛宫':('财帛','收入','财运','理财'), '迁移宫':('迁移','出行','异地'), '田宅宫':('田宅','置业','住房'),
            '福德宫':('福德','休息'), '交友宫':('交友','奴仆','朋友','团队'), '兄弟宫':('兄弟','手足'),
            '子女宫':('子女','晚辈'), '父母宫':('父母','长辈'), '疾厄宫':('疾厄','健康'), '命宫':('命身','命宫','本命格局')}
    names=[name for name,terms in topics.items() if any(term in q for term in terms)]
    return names or (['命宫'] if default else [])


@lru_cache(maxsize=1)
def _chapter_links():
    unit = 'juan-2.txt'
    file = Path(__file__).resolve().parents[2] / 'knowledge/corpus/data/books' / EDITION / unit
    try:
        text = file.read_bytes().decode('utf-8')
        offsets = {s['title']: s['start'] for s in sections_for_text(unit, REVISION, text)}
    except (OSError, ValueError):
        return {}  # Never invent a locator for a missing or different edition.
    return {name: {'chapter':title,'href':reader_link(EDITION, unit, offsets[title])} for name,title in CHAPTERS.items()}


def _stars(palace, group='major_stars'):
    return [s for s in (palace.get(group) or []) if isinstance(s, dict) and s.get('name')]


def _names(palace):
    # The compact seven-grade plate legitimately prints 不. In a sentence
    # “太阳（不）” reads like an unfinished negation. Never promote 不 to 陷.
    return '、'.join(s['name'] + ('（' + ('不得地' if s['brightness']=='不' else s['brightness']) + '）'
                    if s.get('brightness') else '') for s in _stars(palace))


def assemble_palace_readings(chart):
    palaces = [p for p in (chart.get('palaces') or []) if isinstance(p, dict)]
    branches = {p.get('earthly_branch'): p for p in palaces}
    complete = (len(palaces) == 12 and set(branches) == set(BRANCHES)
                and {p.get('name') for p in palaces} == set(TOPICS)
                and {p.get('index') for p in palaces} == set(range(12))
                and all(isinstance(p.get(key), list) for p in palaces for key in ('major_stars','minor_stars','adj_stars','ages','decadal_range'))
                and all(len(p['decadal_range']) == 2 and p['ages'] for p in palaces)
                and sorted(s['name'] for p in palaces for s in _stars(p)) == sorted(MOTIFS)
                and all(sum(bool(p.get(key)) for p in palaces) == 1 for key in ('is_soul', 'is_body')))
    readings = {}
    for p in palaces:
        branch, name, idx = p.get('earthly_branch'), p.get('name'), p.get('index')
        if branch not in branches or not isinstance(branch, str) or branch not in list(BRANCHES) or not isinstance(idx, int):
            continue
        peers = [(role, branches.get(BRANCHES[(BRANCHES.index(branch) + delta) % 12]))
                 for role, delta in [('三合', 4), ('三合', 8), ('对宫', 6)]]
        opp = peers[-1][1] or {}
        majors, opposite = _names(p), _names(opp)
        has_record = isinstance(p.get('major_stars'), list)
        facts = ('、'.join(s['name'] for s in _stars(p)) + '同度' if len(_stars(p)) > 1 else
                 ('坐' + _stars(p)[0]['name'] if majors else ('无正曜' if has_record else '主星资料未列')))
        literary = f'{name}居{branch}，{facts}。'
        if opp.get('name') and opposite:
            literary += '对照' + opp['name'] + '之' + '、'.join(s['name'] for s in _stars(opp)) + '。'
        basis = _stars(p) if majors else (_stars(opp) if has_record else [])
        motifs = '、'.join(MOTIFS[s['name']] for s in basis if s['name'] in MOTIFS)
        lead = f'就{TOPICS.get(name, name)}而言，'
        if majors:
            lead += f'本宫是{majors}。'
        elif has_record:
            lead += '本宫无正曜。' + (f'对宫{opp["name"]}的{opposite}提供参照，不作本宫坐星。' if opposite else '对宫也未列可借的主星。')
        else:
            lead += '本次未取得主星记录。'
        if motifs:
            lead += f'以传统星性来读，这里的重点是{motifs}。'
        transforms = [(s['name'], s['mutagen']) for group in ('major_stars', 'minor_stars')
                      for s in _stars(p, group) if s.get('mutagen') in MUTATIONS]
        if transforms:
            lead += '生年' + '、'.join(f'{star}化{hua}' for star, hua in transforms) + '落在本宫，把' + '、'.join(MUTATIONS[hua] for _, hua in transforms) + '带到这个议题。'
        relations = [{'role': role, 'name': other['name'], 'branch': other['earthly_branch'], 'index': other['index'],
                      'stars': _names(other) or ('无正曜' if isinstance(other.get('major_stars'), list) else '主星资料未列')}
                     for role, other in peers if other and other.get('name') and isinstance(other.get('index'), int)]
        readings[str(idx)] = {'name': name, 'literary': literary, 'plain': lead, 'peers': relations,
                              'chapter':_chapter_links().get(name),
                              'fact_paths': [f'palaces.{j}' for j in [idx] + [r['index'] for r in relations]]}
    return {'complete': complete, 'by_palace': readings, 'source': {'edition': EDITION, 'unit': 'juan-2.txt',
            'title': '《紫微斗数全书》卷二 · 十二宫', 'role': '方法参读；上文是据盘今拟，不是古籍引文。'}}

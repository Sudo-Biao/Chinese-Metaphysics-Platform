"""Compose a reading request from subject, relation and qualifying conditions.

These are retrieval decisions, not predictions. Exact source bindings live in
knowledge.corpus.meaning_units; unfamiliar expressions can also be suggested
by the intake agent, never registered by it.
"""
import re

from knowledge.corpus.meaning_units import BRANCHES, JIE, READINGS, catalog_for
from knowledge.corpus.normalization import normalize_fidelity_text


_NEW_ASK = r'另(?:问|問|外[，,]?\s*(?:再|还|還)?(?:请|請|问|問|想|我|古[籍書书]|说明|說明))|(?:再|还|還)想(?:问|問)|(?:还|還)有(?:一?个|一?個)(?:问题|問題)|此外[，,]?\s*(?:请|請|我|还|還)'


def independently_asked(question):
    """Split an explicit new request, not comma-delimited premises or two table inputs.
    Preserve literal subquestions for intake and the final independent audit."""
    return [part.strip() for part in re.split(r'(?:[，,；;]\s*|(?<=[。？！?!])\s*)(?=(?:'+_NEW_ASK+'))',question) if part.strip()]


def clauses(question):
    # Keep comma-separated conditions together. Do not build a match by taking
    # its predicate from a different, unrelated question.
    return [s.strip() for part in independently_asked(question)
            for s in re.findall(r'[^。？！?!\n]+[。？！?!]*', part) if s.strip()]


def subject_text(q):
    from .question_binding import positive_subjects
    return normalize_fidelity_text(positive_subjects(q))


def picks(module, clause):
    q = subject_text(clause)
    def has(pattern): return re.search(pattern, q) is not None
    keys = []
    if module == 'bazi':
        branches = [b for b,j in zip(BRANCHES,JIE) if b+'月' in q or '月建'+b in q or j in q]
        editions = has(r'四库|万历|明刻|两个版本|这两个本子|两种版本')
        collation = editions and has(r'字形|写[的作成法]|写.{0,9}[己巳]|异文|末[一项]字|用字|是[己巳]|作[己巳]|[己巳]土.{0,12}[巳己]土|同一?个字|一样|相同|对读|对照|差别')
        variants = [b for b in branches if b in '未丑']
        if collation and variants and not unwitnessed_outcome(q):
            compare = has(r'两个|两种|异文|一样|相同|对读|对照|另[一一本]|差别|比较|万历.{0,40}四库|四库.{0,40}万历|明刻.{0,40}四库|四库.{0,40}明刻')
            for b in variants:
                if compare or has(r'万历|明刻'): keys.append('glyph-wanli-'+b)
                if compare or '四库' in q: keys.append('glyph-siku-'+b)
            # A variant question alone is not a question about day allotment.
            if not has(r'怎么(?:分日|计日|换算)|各家|醉醒子|机械分日'): return keys
        all_months = has(r'十二个月|各[个节]?月|每[个节]?月|逐月|寅月.{0,3}到丑月|从寅到丑') and has(r'分日|首表|司事|司令|用事.{0,8}日数')
        month = all_months or has(r'人元司事|司令分日|月内主气|月内.{0,10}分日|醉醒子|玉井.{0,4}表|[子丑寅卯辰巳午未申酉戌亥]月.{0,8}分日|分日.{0,8}司令')
        days = has(r'几天|天数|日数|[零一二两三四五六七八九十百\d]+[天日]|月初.{0,10}月[末底]|(初中末|前后段)|分段|分日|逐日')
        seasonal = has(r'交节|节气|节后|立春|惊蛰|清明|立夏|芒种|小暑|立秋|白露|寒露|立冬|大雪|小寒|同[一个]*月|月内|未月|一个月')
        same_subject = month or days and (seasonal and has(r'生[日辰]|出生|生人|两个人|主气|月令|司事|司令|当令|用事|首表|查表|[换切分]') or
            has(r'五行|主气|当令') and has(r'切|换|分段|变|轮|管|主事'))
        if same_subject and not unwitnessed_outcome(q):
            dissent = has(r'醉醒子|各家|异[说议]|分歧|争议|一致|共识|一刀切|硬[切分]|机械|固定.{0,6}[日天]|都.{0,10}(同意|赞成|承认|认为|一样)|非得|有没有别的说法')
            rows = ['month-'+b for b in branches]
            if not has(r'只问玉井|只看玉井'): keys.extend(['month-full-table'] if all_months else rows or ['month-table'])
            if has(r'玉井|两张表|两套表|两种表|不同.{0,2}分日表'): keys.append('month-other-table')
            if dissent: keys.append('month-dissent')
    elif module == 'fengshui':
        orientation = has(r'坐向|朝向|山向|屋基|坐山|房基|地基|朝哪|面向|朝哪边')
        fixed = has(r'难[以]?更|[改动挪转换]不[了动成]|不[能可好便许].{0,6}[改动挪转换]|已经.{0,6}[定固]|没[法办法].{0,5}[改动挪转换]|不想.{0,4}[改动]|动不得|保持不变|定死')
        priority = has(r'弃命从山|从命.{0,6}从山|从山.{0,6}从命') or (
            has(r'命卦|住的?人|居住者|宅主|人的|看人|以人|按人|跟人|随人|房主|主人') and
            (orientation or has(r'房子|房屋|看宅|宅卦|住宅|看房|随宅|按房')) and
            has(r'优先|取舍|为[主先]|为准|还是|先看|先按|听谁|看哪个|冲突|不[同合]|不一致|重要|先考虑|哪个先'))
        if priority: keys.append('house-priority')
        if fixed and orientation: keys.append('house-fixed')
        names = [('生气','life'),('天医','doctor'),('延年','years'),('伏位','rest')]
        if has(r'哪[一颗个种]*星|星名|对应.{0,7}星|哪[一一种个]*五行|属[于什么哪]*[木金水火土]|五行属|星和五行|四吉星方|指的是.{0,4}星|贪狼|巨门|武曲|辅弼'):
            for (name, key), star in zip(names, ('贪狼','巨门','武曲','辅弼')):
                if name in q or '四吉星方' in q or (star in q and has(r'八宅|四吉星|哪[一项个]*吉方')):
                    keys.append('star-'+key)
    elif module == 'liuyao':
        if has(r'世身|身爻|以身代世') and has(r'代|取代|顶替|看谁|舍世|代世|替|反驳|批评|反对|驳|赞[成同]|旧说|持世身居'):
            keys.extend(['body-old','body-rebuttal'])
        if has(r'月卦身') and has(r'用|起|算|怎|主|区别|一样|不同|同一|反对|也|还是'):
            keys.append('body-month')
    elif module == 'qimen':
        if has(r'符首|超神|置闰|节[气前后].{0,12}符头') and has(r'节前|节后|前近|后近|远近|哪个更近|哪[边个]近'):
            before = has(r'前近后远|(?:节|气)?前[七7](?:[天日]).{0,14}后[八8]')
            after = has(r'前远后近|(?:节|气)?前[八8](?:[天日]).{0,14}后[七7]')
            compare = has(r'对调|倒过来|互换|反过来')
            if before or not after or compare: keys.append('qimen-near-before')
            if after or not before or compare: keys.append('qimen-near-after')
    elif module == 'yangzhai':
        if has(r'院[子落数]|[一二两三四五六七八九十0-9几多]进(?!去)|[一二两三四五六七八九十0-9几多]院|几重院|院层') and has(
                r'静宅|动宅|变宅|分[类辨]|怎么算|怎么[分区]|一回事|楼层|层数|不同|哪[一种类]|几层|宅型'):
            keys.append('yard-count')
    elif module in ('yijing','agent','knowledge'):
        if has(r'形而上|形而下|道器|道[和与跟、]器|道.{0,8}有形.{0,4}(?:物|器)|无形.{0,5}道理.{0,12}有形'):
            keys.append('way-vessel')
    elif module == 'sanqing':
        if has(r'清静经|澄心|遣欲|清静|清心') and has(r'欲[望念]|牵[扰引]|心[乱静]|平静|心神|澄心|遣欲'):
            keys.append('clear-mind')
    elif module == 'ziwei':
        if has(r'子女宫|子息宫|看[子孩][女儿子]的宫'):
            if has(r'(?:无|没有|没坐|没)主星|仅有辅星|只有辅[星曜]|只剩辅星'):
                keys.append('palace-no-major')
            elif has(r'无星|没有星|空宫|一颗星也没|没坐星'):
                keys.append('palace-empty')
    elif module in ('date','daily') and '月破' in q and has(r'怎么[算来定]|如何[定算]|是什么|什么意思|怎么叫|为什么叫|月建.{0,6}[冲对]|名字.{0,4}来'):
        keys.append('calendar-month-break')
    elif module=='xuankong' and has(r'流年|年九星|年星|年紫白|年盘|每年') and has(r'入中|放.{0,4}中宫|中宫.{0,4}(之后|以后)|顺飞|顺行九宫'):
        keys.append('calendar-year-star')
    return keys


def unwitnessed_outcome(q):
    return bool(re.search(r'升职|升迁|晋升|发财|能赚多少钱|得病|患病|会离婚|寿命|一样的命', q))


def outcome_only(module, question):
    parts = clauses(question)
    return module == 'bazi' and bool(parts) and all(
        unwitnessed_outcome(q := subject_text(s)) and re.search(r'小暑|节气|交节|分日|司事|节后|月内|离节', q)
        and re.search(r'凭|单[看凭]|仅|就|只', q) for s in parts)


def resolved_parts(module, parts):
    """Carry only an explicit follow-up about the immediately preceding subject."""
    previous = []
    for clause in parts:
        q = subject_text(clause)
        keys = picks(module, clause)
        if not keys and previous and not unwitnessed_outcome(q):
            if module == 'bazi' and any(k.startswith('month-') for k in previous) and re.fullmatch(
                    r'(?:那|那么|所以|难道|请问|这|都是|是|那么说)*(?:各家|大家|所有流派|古人)都?.{0,13}(?:吗|认为|同意|一样|一致|如此|么|算)[？?。！!]*', q):
                keys = ['month-dissent']
            elif module == 'qimen' and len(previous)==1 and previous[0].startswith('qimen-near-') and re.fullmatch(
                    r'(?:那|如果|把|前后|天数|两者|距离|反而)*(?:对调|倒过来|互换|反过来)(?:了|呢|又如何|怎么办|会怎样|的话)*[？?。！!]*',q):
                keys = ['qimen-near-after' if previous[0]=='qimen-near-before' else 'qimen-near-before']
        yield clause, keys
        previous = keys


def requested(module, question):
    return list(dict.fromkeys(key for _, keys in resolved_parts(module, clauses(question)) for key in keys))


def fully_matched(module,question):
    """A targeted reading is allowed only if EVERY substantive part is covered.
    A request to survey other books or apply a case must keep its wider search."""
    parts=list(resolved_parts(module,clauses(question)))
    if not parts or any(not matched for _,matched in parts): return False
    q=subject_text(question)
    return not re.search(r'各(?:书|派|家).{0,6}(?:分别|逐一|各自)|所有.{0,8}(?:哪些|列举|列出各派)|逐[本家]|'
                         r'其他(?:书|传本|典籍|命书)|哪[几些]本|全书(?:各|还有)|他书|跨书|历代|穷尽|'
                         r'我的(?:房|宅|命|盘)|我家|为我|帮我(?:算|排|判)|怎么办理施工',q)


def apply_requirements(spec, question, *, has_chart):
    """A table label or a dialogue never satisfies an unrelated method requirement."""
    module = spec['id']
    keys = requested(module, question)
    if not keys: return []
    parts = clauses(question)
    bounded_question = all(match or re.fullmatch(r'(?:原书|书中|它|那|又|还有|具体|有|什么|哪些|办法|解法|怎么说|[？?，。 ])+', p)
                           for p,match in resolved_parts(module,parts))
    other_method = re.search(r'(?:命卦|宅卦|方位).{0,8}(?:怎么[算排]|如何[算排]|计算)|'
                             r'(?:计算|推算|排出).{0,8}(?:命卦|宅卦|方位)|飞星|哪一年|应期|疾病|赚多少', subject_text(question))
    if module=='fengshui' and not has_chart and bounded_question and not other_method:
        # The general 八宅 method needs more than these excerpts. A textual
        # question about precisely these excerpts is a different requirement.
        spec['reading_requirements'] = [r for r in spec['reading_requirements'] if r['works'] != ['bazhai-mingjing']]
    for key in keys:
        reading = READINGS[key]
        spec['reading_requirements'].append({'label':reading.label, 'works':[reading.source.work], 'meaning_key':key})
    return keys


def model_catalog(module):
    return [{'key': k, 'topic': r.label, 'scope': r.limit} for k,r in catalog_for(module).items()]


def intake_hints(value, focus):
    # Hints may propose a search, never an answer, source text, or new scope.
    if not isinstance(value, list) or len(value) > 6: return []
    questions = {row['id']: row['question'] for row in focus}
    out = []
    for row in value:
        if not isinstance(row, dict) or set(row) != {'question_id','key','cue'}: return []
        qid,key,cue = (row[f] for f in ('question_id','key','cue'))
        if not all(isinstance(x,str) for x in (qid,key,cue)) or qid not in questions or key not in READINGS or not (
                2 <= len(cue) <= 120 and cue in questions[qid] and subject_text(cue) and subject_text(cue) in subject_text(questions[qid])): return []
        if row not in out: out.append(dict(row))
    return out


def optional_keys(module, question, hints):
    """An AI suggestion cannot displace the reading of a known clause or introduce a different school."""
    parts = list(resolved_parts(module, clauses(question)))
    allowed = catalog_for(module)
    out = []
    for row in hints:
        if not isinstance(row,dict) or not isinstance(row.get('cue'),str): continue
        k, cue = row.get('key'), subject_text(row['cue'])
        if k not in allowed or len(cue)<2: continue
        if any(not matches and not unwitnessed_outcome(q) and cue in q
               for part,matches in parts if (q := subject_text(part))):
            if k not in out: out.append(k)
    return out

"""Edition-bound opening and editorial reading aid, not a translation of the whole work."""
import re


def daily_reader_guide(edition, key, text):
    if edition != 'zhouyi-kanripo-kr1a0001':
        return None
    unit = re.fullmatch(r'KR1a0001_(\d{3})\.txt', key)
    blocks = [part.strip() for part in re.split(r'\n\s*\n', text.strip()) if part.strip()]
    if not unit or len(blocks) < 2:
        return None
    number = int(unit[1])
    # Three TLS titles end in an opening parenthesis and carry a variant
    # hexagram glyph on the next line. Keep that diplomatic text in the reader.
    title = re.fullmatch(r'《([^》]+)》[（(]?', blocks[0])
    if not title:
        return None
    name = title[1].split('第', 1)[0]
    if 1 <= number <= 64:
        from knowledge.bagua_system import LIUSHISI_GUA
        topic = next((g for g in LIUSHISI_GUA if g['序'] == number), None)
        if not topic or len(blocks) < 3 or topic['符'] not in blocks[1]:
            return None
        opening = ''.join(blocks[2].split())
        guide = f'项目读本把这一卦的主题概括为「{topic["核心"]}」。读卦辞时，可对照本篇的爻辞与传文，不把轮读次序当作今天的预示。'
        if name == '旅' and opening == '《旅》小亨。旅貞吉。':
            guide = '“旅”指旅居在外。这里谈旅境中守正的意思，不是说这一天适合出行。'
    else:
        wings = {
            (65,'繫辭上'): '这段从天地的高下谈起，说明古人怎样借天地的次序理解乾与坤。',
            (66,'繫辭下'): '先列八卦，再把卦重叠起来；作者用这个次序说明卦象、爻和变化的关系。',
            (67,'說卦'): '这段回顾古人怎样观察阴阳的变化，借卦与爻来表达他们对事理的理解。',
            (68,'序卦'): '这段从天地与万物的生成说起，说明作者为什么这样安排卦序。',
            (69,'雜卦'): '作者将卦放在一起对读，例如用刚与柔来区分乾、坤，以简短的对照点出卦义。',
        }
        guide = wings.get((number,name))
        if not guide:
            return None
        opening = ''.join(blocks[1].split())
    # Cut only at a complete sentence, never within a line or with made-up punctuation.
    if len(opening) > 65:
        stops = list(re.finditer('[。！？]', opening))
        if stops:
            short = [hit.end() for hit in stops if hit.end() <= 65]
            opening = opening[:short[-1] if short else stops[0].end()]
    return {'name': name, 'excerpt': opening, 'plain': guide,
            'label': '白话导读', 'scope': '项目编辑导读，不是底本附译或当日占断。'}

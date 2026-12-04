"""Reading organization, not a substitute for any module's traditional method."""
from __future__ import annotations

import re

READING_ORDER = ('answer', 'reasoning', 'conditions', 'exceptions', 'next_steps', 'limits')
ORGANIZATION = {
    'version': 'reading-organization-v1',
    'purpose': '仅组织面向用户的解说，不改变各模块传统分析顺序、输入、流派、计算事实或证据要求。',
    'display_order': list(READING_ORDER),
    'section_roles': {
        'answer': '先用一至两句回答本题能确认什么、不能确认什么，再解释这对所问事项的含义；不要把所有细节挤到结论。',
        'reasoning': '按本模块原有分析顺序，逐项连接本次实际记录、所绑定的传统条件及对本题结论的影响；给可核对的依据摘要，不输出内部思维链。',
        'conditions': '区分本次已满足、未满足、尚未核定的具体前提；不用一句须综合判断代替实际条件。',
        'exceptions': '逐条说明反向记录、例外或不同流派意见会限制哪项结论；没有证据时不杜撰反例。',
        'next_steps': '按优先级给与缺项直接对应、实际可执行的补核建议；不能借建议发明古法或承诺效果。',
        'limits': '交代尚不能回答的具体部分及其原因，不重复前几节全文或堆通用免责声明。',
    },
    'paragraphs': '白话每段只谈一个要点；不同对象、时期、条件分支分段。段间用 JSON 字符串中的两个换行符。每段以80至180个汉字为宜，但不能为凑字数删减限定。',
    'scope': '单项解读围绕当前项并说明其与整体的关系；综合解读先概括主结论，再分组交代关联、冲突和未决项，不照抄所有字段。',
    'fidelity': '这不是新增证据；仍须逐节绑定实际段落与事实。原典引文不重写、不重排、不按显示长度断句。',
}

PROSE_INSTRUCTION = """
答文组织：结论先行，依据承接，条件与例外分清，最后给具体补核步骤和边界。
每节只完成自己的任务，避免六个栏目重复同一句结论；对用户解释为什么这些实际结果与问题有关。
有已核结果可说明时应提供 reasoning，把关键记录与结论明确联系起来；不能只罗列术语、数量或书名。
有具体缺项时应提供 next_steps，写清先核哪一项、核对后影响哪个判断，不凭空补出确定结论。
每段白话只讨论一个对象或条件分支，通常80至180个汉字；段与段之间用两个换行符，JSON中正确转义。
复杂内容分成若干完整自然段或逐行编号事项，保留全部必要前提，不把推理压成一句口号。
文言仍在对应白话之前，简短概述同一结论；古籍原文由程序保留，不能用排版为由改写或删字。
这是阅读组织要求，不是新的判断方法；始终遵守各模块原有的传统分析顺序和证据绑定。
"""


def paragraphize_explanation(text: str) -> str:
    """Render generated prose paragraphs without changing words or judgements.

    Call only for newly written explanations/glosses, never original quotations,
    raw calculation records, IDs, input data, or source-position metadata.
    """
    if not isinstance(text, str) or not text:
        return text
    # Live revisions sometimes double-encode paragraph separators. Decode only
    # repeated newline tokens after sentence punctuation, never JSON wholesale,
    # Windows paths, single escapes, source quotations or arbitrary backslashes.
    text = re.sub(r'(?<=[。！？!?；;])(?:\\{1,2}n){2,4}(?=[^\\\s])', '\n\n', text)
    minimum = 160 if re.search(r'[\u3400-\u9fff]', text) else 360
    pairs = {'“': '”', '‘': '’', '「': '」', '『': '』', '（': '）', '(': ')',
             '[': ']', '【': '】', '《': '》'}
    output = []
    # Keep existing whitespace and paragraph boundaries byte-for-byte.
    for part in re.split(r'(\n\s*\n)', text):
        if not part.strip():
            output.append(part)
            continue
        stack, start, offsets = [], 0, []
        for index, char in enumerate(part):
            if char in pairs:
                stack.append(pairs[char])
            elif stack and stack[-1] == char:
                stack.pop()
            sentence_end = char in '。！？!?' or (char == '.' and index + 1 < len(part) and part[index + 1].isspace())
            clause_end = char in '；;' and index + 1 - start >= minimum * 1.5
            if not stack and (sentence_end or clause_end) and index + 1 - start >= minimum and part[index + 1:].strip():
                offsets.append(index + 1)
                start = index + 1
        for offset in reversed(offsets):
            part = part[:offset] + '\n\n' + part[offset:]
        output.append(part)
    return ''.join(output)

// Presentation only: never summarize, truncate, reorder sentences or split quotations.
// Explicit model paragraphs win. Legacy walls of prose may break at sentence endings.
export function normalizeGeneratedParagraphBreaks(text) {
  if (typeof text !== 'string') return text
  // Generated explanation fields only. Do not apply to quotations or raw data.
  return text.replace(/(?<=[。！？!?；;])(?:\\{1,2}n){2,4}(?=[^\\\s])/gu, '\n\n')
}

export function splitReadingParagraphs(text) {
  if (typeof text !== 'string' || !text) return []
  const minimum = /[\u3400-\u9fff]/u.test(text) ? 80 : 240
  const paragraphs = []
  for (const explicit of text.split(/\n\s*\n/)) {
    if (!explicit.trim()) continue
    let start = 0
    const stack = []
    const pairs = { '“': '”', '‘': '’', '「': '」', '『': '』', '（': '）', '(': ')', '[': ']', '【': '】', '《': '》' }
    for (let i = 0; i < explicit.length; i++) {
      const ch = explicit[i]
      if (pairs[ch]) stack.push(pairs[ch])
      else if (stack.at(-1) === ch) stack.pop()
      const sentenceEnd = /[。！？!?]/u.test(ch) || (ch === '.' && /\s/.test(explicit[i + 1] || ''))
      const clauseEnd = /[；;]/u.test(ch) && i + 1 - start >= minimum * 1.5
      // Keep punctuation inside quoted/bracketed expressions, decimals and URLs intact.
      if (!stack.length && (sentenceEnd || clauseEnd) && i + 1 - start >= minimum && explicit.slice(i + 1).trim()) {
        paragraphs.push(explicit.slice(start, i + 1))
        start = i + 1
      }
    }
    if (explicit.slice(start).trim()) paragraphs.push(explicit.slice(start))
  }
  return paragraphs
}

/** Small safe text grammar, not arbitrary HTML/Markdown execution. */
export function readingBlocks(text, { reflow = true } = {}) {
  if (typeof text !== 'string' || !text) return []
  if (!reflow) return [{ type: 'verbatim', text }]
  const blocks = []
  let pending = [], original = false, fence = false, lists = []
  function flush() {
    if (!pending.length) return
    const value = pending.join('\n')
    const parts = reflow && !original && !fence ? splitReadingParagraphs(value) : [value]
    parts.forEach(content => blocks.push({ type: original || fence ? 'verbatim' : 'paragraph', text: content }))
    pending = []
  }
  for (const line of text.replace(/\r\n/g, '\n').split('\n')) {
    const heading = line.match(/^\s*#{1,6}\s+(.+?)\s*#*$/) || line.match(/^\s*【([^】\n]{1,80})】\s*(.*)$/)
    // An internal source heading such as 【按语】 is still source text.
    // Only an explicit modern-explanation boundary ends legacy quotation mode.
    if (original && !(heading && /^(?:白话(?:文|解释|释义|解说)|现代(?:解释|解读|说明))/u.test(heading[1]))) {
      pending.push(line); continue
    }
    if (/^\s*```/.test(line)) { flush(); lists = []; fence = !fence; continue }
    if (fence) { pending.push(line); continue }
    if (heading) {
      flush()
      lists = []
      blocks.push({ type: 'heading', text: heading[1] })
      original = /^(?:原文|原典|典籍引文)/u.test(heading[1])
      if (heading[2]) pending.push(heading[2])
      continue
    }
    if (!line.trim()) { flush(); lists = []; continue }
    const bullet = line.match(/^(\s*)([-*•])\s+(.+)$/)
    const ordinal = line.match(/^(\s*)((?:\d{1,3}[.)、]|[一二三四五六七八九十百]+[、．.]|[（(][一二三四五六七八九十百\d]+[）)]))\s*(\S.*)$/)
    // A decimal like 1.25 is prose, not item 1 followed by 25.
    const list = bullet || (ordinal && !/^\s*\d+\.\d/.test(line) ? ordinal : null)
    if (list) {
      flush()
      const indent = list[1].replace(/\t/g, '    ').length
      const type = bullet ? 'unordered' : 'ordered'
      while (lists.length && lists.at(-1).indent > indent) lists.pop()
      let current = lists.at(-1)
      if (!current || current.indent !== indent || current.block.type !== type) {
        if (current?.indent === indent) { lists.pop(); current = lists.at(-1) }
        const block = { type, start: Number.parseInt(list[2], 10) || undefined, items: [], markers: [], children: [] }
        if (current) (current.block.children[current.block.items.length - 1] ||= []).push(block)
        else blocks.push(block)
        current = { indent, block }; lists.push(current)
      }
      current.block.items.push(list[3])
      current.block.markers.push(bullet ? null : list[2])
    } else if (lists.length && /^\s+\S/.test(line) && line.match(/^\s*/)[0].replace(/\t/g, '    ').length > lists.at(-1).indent) {
      // An indented continuation belongs to its item, not a detached paragraph.
      const current = lists.at(-1).block
      current.items[current.items.length - 1] += '\n' + line.trimStart()
    } else if (!original && /^\s*>\s?/.test(line)) {
      flush(); lists = []; blocks.push({ type: 'verbatim', text: line.replace(/^\s*>\s?/, '') })
    } else { lists = []; pending.push(line) }
  }
  flush()
  return blocks
}

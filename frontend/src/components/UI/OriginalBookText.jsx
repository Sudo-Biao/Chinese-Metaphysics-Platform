import React from 'react'

// Reflow is a reading aid, not a transcription correction. Keep an entire
// paragraph's rows when it contains a diagram or an explicitly aligned table,
// including a partial diagram at a page boundary. Never infer missing lines.
function originalTextBlocks(text) {
  if (typeof text !== 'string' || !text) return []
  return text.split(/\r?\n[\t \u3000]*\r?\n/).filter(p => p.trim()).map(paragraph => {
    const rows = paragraph.split(/\r?\n/)
    const diagram = rows.some(row => row.length <= 120 && !/[。！？；]/u.test(row)
      && (/[\u2630-\u2637\u268a-\u268f\u4dc0-\u4dff\u2500-\u257f]/u.test(row)
        || /(?:父母|兄弟|子[孫孙]|妻[財财]|官鬼|世|[應应]).*[○〇×✕ㄨ]/u.test(row)))
    const table = rows.filter(row => /\S(?:\t+| {2,}|\u3000+)\S/u.test(row)).length >= 2
    return { preserveRows: diagram || table, text: diagram || table ? paragraph : rows.join('') }
  })
}

export default function OriginalBookText({ text, originalLines }) {
  if (originalLines) return text
  return originalTextBlocks(text).map((block, index) => block.preserveRows
    ? <div className="bl-original-rows" key={index} role="group" aria-label="原文逐行内容" tabIndex={0}>{block.text}</div>
    : <p key={index}>{block.text}</p>)
}

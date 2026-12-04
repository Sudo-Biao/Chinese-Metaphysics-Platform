// The server uses Unicode code points and an exclusive end (not JS UTF-16 units).
// A stale link may still open the chapter, but must never highlight a different text.
const natural = value => /^(0|[1-9]\d{0,7})$/.test(value ?? '') ? Number(value) : -1

export function electronicRange(page, search) {
  const p = new URLSearchParams(search)
  const a = natural(p.get('start')), b = natural(p.get('end'))
  if (!page || p.get('edition') !== page.edition_id || p.get('unit') !== page.unit_key ||
    !page.text_sha256 || p.get('revision') !== page.text_sha256 || a < 0 || b <= a ||
    b > page.total_characters || a < page.offset || a >= page.offset + Array.from(page.text_original).length) return null
  return [a, b]
}

export function splitSelection(text, offset, range) {
  if (!range) return null
  const chars = Array.from(text), a = Math.max(0, range[0] - offset), b = Math.min(chars.length, range[1] - offset)
  if (a >= b) return null
  return [chars.slice(0, a).join(''), chars.slice(a, b).join(''), chars.slice(b).join('')]
}

export function reviewedLines(section, search) {
  const params = new URLSearchParams(search)
  const start = natural(params.get('start')), end = natural(params.get('end'))
  const original = section.context_original
  const active = params.get('reviewed') === section.reviewed_section_id &&
    Boolean(section.text_sha256) && params.get('revision') === section.text_sha256 &&
    start >= 0 && start < end && end <= Array.from(original).length
  let offset = 0
  return original.split('\n').map(line => {
    const chars = Array.from(line), a = Math.max(0, start - offset), b = Math.min(chars.length, end - offset)
    offset += chars.length + 1
    return active && a < b
      ? [chars.slice(0, a).join(''), chars.slice(a, b).join(''), chars.slice(b).join('')]
      : [line, '', '']
  })
}

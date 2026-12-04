const DECISIONS = Object.freeze({ preferred: '优先候选', candidate: '条件候选', reject: '已剔除', avoid: '本事忌项', review: '有待复核', mixed: '条件相杂' })
export const dateDecisionLabel = value => Object.hasOwn(DECISIONS, value) ? DECISIONS[value] : '条件待核'

export function listCandidateDays(result) {
  const seen = new Set()
  return [...(result.best_days || []), ...(result.auspicious_days || [])].filter(row => {
    const key = row.date || row.day
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })
}

export function buildCalendar(year, month, result) {
  const startDow = (new Date(year, month - 1, 1).getDay() + 6) % 7
  const lastDay = new Date(year, month, 0).getDate()
  const auspSet = new Set((result.auspicious_days || []).map(d => d.day))
  const bestSet = new Set((result.best_days || []).map(d => d.day))
  const inauspSet = new Set((result.inauspicious_days || []).map(d => d.day))
  // 全月记录是事实底座；不能丢掉 review/mixed 或被旧缓存列表覆盖。
  const rows = [...(result.best_days || []), ...(result.auspicious_days || []), ...(result.inauspicious_days || []), ...(result.all_days || [])]
  const dayMap = new Map(rows.map(d => [d.day, d]))
  const cells = Array(startDow).fill(null)
  for (let day = 1; day <= lastDay; day++) cells.push({ day, auspicious: auspSet.has(day), best: bestSet.has(day), inauspicious: inauspSet.has(day), info: dayMap.get(day) })
  while (cells.length % 7) cells.push(null)
  return cells
}

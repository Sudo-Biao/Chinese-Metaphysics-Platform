// A reading aid for the twelve branches in sequence, not a compass or a fortune score.
export const BRANCHES = Array.from('子丑寅卯辰巳午未申酉戌亥')
const point = (angle, radius) => [80 + Math.sin(angle) * radius, 80 - Math.cos(angle) * radius]
export const dialMarks = Array.from({ length: 60 }, (_, i) => {
  const a = i * Math.PI / 30
  return { start: point(a, i % 5 ? 71 : 68), end: point(a, 74), major: i % 5 === 0 }
})
export const dialLabels = BRANCHES.map((branch, i) => {
  const a = i * Math.PI / 6
  return { branch, at: point(a, 56), pointer: point(a, 39) }
})

export function adjacentDay(iso, delta) {
  if (!/^\d{4}-\d\d-\d\d$/.test(iso)) return null
  const date = new Date(iso + 'T12:00:00Z')
  if (!Number.isFinite(date.getTime())) return null
  date.setUTCDate(date.getUTCDate() + delta)
  const result = date.toISOString().slice(0, 10)
  return /^[0-9]{4}-\d\d-\d\d$/.test(result) && !result.startsWith('0000') ? result : null
}

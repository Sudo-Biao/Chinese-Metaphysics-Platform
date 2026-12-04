// Separate the weekday on the Chinese folio mast; preserve native order and
// punctuation in other languages. Noon is safe across the local midnight.
export function folioDate(day, locale, withWeekday=true) {
  const date = new Date(day+'T12:00:00')
  if (!Number.isFinite(date.getTime())) return day
  const fmt = new Intl.DateTimeFormat(locale,{year:'numeric',month:'long',day:'numeric',...(withWeekday?{weekday:'long'}:{})})
  return fmt.formatToParts(date).map(p=>(p.type==='weekday' && /^zh\b/i.test(locale)?'　':'')+p.value).join('')
}

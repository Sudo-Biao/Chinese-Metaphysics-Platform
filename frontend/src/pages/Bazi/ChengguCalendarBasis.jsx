import React from 'react'
import ReadableText from '../../components/UI/ReadableText'
import StructuredValue from '../../components/UI/StructuredValue'

// Present the engine's two dates. No browser date conversion (or timezone shift).
function dateText(date, lunar = false) {
  if (!date || typeof date !== 'object') return typeof date === 'string' && date ? date : '本次未记录'
  const month = lunar && date.is_leap_month === true ? '闰' : ''
  const leapNote = lunar && date.is_leap_month == null ? '（闰月状态未记录）' : ''
  return (date.year ?? '—')+'年'+month+(date.month ?? '—')+'月'+(date.day ?? '—')+'日'+leapNote
}

export default function ChengguCalendarBasis({ basis }) {
  if (!basis) return null
  if (typeof basis === 'string') return <div className="bazi-calendar-basis"><strong data-type-role="card">历法口径</strong><ReadableText text={basis} /></div>
  const {method,solar_date,lunar_date,limitation,...additional} = basis
  const methodText = method === 'lunar-python 公历转农历' ? '根据输入的公历日期换算农历'
    : method === '用户农历输入' ? '按输入的农历日期取数' : method || '本次未记录'
  return <section className="bazi-calendar-basis" aria-label="称骨历法口径">
    <h4 data-type-role="card">历法口径</h4>
    <dl>
      <div><dt>取数方法</dt><dd>{methodText}</dd></div>
      <div><dt>公历日期</dt><dd>{dateText(solar_date)}</dd></div>
      <div><dt>农历日期</dt><dd>{dateText(lunar_date,true)}</dd></div>
    </dl>
    {limitation && <ReadableText text={limitation} />}
    {Object.keys(additional).length > 0 && <details><summary>其他历法说明</summary><StructuredValue value={additional} /></details>}
  </section>
}

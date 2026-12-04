import React from 'react'
import SectionInterpretation from '../../components/UI/SectionInterpretation'
import './temporal-stars.css'

const star = value => ['未提供', '一白', '二黑', '三碧', '四绿', '五黄', '六白', '七赤', '八白', '九紫'][value] || '未提供'
const time = value => String(value || '').replace('T', ' ')

export default function TemporalStars({ calendar }) {
  if (!calendar) return null
  if (!calendar.available) return <section className="card temporal-stars"><h3>流年月星位</h3><p>本次流月历法未完成，请重新排盘后核对。</p></section>
  return <section className="card temporal-stars" aria-label="流年月星位与交节分段">
    <header><div><span>独立时间层</span><h3>流年月星位 · 交节分段</h3></div><p>公历 {calendar.year} 年 {calendar.month} 月 · {calendar.timezone}</p></header>
    <p>{calendar.basis}</p>
    <div className="temporal-stars-grid">
      {(calendar.segments || []).map(segment => <article key={segment.start_inclusive}>
        <header><h4>{segment.month_ganzhi}月</h4><span>节月序 {segment.solar_month_index} · {segment.solar_year} 立春年（{segment.year_branch}）</span></header>
        <p className="temporal-stars-range">{time(segment.start_inclusive)} 起<br />至 {time(segment.end_exclusive)} 前</p>
        <p className="temporal-stars-event">{segment.start_event} → {segment.end_event}</p>
        <table><caption>年{star(segment.annual_center)}、月{star(segment.monthly_center)}入中</caption>
          <thead><tr><th scope="col">宫位</th><th scope="col">流年星</th><th scope="col">流月星</th></tr></thead>
          <tbody>{(segment.palaces || []).map(row => <tr key={row.palace}><th scope="row">{row.direction}</th><td>{star(row.annual)}</td><td>{star(row.monthly)}</td></tr>)}</tbody>
        </table>
      </article>)}
    </div>
    {calendar.annual_reference && <p className="temporal-stars-note">{calendar.annual_reference.label}：{time(calendar.annual_reference.start_inclusive)} 起，至 {time(calendar.annual_reference.end_exclusive)} 前。{calendar.annual_reference.scope}</p>}
    <p className="temporal-stars-note">{calendar.range_semantics} {calendar.scope}</p>
    <details><summary>历法依据与计算范围</summary><p>{calendar.verification}</p>
      {(calendar.method_sources || []).map(source => <p key={source.chapter}>《{source.work}》{source.chapter}</p>)}
      <p>交节时刻采用项目共用历法库；秒级显示不代表秒级精度认证。不能用星名直接诊断健康、财务或安全问题。</p>
    </details>
    <SectionInterpretation title="流年月星位与交节分段" />
  </section>
}

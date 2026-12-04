/** Read-only presentation of the server's selected line and dated candidates.
 * No client-side branch selection, cycle arithmetic or traditional inference.
 */
import React, { useState } from 'react'
import './LiuyaoYingqiCalendar.css'

const dateLabel = value => /^\d{4}-\d{2}-\d{2}$/.test(value || '') ? value.replaceAll('-', '.') : '日期未提供'

export default function LiuyaoYingqiCalendar({ data }) {
  const [selected, setSelected] = useState('')
  const [selectedUse, setSelectedUse] = useState('')
  if (!data) return null
  const result = data.yingqi
  if (!result?.available) return <section className="card ly-timing">
    <h3>应期候选</h3><p>{result?.reason || '本次尚未提供应期结果，请先完成排盘。'}</p>
  </section>
  const cases = result.candidate_readings || []
  const yq = cases.find(row => String(row.yong_shen?.position) === selectedUse) || cases[0] || result
  const days = Array.isArray(yq.calendar) ? yq.calendar : []
  const active = days.find(day => day.date === selected)
  const candidates = (yq.candidates || []).filter(candidate => candidate.dates?.length)
  const primary = yq.primary
  return <section className="card ly-timing" aria-label="应期候选日历">
    {!!cases.length && <div className="ly-timing-selection"><h3>用神多现 · 分爻核对应期</h3>
      <p>{result.state_summary} {result.verdict}</p>
      <label>当前展示的候选 <select aria-label="选择应期用神候选" value={String(yq.yong_shen.position)}
        onChange={event => { setSelectedUse(event.target.value); setSelected('') }}>
        {cases.map(row => <option key={row.yong_shen.position} value={String(row.yong_shen.position)}>
          第{row.yong_shen.position}爻 · {row.yong_shen.branch} · {row.yong_shen.liu_qin}
        </option>)}
      </select></label><p>切换只用于阅读，不会替你裁定用神；每个候选保留自己的完整日期与条件。</p>
    </div>}
    <header><div><h3>应期候选</h3><p>{yq.state_summary}</p></div>
      <span>起卦日 {dateLabel(yq.divine_date)}</span></header>
    {primary && <div className="ly-timing-primary">
      <span>优先核查</span><strong>{dateLabel(primary.date)} · {primary.ganzhi}{primary.scope}</strong>
      <p>{primary.type} · {primary.principle}</p>
      <small>{primary.classic}（规则说明，非逐字引文）</small>
    </div>}
    <p className="ly-timing-note">候选排序不是事件发生概率。是否取用，须合全卦条件与所问事项，不能仅凭日期判断成败。</p>
    {days.length ? <>
      <h4>起卦次日起 · {days.length} 日历</h4>
      <div className="ly-timing-grid">
        {days.map(day => <button type="button" key={day.date}
          className={day.candidates?.length ? 'has-candidates' : ''}
          aria-pressed={active?.date === day.date}
          aria-label={dateLabel(day.date) + '，' + day.ganzhi + '，' + day.days_ahead + '日后，' + (day.candidates?.length || 0) + '项候选'}
          onClick={() => setSelected(day.date)}>
          <span>{day.date.slice(5).replace('-', '.')}</span><strong>{day.ganzhi}</strong>
          <small>{day.candidates?.length ? day.candidates.length + '项' : '—'}</small>
        </button>)}
      </div>
      <div className="ly-timing-detail" aria-live="polite">
        {active ? <><h4>{dateLabel(active.date)} · {active.ganzhi} · {active.days_ahead}日后</h4>
          {active.candidates?.length ? active.candidates.map((candidate, index) => <p key={index}>
            <strong>{candidate.type}</strong> {candidate.principle}<small>{candidate.classic}</small>
          </p>) : <p>本日未命中当前候选规则，不代表事情不会发生或必然拖延。</p>}</>
          : <p>选择日期，查看后端列出的候选条件与依据。</p>}
      </div>
    </> : <p role="status">此记录未包含逐日日历，可重新排盘获取。不会在前端另行推算。</p>}
    <details><summary>全部候选与月段 · {candidates.length} 项</summary>
      {candidates.map((candidate, index) => <article className="ly-timing-candidate" key={index}>
        <h4>{candidate.type} · {candidate.branch}</h4><p>{candidate.principle}</p>
        <ul>{candidate.dates.map((day, at) => <li key={at}>
          {dateLabel(day.date)} · {day.ganzhi}{day.scope} · {day.days_ahead}日后
          {day.scope === '月' && <small>交节起讫 {day.starts_at || '待核'} — {day.ends_at || '待核'}（UTC+08:00）</small>}
        </li>)}</ul><small>{candidate.classic}（规则说明，非逐字引文）</small>
      </article>)}
      {(yq.methodology?.limitations || []).map(note => <p className="ly-timing-note" key={note}>{note}</p>)}
    </details>
  </section>
}

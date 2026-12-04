import React, { useCallback, useEffect, useId, useRef, useState } from 'react'
import { apiFetch, apiErrorMessage, readJsonResponse } from '../../api/client'
import { useUiCopy } from '../../i18n/useUiCopy'
import { ResultValue } from '../../i18n/ResultLanguage'
import './BaziNatalReport.css'

const PILLARS = new Set(['year', 'month', 'day', 'hour'])
const aiTopics = ['overview', 'career', 'wealth', 'relationships', 'cycles']
const books = {
  'ziping-yongshen-1926': '《子平真诠》论用神',
  'ziping-chengbai-1926': '《子平真诠》论用神成败救应',
  'ziping-pianguan-1926': '《子平真诠》论偏官格',
}
const groups = [
  ['overview', '总论', s => s.id === 'overview'],
  ['pillars', '四柱分读', s => PILLARS.has(s.id)],
  ['structure', '格局与调候', s => s.id === 'structure'],
  ['life', '生活主题', s => ['career', 'wealth', 'relationships', 'elements'].includes(s.id)],
  ['cycles', '岁运', s => s.id === 'cycles'],
]

export function fullReportText(report, readings = []) {
  const notes = new Map(readings.map(r => [r.topic, r]))
  const facts = new Map(report.sections.flatMap(s => s.facts.map(f => [f.id, f.text])))
  return [report.title, report.pillar_line, '简断为今拟，白话按本盘规则撰成。', ...report.sections.flatMap(s => {
    const ai = notes.get(s.id)
    return ['', s.title, '简断：' + s.brief, ...s.paragraphs,
      ...(ai ? ['DeepSeek 白话解读：' + ai.text, '生活对照：' + ai.example, ...ai.fact_ids.map(id => '所据：' + facts.get(id))] : []),
      ...s.source_chapter_ids.map(id => '方法出处：' + (books[id] || id))]
  }), ...(report.missing_sections.length ? ['此次未生成：' + report.missing_sections.join('、')] : [])].join('\n\n')
}

export default function BaziNatalReport({ chart, autoRead = false }) {
  const ui = useUiCopy(), uid = useId()
  const report = chart.natal_report, replay = chart.calculation_input?.values
  const [answer, setAnswer] = useState({ status: 'idle', readings: [] })
  const [copy, setCopy] = useState('')
  const flight = useRef(null)
  const confirmed = useRef([])
  const generate = useCallback(async () => {
    if (!report?.report_id || !replay || flight.current) return
    const controller = new AbortController()
    flight.current = controller
    const previous = confirmed.current
    const topics = aiTopics.filter(topic => !previous.some(note => note.topic === topic))
    setAnswer({ status: 'loading', readings: previous })
    try {
      const response = await apiFetch('/api/v1/agent/bazi-report', {
        method: 'POST', signal: controller.signal, headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ report_id: report.report_id, birth: replay, ...(previous.length ? {topics} : {}) }),
      })
      const json = await readJsonResponse(response)
      if (!response.ok || !json.success) throw new Error(apiErrorMessage(json, response.status))
      if (json.data?.report_id !== report.report_id) throw new Error('解读与当前命盘不一致，请重新排盘。')
      if (!controller.signal.aborted) {
        const incoming = json.data.readings || []
        if (incoming.length && (json.data.agent_version !== 3 || !incoming.every(note =>
          /^bz-[a-f0-9]{20}$/.test(note.audit?.receipt || '') && note.audit?.excerpt &&
          note.text?.includes(note.audit.excerpt) && note.audit?.witnesses?.length >= 2))) {
          throw new Error('这份白话解读没有对应的逐题审核回执，未刊入正文。')
        }
        const accepted = [...previous, ...incoming.filter(note => topics.includes(note.topic))]
        confirmed.current = accepted
        const status = accepted.length === aiTopics.length ? 'ready' : accepted.length ? 'incomplete' : json.data.status
        setAnswer({ ...json.data, status, readings: accepted })
      }
    } catch (error) {
      if (!controller.signal.aborted) setAnswer({ status: previous.length ? 'incomplete' : 'unavailable', readings: previous, message: error.message })
    } finally {
      if (flight.current === controller) flight.current = null
    }
  }, [report, replay])
  useEffect(() => {
    // Schedule only an explicitly opted-in fresh calculation. StrictMode's probe is cancelled.
    const timer = autoRead && report?.status === 'complete' ? setTimeout(generate, 0) : null
    return () => { clearTimeout(timer); flight.current?.abort(); flight.current = null }
  }, [generate, autoRead, report?.status])
  if (!report) return <p className="bz-natal-missing">{ui('这份结果未附本命详解，请重新排盘。')}</p>
  const facts = new Map(report.sections.flatMap(s => s.facts.map(f => [f.id, f.text])))
  const notes = new Map((answer.readings || []).map(r => [r.topic, r]))
  const available = groups.map(([id, title, filter]) => [id, title, report.sections.filter(filter)]).filter(([, , entries]) => entries.length)
  const anchor = id => uid + '-' + id
  const copyText = async () => {
    try { await navigator.clipboard.writeText(fullReportText(report, answer.readings)); setCopy('已复制全文') }
    catch { setCopy('未获得剪贴板权限，可选中正文复制。') }
  }
  const chapter = s => {
    const note = notes.get(s.id)
    return <article key={s.id} data-chapter={s.id} className="bz-natal-chapter">
      <h4><ResultValue value={s.title} modern/></h4>
      <p className="bz-natal-brief"><span>{ui('简断')}</span><ResultValue value={s.brief} modern/></p>
      {s.paragraphs.map((p, i) => <p key={i}><ResultValue value={p} modern/></p>)}
      {!!s.source_chapter_ids.length && <div className="bz-natal-sources">{s.source_chapter_ids.map(id =>
        <a key={id} href={'/knowledge?reviewed=' + encodeURIComponent(id)}>{ui(books[id] || '打开方法所据篇章')} ↗</a>)}</div>}
      {note && <aside className="bz-natal-note"><h5>{ui('DeepSeek 白话解读')}</h5><p><ResultValue value={note.text} modern/></p>
        <p className="bz-natal-example"><span>{ui('生活对照')}</span><ResultValue value={note.example} modern/></p>
        <details><summary>{ui('这段解读依据什么？')}</summary>
          <p>{ui('审核定位的答句：')}{note.audit.excerpt}</p>
          <ul>{note.fact_ids.map(id => <li key={id}>{facts.get(id)}</li>)}</ul></details>
      </aside>}
    </article>
  }
  return <section className="bz-natal" aria-labelledby={anchor('title')}>
    <header className="bz-natal-head"><div><h2 id={anchor('title')}>{ui(report.title)}</h2>
      <p>{ui('先读整盘，再分读四柱。简断是据盘写的今文，原典另列出处。')}</p></div>
      <button type="button" className="btn btn-sm" onClick={copyText}>{ui('复制详解全文')}</button></header>
    {copy && <small role="status">{ui(copy)}</small>}
    <div className="bz-natal-tools"><nav aria-label={ui('详解目录')}>{available.map(([id, title]) =>
      <a href={'#' + anchor(id)} key={id} onClick={e => { e.preventDefault(); document.getElementById(anchor(id))?.focus() }}>{ui(title)}</a>)}</nav>
      <div className="bz-natal-action">
        {answer.status !== 'ready' && report.status === 'complete' && replay &&
          <button type="button" className="btn btn-sm" onClick={generate} disabled={answer.status === 'loading'}>
            {ui(answer.status === 'loading' ? 'DeepSeek 正在解读…' : answer.status === 'idle' ? '请 DeepSeek 解读本盘' : answer.status === 'incomplete' ? '只补读剩余章节' : '重试 AI 解读')}</button>}
        <small role="status">{answer.status === 'ready' ? ui('已补入五段 AI 白话解读，可逐段查看依据。') :
          answer.message ? ui(answer.message) : report.status !== 'complete' ? ui('本次只展示已核算的分项。') :
          !replay ? ui('重排后可使用 AI 解读。') : ui('仅将四柱及解读依据发送至 DeepSeek，不发送姓名、原始出生日期或地点。')}</small>
      </div></div>
    {available.map(([id, title, entries]) => <section className={'bz-natal-group bz-natal-' + id} key={id} aria-label={ui(title)}>
      <h3 id={anchor(id)} tabIndex={-1}>{ui(title)}</h3>
      <div className="bz-natal-entries">{entries.map(chapter)}</div></section>)}
    {!!report.missing_sections.length && <p>{ui('此次未生成：')}{report.missing_sections.join('、')}</p>}
  </section>
}

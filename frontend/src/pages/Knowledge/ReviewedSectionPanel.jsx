import React, { useEffect, useRef, useState } from 'react'
import { knowledgeApi } from '../../api/client'
import { useUiCopy } from '../../i18n/useUiCopy'
import { reviewedLines } from './reviewedRange'

export default function ReviewedSectionPanel() {
  const ui = useUiCopy()
  const initial = new URLSearchParams(window.location.search).get('reviewed') || ''
  const [items, setItems] = useState([])
  const [selected, setSelected] = useState(initial)
  const [section, setSection] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(Boolean(initial))
  const [reload, setReload] = useState(0)
  const readingArea = useRef(null)
  useEffect(() => {
    if (section) readingArea.current?.querySelector('mark')?.scrollIntoView({block: 'center'})
  }, [section])
  useEffect(() => {
    let active = true
    knowledgeApi.reviewedSections().then(data => { if (active) setItems(data.items) })
      .catch(e => { if (active) setError(e.message) })
    return () => { active = false }
  }, [reload])
  useEffect(() => {
    if (!selected) return
    let active = true
    knowledgeApi.reviewedSection(selected).then(data => { if (active) setSection(data) })
      .catch(e => { if (active) setError(e.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [selected, reload])
  return <details className="bl-coverage" open={Boolean(selected) || undefined}>
    <summary>影印复核篇章 · 原文、篇界与底本</summary>
    <p>{ui('校录仅限所列篇章，不代表全书已经校勘。')}</p>
    <label>选择篇章 <select value={selected} onChange={e => {
      setSelected(e.target.value); setSection(null); setError(''); setLoading(Boolean(e.target.value))
      const url = new URL(window.location.href)
      for (const key of ['start', 'end', 'revision']) url.searchParams.delete(key)
      if (e.target.value) url.searchParams.set('reviewed', e.target.value)
      else url.searchParams.delete('reviewed')
      window.history.replaceState(window.history.state, '', url)
    }}>
      <option value="">请选择</option>
      {items.map(item => <option key={item.id} value={item.id}>{item.title} · {item.chapter}</option>)}
    </select></label>
    {error && <p role="alert">{error} <button onClick={() => { setError(''); setLoading(Boolean(selected)); setSection(null); setReload(v => v + 1) }}>重试</button></p>}
    {loading && <p role="status">正在核对篇章和底本摘要…</p>}
    {section && <article>
      <h3>{section.title} · {section.chapter}</h3>
      <p>{section.edition_label} · PDF 第 {section.pdf_pages.join('、')} 页 · 原印叶码 {section.printed_leaves.join('、')}</p>
      <p>{section.boundary_review}</p>
      <p>{section.text_status_note}</p>
      {section.variant_notes?.map((note, i) => <p key={i}>异文核记 · {note.location}：本传本「{note.this_witness}」；{note.comparison}。{note.decision}</p>)}
      <a href={`${section.source_url}#page=${section.pdf_pages[0]}`} target="_blank" rel="noreferrer">对照公开影印原页 ↗</a>
      <div className="bl-text flow" ref={readingArea} lang="zh-Hant" translate="no">
        {reviewedLines(section, window.location.search).map(([before, hit, after], i) =>
          <p key={i}>{before}{hit && <mark style={{background: 'var(--jade-soft, #e2eee6)', color:'inherit'}}>{hit}</mark>}{after}</p>)}
      </div>
      {section.transcription_corrections?.map((review, i) => <details className="bl-transcription-corrections" key={`${review.reviewed_at}-${i}`}>
        <summary>转录更正记录 · {review.reviewed_at} · {review.corrections.length} 项</summary>
        <p>{review.method}</p>
        <p>以下是项目转录更正，不冒称原书异文。旧评测与旧文本摘要保留，当前正文采用更正后的录文。</p>
        <ol>{review.corrections.map((correction, j) => <li key={`${correction.location}-${j}`}>
          <strong>{correction.location}</strong>
          <p>旧录：<span lang="zh-Hant" translate="no">{correction.before}</span></p>
          <p>核后：<span lang="zh-Hant" translate="no">{correction.after}</span></p>
          <p>{correction.reason}</p>
        </li>)}</ol>
      </details>)}
      {section.illustrations && <DiagramTranscription data={section.illustrations} sourceUrl={section.source_url} />}
      <small>本篇文本 SHA-256：{section.text_sha256}</small>
    </article>}
  </details>
}

export function DiagramTranscription({ data, sourceUrl }) {
  return <section className="bl-diagram-transcription">
    <h4>附图逐宫校录</h4>
    <p>{data.policy}</p><p>{data.orientation}</p>
    {data.diagrams.map(diagram => <details key={diagram.id}>
      <summary>{diagram.title} · PDF {diagram.pdf_page} 页 · {diagram.position}</summary>
      <a href={`${sourceUrl}#page=${diagram.pdf_page}`} target="_blank" rel="noreferrer">对照影印图 ↗</a>
      <div className="bl-diagram-table-wrap" role="region" aria-label={`${diagram.title}逐宫录文`} tabIndex={0}>
        <table lang="zh-Hant" translate="no">
          <caption>原图字面记录，不由排盘算法生成</caption>
          <thead><tr>{['宮','外圈本位／干','甲旬及附記','內盤星／干','門','神'].map(h => <th key={h} scope="col">{h}</th>)}</tr></thead>
          <tbody>{diagram.cells.map(([position, star, stem, door, deity]) => {
            const outer = data[diagram.outer].find(row => row[0] === position)
            return <tr key={position}>
              <th scope="row">{data.palaces[position]} {position}</th>
              <td>{outer[1] ? `${outer[1]} ${outer[2]}` : '圖中未列'}</td>
              <td>{[outer[3], outer[4]].filter(Boolean).join(' · ') || '—'}</td>
              <td>{star} {stem}</td><td>{door || '圖中未列'}</td><td>{deity || '圖中未列'}</td>
            </tr>
          })}</tbody>
        </table>
      </div>
      {data.variants.filter(v => v.diagram_id === diagram.id).map(v => <p className="bl-diagram-variant" key={`${v.palace}-${v.field}`}>
        图文冲突 · {data.palaces[v.palace]}宫原印「{v.printed}」：{v.comparison}{v.decision}
      </p>)}
    </details>)}
    <small>图录 SHA-256：{data.transcription_sha256}</small>
  </section>
}

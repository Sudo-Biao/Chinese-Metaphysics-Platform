import { useUiCopy } from '../../i18n/useUiCopy'
import React, { useEffect, useId, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { knowledgeApi } from '../../api/client'
import ScanSourceList from './ScanSourceList'
import BookCoverageStatus from './BookCoverageStatus'
import './WholeBookSupport.css'

const MODULE_IDS = { guardian: 'daily', dayun: 'date' }

export default function ModuleBookSupport({ moduleId }) {
  const ui=useUiCopy()

  const dialog = useRef(null)
  const titleId = useId()
  const [opened, setOpened] = useState(false)
  const [support, setSupport] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    if (!opened) return
    let active = true
    knowledgeApi.bookSupport(MODULE_IDS[moduleId] || moduleId).then(data => {
      if (active) setSupport(data)
    }).catch(e => { if (active) setError(e.message) }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [opened, moduleId, retry])

  const domain = { guardian: 'date', dayun: 'date', agent: '', account: '' }[moduleId] ?? moduleId
  return <>
    <a className="module-library-link" href={`/knowledge?domain=${encodeURIComponent(domain)}`}>{ui("进入书库")}</a>
    <button type="button" className="wbs-trigger" onClick={() => { dialog.current.showModal(); setLoading(true); setError(''); setOpened(true) }}>{ui("全书依据")}</button>
    {createPortal(<dialog ref={dialog} className="wbs-dialog" data-type-scope={moduleId === 'agent' ? 'reference' : 'editorial'} aria-labelledby={titleId} onClose={() => setOpened(false)}>
      <header><div><p>原典为本 · 分本核验</p><h2 id={titleId}>{support?.name || '本模块'}的全书依据</h2></div><button type="button" onClick={() => dialog.current.close()}>关闭</button></header>
      {loading && <p role="status">正在核对本地书库…</p>}
      {error && <p role="alert" className="wbs-error">{error} <button onClick={() => { setLoading(true); setError(''); setRetry(v => v + 1) }}>重试</button></p>}
      {support && <>
        <p className="wbs-policy">{support.policy}</p>
        <p>{support.scope}</p>
        <section className="wbs-missing"><h3>全文与版本核验</h3><BookCoverageStatus coverage={support} /></section>
        <h3>可逐卷阅读的本地文本</h3>
        <div className="wbs-books">{support.books.map(book => <a key={book.edition_id} href={book.reader_href}>
          <strong>{book.title}</strong><span>{book.global_core ? '共同经典 · 义理基础' : '模块专书'}</span>
          <p>{book.edition_label}</p><small>{book.received_count}/{book.expected_count} 篇卷 · {book.status_label}</small>
          {book.known_gaps.map(gap => <em key={gap}>{gap}</em>)}<b>进入整书目录 →</b>
        </a>)}</div>
        {!!support.scans.length && <><h3>影印与转录文本 · 分本核验</h3><ScanSourceList sources={support.scans} /></>}
      </>}
    </dialog>, document.body)}
  </>
}

import React, { useEffect, useRef, useState } from 'react'
import { apiFetch, readJsonResponse, apiErrorMessage } from '../../api/client'
import './ResearchTextPanel.css'

const BASE = '/api/v1/knowledge/corpus/research-texts'
async function read(path, signal) {
  const response = await apiFetch(path, { signal }, { locale: false })
  const body = await readJsonResponse(response)
  if (!response.ok || body.success === false) throw new Error(apiErrorMessage(body, response.status))
  return body.data
}
function initial() {
  const params = new URLSearchParams(window.location.search)
  return { id: params.get('research') || '', offset: Math.max(0, Math.min(10000000, Number.parseInt(params.get('research_offset'), 10) || 0)) }
}

export default function ResearchTextPanel() {
  const [open, setOpen] = useState(() => !!initial().id)
  const [selected, setSelected] = useState(() => initial().id)
  const [offset, setOffset] = useState(() => initial().offset)
  const [catalog, setCatalog] = useState(null)
  const [book, setBook] = useState(null)
  const [page, setPage] = useState(null)
  const [error, setError] = useState('')
  const [bookError, setBookError] = useState('')
  const [pageError, setPageError] = useState('')
  const [reload, setReload] = useState(0)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState(null)
  const [searching, setSearching] = useState(false)
  const [actionError, setActionError] = useState('')
  const [downloading, setDownloading] = useState(false)
  const searchRef = useRef(null)
  const downloadRef = useRef(null)

  useEffect(() => {
    if (!open) return
    const controller = new AbortController()
    setError('')
    read(BASE, controller.signal).then(value => { if (!controller.signal.aborted) setCatalog(value) })
      .catch(e => { if (!controller.signal.aborted) setError(e.message) })
    return () => controller.abort()
  }, [open, reload])

  useEffect(() => {
    setBook(null); setBookError(''); setResults(null); setActionError(''); setQuery('')
    setSearching(false); setDownloading(false)
    if (!open || !selected) return
    const controller = new AbortController()
    read(`${BASE}/${encodeURIComponent(selected)}`, controller.signal).then(value => {
      if (!controller.signal.aborted) setBook(value)
    }).catch(e => { if (!controller.signal.aborted) setBookError(e.message) })
    return () => { controller.abort(); searchRef.current?.abort(); downloadRef.current?.abort() }
  }, [open, selected, reload])

  useEffect(() => {
    setPage(null); setPageError('')
    if (!open || !selected) return
    const controller = new AbortController()
    read(`${BASE}/${encodeURIComponent(selected)}/text?offset=${offset}`, controller.signal).then(value => {
      if (!controller.signal.aborted) setPage(value)
    }).catch(e => { if (!controller.signal.aborted) setPageError(e.message) })
    return () => controller.abort()
  }, [open, selected, offset, reload])

  function go(id, start = 0) {
    searchRef.current?.abort(); setSearching(false)
    downloadRef.current?.abort(); setDownloading(false)
    setSelected(id); setOffset(start)
    const url = new URL(window.location.href)
    url.searchParams.set('research', id)
    url.searchParams.set('research_offset', String(start))
    window.history.replaceState(window.history.state, '', url.pathname + url.search + url.hash)
  }

  async function search(event, start = 0) {
    event?.preventDefault()
    if (!query.trim() || !selected) return
    searchRef.current?.abort()
    const controller = new AbortController(); searchRef.current = controller
    setSearching(true); setActionError('')
    if (!start) setResults(null)
    try {
      const value = await read(`${BASE}/${encodeURIComponent(selected)}/search?keyword=${encodeURIComponent(query.trim())}&offset=${start}`, controller.signal)
      if (!controller.signal.aborted) setResults(old => start && old ? { ...value, hits: [...old.hits, ...value.hits] } : value)
    } catch (e) { if (!controller.signal.aborted) setActionError(e.message) }
    finally { if (!controller.signal.aborted) setSearching(false) }
  }

  async function download() {
    downloadRef.current?.abort()
    const controller = new AbortController(); downloadRef.current = controller
    setDownloading(true); setActionError('')
    try {
      const response = await apiFetch(`${BASE}/${encodeURIComponent(selected)}/download`, { signal: controller.signal }, { locale: false })
      if (!response.ok) throw new Error(apiErrorMessage(await readJsonResponse(response), response.status))
      if (!response.headers.get('content-type')?.startsWith('text/plain')) throw new Error('未取得文本文件，已停止下载')
      const blob = await response.blob()
      if (controller.signal.aborted) return
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a'); link.href = url; link.download = `${selected}-待校文本.txt`
      document.body.appendChild(link); link.click(); link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 0)
    } catch (e) { if (!controller.signal.aborted) setActionError(e.message) }
    finally { if (!controller.signal.aborted) setDownloading(false) }
  }

  const visibleBook = book?.id === selected ? book : null
  const matchingPage = page?.id === selected && page.offset === offset ? page : null
  const revisionMismatch = visibleBook && matchingPage && matchingPage.text_sha256 !== visibleBook.text_sha256
  const visiblePage = visibleBook && !revisionMismatch ? matchingPage : null
  const section = visibleBook?.sections.find(s => s.start <= offset && offset < s.end)
  return <section className="research-reader" aria-label="补证待校文本">
    <button className="research-reader-toggle" aria-expanded={open} onClick={() => setOpen(value => !value)}>
      <strong>参考文本 <small>待校</small></strong><span>按目录阅读，也可查找原字</span><span aria-hidden="true">{open ? '−' : '＋'}</span>
    </button>
    {open && <div className="research-reader-content">
      <p className="research-reader-warning">这些电子文本尚待校勘，不计入正式书库，也不自动作为 AI 的规则依据。</p>
      {!catalog && !error && <p role="status">正在核对待校文本…</p>}
      {error && <p role="alert">{error} <button onClick={() => setReload(n => n + 1)}>重试目录</button></p>}
      <div className="research-reader-books">{catalog?.items.map(item => <button key={item.id} disabled={!item.available}
        aria-pressed={selected === item.id} onClick={() => go(item.id)}>
        <strong>{item.title}</strong><span>{item.available ? `${item.characters.toLocaleString()} 字符 · 可阅读` : item.note}</span>
      </button>)}</div>
      {selected && <article aria-label="待校全文阅读" aria-busy={!visiblePage && !pageError && !bookError}>
        {visibleBook && <header>
          <div className="research-reader-heading"><div><h3>{visibleBook.title}</h3><p>按电子目录分章 · 保留原字与注解</p></div>
            <button onClick={download} disabled={downloading}>{downloading ? '准备文本…' : '下载待校 TXT'}</button></div>
          <label>按目录阅读<select aria-label="待校文本目录" value={section?.id || ''} onChange={event => {
            const target = visibleBook.sections.find(s => s.id === event.target.value); if (target) go(selected, target.start)
          }}>{visibleBook.sections.map(s => <option key={s.id} value={s.id}>{'　'.repeat(Math.max(0, s.level - 2))}{s.title}</option>)}</select></label>
          <form className="research-reader-search" onSubmit={search}>
            <input aria-label="逐字检索待校文本" maxLength={80} value={query} placeholder="按原字检索，繁简不自动替换" onChange={event => {
              searchRef.current?.abort(); setSearching(false); setResults(null); setQuery(event.target.value)
            }} />
            <button disabled={searching || !query.trim()}>{searching ? '检索中…' : '查找原字'}</button>
          </form>
        </header>}
        {(bookError || pageError) && <p role="alert">{bookError || pageError} <button onClick={() => setReload(n => n + 1)}>重试正文</button></p>}
        {revisionMismatch && <p role="alert">正文与目录的固定摘要不一致，已停止显示。<button onClick={() => setReload(n => n + 1)}>重新核对版本</button></p>}
        {actionError && <p role="alert">{actionError}</p>}
        {results?.id === selected && <div className="research-reader-hits" aria-label="待校文本检索结果">
          <p>{results.hits.length} 处逐字命中，仅用于定位；不代表证据成立。</p>
          {results.hits.map(hit => <button key={hit.start} onClick={() => go(selected, hit.start)}>
            <strong>{hit.section_title}</strong><span translate="no">{hit.before}<mark>{hit.match}</mark>{hit.after}</span>
          </button>)}
          {results.next_offset !== null && <button disabled={searching} onClick={() => search(null, results.next_offset)}>继续查找</button>}
        </div>}
        {!visiblePage && !bookError && !pageError && !revisionMismatch && <p role="status">正在定位原字与注解标记…</p>}
        {visiblePage && <>
          <div className="research-reader-progress"><span>{section?.title || '正文'}</span><span>阅读位置 {Math.round(visiblePage.end / Math.max(1, visiblePage.total_characters) * 100)}%</span></div>
          <div className="research-reader-text" translate="no">{visiblePage.blocks.map(block => <div key={block.start} className={`research-reader-block ${block.kind}`}>
            <small>{block.label}{block.continued_before ? ' · 承前' : ''}{block.continued_after ? ' · 后续尚有正文' : ''}</small><pre>{block.text}</pre>
          </div>)}</div>
          <nav aria-label="待校正文翻页"><button disabled={visiblePage.previous_offset === null} onClick={() => go(selected, visiblePage.previous_offset)}>前一段</button>
            <button disabled={visiblePage.next_offset === null} onClick={() => go(selected, visiblePage.next_offset)}>后一段</button></nav>
        </>}
        {visibleBook && <footer><p>{visibleBook.license} · {visibleBook.attribution}</p>
          {visibleBook.source_url?.startsWith('https://zh.wikisource.org/') && <p><a href={visibleBook.source_url} target="_blank" rel="noreferrer">查看来源固定修订与署名记录 ↗</a></p>}
          <p>{visibleBook.policy}</p>
          <details><summary>版本、定位与校验记录</summary>
            <p>固定修订 {visibleBook.revision_id} · 电子目录切分，非原刊卷数。</p>
            {visiblePage && <p className="research-reader-position">字符位置 {visiblePage.offset}–{visiblePage.end} / {visiblePage.total_characters}（左闭右开）</p>}
            <p>注解标签只识别文本已有的“原注”“任氏曰”，不代表作者或经注归属已考定。未标明的段落保留为“未分层正文”。</p>
            <code>{visibleBook.text_sha256}</code><p>与归档网页重新提取的正文一致；不等于影印本校勘通过。</p>
          </details></footer>}
      </article>}
    </div>}
  </section>
}

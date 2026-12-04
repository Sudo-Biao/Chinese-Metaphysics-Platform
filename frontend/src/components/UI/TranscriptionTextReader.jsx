import React, { useEffect, useRef, useState } from 'react'
import { apiFetch, apiErrorMessage, readJsonResponse } from '../../api/client'

async function readTextData(url, signal) {
  const response = await apiFetch(url, { signal }, { locale: false })
  const payload = await readJsonResponse(response)
  if (!response.ok || payload.success === false) throw new Error(apiErrorMessage(payload, response.status))
  return payload.data
}

function TextPages({ run, label }) {
  const source = run.text_export
  const [page, setPage] = useState(run.suggested_start_page || 1)
  const [attempt, setAttempt] = useState(0)
  const [state, setState] = useState({ loading: true })
  const [query, setQuery] = useState('')
  const [request, setRequest] = useState(null)
  const [search, setSearch] = useState(null)

  useEffect(() => {
    const controller = new AbortController()
    let active = true
    readTextData(`${source.page_api}?page=${page}`, controller.signal).then(data => {
      if (data.pdf_page !== page || typeof data.text !== 'string') throw new Error('文本与页码不对应')
      if (active) setState({ page, data })
    }).catch(error => { if (active && error.name !== 'AbortError') setState({ error: error.message }) })
    return () => { active = false; controller.abort() }
  }, [source.page_api, page, attempt])

  useEffect(() => {
    if (!request) return
    const controller = new AbortController()
    let active = true
    const params = new URLSearchParams({ keyword: request.keyword, offset: String(request.offset), limit: '20' })
    readTextData(`${source.search_api}?${params}`, controller.signal).then(data => {
      if (active) setSearch({ data })
    }).catch(error => { if (active && error.name !== 'AbortError') setSearch({ error: error.message }) })
    return () => { active = false; controller.abort() }
  }, [source.search_api, request])

  function navigate(number) { setState({ loading: true }); if (number === page) setAttempt(value => value + 1); else setPage(number) }
  function find(keyword, offset = 0) { setSearch({ loading: true }); setRequest({ keyword, offset }) }
  const data = state.page === page ? state.data : null
  return <section className="wbs-text-reader" aria-label={`${label}转录文本`}>
    <p className="wbs-ocr-warning">{source.warning} 图式及大小字夹注仍须对照原件。</p>
    <form className="wbs-text-search" onSubmit={event => { event.preventDefault(); if (query.trim()) find(query.trim()) }}>
      <label>册内查字<input aria-label={`${label}册内查字`} maxLength={100} value={query} onChange={event => setQuery(event.target.value)} placeholder="按原字查找，如「用神」" /></label>
      <button type="submit" disabled={!query.trim()}>查找文本</button>
    </form>
    {search?.loading && <p role="status">正在检索本册文本…</p>}
    {search?.error && <p role="alert">{search.error} <button type="button" onClick={() => find(request.keyword, request.offset)}>重新检索</button></p>}
    {search?.data && <div className="wbs-text-hits">
      <p>{search.data.total_pages} 个 PDF 页面有匹配 · {search.data.match_policy}</p>
      {search.data.hits.map(hit => <button type="button" key={hit.pdf_page} onClick={() => navigate(hit.pdf_page)}>
        <strong>第 {hit.pdf_page} 页 · {hit.occurrences} 处</strong><span translate="no" lang="zh-Hant">{hit.snippet}</span>
      </button>)}
      <nav aria-label="转录文本搜索分页">
        <button type="button" disabled={search.data.offset === 0} onClick={() => find(request.keyword, Math.max(0, request.offset - 20))}>上一组结果</button>
        <button type="button" disabled={!search.data.has_more} onClick={() => find(request.keyword, request.offset + 20)}>下一组结果</button>
        <button type="button" onClick={() => { setRequest(null); setSearch(null) }}>收起查找结果</button>
      </nav>
    </div>}
    <nav className="wbs-text-pages" aria-label="转录文本页导航">
      <button type="button" disabled={page <= 1} onClick={() => navigate(page - 1)}>上一文本页</button>
      <label>PDF 页码 <select value={page} onChange={event => navigate(Number(event.target.value))}>
        {Array.from({ length: source.page_count }, (_, i) => <option key={i + 1} value={i + 1}>第 {i + 1} / {source.page_count} 页</option>)}
      </select></label>
      <button type="button" disabled={page >= source.page_count} onClick={() => navigate(page + 1)}>下一文本页</button>
    </nav>
    {state.loading && <p role="status">正在读取文字…</p>}
    {state.error && <p role="alert">{state.error} <button type="button" onClick={() => { setState({ loading: true }); setAttempt(value => value + 1) }}>重读文本</button></p>}
    {data && <><p>第 {data.pdf_page} 页 · {data.characters} 个识别字符 · {data.low_score_blocks} 个低分识别框（高分也可能有错漏）</p>
      {data.review_notes?.map(note => <p className="wbs-ocr-warning" key={note}>本页抽查提示：{note}</p>)}
      <div className="wbs-text-body" translate="no" lang="zh-Hant" key={page}>
        {data.block_count ? data.text : '本页未识别出文字；须对照影印核查，不能认定空白。'}
      </div></>}
  </section>
}

export default function TranscriptionTextReader({ run, label }) {
  const [open, setOpen] = useState(false)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const downloadController = useRef(null)
  useEffect(() => () => downloadController.current?.abort(), [])

  async function download() {
    if (pending) return
    const controller = new AbortController()
    downloadController.current = controller
    setPending(true); setError('')
    try {
      const response = await apiFetch(run.text_export.download_path, { signal: controller.signal }, { locale: false })
      if (!response.ok) throw new Error(apiErrorMessage(await readJsonResponse(response), response.status))
      if (!response.headers.get('content-type')?.includes('text/plain')) throw new Error('服务未返回 TXT 文本')
      const blob = await response.blob()
      if (controller.signal.aborted) return
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url; link.download = `${label.replace(/[<>:"/\\|?*]/g, '-')}-转录初稿.txt`
      document.body.append(link); link.click(); link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 60000)
    } catch (reason) { if (!controller.signal.aborted) setError(reason.message) }
    finally { if (!controller.signal.aborted) setPending(false) }
  }

  return <div className="wbs-text-export">
    <div className="wbs-text-heading"><strong>整册文字 · {run.text_export.page_count} 页 · {run.text_export.characters.toLocaleString()} 个识别字符</strong>
      <button type="button" onClick={download} disabled={pending}>{pending ? '读取 TXT…' : '下载整册 TXT'}</button></div>
    {error && <p role="alert" className="wbs-error">{error}</p>}
    <details onToggle={event => setOpen(event.currentTarget.open)}><summary>阅读转录文本与册内检索 · 未校勘</summary>
      {open && <TextPages run={run} label={label} />}
    </details>
  </div>
}

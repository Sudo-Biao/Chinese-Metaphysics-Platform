import React, { useEffect, useState } from 'react'
import { apiFetch, apiErrorMessage, readJsonResponse } from '../../api/client'

function PageReader({ run, label }) {
  const pages = run.available_pages || []
  const [page, setPage] = useState(pages.includes(run.suggested_start_page) ? run.suggested_start_page : (pages[0] || 1))
  const [attempt, setAttempt] = useState(0)
  const [zoomed, setZoomed] = useState(false)
  const [state, setState] = useState({ loading: true })

  useEffect(() => {
    const controller = new AbortController()
    let active = true
    let objectUrl
    // Do not translate or normalize an OCR witness, even when UI language differs.
    async function load() {
      try {
        const response = await apiFetch(`${run.page_api_prefix}${page}`, { signal: controller.signal }, { locale: false })
        const payload = await readJsonResponse(response)
        if (!response.ok || payload.success === false) throw new Error(apiErrorMessage(payload, response.status))
        if (!active) return
        const data = payload.data
        const expected = `${run.page_api_prefix}${page}/image`
        if (data.pdf_page !== page || data.image_path !== expected) throw new Error('转录与影印页不对应')
        const image = await apiFetch(expected, { signal: controller.signal }, { locale: false })
        if (!image.ok) throw new Error(apiErrorMessage(await readJsonResponse(image), image.status))
        if (!image.headers.get('content-type')?.includes('image/png')) throw new Error('未返回影印对照图')
        const blob = await image.blob()
        if (!active) return
        objectUrl = URL.createObjectURL(blob)
        setState({ data, imageUrl: objectUrl, page, loading: false })
      } catch (error) {
        if (active && error.name !== 'AbortError') setState({ error: error.message, loading: false })
      }
    }
    load()
    return () => { active = false; controller.abort(); if (objectUrl) URL.revokeObjectURL(objectUrl) }
  }, [page, attempt, run.page_api_prefix])

  function navigate(value) { setState({ loading: true }); setPage(value) }
  const index = pages.indexOf(page)
  const data = state.page === page ? state.data : null
  const order = data?.reading_order || []
  const rawBlocks = data?.blocks || []
  const byId = new Map(rawBlocks.map(block => [block.id, block]))
  // Display every detected block, even if an order list is incomplete.
  const blocks = [...new Set([...order, ...rawBlocks.map(block => block.id)])].map(id => byId.get(id)).filter(Boolean)

  return <section className="wbs-ocr-reader" aria-label={`${label}影印与初稿对照`}>
    <p className="wbs-ocr-warning">{run.warning} 全页处理完毕不等于文字完整；没有识别结果的页也需要检查。</p>
    <nav aria-label="转录页导航">
      <button type="button" disabled={index <= 0} onClick={() => navigate(pages[index - 1])}>前一影印页</button>
      <label>PDF 页码 <select value={page} onChange={event => navigate(Number(event.target.value))}>
        {pages.map(number => <option value={number} key={number}>第 {number} / {run.expected_pages} 页</option>)}
      </select></label>
      <button type="button" disabled={index < 0 || index >= pages.length - 1} onClick={() => navigate(pages[index + 1])}>后一影印页</button>
    </nav>
    {state.loading && <p role="status">读取对应影印与初稿…</p>}
    {state.error && <p role="alert">{state.error} <button type="button" onClick={() => { setState({ loading: true }); setAttempt(value => value + 1) }}>重新读取</button></p>}
    {data && <div className="wbs-ocr-spread">
      <figure>
        <button type="button" aria-pressed={zoomed} onClick={() => setZoomed(value => !value)}>{zoomed ? '适应宽度' : '放大影印'}</button>
        <div className={`wbs-ocr-image${zoomed ? ' is-zoomed' : ''}`} key={page} tabIndex={zoomed ? 0 : undefined} aria-label="影印页，可放大后滚动查看">
          <img src={state.imageUrl} alt={`${label} PDF 第 ${page} 页的影印对照图`} />
        </div>
        <figcaption>影印对照图 · 第 {page} 页（PDF 页码，不是原书叶码）</figcaption>
      </figure>
      <div className="wbs-ocr-text" translate="no" lang="zh-Hant">
        <h5>机器转录初稿</h5><p className="wbs-ocr-note">按推测的右起列序排列，标题、正文和夹注尚未分层。低分提示不能发现全部错误。</p>
        {blocks.length ? blocks.map(block => <p key={block.id} className={block.score < 0.8 ? 'wbs-ocr-uncertain' : ''}>
          {block.score < 0.8 && <small>识别存疑 · </small>}{block.text}
        </p>) : <p>本页未识别出文字。不能据此认定该页为空白或正文已完整。</p>}
      </div>
    </div>}
  </section>
}

export default function OcrDraftReader({ run, label }) {
  const [open, setOpen] = useState(false)
  return <details className="wbs-ocr" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary>影印与转录初稿对照 · {run.processed_pages}/{run.expected_pages} 页已处理 · 未校勘</summary>
    {open && (run.available_pages?.length ? <PageReader run={run} label={label} /> : <p>尚无通过文件校验的转录页。</p>)}
  </details>
}

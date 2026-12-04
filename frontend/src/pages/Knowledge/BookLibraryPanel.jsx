import { useUiCopy } from '../../i18n/useUiCopy'
import React, { useEffect, useMemo, useRef, useState } from 'react'
import { knowledgeApi } from '../../api/client'
import ScanSourceList from '../../components/UI/ScanSourceList'
import BookCoverageStatus from '../../components/UI/BookCoverageStatus'
import ResearchTextPanel from './ResearchTextPanel'
import PortableTextShelf from './PortableTextShelf'
import ReviewedSectionPanel from './ReviewedSectionPanel'
import OriginalText from '../../components/UI/OriginalBookText'
import { electronicRange, splitSelection } from './reviewedRange'
import './BookLibraryPanel.css'

const DOMAINS = [['', '全部典籍'], ['yijing', '易学'], ['bazi', '八字'], ['ziwei', '紫微'], ['qimen', '奇门'], ['liuyao', '六爻'], ['date', '日课与择日'], ['fengshui', '风水'], ['sanqing', '三清']]

function LinkedOriginal({ text, offset, range, originalLines }) {
  const parts = splitSelection(text, offset, range)
  return parts ? <span className="bl-range-original">{parts[0]}<mark>{parts[1]}</mark>{parts[2]}</span>
    : <OriginalText text={text} originalLines={originalLines} />
}

function LayeredOriginal({ page, originalLines, range }) {
  const chars = Array.from(page.text_original)
  const end = page.offset + chars.length
  return page.textual_structure.segments.filter(segment => segment.start < end && segment.end > page.offset).map(segment =>
    <section className="bl-text-layer" key={segment.start} data-layer={segment.kind}>
      <h4>{segment.label}{segment.start < page.offset ? ' · 续前页' : ''}</h4>
      <div className={`bl-text ${originalLines ? '' : 'flow'}`} lang="zh-Hant" translate="no"><LinkedOriginal text={chars.slice(Math.max(0, segment.start - page.offset), Math.min(chars.length, segment.end - page.offset)).join('')} offset={Math.max(segment.start, page.offset)} range={range} originalLines={originalLines} /></div>
    </section>)
}

export default function BookLibraryPanel({ deepLink = false } = {}) {
  const ui=useUiCopy()

  const [books, setBooks] = useState([])
  const [coverage, setCoverage] = useState(null)
  const [scans, setScans] = useState([])
  const [portable, setPortable] = useState([])
  const [scanError, setScanError] = useState('')
  const [domain, setDomain] = useState(() => {
    const value = new URLSearchParams(window.location.search).get('domain') || ''
    return DOMAINS.some(([id]) => id === value) ? value : ''
  })
  const [focused, setFocused] = useState(() => deepLink && new URLSearchParams(window.location.search).has('edition'))
  const [selected, setSelected] = useState(() => new URLSearchParams(window.location.search).get('edition') || '')
  const [unitKey, setUnitKey] = useState(() => new URLSearchParams(window.location.search).get('unit') || '')
  const [offset, setOffset] = useState(() => Math.max(0, Math.min(10000000, Number.parseInt(new URLSearchParams(window.location.search).get('offset'), 10) || 0)))
  const [history, setHistory] = useState([])
  const [page, setPage] = useState(null)
  const [loading, setLoading] = useState(true)
  const [reading, setReading] = useState(false)
  const [error, setError] = useState('')
  const [readerError, setReaderError] = useState('')
  const [reload, setReload] = useState(0)
  const [query, setQuery] = useState('')
  const [hits, setHits] = useState(null)
  const [searching, setSearching] = useState(false)
  const [searchError, setSearchError] = useState('')
  const [searchedQuery, setSearchedQuery] = useState('')
  const [originalLines, setOriginalLines] = useState(false)
  const [showLayers, setShowLayers] = useState(true)
  const readerRef = useRef(null)
  const searchVersion = useRef(0)
  useEffect(() => () => { searchVersion.current++ }, [])

  useEffect(() => {
    let active = true
    setScanError('')
    knowledgeApi.detailEndpoint('/api/v1/knowledge/corpus/portable-texts').then(async list => {
      if (!active) return
      setPortable(list)
      if (!list.length) {
        const data = await knowledgeApi.bookScans()
        if (active) setScans(data)
      }
    })
      .catch(e => { if (active) setScanError(e.message) })
    return () => { active = false }
  }, [reload])

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    Promise.all([knowledgeApi.books(), knowledgeApi.bookCoverage()]).then(([items, state]) => {
      if (!active) return
      setBooks(items)
      setCoverage(state)
    }).catch(e => { if (active) setError(e.message) }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [reload])

  const filtered = useMemo(() => books.filter(b => !domain || b.global_core || b.domains.includes(domain)), [books, domain])
  const book = books.find(b => b.edition_id === selected)
  const pendingJump = useRef(deepLink && !!selected)
  const range = electronicRange(page, window.location.search)
  useEffect(() => {
    if (!book || unitKey) return
    const first = book.expected_units.find(u => !book.missing_units?.some(m => m.key === u.key))
    if (first) { setUnitKey(first.key); setOffset(0); updateReaderLocation(book.edition_id, first.key, 0) }
  }, [book, unitKey])
  useEffect(() => {
    if (!page || !pendingJump.current) return
    pendingJump.current = false
    const reader = readerRef.current
    const mark = reader?.querySelector('.bl-range-original mark')
    ;(mark || reader)?.scrollIntoView({block:mark ? 'center' : 'start', behavior:'instant'})
    reader?.focus({preventScroll:true})
  }, [page])
  const selectedIndex = book?.expected_units.findIndex(u => u.key === unitKey) ?? -1

  useEffect(() => {
    let active = true
    setPage(null)
    setReaderError('')
    if (!selected || !unitKey) { setReading(false); return () => { active = false } }
    setReading(true)
    knowledgeApi.bookUnit(selected, unitKey, offset).then(data => {
      if (active) setPage(data)
    }).catch(e => { if (active) setReaderError(e.message) }).finally(() => { if (active) setReading(false) })
    return () => { active = false }
  }, [selected, unitKey, offset, reload])

  function openUnit(edition, unit, start = 0) {
    setSelected(edition)
    setUnitKey(unit)
    setOffset(start)
    setHistory([])
    updateReaderLocation(edition, unit, start)
    readerRef.current?.scrollIntoView({ block: 'start', behavior: 'instant' })
  }

  function updateReaderLocation(edition, unit, start) {
    const url = new URL(window.location.href)
    url.searchParams.set('edition', edition)
    url.searchParams.set('unit', unit)
    url.searchParams.set('offset', String(start))
    for (const key of ['start','end','revision']) url.searchParams.delete(key)
    window.history.replaceState(window.history.state, '', url.pathname + url.search + url.hash)
  }

  function moveOffset(start) {
    setOffset(start)
    updateReaderLocation(selected, unitKey, start)
    readerRef.current?.scrollIntoView({ block: 'start', behavior: 'instant' })
  }

  async function search(event) {
    event.preventDefault()
    if (!query.trim()) return
    const version = ++searchVersion.current
    setSearching(true)
    setSearchError('')
    setSearchedQuery(query.trim())
    try { const result = await knowledgeApi.bookSearch(query.trim(), domain); if (version === searchVersion.current) setHits(result) }
    catch (e) { if (version === searchVersion.current) setSearchError(e.message) }
    finally { if (version === searchVersion.current) setSearching(false) }
  }

  return <section className={`bl-library${focused && book ? ' is-focused' : ''}`} aria-label={ui("全本典籍书库")}>
    <div className="bl-intro">
      <div><span className="bl-eyebrow">{ui("原典为本 · 逐卷可查")}</span><h2>{ui("全本典籍书库")}</h2>
        <p>保存整卷原文与固定版本。检索只负责定位，读章不止于摘句。</p></div>
      {coverage && <div className="bl-count"><strong>{coverage.registered_text_complete_count ?? coverage.inventory_complete_count}</strong><span>部登记电子全文齐备 · {coverage.book_count} 部登记版本</span></div>}
    </div>
    <p className="bl-boundary">目录齐备 ≠ 校勘定本。当前为电子校录文本；缺卷、图版缺失、经注合排及算法尚未验证的部分均须分别核对。</p>
    {!portable.length && <details className="bl-research-entry" open={new URLSearchParams(window.location.search).has('research') || undefined}><summary><strong>专书补核与研究文本</strong><span>分本查看整册转录、缺项与待校资料</span></summary><ResearchTextPanel /></details>}
    <div className="bl-toolbar">
      <label>领域<select value={domain} onChange={e => { searchVersion.current++; setDomain(e.target.value); setHits(null); setSearching(false); setSearchError('') }}>{DOMAINS.map(([id, label]) => <option key={id} value={id}>{label}</option>)}</select></label>
      <form onSubmit={search}><input aria-label="检索整书原文" placeholder={ui("在整书中查找原文…")} value={query} onChange={e => { searchVersion.current++; setQuery(e.target.value); setHits(null); setSearching(false); setSearchError('') }} /><button disabled={searching || !query.trim()}>{searching ? '检索中…' : ui('查原文')}</button></form>
    </div>
    {searchError && <p role="alert" className="bl-error">原文检索未完成：{searchError}。可再次点击“查原文”，已打开的篇卷不受影响。</p>}
    {loading && <p role="status">正在读取本地书库…</p>}
    {error && <p role="alert" className="bl-error">{error} <button onClick={() => setReload(v => v + 1)}>重试</button></p>}
    {coverage && <details className="bl-coverage"><summary>查看各模块的书籍支撑与待补项目</summary><div className="bl-coverage-grid">
      {coverage.modules.map(m => <div key={m.id}><strong>{m.name}</strong><BookCoverageStatus coverage={m} /><p>{m.scope}</p></div>)}
    </div></details>}
    <ReviewedSectionPanel />
    {portable.length > 0 ? <PortableTextShelf entries={portable} /> : <details className="bl-coverage"><summary>影印转录书库 · 整册 TXT、文字阅读与原页对照</summary>
      <p>已转出的文字可直接阅读、按页查找和整册下载。机器转录与电子校录版本分开列示，不将未校勘初稿计作已核原文。</p>
      {scanError && <p role="alert" className="bl-error">影印目录加载失败：{scanError} <button onClick={() => setReload(v => v + 1)}>重试</button></p>}
      <ScanSourceList sources={scans.filter(s => !domain || s.domains.includes(domain))} />
    </details>}
    {hits && <div className="bl-search-results"><div><h3>“{searchedQuery}” · 本次返回 {hits.length} 条</h3><button onClick={() => setHits(null)}>收起结果</button></div>
      <p>结果为本次检索返回的定位片段，不代表全书相关论述的数量。</p>
      {!hits.length && <p>没有检得原文。不要将“未检得”理解为原典没有相关论述。</p>}
      {hits.map(hit => <button key={hit.id} className="bl-hit" onClick={() => openUnit(hit.edition_id, hit.unit_key, hit.context_start || 0)}>
        <strong>《{hit.title}》 · {hit.chapter}</strong><span>{hit.text_original.slice(0, 180)}{hit.text_original.length > 180 ? '…' : ''}</span><small>{hit.context_scope_label} · 打开整卷上下文 →</small>
      </button>)}
    </div>}
    <div className="bl-layout">
      <aside className="bl-shelf" aria-label="选择典籍">
        {!loading && !filtered.length && <p>此领域尚无登记的全文版本。</p>}
        {filtered.map(b => <button key={b.edition_id} className={`bl-book ${selected === b.edition_id ? 'active' : ''}`} onClick={() => openUnit(b.edition_id, b.expected_units[0]?.key || '')}>
          {b.global_core && <span className="bl-core">共同经典</span>}<strong>{b.title}</strong><span>{b.edition_label}</span>
          <small>{b.received_count}/{b.expected_count} 篇卷文件 · {b.status_label}</small>
          {b.known_gaps?.map(gap => <em key={gap}>{gap}</em>)}
        </button>)}
      </aside>
      <article ref={readerRef} tabIndex={-1} className="bl-reader" aria-label="典籍阅读">
        {!book ? <div className="bl-empty"><span aria-hidden="true">易</span><h3>从一部完整的书开始</h3><p>选择典籍后，可按原书目录逐卷阅读，也可由关键词定位到完整上下文。</p><p>《周易》与注疏为各领域保留共同入口，专门术法仍以各自专书为据。</p></div> : <>
          <header><div className="bl-reader-heading"><div><span className="bl-eyebrow">{book.edition_label}</span><h3>{book.title}</h3></div>
            <button type="button" className="btn btn-sm" aria-pressed={focused} onClick={() => setFocused(value => !value)}>{focused ? ui('显示书目与工具') : ui('专注阅读')}</button></div><p>{book.status_label}</p>
            {book.registered_electronic_text_complete && <p className="bl-edition-scope">已保存本电子传本全部登记篇卷；不等于原刊各卷及图版已齐，也不等于影印校勘完成。</p>}
            {book.text_status_note && <p className="bl-edition-scope">{book.text_status_note}</p>}
            <label>{ui("篇卷目录")}<select aria-label="选择篇卷" value={unitKey} onChange={e => openUnit(selected, e.target.value)}>{book.expected_units.map(u => <option key={u.key} value={u.key}>{u.title}{book.missing_units.some(m => m.key === u.key) ? '（缺正文）' : ''}</option>)}</select></label>
            {!!page?.sections?.length && <label className="bl-section-select">卷内篇章<select aria-label="选择卷内篇章" value="" onChange={e => openUnit(selected, unitKey, Number(e.target.value))}><option value="" disabled>按原书篇题定位（正文不删节）</option>{page.sections.map(s => <option key={s.start} value={s.start}>{s.title} · {s.end - s.start} 字符</option>)}</select></label>}
            {page?.textual_structure?.status === 'explicit_markers_indexed' && <div className="bl-layer-controls">
              <label>原典层次<select aria-label="定位原典层次" value="" onChange={e => openUnit(selected, unitKey, Number(e.target.value))}><option value="" disabled>按经、传及附文定位（不删节）</option>{page.textual_structure.segments.map(s => <option value={s.start} key={s.start}>{s.label} · {s.start + 1}–{s.end}</option>)}</select></label>
              <label className="bl-typesetting"><input type="checkbox" checked={showLayers} onChange={e => setShowLayers(e.target.checked)} />显示经传与附文层次</label><p>{page.textual_structure.note}</p>
            </div>}
            {page?.textual_structure?.status === 'needs_review' && <p role="status">{page.textual_structure.note}</p>}
            <label className="bl-typesetting"><input type="checkbox" checked={originalLines} onChange={e => setOriginalLines(e.target.checked)} />保留全部校录行序（默认合并正文折行，卦图与表列保留逐行，不改原字）</label>
          </header>
          {reading && <p role="status">正在加载篇卷…</p>}
          {readerError && <p role="alert" className="bl-error">{readerError} <button onClick={() => setReload(v => v + 1)}>重试</button></p>}
          {page?.annotation_note && <p className="bl-annotation-note" role="note">{page.annotation_note}</p>}
          {page && <>{showLayers && page.textual_structure?.status === 'explicit_markers_indexed'
            ? <LayeredOriginal page={page} originalLines={originalLines} range={range} />
            : <div className={`bl-text ${originalLines ? '' : 'flow'}`} lang="zh-Hant" translate="no"><LinkedOriginal text={page.text_original} offset={page.offset} range={range} originalLines={originalLines} /></div>}
            <nav className="bl-pagination" aria-label="卷内阅读分页">
              <button disabled={!history.length && page.previous_offset == null} onClick={() => { moveOffset(history.length ? history.at(-1) : page.previous_offset); setHistory(h => h.slice(0, -1)) }}>{ui("上一页")}</button>
              <span>{page.text_original ? `${page.offset + 1}–${page.offset + Array.from(page.text_original).length}` : '已到卷末'} / {page.total_characters} 字符</span>
              <button disabled={page.next_offset === null} onClick={() => { setHistory(h => [...h, offset]); moveOffset(page.next_offset) }}>{ui("下一页")}</button>
            </nav>
            <details className="bl-source"><summary>版本、页码标记与授权</summary><p>{page.source_metadata.projection}</p><p>{page.source_metadata.images}</p><p>{book.attribution}</p>
              <a href={page.source_url} target="_blank" rel="noreferrer">查看固定修订的原始文件 ↗</a><a href={book.license_url} target="_blank" rel="noreferrer">{book.license}</a>
              <code>SHA-256: {page.raw_sha256}</code>
            </details></>}
          <div className="bl-volume-nav"><button disabled={selectedIndex <= 0} onClick={() => openUnit(selected, book.expected_units[selectedIndex - 1].key)}>{ui("← 上一篇卷")}</button><button disabled={selectedIndex < 0 || selectedIndex >= book.expected_units.length - 1} onClick={() => openUnit(selected, book.expected_units[selectedIndex + 1].key)}>{ui("下一篇卷 →")}</button></div>
        </>}
      </article>
    </div>
  </section>
}

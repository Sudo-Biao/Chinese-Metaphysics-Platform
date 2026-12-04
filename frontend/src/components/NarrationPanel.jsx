/**
 * Presentation of the existing engine summary, not the classical evidence workflow.
 * Cache and asynchronous responses belong to one chart snapshot only.
 */
import { useEffect, useRef, useState } from 'react'
import { narrationApi } from '../api/client'
import StructuredAnswerPanel from './StructuredAnswerPanel'
import PairedText from './UI/PairedText'
import ReadableText from './UI/ReadableText'
import './NarrationPanel.css'

const STYLES = ['文白对照', '白话', '半文', '文言']
const sourceNote = (source, enabled) => {
  if (source === 'ai') return '现代拟写 · 部分事实检查通过，解释仍待复核'
  if (source === 'fallback_fidelity') return '生成内容未通过检查，已改用引擎摘要。'
  return enabled === false ? '根据引擎结果整理；未调用 AI 服务。' : '根据引擎结果整理；不作为原典引文。'
}

export default function NarrationPanel({ ms, fullData = null, module = null, companions = null, title = '文白解说' }) {
  const hasFull = !!(fullData && module)
  const hasMulti = !!(hasFull && companions?.length)
  const [open, setOpen] = useState(false)
  const [style, setStyle] = useState('文白对照')
  const [scope, setScope] = useState(hasFull ? 'full' : 'single')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [cache, setCache] = useState({})
  const [exporting, setExporting] = useState(false)
  const generation = useRef(0)
  const requestId = useRef(0)
  const companionsRef = useRef(null)
  useEffect(() => {
    generation.current += 1; requestId.current += 1
    companionsRef.current = null
    setCache({}); setError(''); setLoading(false); setExporting(false)
    setScope(fullData && module ? 'full' : 'single')
    return () => { generation.current += 1; requestId.current += 1 }
  }, [ms, fullData, module])
  if (!ms || ms.available === false) return null
  const current = cache[scope + '|' + style]

  async function run() {
    if (loading) return
    const chartId = generation.current, callId = ++requestId.current
    const stillCurrent = () => chartId === generation.current && callId === requestId.current
    const key = scope + '|' + style
    setLoading(true); setError('')
    try {
      let data
      if (scope === 'multi') {
        let related = companionsRef.current
        if (!related) {
          related = []
          for (const companion of companions) {
            const chart = await companion.fetch()
            if (!stillCurrent()) return
            related.push({ chart_data: chart, module: companion.module, label: companion.label })
          }
          companionsRef.current = related
        }
        data = await narrationApi.synthesizeMulti([{ chart_data: fullData, module, label: '本盘' }, ...related], style, true)
      } else if (scope === 'full') {
        data = await narrationApi.synthesizeFull(fullData, module, style, true)
      } else data = await narrationApi.synthesize(ms, style, true)
      if (stillCurrent()) setCache(items => ({ ...items, [key]: data }))
    } catch (e) { if (stillCurrent()) setError(e.message || '暂时未能生成解说，请重试。') }
    finally { if (stillCurrent()) setLoading(false) }
  }

  async function handleExport() {
    if (exporting || scope === 'multi') return
    const chartId = generation.current
    setExporting(true); setError('')
    try {
      const payload = hasFull && scope !== 'single'
        ? { chart_data: fullData, module, use_ai: true } : { master_synthesis: ms, use_ai: true }
      const data = await narrationApi.exportDoc(payload)
      if (chartId !== generation.current) return
      const url = URL.createObjectURL(new Blob([data.document], { type: 'text/markdown;charset=utf-8' }))
      const link = document.createElement('a')
      link.href = url; link.download = data.filename || '解说存档.md'
      document.body.appendChild(link); link.click(); link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 0)
    } catch (e) { if (chartId === generation.current) setError(e.message || '导出失败，请重试。') }
    finally { if (chartId === generation.current) setExporting(false) }
  }

  return <section className="narration-panel">
    <StructuredAnswerPanel answer={ms.answer} />
    <button className="narration-heading" aria-expanded={open} onClick={() => setOpen(value => !value)}>
      <span><strong>{title}</strong><small>将本次引擎判断整理为易读的解释</small></span>
      <span aria-hidden="true">{open ? '−' : '＋'}</span>
    </button>
    {open && <div className="narration-body">
      <p className="narration-note">此处解释计算结果，不是古籍原文。需要核对原典时，请使用本页的典籍解读。</p>
      <div className="narration-options">
        {(hasFull || hasMulti) && <div role="group" aria-label="解说范围">
          {[['full', '整盘'], ['single', '本论'], ...(hasMulti ? [['multi', '合参']] : [])].map(([value, label]) =>
            <button key={value} disabled={loading} aria-pressed={scope === value} onClick={() => setScope(value)}>{label}</button>)}
        </div>}
        <div role="group" aria-label="解说文风">{STYLES.map(value =>
          <button key={value} disabled={loading} aria-pressed={style === value} onClick={() => setStyle(value)}>{value}</button>)}</div>
      </div>
      <div className="narration-actions">
        <button className="narration-start" disabled={loading} onClick={run}>{loading ? '正在整理…' : current ? '重新生成解说' : '生成解说'}</button>
        <button disabled={exporting || loading || scope === 'multi'} onClick={handleExport}
          title={scope === 'multi' ? '暂不支持导出合参，请选择整盘或本论。' : '另行整理文白对照及其他文风并下载'}>
          {exporting ? '准备存档…' : '导出解说'}
        </button>
      </div>
      {error && <p className="narration-error" role="alert">{error}</p>}
      {loading && <p className="narration-note" role="status">正在根据本次结果整理文白解说…</p>}
      {!loading && !error && current && <div className="narration-result">
        {current.source === 'ai' && current.pairs?.length
          ? current.pairs.map((pair, index) => <PairedText key={index} wenyan={pair.wenyan} plain={pair.plain} />)
          : <ReadableText className="narration-prose" text={current.prose} />}
        <p className="narration-note">{sourceNote(current.source, current.ai_enabled)}</p>
      </div>}
    </div>}
  </section>
}

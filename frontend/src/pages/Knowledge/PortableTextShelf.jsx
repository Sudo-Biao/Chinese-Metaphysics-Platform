import React, { useState } from 'react'
import { apiFetch, knowledgeApi } from '../../api/client'
import { useUiCopy } from '../../i18n/useUiCopy'

const base = '/api/v1/knowledge/corpus/portable-texts/'

function Reader({ entry, initialIndex = 0 }) {
  const ui = useUiCopy()
  const [pages, setPages] = useState(null)
  const [index, setIndex] = useState(initialIndex)
  const [term, setTerm] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const path = base + encodeURIComponent(entry.id)
  const visible = (pages || []).filter(p => !term || p.text.includes(term) || p.witness_readings?.some(line => line.includes(term)))
  const current = visible[index]
  async function open(download) {
    setPending(true); setError('')
    try {
      if (!download) {
        const result = await knowledgeApi.detailEndpoint(path)
        setPages(result); setIndex(i => Math.min(i, Math.max(0, result.length - 1))); return
      }
      const response = await apiFetch(path + '?download=true')
      if (!response.ok) throw new Error(ui('读取失败'))
      const url = URL.createObjectURL(await response.blob())
      const link = document.createElement('a')
      link.href = url; link.download = entry.title + '-' + entry.label + '.txt'
      link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (e) { setError(e.message) } finally { setPending(false) }
  }
  return <div>
    <button type="button" disabled={pending} onClick={() => open(false)}>{ui('查看正文')}</button>{' '}
    <button type="button" disabled={pending} onClick={() => open(true)}>{ui('下载整册 TXT')}</button>
    {error && <p role="alert">{error}</p>}
    {pages && <><p><input type="search" aria-label={ui('查原文')} placeholder={ui('查原文')} value={term} onChange={e => { setTerm(e.target.value); setIndex(0) }} /></p>
      <button type="button" disabled={!index} onClick={() => setIndex(i => i-1)}>{ui('上一页')}</button>{' '}
      <span aria-live="polite">{visible.length ? index + 1 : 0} / {visible.length}</span>{' '}
      <button type="button" disabled={index + 1 >= visible.length} onClick={() => setIndex(i => i+1)}>{ui('下一页')}</button>
      {current && <div>
        <small>{entry.kind === 'ocr' ? ui('扫描页') : ui('阅读段')} {current.page}</small>
        <div className="bl-text" lang="zh" translate="no" style={{ whiteSpace: 'pre-wrap' }}>{current.text || ui('本页未识别出文字')}</div>
        {current.review_notes?.length > 0 && <aside>
          <strong>{ui('原页核对')}</strong>
          {current.witness_readings?.map(line => <p key={line} lang="zh-Hant" translate="no">{line}</p>)}
          {current.review_notes.map(note => <p key={note} lang="zh" translate="no">{note}</p>)}
        </aside>}
      </div>}
    </>}
  </div>
}

export default function PortableTextShelf({ entries }) {
  const ui = useUiCopy()
  const params = new URLSearchParams(window.location.search)
  const deepLink = entries.find(item => item.id === 'research-' + params.get('research'))
  const [id, setId] = useState(deepLink?.id || entries[0].id)
  const entry = entries.find(item => item.id === id)
  return <details className="bl-coverage" open={deepLink ? true : undefined}><summary>{ui('整册文字')} · {entries.length}</summary>
    <p>{ui('机器转录与补证文本，供阅读，不作校定引文。阅读段不是原书页码。')}</p>
    <select aria-label={ui('整册文字')} value={id} onChange={e => setId(e.target.value)}>
      {entries.map(item => <option key={item.id} value={item.id}>{item.kind === 'ocr' ? 'OCR' : ui('待校')} · {item.title} · {item.label}</option>)}
    </select>
    <Reader key={id} entry={entry} initialIndex={deepLink?.id === id ? Math.max(0, Math.floor((parseInt(params.get('research_offset'), 10) || 0) / 4000)) : 0} />
  </details>
}

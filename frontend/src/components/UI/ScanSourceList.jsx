import React, { useState } from 'react'
import { apiFetch, apiErrorMessage, readJsonResponse } from '../../api/client'
import OcrDraftReader from './OcrDraftReader'
import TranscriptionTextReader from './TranscriptionTextReader'
import './WholeBookSupport.css'

export default function ScanSourceList({ sources = [] }) {
  const [pending, setPending] = useState('')
  const [error, setError] = useState('')

  async function download(source, file) {
    if (!file.download_path || pending) return
    setPending(`${source.id}/${file.key}`)
    setError('')
    try {
      const response = await apiFetch(file.download_path, {}, { locale: false })
      if (!response.ok) throw new Error(apiErrorMessage(await readJsonResponse(response), response.status))
      if (!response.headers.get('content-type')?.includes('application/pdf')) throw new Error('服务未返回影印 PDF')
      const url = URL.createObjectURL(await response.blob())
      const link = document.createElement('a')
      link.href = url
      link.download = `${source.id}-${file.key}.pdf`
      document.body.append(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 60000)
    } catch (e) { setError(e.message) }
    finally { setPending('') }
  }

  return <div className="wbs-scans">
    {error && <p role="alert" className="wbs-error">{error}</p>}
    {sources.map(source => <article className="wbs-scan" key={source.id}>
      <h4>{source.title}</h4><p>{source.edition_label}</p>
      <p className="wbs-state">{source.status_label} · {source.archived_files}/{source.expected_files} 个文件 · {source.expected_pages} 页</p>
      <p>{source.inventory_basis}</p><p>{source.review_note}</p>
      {source.known_gaps?.map(gap => <p className="wbs-ocr-warning" key={gap}>底本缺项：{gap}</p>)}
      {!!source.spot_checks?.length && <details><summary>已做的版面抽查（不是全书校勘）</summary>
        {source.spot_checks.map(check => <p key={check.file_key}>{source.files.find(file => file.key === check.file_key)?.label || check.file_key} · PDF 第 {check.pdf_pages_1_based.join('、')} 页：{check.note}</p>)}
      </details>}
      <ul>{source.files.map(file => <li key={file.key}>
        <span>{file.label} · {file.pages} 页</span>
        <a href={file.source_page} target="_blank" rel="noreferrer">版本与公版依据 ↗</a>
        {file.local_verified
          ? <button type="button" disabled={!!pending} onClick={() => download(source, file)}>{pending === `${source.id}/${file.key}` ? '读取影印文件…' : '下载本地影印 PDF'}</button>
          : <a href={file.url} target="_blank" rel="noreferrer">查看来源影印 ↗</a>}
        {(file.ocr_drafts || []).map(run => <React.Fragment key={run.run_id}>
          {run.text_export && <TranscriptionTextReader run={run} label={`${source.title}·${file.label}`} />}
          <OcrDraftReader run={run} label={`${source.title}·${file.label}`} />
        </React.Fragment>)}
      </li>)}</ul>
      <small>影印文件不计入“文字全文已收齐”，未经校勘的 OCR 不作为已核原文。</small>
    </article>)}
  </div>
}

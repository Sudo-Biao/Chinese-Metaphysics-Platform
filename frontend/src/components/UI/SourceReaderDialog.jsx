import React, { lazy, Suspense, useEffect, useRef } from 'react'
import { useI18n } from '../../i18n'
import ModuleErrorBoundary from './ModuleErrorBoundary'
import './SourceReaderDialog.css'

const Books = lazy(() => import('../../pages/Knowledge/BookLibraryPanel'))

// Reader links remain real local URLs. For normal clicks the owner stays
// mounted: the tab keeps its session and returning doesn't lose the answer.
export function sourceLocation(event) {
  if(event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return null
  const link=event.target.closest?.('a[href]')
  if(!link||link.hasAttribute('download'))return null
  const url=new URL(link.href,window.location.href)
  if(url.origin!==location.origin||url.pathname!=='/knowledge'||
      !['edition','research','reviewed'].some(k=>url.searchParams.has(k)))return null
  return {link,href:url.pathname+url.search+url.hash}
}

export default function SourceReaderDialog({ onClose }) {
  const ref=useRef(null), { t }=useI18n()
  useEffect(()=>{const dialog=ref.current;dialog.showModal();return ()=>dialog.close()},[])
  return <dialog ref={ref} className="source-reader-dialog" aria-labelledby="source-reader-title"
    onCancel={e=>{e.preventDefault();onClose()}}>
    <header><h2 id="source-reader-title">{t('reader.source')}</h2>
      <button type="button" className="btn btn-sm" onClick={onClose} autoFocus>{t('reader.return')}</button></header>
    <ModuleErrorBoundary name={t('reader.source')}><Suspense fallback={<p role="status">{t('common.loading')}</p>}><Books deepLink /></Suspense></ModuleErrorBoundary>
  </dialog>
}

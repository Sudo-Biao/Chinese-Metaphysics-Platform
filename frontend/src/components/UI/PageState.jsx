import React from 'react'
import './PageState.css'

export default function PageState({ title, children, loading = false, onRetry, retryLabel = '重新加载', alert = false }) {
  return <section className="page-state" role={alert ? 'alert' : 'status'} aria-busy={loading}>
    <span className="page-state-mark" aria-hidden="true">{loading ? '◌' : '·'}</span>
    <div><h2>{title}</h2>{children && <div className="page-state-copy">{children}</div>}
      {onRetry && <button type="button" className="btn" onClick={onRetry} disabled={loading}>{retryLabel}</button>}
    </div>
  </section>
}

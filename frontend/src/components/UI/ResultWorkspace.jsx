import { useUiCopy } from '../../i18n/useUiCopy'
import React, { Children, useEffect, useId, useRef, useState } from 'react'
import './ResultWorkspace.css'
import ResultNavigation from './ResultNavigation'
import SaveResultButton from './SaveResultButton'
import ResultReadingProvider from './ResultReadingProvider'
import { ResultLanguageTools } from '../../i18n/ResultLanguage'

// Two stable, keyed regions preserve local form state when the result becomes primary.
export default function ResultWorkspace({ result, loading = false, error, title = '推演结果', settingsLabel = '修改参数', module, parameters, children, folioHeading, folioSubtitle, folioEmbedded = false }) {
  const ui=useUiCopy()

  const [input, output] = Children.toArray(children)
  const [editingResult, setEditingResult] = useState(null)
  const hasResult = result != null
  const editing = !hasResult || editingResult === result
  const resultRef = useRef(null)
  const headingRef = useRef(null)
  const settingsRef = useRef(null)
  const settingsId = useId()

  useEffect(() => {
    if (!hasResult) return
    const target = editing ? settingsRef.current : resultRef.current
    const scrollTarget = !editing && headingRef.current ? headingRef.current : target
    scrollTarget?.scrollIntoView({ block: 'start', behavior: 'instant' })
    if (editing) {
      const field = target?.querySelector('input:not([disabled]), select:not([disabled]), textarea:not([disabled]), button:not([disabled])')
      ;(field || target)?.focus({ preventScroll: true })
    } else {
      target?.focus({ preventScroll: true })
    }
  }, [result, hasResult, editing])

  const settings = (
    <section key="settings" ref={settingsRef} id={settingsId} className="result-workspace-settings"
      aria-label="输入与设置" hidden={!editing} tabIndex={-1}>
      <ResultReadingProvider module={module} data={null}>{input}</ResultReadingProvider>
    </section>
  )
  const renderedResult = (
    <section key="result" ref={resultRef} className="result-workspace-output"
      aria-label={ui(title)} aria-busy={loading} tabIndex={-1}>
      <ResultReadingProvider module={module} data={result} extraContext={title} disabled={loading}>
        {hasResult && <ResultLanguageTools/>}
        {output}
      </ResultReadingProvider>
    </section>
  )

  return (
    <div className={`result-workspace ${editing ? 'is-editing' : 'has-result'}${hasResult && editing && folioHeading ? ' is-revising' : ''}`}>
      {(hasResult || folioHeading) && (
        <div ref={folioHeading ? headingRef : undefined} className={folioHeading ? 'result-workspace-toolbar cp-mast' : 'result-workspace-toolbar'}>
          {folioHeading ? <div>{folioEmbedded ? <h2>{ui(folioHeading)}</h2> : <h1>{ui(folioHeading)}</h1>}<p>{ui(folioSubtitle)}</p></div> : <h2>{ui(title)}</h2>}
          {hasResult && <div className="result-workspace-actions">
          <button type="button" className="btn btn-sm" aria-controls={settingsId} aria-expanded={editing}
            disabled={loading} onClick={() => setEditingResult(editing ? null : result)}>
            {editing ? '收起参数' : ui(settingsLabel)}
          </button>
          <SaveResultButton module={module} data={result} parameters={parameters} title={title} disabled={loading} />
          </div>}
        </div>
      )}
      {hasResult && !folioHeading && <ResultNavigation rootRef={resultRef} revision={result} />}
      {hasResult && loading && <p className="result-workspace-status" role="status">正在重新推算，当前保留上一次结果…</p>}
      {hasResult && error && <p className="error-box" role="alert">本次推算未完成：{error}。当前仍为上一次结果。</p>}
      <div className={editing ? 'result-workspace-body page-cols' : 'result-workspace-body'}>
        {hasResult && !editing ? [renderedResult, settings] : [settings, renderedResult]}
      </div>
      {hasResult && folioHeading && <ResultNavigation rootRef={resultRef} revision={result} />}
    </div>
  )
}

import { useUiCopy } from '../../i18n/useUiCopy'
import React, { useEffect, useRef, useState } from 'react'
import { useAuthStore } from '../../store/authStore'

/** Saves the displayed snapshot only. Editing a form never changes this payload. */
export default function SaveResultButton({ module, data, parameters, title = '推演记录', disabled = false }) {
  const ui=useUiCopy()

  const { user, saveChart } = useAuthStore()
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')
  const generation = useRef(0)
  const pending = useRef(false)
  useEffect(() => {
    const tracker = generation
    generation.current++; pending.current = false; setStatus(''); setError('')
    return () => { tracker.current++ }
  }, [data, module, user?.token])
  if (!module || !data || !user) return null
  async function save() {
    if (pending.current || disabled || status === 'saved') return
    pending.current = true
    const request = generation.current
    setStatus('saving'); setError('')
    try {
      const response = await saveChart(module, title, title, parameters || {}, data, '')
      if (response?.success === false) throw new Error(response.error || '保存未完成')
      if (request === generation.current) setStatus('saved')
    } catch (failure) {
      if (request === generation.current) { setStatus(''); setError(failure.message || '保存未完成，请重试') }
    } finally { if (request === generation.current) pending.current = false }
  }
  return <div className="save-result-action">
    <button type="button" className="btn btn-sm" onClick={save} disabled={disabled || status === 'saving' || status === 'saved'}>
      {status === 'saving' ? ui('保存中…') : status === 'saved' ? ui('已存档') : ui('保存结果')}
    </button>
    {status === 'saved' && <a href="/account">{ui("查看档案 →")}</a>}
    {error && <span role="alert">{error}</span>}
  </div>
}

import React, { useEffect, useState } from 'react'
import { apiFetch, readJsonResponse, apiErrorMessage } from '../../api/client'
import { useSettingsStore } from '../../store/settingsStore'

export default function ServerModelStatus() {
  const apiBaseUrl = useSettingsStore(s => s.apiBaseUrl)
  const [status, setStatus] = useState(null)
  const [error, setError] = useState('')
  const [revision, refresh] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    let active = true
    setStatus(null); setError('')
    async function load() {
      try {
        const response = await apiFetch('/api/v1/agent/config', { signal: controller.signal })
        const result = await readJsonResponse(response)
        if (!response.ok || result.success === false) throw new Error(apiErrorMessage(result, response.status))
        if (active) setStatus(result.data)
      } catch (e) { if (active && e.name !== 'AbortError') setError('无法核对服务端配置，请检查后端连接。') }
    }
    load()
    return () => { active = false; controller.abort() }
  }, [apiBaseUrl, revision])
  return <div className="sp-field-group" aria-live="polite">
    <h3>服务端模型</h3>
    <p>{error || (status ? (status.available ? `${status.provider} · ${status.model} · 已配置` : '服务端尚未配置模型密钥') : '正在核对配置…')}</p>
    {status?.available && status.consultation_model && <p className="sp-hint">
      经典解答与独立复核：{status.consultation_model} · {status.consultation_reasoning ? '深度推理' : '普通推理'}。
      问题梳理与普通语言处理沿用基础模型；排盘仍由各模块原引擎完成。
    </p>}
    <p className="sp-hint">密钥仅保留在后端，本页不会读取或显示。已配置不等于回答已经通过专业评测；实际问答仍须核对原典和适用条件。</p>
    <button type="button" className="btn btn-sm" onClick={() => refresh(n => n + 1)}>刷新配置状态</button>
  </div>
}

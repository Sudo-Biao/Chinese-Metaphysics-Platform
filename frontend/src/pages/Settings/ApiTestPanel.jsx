import React, { useEffect, useRef, useState } from 'react'
import { useSettingsStore } from '../../store/settingsStore'
import { apiErrorMessage, apiFetch, readJsonResponse } from '../../api/client'
import { readAgentStream } from '../../api/agentStream'

const BIRTH = { year:1990, month:6, day:15, hour:8, minute:0, gender:'male', is_lunar:false }
const TESTS = [
  { id:'health', label:'后端健康', method:'GET', path:'/health' },
  { id:'bazi', label:'八字', method:'POST', path:'/api/v1/bazi/chart', body:BIRTH },
  { id:'ziwei', label:'紫微', method:'POST', path:'/api/v1/ziwei/chart', body:BIRTH },
  { id:'qimen', label:'奇门', method:'GET', path:'/api/v1/qimen/now' },
  { id:'liuyao', label:'六爻', method:'POST', path:'/api/v1/liuyao/divine', body:{ method:'manual', yao_values:[7,9,8,7,8,6], question:'接口连通性测试' } },
  { id:'fengshui', label:'八宅', method:'POST', path:'/api/v1/fengshui/analysis', body:{ birth_year:1990, gender:'male', house_facing:'南' } },
  { id:'datesel', label:'择日', method:'POST', path:'/api/v1/date-selection/select', body:{ purpose:'婚嫁', year:2026, month:11 } },
  { id:'knowledge', label:'知识资料', method:'GET', path:'/api/v1/knowledge/classical/shishen' },
  { id:'books', label:'全本书库', method:'GET', path:'/api/v1/knowledge/corpus/books' },
  { id:'agent', label:'AI 问答', method:'STREAM', path:'/api/v1/agent/consult', body:{ question:'简要说明卦辞与爻辞的区别。', evidence_mode:true, evidence_module:'yijing' } },
]

export default function ApiTestPanel() {
  const { apiBaseUrl, llmKey, llmProvider, llmModel, llmBaseUrl, llmStyle } = useSettingsStore()
  const [results, setResults] = useState({})
  const [batch, setBatch] = useState(false)
  const controllers = useRef(new Map())
  const generation = useRef(0)
  const batchLock = useRef(false)
  useEffect(() => {
    const requests = controllers.current
    const requestGeneration = generation
    return () => { requestGeneration.current++; requests.forEach(c => c.abort()); requests.clear(); batchLock.current = false }
  }, [apiBaseUrl, llmKey, llmProvider, llmModel, llmBaseUrl, llmStyle])

  async function runTest(test) {
    if (controllers.current.has(test.id)) return
    const controller = new AbortController()
    const current = generation.current
    controllers.current.set(test.id, controller)
    setResults(r => ({ ...r, [test.id]: { status:'running', msg:'测试中…' } }))
    const started = Date.now()
    const timer = setTimeout(() => controller.abort('timeout'), 45000)
    const update = value => { if (current === generation.current) setResults(r => ({ ...r, [test.id]: value })) }
    try {
      if (test.method === 'STREAM' && !llmKey?.trim()) {
        update({ status:'skip', msg:'未配置 API Key；未发送 AI 请求。' }); return
      }
      const streaming = test.method === 'STREAM'
      const response = await apiFetch(test.path, {
        method:streaming ? 'POST' : test.method, signal:controller.signal,
        headers:{ 'Content-Type':'application/json', ...(streaming ? {
          'X-LLM-Key':llmKey.trim(), 'X-LLM-Provider':llmProvider || 'anthropic',
          'X-LLM-Model':llmModel || '', 'X-LLM-Base-Url':llmBaseUrl?.trim() || '',
          'X-LLM-Style':llmStyle || (llmProvider === 'anthropic' ? 'anthropic' : llmProvider === 'gemini' ? 'gemini' : 'openai'),
        } : {}) },
        body:test.body ? JSON.stringify(test.body) : undefined,
      }, test.id === 'health' ? { auth:false, locale:false } : undefined)
      if (streaming) {
        if (!response.ok) throw new Error(apiErrorMessage(await readJsonResponse(response).catch(() => ({})), response.status))
        let text = ''
        await readAgentStream(response, event => { if (event.text) text += event.text })
        if (!text.trim()) throw new Error('流已结束，但没有返回回答正文')
        update({ status:'ok', msg:`流式回答完整接收 · ${Date.now() - started} ms；未评定内容的专业正确性。` })
      } else {
        const json = await readJsonResponse(response)
        if (!response.ok || json.success === false) throw new Error(apiErrorMessage(json, response.status))
        if (json.data == null && test.id !== 'health') throw new Error('接口未返回数据')
        update({ status:'ok', msg:`接口返回正常 · ${Date.now() - started} ms` })
      }
    } catch (error) {
      update({ status:controller.signal.aborted ? 'skip' : 'error', msg:controller.signal.aborted
        ? (controller.signal.reason === 'timeout' ? '45 秒内未完成，已中止；可单独重试。' : '测试已停止。') : error.message })
    } finally { clearTimeout(timer); if (controllers.current.get(test.id) === controller) controllers.current.delete(test.id) }
  }

  async function runLocal() {
    if (batchLock.current || controllers.current.size) return
    batchLock.current = true; setBatch(true)
    const current = generation.current
    try {
      for (const test of TESTS.filter(item => item.method !== 'STREAM')) {
        if (current !== generation.current) break
        await runTest(test)
      }
    } finally { if (current === generation.current) { batchLock.current = false; setBatch(false) } }
  }
  function stop() {
    generation.current++
    controllers.current.forEach(controller => controller.abort())
    controllers.current.clear(); batchLock.current = false; setBatch(false)
    setResults(items => Object.fromEntries(Object.entries(items).map(([id, item]) => [id, item.status === 'running' ? { status:'skip', msg:'测试已停止。' } : item])))
  }
  const busy = batch || Object.values(results).some(item => item.status === 'running')
  return <section className="api-diagnostics" aria-label="接口连通性检查">
    <p>使用固定的测试参数，只检查接口与响应，不保存命盘，也不代表传统规则已通过专业验收。</p>
    <p>当前后端：<code>{apiBaseUrl || '当前站点（同源）'}</code></p>
    <div className="api-diagnostic-actions"><button className="btn btn-primary" disabled={busy} onClick={runLocal}>检查本地功能</button>
      {busy && <button className="btn" onClick={stop}>停止检查</button>}</div>
    <p className="api-ai-notice">AI 问答须单独点击测试，会调用当前配置的模型服务，可能产生费用。</p>
    <div className="api-diagnostic-list">{TESTS.map(test => {
      const result = results[test.id]
      return <article key={test.id} className={'api-diagnostic-row ' + (result?.status || '')}>
        <div><strong>{test.label}</strong><small>{test.method === 'STREAM' ? '外部模型 · SSE' : test.method}</small></div>
        <p role="status">{result?.msg || '尚未检查'}</p>
        <button className="btn btn-sm" disabled={batch || result?.status === 'running'} onClick={() => runTest(test)}>{result?.status === 'running' ? '检查中…' : test.method === 'STREAM' ? '测试 AI' : '测试'}</button>
      </article>
    })}</div>
  </section>
}

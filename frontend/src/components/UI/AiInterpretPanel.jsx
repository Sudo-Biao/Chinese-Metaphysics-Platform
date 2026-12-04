import { useUiCopy } from '../../i18n/useUiCopy'
import React, { useEffect, useId, useMemo, useRef, useState } from 'react'
import { useSettingsStore } from '../../store/settingsStore'
import { apiErrorMessage, apiFetch, readJsonResponse, llmHeaders } from '../../api/client'
import EvidenceTracePanel from './EvidenceTracePanel'
import EvidenceAnswer from './EvidenceAnswer'
import { answerTranslation,questionInputError } from '../../i18n/answerTranslation'
import { readAgentStream } from '../../api/agentStream'
import './AiInterpretPanel.css'

const LABELS = { bazi: '八字', ziwei: '紫微', liuyao: '六爻', qimen: '奇门', fengshui: '八宅',
  xuankong: '玄空', yangzhai: '阳宅三要', date: '择日', knowledge: '专题', yijing: '易学', daily: '日课', sanqing: '三清',
  bazi_audit: '八字复核', ziwei_audit: '紫微复核', liuyao_audit: '六爻复核', qimen_audit: '奇门复核',
  xuankong_audit: '玄空复核', yangzhai_audit: '阳宅复核', zeri_audit: '择日复核' }
const DEFAULTS = { server: '服务端配置', anthropic: 'claude-sonnet-4-6', deepseek: 'deepseek-flash', openai: 'gpt-4o', moonshot: 'moonshot-v1-8k' }

export default function AiInterpretPanel({ module, data, extraContext = '', disabled = false, sectionTitle = '', dataKey, selectedDate }) {
  const ui=useUiCopy()

  const { llmProvider, llmKey, llmBaseUrl, llmModel, llmStyle, locale, translationEnabled, showOriginalClassics } = useSettingsStore()
  const model = llmModel || DEFAULTS[llmProvider] || DEFAULTS.anthropic
  const label = LABELS[module] || '典籍'
  const isSection = !!sectionTitle
  const displaySection = selectedDate && sectionTitle === selectedDate+' · 当日用事条件' ? selectedDate+' · '+ui('当日用事条件') : ui(sectionTitle)
  const title = `${isSection ? displaySection : ui(label)} · ${ui(isSection ? 'AI 解读' : 'AI 综合解读')}`
  // Inline object props may be recreated by a parent; identical results must not erase an answer.
  const resultIdentity = useMemo(() => dataKey ?? JSON.stringify(data), [dataKey, data])
  const [open, setOpen] = useState(false)
  const [streaming, setStreaming] = useState(false)
  const [text, setText] = useState('')
  const [question, setQuestion] = useState('')
  const [submittedQuestion, setSubmittedQuestion] = useState('')
  const [questionOpen, setQuestionOpen] = useState(true)
  const [error, setError] = useState(null)
  const [evidence, setEvidence] = useState(null)
  const [localization, setLocalization] = useState(null)
  const abortRef = useRef(null)
  const answerRef = useRef(null)
  const panelId = useId()
  const hasKey = llmProvider === 'server' || llmProvider === 'ollama' || !!llmKey?.trim()
  const focusLabel = submittedQuestion || ui(isSection ? sectionTitle : '本次全部结果')

  useEffect(() => {
    abortRef.current?.abort(); abortRef.current = null
    setStreaming(false); setText(''); setQuestion(''); setSubmittedQuestion(''); setQuestionOpen(true); setError(null); setEvidence(null); setLocalization(null); setOpen(false)
  }, [resultIdentity, module, extraContext, sectionTitle, selectedDate])
  useEffect(() => () => abortRef.current?.abort(), [])

  async function start(customQuestion = question) {
    if (abortRef.current || disabled || !data) return
    setSubmittedQuestion(customQuestion?.trim() || '')
    setOpen(true); setQuestionOpen(true); setStreaming(true); setText(''); setError(null); setEvidence(null); setLocalization(null)
    const controller = new AbortController(); abortRef.current = controller
    try {
      const response = await apiFetch('/api/v1/agent/interpret', {
        method: 'POST', signal: controller.signal,
        headers: { 'Content-Type': 'application/json', ...llmHeaders({ llmProvider, llmKey, llmBaseUrl, llmModel, llmStyle }),
          'X-Locale': locale || 'zh-CN',
          'X-Translation-Enabled': translationEnabled === false ? '0' : '1', 'X-Show-Original-Classics': showOriginalClassics === false ? '0' : '1' },
        body: JSON.stringify({ module, data, question: customQuestion?.trim() || null, extra_context: extraContext, evidence_mode: true,
          reading_scope: isSection ? 'section' : 'overall', section_title: sectionTitle || null,
          ...(module === 'date' && selectedDate ? {selected_date:selectedDate} : {}) }),
      })
      if (!response.ok) throw new Error(questionInputError(apiErrorMessage(await readJsonResponse(response).catch(() => ({})), response.status),ui))
      await readAgentStream(response, chunk => {
        if (abortRef.current !== controller || controller.signal.aborted) return
        if (chunk.meta?.evidence) setEvidence(chunk.meta.evidence)
        const local=answerTranslation(chunk.meta)
        if (local) setLocalization(local)
        if (chunk.text) setText(previous => previous + chunk.text)
      })
      if (abortRef.current === controller && !controller.signal.aborted) {
        setQuestionOpen(false)
        // Keep keyboard focus out of the composer that is about to collapse.
        answerRef.current?.focus({ preventScroll: true })
      }
    } catch (failure) {
      if (abortRef.current === controller && failure.name !== 'AbortError') {
        setError(failure.message); setEvidence(value => value ? { ...value, status: 'interrupted' } : null)
      }
    } finally {
      if (abortRef.current === controller) { setStreaming(false); abortRef.current = null }
    }
  }
  function stop() {
    abortRef.current?.abort(); abortRef.current = null; setStreaming(false)
    setEvidence(value => value ? { ...value, status: 'stopped' } : null)
  }
  const stateLabel = streaming ? '正在解答与复核' : error ? '暂未完成' : evidence?.status === 'fallback' ? '已有阅读线索'
    : evidence?.status === 'stopped' ? '已停止' : text ? '查看解答' : '展开阅读'

  return <section className={`interpret-panel${isSection ? ' interpret-panel-section' : ' interpret-panel-overall'}`} aria-label={title} data-reading-scope={isSection ? 'section' : 'overall'}>
    <div className="interpret-entry">
    <button type="button" className="interpret-heading" aria-expanded={open} aria-controls={panelId}
      disabled={disabled} onClick={() => setOpen(value => !value)}>
      <span className="interpret-mark" aria-hidden="true">释</span>
      <span className="interpret-title"><strong>{title}</strong><small>{isSection ? ui('解释这一部分的术语、结果和前提') : ui('统看本次全部结果，说明关联、分歧与需要注意的地方')}</small></span>
      <span className="interpret-heading-state">{ui(stateLabel)}<span aria-hidden="true">{open ? ' −' : ' ＋'}</span></span>
    </button>
    <button type="button" className="btn btn-primary btn-sm interpret-quick-start" disabled={disabled || streaming || !data}
      onClick={() => start()}>{streaming ? ui('解读中…') : text ? ui('重新解读') : isSection ? ui('解读这一项') : ui('解读全部结果')}</button>
    </div>
    {open && <div id={panelId} className="interpret-content">
      {text && !streaming && <div className="interpret-question-summary">
        <p title={focusLabel}><span>{ui("本次关注")}</span>{focusLabel}</p>
        <button type="button" aria-expanded={questionOpen} onClick={() => setQuestionOpen(value => !value)}>{questionOpen ? ui('收起问题') : ui('修改问题')}</button>
      </div>}
      <form className="interpret-composer" hidden={!!text && !streaming && !questionOpen} onSubmit={event => { event.preventDefault(); start() }}>
        <label htmlFor={panelId + '-question'}>{ui("你想进一步了解什么？")}</label>
        <div className="interpret-suggestions" aria-label="解读关注点">
          {['用白话说明结果', '解释主要依据', '有哪些例外'].map(focus => <button type="button" key={focus} disabled={streaming}
            onClick={() => setQuestion(ui(focus))}>{ui(focus)}</button>)}
        </div>
        <textarea id={panelId + '-question'} value={question} rows={2} maxLength={6000} disabled={streaming} onChange={event => setQuestion(event.target.value)}
          placeholder={ui(isSection ? '可写下具体问题，也可留空解读这一项。' : '可写下具体问题，也可留空阅读整体解说。')}
          onKeyDown={event => { if (event.key === 'Enter' && (event.ctrlKey || event.metaKey) && !event.nativeEvent.isComposing) { event.preventDefault(); start() } }} />
        <div className="interpret-actions">
          <span>{ui(hasKey ? '文言撮要 → 白话解释 → 依据与限制' : '未连接 AI，可先查阅本地依据')}</span>
          {streaming ? <button type="button" className="btn btn-sm" onClick={stop}>{ui("停止生成")}</button>
            : <button className="btn btn-primary btn-sm">{hasKey ? (text ? ui('继续解读') : ui('开始解读')) : ui('查阅依据')}</button>}
        </div>
      </form>
      {error && <div className="interpret-error" role="alert">{error}{!hasKey && <a href="/settings">{ui("设置 AI 服务 →")}</a>}</div>}
      {(text || streaming) && <div className="interpret-answer" ref={answerRef} tabIndex={-1} aria-label="本次解读" aria-busy={streaming}>
        <EvidenceAnswer evidence={evidence} text={text} streaming={streaming} translated={localization?.translated} localization={localization} />
      </div>}
      <EvidenceTracePanel evidence={evidence} />
      <details className="interpret-settings"><summary>{ui("阅读设置")}</summary>
        <p>本模块的计算核对、原文定位与答文复核始终开启。{isSection ? '本次重点解释这一项，同时保留完整结果供核对，不把单项当成全局结论。' : '综合解读针对本次已经计算的结果；未计算的项目与未传入的内容不会被冒称已读。'}未通过复核的生成内容不会作为正式解答发布。</p>
        <p>{hasKey ? llmProvider + ' · ' + model : '本地阅读无需 AI 服务密钥。'}{llmBaseUrl ? ' · 使用自定义服务' : ''}</p>
      </details>
    </div>}
  </section>
}

import { useUiCopy } from '../../i18n/useUiCopy'
import React, { useState, useRef, useEffect } from 'react'
import BirthFillBar from '../../components/UI/BirthFillBar'
import BirthForm from '../../components/UI/BirthForm'
import { validBirthDate } from '../../utils/birthCalendar'
import { useSettingsStore } from '../../store/settingsStore'
import { apiErrorMessage, apiFetch, readJsonResponse, llmHeaders } from '../../api/client'
import { buildConsultRequest } from './consultContext'
import { readAgentStream } from '../../api/agentStream'
import EvidenceTracePanel from '../../components/UI/EvidenceTracePanel'
import EvidenceAnswer from '../../components/UI/EvidenceAnswer'
import { answerTranslation,questionInputError } from '../../i18n/answerTranslation'
import AnswerSources from './AnswerSources'
import './AgentPage.css'
import './AnswerFolio.css'

const PROMPTS = [
  { glyph: '经', title: '读懂古籍', question: '《周易》中的卦辞与爻辞有什么区别？' },
  { glyph: '理', title: '理解规则', question: '五行的相生、相克与制化，应怎样区分？' },
  { glyph: '辨', title: '比较方法', question: '八字、紫微与六爻分别适合讨论哪些问题？' },
  { glyph: '用', title: '结合命盘', question: '请结合我的生辰，解释命盘中的日主与十神。', personal: true },
]
const DEFAULT_BIRTH = { year: '', month: 1, day: '', hour: 12, minute: 0,
  gender: 'male', is_lunar: true, is_leap_month: false }

function birthSummary(birth) {
  return (birth.is_lunar !== false ? '农历 ' : '公历 ') + birth.year + '年' +
    (birth.is_leap_month && birth.is_lunar !== false ? '闰' : '') + birth.month + '月' + birth.day + '日 ' +
    String(birth.hour).padStart(2, '0') + ':' + String(birth.minute ?? 0).padStart(2, '0')
}

export default function AgentPage() {
  const ui=useUiCopy()

  const { llmProvider, llmKey, llmBaseUrl, llmModel, llmStyle, locale, translationEnabled, showOriginalClassics } = useSettingsStore()
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [streaming, setStreaming] = useState(false)
  const [contextOpen, setContextOpen] = useState(false)
  const [birth, setBirth] = useState(DEFAULT_BIRTH)
  const [confirmedBirth, setConfirmedBirth] = useState(null)
  const [evidenceModule, setEvidenceModule] = useState('auto')
  const listRef = useRef(null)
  const inputRef = useRef(null)
  const formRef = useRef(null)
  const abortRef = useRef(null)
  const readingPending = useRef(false)

  useEffect(() => {
    if (streaming) { readingPending.current = true; return }
    if (!readingPending.current) return
    readingPending.current = false
    // A finished answer is a document, not a small scroll box behind the composer.
    // Do not steal focus if the reader is already reading or drafting the next question.
    if (inputRef.current?.value || !document.activeElement?.closest('.agent-composer')) return
    const answer = [...(listRef.current?.querySelectorAll('.agent-msg.ai') || [])].at(-1)
    answer?.closest('.qa-turn')?.scrollIntoView({ block: 'start', behavior: 'instant' })
    answer?.focus({ preventScroll: true })
  }, [streaming])
  useEffect(() => () => abortRef.current?.abort(), [])

  const updateAnswer = (update) => setMessages(items => items.map((item, index) =>
    index === items.length - 1 && item.role === 'assistant' ? update(item) : item))

  const sendMessage = async () => {
    const q = question.trim()
    if (streaming || abortRef.current || !q) return
    const body = buildConsultRequest(q, messages, confirmedBirth)
    body.evidence_mode = true
    body.evidence_module = evidenceModule
    setMessages(items => [...items, { role: 'user', content: q,
      contextLabel: confirmedBirth ? birthSummary(confirmedBirth) : null }])
    setQuestion('')
    setStreaming(true)
    setMessages(items => [...items, { role: 'assistant', content: '' }])
    const controller = new AbortController()
    abortRef.current = controller
    try {
      const resp = await apiFetch('/api/v1/agent/consult', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json', ...llmHeaders({ llmProvider, llmKey, llmBaseUrl, llmModel, llmStyle }),
          'X-Locale': locale || 'zh-CN',
          'X-Translation-Enabled': translationEnabled === false ? '0' : '1',
          'X-Show-Original-Classics': showOriginalClassics === false ? '0' : '1',
        },
        body: JSON.stringify(body), signal: controller.signal,
      })
      if (!resp.ok) {
        const error = await readJsonResponse(resp).catch(() => ({}))
        throw new Error(questionInputError(apiErrorMessage(error, resp.status),ui))
      }
      await readAgentStream(resp, chunk => {
        if (abortRef.current !== controller || controller.signal.aborted) return
        if (chunk.meta?.evidence) updateAnswer(item => ({ ...item, evidence: chunk.meta.evidence }))
        const localization=answerTranslation(chunk.meta)
        if (localization) updateAnswer(item => ({ ...item, translated:localization.translated, localization }))
        if (chunk.text) updateAnswer(item => ({ ...item, content: item.content + chunk.text }))
      })
    } catch (error) {
      if (abortRef.current !== controller) return
      if (error.name === 'AbortError') {
        updateAnswer(item => ({ ...item, stopped: true, content: item.content || '已停止生成。',
          evidence: item.evidence ? { ...item.evidence, status: 'stopped' } : null }))
      } else {
        updateAnswer(item => ({ ...item, error: true,
          evidence: item.evidence ? { ...item.evidence, status: 'interrupted' } : null,
          content: item.content ? item.content + '\n\n生成中断：' + error.message : error.message }))
      }
    } finally { if (abortRef.current === controller) { setStreaming(false); abortRef.current = null } }
  }

  const applyBirth = event => {
    event.preventDefault()
    if (!formRef.current?.reportValidity() || !validBirthDate(birth)) return
    // Later edits do not silently change the confirmed snapshot.
    setConfirmedBirth({ ...birth })
    setContextOpen(false)
    inputRef.current?.focus()
  }

  const newConversation = () => {
    readingPending.current = false
    setMessages([]); setQuestion(''); setConfirmedBirth(null)
    setBirth({ ...DEFAULT_BIRTH }); setContextOpen(false); setEvidenceModule('auto')
    inputRef.current?.focus()
  }

  const turns=[]
  for(let i=0;i<messages.length;i++){const item=messages[i];if(item.role==='user')turns.push({question:item,index:i});else if(turns.length)turns[turns.length-1].answer=item}
  return <div className={'page agent-page'+(turns.length?' qa-folio':'')}>
    <header className="agent-page-heading">
      <div><h1>{ui("问答")}</h1>{!turns.length&&<p>{ui("问清缘由，读懂出处。")}</p>}</div>
      <div className="qa-heading-actions">
        {messages.length>0&&<nav className="agent-conversation-nav" aria-label="对话阅读导航">
          {turns.length>1&&<button type="button" onClick={()=>{const a=[...(listRef.current?.querySelectorAll('.agent-msg.ai')||[])].at(-1);a?.scrollIntoView({block:'start',behavior:'instant'});a?.focus({preventScroll:true})}}>{ui("阅读最新解答")}</button>}
          <button type="button" onClick={()=>{inputRef.current?.scrollIntoView({block:'center',behavior:'instant'});inputRef.current?.focus({preventScroll:true})}}>{ui("继续提问")}</button>
        </nav>}
      <button className="agent-text-button" disabled={streaming || (!messages.length && !question && !confirmedBirth && !contextOpen && evidenceModule==='auto')}
        onClick={newConversation}>{ui("新对话")}</button>
      </div>
    </header>
    <div className={'agent-layout' + (contextOpen ? ' with-context' : '')}>
      <section className={'agent-main' + (messages.length ? ' has-conversation' : '')} aria-label="问答对话">
        <div className="agent-messages" ref={listRef} role="log" aria-label="对话记录" aria-live="polite" aria-busy={streaming}>
          {!messages.length && <div className="agent-empty">
            <h2>{ui("今天想了解什么？")}</h2>
            <p>{ui("读章、辨义、讨论方法，都可以直接提问。只有需要结合命盘时，才补充生辰。")}</p>
            <div className="agent-prompt-grid">{PROMPTS.map(prompt =>
              <button key={prompt.title} className="agent-prompt" onClick={() => {
                setQuestion(ui(prompt.question))
                if (prompt.personal && !confirmedBirth) setContextOpen(true)
                else inputRef.current?.focus()
              }}>
                <span className="agent-prompt-glyph" aria-hidden="true">{prompt.glyph}</span>
                <span><strong>{ui(prompt.title)}</strong><small>{ui(prompt.question)}</small></span>
                <span className="agent-prompt-arrow" aria-hidden="true">↗</span>
              </button>
            )}</div>
          </div>}
          {turns.map(({question:asked,answer:msg,index},turnIndex)=><article key={index} className="qa-turn" aria-labelledby={'qa-prompt-'+index}>
            <header className="qa-question agent-msg user"><small>{ui("本次提问")}</small><h2 id={'qa-prompt-'+index}>{asked.content}</h2>
              {asked.contextLabel&&<span className="agent-message-context">本次附有生辰 · {asked.contextLabel}</span>}
              {msg?.evidence&&!(streaming&&turnIndex===turns.length-1)&&<a className="qa-mobile-source-jump" href={'#qa-sources-'+index}>{ui("核对本题出处 ↓")}</a>}</header>
            {msg&&<section aria-label={ui("本次解答")} className={'agent-msg ai qa-answer'+(msg.error?' error':'')} tabIndex={-1}><div className="agent-bubble">
              <EvidenceAnswer folio evidence={msg.evidence} text={msg.content} translated={msg.translated} localization={msg.localization}
                streaming={streaming && turnIndex===turns.length-1} />
              <EvidenceTracePanel evidence={msg.evidence}/>
              {msg.error && !llmKey?.trim() && <a href="/settings">{ui("前往设置")}</a>}
              {(msg.error || msg.stopped) && !streaming && <button className="agent-text-button agent-reedit" onClick={() => {
                setQuestion(asked.content)
                inputRef.current?.focus()
              }}>{ui("重新编辑这个问题")}</button>}
            </div></section>}
            <AnswerSources id={'qa-sources-'+index} evidence={msg?.evidence} pending={streaming&&turnIndex===turns.length-1}/>
          </article>)}
        </div>
        <div className="agent-composer">
          {confirmedBirth && <div className="agent-context-chip">
            <button onClick={() => setContextOpen(true)}>生辰 · {birthSummary(confirmedBirth)}</button>
            <button aria-label={ui("移除生辰资料")} title="后续问题不再附带此资料" onClick={() => setConfirmedBirth(null)}>×</button>
          </div>}
          <textarea ref={inputRef} className="agent-input" aria-label={ui("输入问题")} value={question}
            onChange={e => setQuestion(e.target.value)} rows={2}
            onKeyDown={e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && !e.nativeEvent.isComposing) { e.preventDefault(); sendMessage() } }}
            placeholder={turns.length?ui('继续提问…'):ui('写下你的问题…')} />
          <div className="agent-composer-footer">
            <button className={'agent-context-toggle' + (contextOpen ? ' active' : '')}
              aria-expanded={contextOpen} aria-controls="agent-birth-panel" onClick={() => setContextOpen(open => !open)}>
              <span aria-hidden="true">＋</span>{confirmedBirth ? ui('编辑生辰') : ui('生辰资料')}<small>{ui("选填")}</small>
            </button>
            <span className="agent-key-hint">Ctrl / ⌘ + Enter</span>
            {streaming ? <button className="agent-send-btn stop" onClick={() => abortRef.current?.abort()}>{ui("停止生成")}</button>
              : <button className="agent-send-btn" disabled={!question.trim()} onClick={sendMessage}>{ui("发送")} <span aria-hidden="true">↑</span></button>}
          </div>
        </div>
        <div className="agent-reading-controls">
          <label>{ui("讨论范围")}<select aria-label={ui("讨论范围")} value={evidenceModule} disabled={streaming} onChange={event => setEvidenceModule(event.target.value)}>
            {[['auto', '按问题识别'], ['yijing', '易经与易学'], ['bazi', '八字'], ['ziwei', '紫微'], ['liuyao', '六爻'], ['qimen', '奇门'],
              ['date', '择日'], ['fengshui', '八宅'], ['xuankong', '玄空'], ['yangzhai', '阳宅三要'], ['sanqing', '道经与静修'], ['daily', '日课'], ['knowledge', '基础知识']]
              .map(([value, name]) => <option key={value} value={value}>{ui(name)}</option>)}
          </select></label>
          <span className="evidence-mode-toggle">{ui("各模块独立解答 · 依据复核始终开启")}</span>
        </div>
        <p className="agent-composer-note">{ui("结合问题与已有结果，先作简短文言说明，再给现代白话解答；完成复核后呈现。")}</p>
      </section>
      {contextOpen && <aside className="agent-context-panel" id="agent-birth-panel" aria-label={ui("生辰资料")}>
        <div className="agent-context-heading"><h2>{ui("生辰资料")} <span>{ui("选填")}</span></h2>
          <button className="agent-close" aria-label={ui("收起生辰资料")} onClick={() => setContextOpen(false)}>×</button></div>
        <p>{ui("仅在需要个人排盘时使用。填写并核对历法与日期，确认后才会附入问题。")}</p>
        <BirthFillBar currentValues={birth} onFill={setBirth} />
        <form ref={formRef} onSubmit={applyBirth}>
          <BirthForm values={birth} onChange={setBirth} compact showLocation={false} title="" />
          <button className="agent-apply-birth" type="submit">{ui("确认并使用生辰")}</button>
        </form>
        <p className="agent-context-note">{ui("按所选历法换算，保留时、分。暂按当地钟表时间排盘，不作真太阳时校正。")}</p>
      </aside>}
    </div>
  </div>
}

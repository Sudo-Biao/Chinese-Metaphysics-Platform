import React, { useId } from 'react'
import PairedText from './PairedText'
import ReadableText from './ReadableText'
import AgentProgress from './AgentProgress'
import EvidenceFactRecord from './EvidenceFactRecord'
import { resultRecordLabel } from '../../utils/resultLabels'
import { useUiCopy } from '../../i18n/useUiCopy'
import { useSettingsStore } from '../../store/settingsStore'

const TITLES = { answer: '直接回答', reasoning: '关键依据', conditions: '适用前提', exceptions: '例外与制约', limits: '证据边界', next_steps: '补证与行动' }
const READING_ORDER = ['answer', 'reasoning', 'conditions', 'exceptions', 'next_steps', 'limits']
const SECTION_REASON = new RegExp(`^(\\s*)(${Object.keys(TITLES).join('|')})\\s*节(?=\\s*[：:])`, 'gm')
const readingStatusMessage = reason => typeof reason === 'string'
  ? reason.replace(SECTION_REASON, (_, space, section) => `${space}${TITLES[section]}部分`) : ''

function FactRecord({ claim, facts }) {
  const ui=useUiCopy()
  const record = facts?.find(item => item.id === claim.fact_id)
  // Preserve exact diagnostic values, but don't print JSON / machine identifiers
  // as the user's natural-language answer. They remain inspectable and linked.
  const label = resultRecordLabel(record?.label)
  return <div><strong>{localizedRecordLabel(label,ui)}</strong><EvidenceFactRecord fact={record} text={claim.text} id={claim.fact_id} /></div>
}
const localizedRecordLabel=(label,ui)=>typeof label==='string'?label.split(' · ').map(ui).join(' · '):label

function EditionTable({table}) {
  const ui = useUiCopy()
  const locale = useSettingsStore(s=>s.locale)
  if (!table?.rows?.length) return null
  const duration = new Intl.NumberFormat(locale || 'zh-CN', {style:'unit', unit:'day', unitDisplay:'long'})
  return <details open className="edition-reading-table"><summary>{ui(table.title)}</summary>
    <table><caption>{ui(table.note)}</caption><thead><tr><th scope="col">{ui('月份')}</th><th scope="col">{ui('用事次序与日数')}</th></tr></thead>
      <tbody>{table.rows.map(r=><tr key={r.month}><th scope="row">{r.month}</th>
        <td>{r.items.map(p=><span key={p.name}><bdi lang="zh" translate="no">{p.name}</bdi> {duration.format(p.days)}</span>)}</td></tr>)}</tbody>
    </table>{table.reader_href?.startsWith('/knowledge?') && <a href={table.reader_href}>{ui('核对原文')} ↗</a>}
  </details>
}

function ScopeNotice({ evidence }) {
  const missing = (evidence?.scope_coverage || []).filter(item => ['no_context', 'foundation_only', 'method_source_missing'].includes(item.status))
  return missing.length ? <div className="evidence-answer-note evidence-scope-notice" role="status">
    <p>本次未取得{missing.map(item => item.name).join('、')}的专书正文或本题所需的方法篇章，不能用其他模块的资料代答。</p>
    {missing.some(item => item.missing_requirements?.length) && <ul>{missing.flatMap(item =>
      (item.missing_requirements || []).map(requirement => <li key={`${item.module}-${requirement}`}>待补核：{requirement}</li>))}</ul>}
    <p>已列篇章仍可阅读，但不能据此发布完整的方法结论。</p>
  </div> : null
}

export default function EvidenceAnswer(props) {
  const ui=useUiCopy(), local=props.localization
  const legacy=props.evidence && props.translated && !local?.items?.length
  return <>
    {local?.notice && <p className="locale-feedback" role="status">{ui(local.notice)}</p>}
    {props.translated && <small className="locale-feedback">{ui('译文只解释原结果，未经独立专业审核。')}</small>}
    {legacy && <div lang={local?.locale} dir="auto"><ReadableText text={(props.text||'').split('【中文回答及原典引文】')[0]} /></div>}
    <CanonicalAnswer {...props} text={legacy ? props.evidence.display_text||'' : props.text} />
  </>
}

function CanonicalAnswer({ evidence, text, streaming = false, localization, folio = false }) {
  const answerId = useId()
  const ui=useUiCopy()
  const claims = evidence?.claims || []
  if (Array.isArray(evidence?.module_runs)) return <div className="evidence-module-answers" aria-label="各模块独立解答">
    <p className="evidence-answer-note">各模块分别使用自己的排盘结果、原典和复核机制，以下结论不混合为统一断语。</p>
    {evidence.module_runs.map(run => <section key={run.module} data-evidence-module={run.module}>
      <h2>{ui(run.workflow?.module_name || run.scope || run.module)}</h2>
      <CanonicalAnswer folio={folio} localization={localization} evidence={['stopped', 'interrupted'].includes(evidence.status) && !['completed', 'fallback'].includes(run.status)
        ? { ...run, status: evidence.status } : run} text={run.display_text || ''}
        streaming={streaming && !['completed', 'fallback'].includes(run.status)} />
    </section>)}
  </div>
  if (evidence?.status === 'fallback' && !streaming) {
    const sources = evidence.sources || []
    const guide = evidence.reading_guide
    return <div className="evidence-reading-state" aria-label="本次阅读线索">
      <AgentProgress workflow={evidence.workflow} status={evidence.status} />
      {evidence.verified_digest?.text && <section className="evidence-verified-digest"><h3>本次已核对的结果</h3>
        {evidence.verified_digest.text.split(/\n\s*\n/).map((p,i)=><p key={i}>{p}</p>)}
        <small>来自本次排盘；其中的规则归类与实际经历分开阅读。</small>
        {!!evidence.verified_digest.fact_ids?.length && <details className="digest-records">
          <summary>核对用到的 {evidence.verified_digest.fact_ids.length} 项记录</summary>
          <ul>{evidence.verified_digest.fact_ids.map(id=>{
            const row=evidence.facts?.find(f=>f.id===id)
            return row && <li key={id}><strong>{resultRecordLabel(row.label)}</strong>
              <EvidenceFactRecord fact={row} id={id} /></li>
          })}</ul></details>}</section>}
      {guide && <section className="edition-reading-guide" aria-label="编辑导读">
        <small>编辑导读 · 非 AI 答文</small><h3>{guide.title}</h3><p>{guide.text}</p>
        {guide.quotes?.map(q=><div key={q.meaning_key || q.edition_id+q.unit_key+q.start}>
          <a href={q.reader_href}>《{q.title}》 · {q.label} ↗</a>
          <blockquote lang="zh" dir="ltr" translate="no">{q.quote}</blockquote><p>{q.text}</p>
        </div>)}
        {!!guide.links?.length && <p>{guide.links.map(k=><a key={k.href} href={k.href}>{k.title} ↗　</a>)}</p>}
      </section>}
      {guide && evidence.edition_table && <EditionTable table={evidence.edition_table}/>}
      <h3>暂未生成完整解答</h3>
      <p>{evidence.verification?.display_reason || readingStatusMessage(evidence.verification?.reason) || '本次未发布未经检查的模型解答。'}</p>
      <ScopeNotice evidence={evidence} />
      <p className="evidence-answer-note">{sources.length ? '可以先阅读以下篇章。它们是检索线索，不代表已支持某个结论。' : '尚未找到可核对的篇章，请缩小问题范围，或在书库中继续查找。'}</p>
      {!!sources.length && <ul>{sources.map(source => <li key={source.id}>
        {source.reader_href?.startsWith('/knowledge?')
          ? <a href={source.reader_href}>《{source.title}》<span>{source.chapter} ↗</span></a>
          : <span>《{source.title}》{source.chapter}</span>}
      </li>)}</ul>}
      {!!evidence.facts?.filter(f => f.kind !== 'system_boundary').length && <p className="evidence-answer-note">另有 {evidence.facts.filter(f => f.kind !== 'system_boundary').length} 项结果记录，可在下方“出处与阅读记录”中核对。</p>}
      <details><summary>查看本次完整记录文本</summary><ReadableText className="evidence-answer-fallback" text={text} reflow={false} /></details>
    </div>
  }
  const canRenderPairs = evidence?.schema_version >= 2 && evidence.status === 'completed' &&
    evidence.verification?.status === 'mechanical_checks_passed' && !streaming && claims.length &&
    claims.every(c => c.kind === 'fact' || (c.kind === 'quote' ? c.quote && c.text : c.kind === 'explanation' && c.wenyan && c.text))
  if (!canRenderPairs) return <div className="evidence-answer-fallback" translate={evidence ? 'no' : undefined}>
    <AgentProgress workflow={evidence?.workflow} status={evidence?.status} />
    <ReadableText text={text || (streaming && !evidence?.workflow ? '正在核对资料与整理回答…' : '')} />
  </div>
  const sources = Object.fromEntries((evidence.sources || []).map(s => [s.id, s]))
  const audit = evidence.verification?.question_audit
  const jumpToClaim = (event, id) => {
    const target = document.getElementById(`${answerId}-${id}`)
    if (!target) return
    event.preventDefault()
    for (let detail = target.closest('details'); detail; detail = detail.parentElement?.closest('details')) detail.open = true
    target.scrollIntoView({ block: 'start', behavior: 'instant' })
    target.focus({ preventScroll: true })
  }
  const audited = audit?.protocol === 'question-witness-v1' && audit.run_id === evidence.run_id &&
    audit.module === evidence.module && /^qa-[a-f0-9]{20}$/.test(audit.receipt || '') &&
    audit.receipt === evidence.workflow?.review?.receipt && Array.isArray(audit.links) && audit.links.length > 0
  const titleFor = claim => ui(claim.kind === 'quote' ? '原典依据' : claim.kind === 'fact'
    ? claim.fact_kind === 'model_assessment' ? '引擎评估记录' : claim.fact_kind === 'project_selection' ? '项目读章安排' : claim.fact_kind === 'engine_method' ? '本次采用的方法与限制' : '计算记录' : TITLES[claim.section] || '依据解说')
  // Presentation order only. IDs, bindings, original claims and engine order stay intact.
  const explanations = claims.filter(c => c.kind === 'explanation').sort((a, b) =>
    (READING_ORDER.indexOf(a.section) < 0 ? 99 : READING_ORDER.indexOf(a.section)) -
    (READING_ORDER.indexOf(b.section) < 0 ? 99 : READING_ORDER.indexOf(b.section)))
  const quotations = claims.filter(c => c.kind === 'quote')
  const records = claims.filter(c => c.kind === 'fact')
  const outline = explanations.filter((claim, index) => explanations.findIndex(item => item.section === claim.section) === index)
  const renderClaim = claim => <section key={`${evidence.run_id || evidence.module || ''}:${claim.id}`} id={`${answerId}-${claim.id}`} tabIndex={-1} data-answer-kind={claim.kind} data-answer-section={claim.section}>
      <h3>{claim.kind === 'quote' ? `${titleFor(claim)} · ${sources[claim.source_id]?.title || claim.source_id}`
        : titleFor(claim)}</h3>
      {claim.kind === 'fact' ? <FactRecord claim={claim} facts={evidence.facts} />
        : <PairedText wenyan={claim.wenyan} plain={claim.text} quote={claim.quote} concise={folio || !!evidence.workflow}
            translation={localization?.items?.find(a=>a.run_id===evidence.run_id && a.module===evidence.module && a.claim_id===claim.id)?.text} locale={localization?.locale} />}
      {claim.section==='answer' && evidence.edition_table && <EditionTable table={evidence.edition_table}/>}
      <nav className="answer-citations" aria-label={ui('依据入口')+' · '+titleFor(claim)}>
        {claim.citations?.length ? claim.citations.map((citation,index) =>
          citation.reader_href?.startsWith('/knowledge?')
            ? <a key={citation.id} href={citation.reader_href}
                title={`卷内字符 ${citation.start_offset}–${citation.end_offset}，不是影印页码`}>
                {folio?'原文 '+(index+1):citation.id} · {citation.title} · {citation.chapter} ↗
              </a>
            : <span key={citation.id}>{citation.id}</span>
        ) : [...new Set([...(claim.source_ids || []), claim.source_id].filter(Boolean))].map(id => {
          const source = sources[id]
          return source?.reader_href?.startsWith('/knowledge?')
            ? <a key={id} href={source.reader_href}>{id} · {source.title} · {source.chapter} ↗</a>
            : <span key={id}>{id}</span>
        })}
      </nav>
      {!!claim.fact_ids?.length && <details className="answer-bound-records">
        <summary>核对本节的 {claim.fact_ids.length} 项结果与边界</summary>
        <ul>{claim.fact_ids.map(id => {
          const record = evidence.facts?.find(item => item.id === id)
          return <li key={id}><span>{id.startsWith('B') ? '资料边界' : '结果记录'} {id}</span>
            {record?.label && <span>{localizedRecordLabel(resultRecordLabel(record.label),ui)}</span>}</li>
        })}</ul>
      </details>}
      {!!claim.rule_ids?.length && <p className="evidence-answer-note">规则仅供参考，尚未核定本次适用性。</p>}
    </section>
  return <div className="evidence-answer" aria-label="文言与白话解答">
    {!folio && <AgentProgress workflow={evidence.workflow} status={evidence.status} />}
    {evidence.answer_mode && evidence.answer_mode !== 'full_reading' && <p className="evidence-answer-note evidence-scope-notice" role="status">
      {evidence.answer_mode === 'results_only' ? '本次仅解释已复算的结果与具体缺项，未形成完整的传统方法判断。'
        : '本次说明可回答的范围与补充条件，不提供缺乏依据的推断。'}
    </p>}
    {folio && explanations.filter(c=>c.section==='answer').map(renderClaim)}
    {audited && <details className="answer-question-audit"><summary>{ui(audit.status === 'partial' ? '本题有未决部分 · 查看具体缺项与下一步' : '逐题核对 · 查看问题、答句与依据')}</summary>
      {localization?.items?.length>0&&<small>{ui('以下保留复核时的中文问句和原答句，便于逐字对照。')}</small>}
      {audit.links.map(link => <div key={link.question_id}>
        <strong lang="zh" dir="ltr" translate="no">{link.question}</strong>
        {[link, ...(link.additional || [])].map((span,i) => <div key={i}><p lang="zh" dir="ltr" translate="no">{span.excerpt}</p>
        <a href={`#${answerId}-${span.claim_id}`} onClick={event => jumpToClaim(event,span.claim_id)}>{ui('回到直接回答')}</a>
        {span.evidence_ids.map(id => {
          const citation = claims.find(c => c.id === span.claim_id)?.citations?.find(p => p.id === id)
          if (citation?.reader_href?.startsWith('/knowledge?')) return <p key={id}><a href={citation.reader_href}>读原文 · {citation.title} · {citation.chapter} ↗</a></p>
          const fact = evidence.facts?.find(f=>f.id===id)
          return fact ? <details key={id}><summary>{localizedRecordLabel(resultRecordLabel(fact.label),ui)}</summary><EvidenceFactRecord fact={fact} id={id}/></details> : null
        })}</div>)}
        {link.status === 'limited_with_reason' && <p>尚缺：{link.missing}　下一步：{link.next_step}</p>}
      </div>)}</details>}
    <p className="evidence-answer-note">下列文言为现代解说，原典引文另列。{!quotations.length
      ? '本次未使用原典引文，不把资料缺项说明当作古籍结论。' : evidence.verification?.quote_origin === 'server_bound_spans'
      ? '引文由程序按底本位置直接取出，未让模型重抄；解释仍需结合完整篇章判断。'
      : '引文已逐字核对，解释仍需结合完整篇章判断。'}</p>
    <ScopeNotice evidence={evidence} />
    {outline.length > 1 && <nav className="answer-outline" aria-label="解答目录">{outline.map(claim => <a key={claim.id}
      href={`#${answerId}-${claim.id}`} onClick={event => jumpToClaim(event,claim.id)}>{titleFor(claim)}</a>)}</nav>}
    {folio && explanations.some(c=>c.section==='answer') ? explanations.some(c=>c.section!=='answer')&&
      <details className="qa-additional-claims"><summary>展开推理、条件与局限</summary>{explanations.filter(c=>c.section!=='answer').map(renderClaim)}</details>
      : explanations.map(renderClaim)}
    {folio&&evidence.workflow&&<details className="qa-review-flow"><summary>查看复核过程</summary><AgentProgress workflow={evidence.workflow} status={evidence.status}/></details>}
    {!!quotations.length && <details className="answer-reference-group" open={!explanations.length}>
      <summary>核对原典与白话释义 <span>{quotations.length} 处原文 · 保留全部内容</span></summary>
      {quotations.map(renderClaim)}
    </details>}
    {!!records.length && <details className="answer-reference-group">
      <summary>核对计算与引擎记录 <span>{records.length} 项记录 · 非古籍定论</span></summary>
      {records.map(renderClaim)}
    </details>}
    {!!evidence.limitations?.length && <details><summary>阅读范围与尚未完成的核验</summary><ul>
      {evidence.limitations.map((item, i) => <li key={i}>{item}</li>)}
    </ul></details>}
  </div>
}

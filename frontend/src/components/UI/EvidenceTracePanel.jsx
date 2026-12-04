import React from 'react'
import { resultStatusLabel, resultRecordLabel } from '../../utils/resultLabels'
import StructuredValue from './StructuredValue'
import ReadableText from './ReadableText'
import { useUiCopy } from '../../i18n/useUiCopy'
import EvidenceFactRecord from './EvidenceFactRecord'
import './EvidenceTracePanel.css'

const STATUS = { preparing: '正在核对依据', ready: '依据已就绪', limited: '依据尚有缺项', generating: '正在综合解答与复核',
  completed: '引用检查完成 · 解释待复核', fallback: '未发布模型解答', stopped: '核查已停止', interrupted: '回答已中断' }
const STEP = { done: '完成', running: '进行中', limited: '有限支持', failed: '未通过',
  not_requested: '无需排盘', mismatch: '结果不一致', unverified: '需重新排盘' }
const IMPLEMENTATION = { documented_not_implemented: '已整理，尚未实现', partially_implemented: '部分实现',
  implemented_as_forecast_guard: '已作为运势判断约束实现' }
const COMPARISON = { located_for_comparison: '已定位全书对读线索', whole_edition_missing: '该书尚缺登记全本',
  not_located: '全书中暂未定位此句', query_too_short: '引文过短，需人工定位', integrity_failed: '原文完整性检查未通过' }
function readingLink(value) {
  // Only the local whole-book reader is an allowed navigation target.
  return typeof value === 'string' && value.startsWith('/knowledge?') ? value : null
}
const FIELDS = { target_pattern: '目标格局', month_command: '月令条件', target: '判断对象',
  evaluation_order: '考察顺序', reason: '依据', success_conditions: '成立条件', fortune_condition: '行运条件',
  break_conditions: '破格条件', default: '通常情形', exception_if: '例外前提', exception_result: '例外结果',
  eligible_locations: '可察位置', condition: '必要条件', other_rule_name: '另一规则', conflict_type: '分歧类型',
  resolution_policy: '处理原则', note: '说明' }
function researchLink(value) {
  try {
    const url = new URL(value)
    return url.protocol === 'https:' && !url.username && !url.password && !url.port &&
      ['zh.wikisource.org', 'commons.wikimedia.org', 'taiwanebook.ncl.edu.tw', 'www.digital.archives.go.jp'].includes(url.hostname) ? url.href : null
  } catch { return null }
}
const SECTIONS = { answer: '直接回答', reasoning: '关键依据', conditions: '适用前提', exceptions: '例外与制约', limits: '证据边界', next_steps: '补证与行动' }
const FACT_KINDS = { engine_method:'引擎方法声明', model_assessment:'引擎候选记录', project_selection:'项目读章安排', system_boundary:'服务端资料状态', calculation:'程序排布记录' }

export default function EvidenceTracePanel({ evidence }) {
  const ui=useUiCopy()
  const ownLabel=(labels,key,fallback)=>ui(Object.hasOwn(labels,key)?labels[key]:fallback)
  if (!evidence) return null
  if (Array.isArray(evidence.module_runs)) return <div className="evidence-module-traces" aria-label="各模块独立依据">
    {evidence.module_runs.map(run => <EvidenceTracePanel key={run.module} evidence={run} />)}
  </div>
  const sources = evidence.sources || []
  const facts = evidence.facts || []
  const claims = evidence.claims || []
  const prefix = `evidence-${evidence.run_id || 'preparing'}`
  return <details className="evidence-trace" data-status={evidence.status}>
    <summary>
      <span className="evidence-trace-mark" aria-hidden="true">据</span>
      <span>出处与阅读记录</span>
      <small>{sources.length ? sources.length + ' 处文献' : '查看资料状态'}</small>
    </summary>
    <div className="evidence-trace-body">
      <p className="evidence-trace-boundary">{evidence.scope || '典籍阅读'} · {ownLabel(STATUS, evidence.status, '资料核对中')}。逐字核对仅保证引文与所读版本一致，不代表解释或算法已获验证。</p>
      {evidence.workflow && <section aria-label="Agent 执行记录"><h3>Agent 执行记录</h3>
        <p>{evidence.workflow.module_name}专属流程，本次已调用模型 {evidence.workflow.model_calls} 次，修订 {evidence.workflow.revisions || 0} 次；连接失败不自动重试。{evidence.workflow.review?.status === 'passed'
          ? '已完成 AI 辅助语义复核，人工专业复核尚未完成。' : '尚未通过 AI 辅助语义复核。'}</p>
        {!!evidence.workflow.focus?.length && <ul>{evidence.workflow.focus.map(q => <li key={q.id}>{q.question}</li>)}</ul>}
      </section>}
      {!!evidence.scope_coverage?.length && <section aria-label="分项专书覆盖"><h3>分项专书覆盖</h3><ul>
        {evidence.scope_coverage.map(item => <li key={item.module}>{item.name}：{item.status === 'no_context'
          ? '本次未取得专书正文，不可借其他模块代答'
          : item.status === 'foundation_only' ? '只有共同经典义理，不能证明本模块专门方法'
          : item.status === 'method_source_missing' ? `相关通论不能代替本题方法；待补核：${(item.missing_requirements || []).join('；')}`
          : `已取得 ${(item.source_ids || []).join('、')} 阅读窗口；仍需核对解释是否有据`}</li>)}
      </ul></section>}
      <ol className="evidence-trace-steps">{(evidence.steps || []).map((step, index) =>
        <li key={`${step.name}-${index}`}><strong>{step.name}</strong><span>{ownLabel(STEP, step.status, resultStatusLabel(step.status))}</span><ReadableText text={step.detail} /></li>
      )}</ol>
      {evidence.research && <section aria-label="深度补证记录"><h3>深度补证记录</h3>
        <ReadableText text={evidence.research.note} />
        <ul>{(evidence.research.rounds || []).map((round, index) => <li key={`${round.facet}-${index}`}>
          {round.label}：{round.canonical_hits} 个可核命中；本次采用 {round.selected_source_ids?.join('、') || '无'}
          {round.query_origin === 'ai_hypothesis_not_evidence' && <p>
            现代问法：{round.modern}；补查词：{round.terms?.join('、')}。仅用于检索，不是已经成立的古今词义对应。
            {round.ambiguity && <span>歧义：{round.ambiguity}</span>}
          </p>}
        </li>)}</ul>
        {evidence.research.context_budget && <p>正文读取 {evidence.research.context_characters} / {evidence.research.context_budget} 字符预算；检索命中不等于论证成立。</p>}
        {(evidence.research.follow_up_tasks || []).map((task, index) => <details className="evidence-research-task" key={`${task.work_id || task.kind}-${index}`}>
          <summary>{task.title}</summary>
          <ol>{task.actions.map(action => <li key={action}>{action}</li>)}</ol>
          {(task.candidates || []).map(candidate => <article key={candidate.id}>
            <strong>{candidate.title} · 补证候选，未进入正式证据库</strong>
            <p>{candidate.observed}</p>
            {candidate.local_text_characters && <p>已提取 {candidate.local_text_characters.toLocaleString()} 字符网页文本；仍待核本与校勘。</p>}
            <ul>{candidate.next_actions.map(action => <li key={action}>{action}</li>)}</ul>
            {readingLink(candidate.reader_href) && <p><a href={candidate.reader_href}>在本地阅读待校全文 →</a></p>}
            {researchLink(candidate.source_url) && <a href={researchLink(candidate.source_url)} target="_blank" rel="noopener noreferrer">查阅来源登记 ↗</a>}
          </article>)}
        </details>)}
      </section>}
      {facts.length > 0 && <section aria-label="本次计算记录"><h3>{facts.some(f => f.kind === 'system_boundary') ? '结果记录与资料边界' : '计算记录'}</h3><dl className="evidence-facts">
        {facts.map(fact => <div key={fact.id} id={`${prefix}-${fact.id}`}><dt>{fact.id} · {resultRecordLabel(fact.label)}</dt><dd><EvidenceFactRecord fact={fact} />
          {fact.kind === 'model_assessment' && <small>引擎候选，非古籍定论</small>}
          {fact.kind === 'project_selection' && <small>项目安排的阅读篇目，不是个人占卜或经典预测</small>}
          {fact.kind === 'engine_method' && <small>原引擎的方法与限制声明，不是古籍证明或跨流派共识</small>}
          {fact.kind === 'system_boundary' && <small>服务端状态说明，不是计算结论或古籍规则</small>}</dd></div>)}
      </dl></section>}
      {sources.length > 0 && <section aria-label="本次原典阅读范围"><h3>原典与实际阅读范围</h3>
        <div className="evidence-sources">{sources.map(source => <article key={source.id} id={`${prefix}-${source.id}`}>
          <header><span>{source.id}</span><strong>《{source.title}》{source.chapter}</strong></header>
          <p>{source.edition_label} · {source.book_status}</p>
          <p>{source.context_scope_label} · 字符位置 {source.context_start}–{source.context_end} / {source.unit_characters}</p>
          {!source.context_complete && <p>本卷前方尚余 {source.omitted_before}、后方尚余 {source.omitted_after} 字符未读。</p>}
          <p>电子校录文本；摘要核对不等于逐字校勘。</p>
          <details><summary>固定修订与校验记录</summary><code>{source.revision_id}</code><code>{source.context_sha256}</code>
            <p>来源状态标识：{source.verification_status}</p>
            <p>{source.license} · {source.attribution}</p></details>
          {readingLink(source.reader_href) && <a href={source.reader_href}>打开本卷并定位 →</a>}
        </article>)}</div>
      </section>}
      {claims.length > 0 && <section aria-label="回答与依据对应"><h3>回答与依据对应</h3>
        <ol className="evidence-claims">{claims.map(claim => <li key={claim.id}>
          <strong>{claim.id} · {claim.kind === 'quote' ? '逐字引文' : claim.kind === 'fact' ? ownLabel(FACT_KINDS, claim.fact_kind, '程序回填记录') : `${ownLabel(SECTIONS, claim.section, '现代解释')} · 待复核`}</strong>
          {claim.kind === 'quote' && <blockquote translate="no" lang="zh-Hant">{claim.quote}</blockquote>}
          {claim.wenyan && <div className="evidence-wenyan"><small>文言解说 · 现代拟写，非古籍原文</small><p translate="no" lang="zh" dir="ltr">{claim.wenyan}</p></div>}
          {claim.text && <div className={claim.kind === 'fact' ? '' : 'evidence-plain'}>
            {claim.kind !== 'fact' && <small>{claim.kind === 'quote' ? '白话释义 · 现代解释，待复核' : '对应白话解释 · 待复核'}</small>}
            {claim.kind === 'fact' ? <EvidenceFactRecord fact={facts.find(fact => fact.id === claim.fact_id)} text={claim.text} /> : <ReadableText text={claim.text} />}
          </div>}
          <nav aria-label={`${claim.id}依据`}>{[...(claim.source_ids || []), ...(claim.fact_ids || []), claim.source_id, claim.fact_id].filter(Boolean).map(id =>
            <a key={id} href={`#${prefix}-${id}`}>{id}</a>)}</nav>
          {claim.rule_ids?.length > 0 && <small>规则仅供参考：{claim.rule_ids.join('、')}</small>}
        </li>)}</ol>
      </section>}
      {(evidence.rules || []).length > 0 && <section aria-label="规则参考"><h3>规则参考 · 并非已应用</h3>
        {evidence.rules.map(rule => <details className="evidence-rule" key={rule.id}>
          <summary>{rule.name}</summary><p>{rule.school} · {ownLabel(IMPLEMENTATION, rule.implementation_status, resultStatusLabel(rule.implementation_status, null, '实现范围尚待说明'))}</p>
          <ReadableText text={rule.application_note} />
          <h4>适用前提</h4><StructuredValue value={rule.premises} labels={FIELDS} path={`rules.${rule.id}.premises`} />
          <h4>结论结构</h4><StructuredValue value={rule.conclusion} labels={FIELDS} path={`rules.${rule.id}.conclusion`} />
          <h4>例外与制约</h4><StructuredValue value={rule.exceptions} labels={FIELDS} path={`rules.${rule.id}.exceptions`} />
          {(rule.evidence || []).map((witness, index) => <div key={index}>
            <p>原绑定版本：{witness.edition_label} · {witness.chapter}（旧段落证据，不自动等同于上方整书版本）</p>
            <blockquote translate="no" lang="zh-Hant">{witness.quote}</blockquote>
            {witness.whole_book_comparison && <details className="evidence-comparison"><summary>{ownLabel(COMPARISON, witness.whole_book_comparison.status, '全书对读状态')}</summary>
              <p>{witness.whole_book_comparison.note}</p>
              {witness.whole_book_comparison.ambiguous && <p>共 {witness.whole_book_comparison.match_count} 处候选，不自动选取其中一处；下列最多显示 8 处。</p>}
              {witness.whole_book_comparison.status === 'not_located' && <p>未定位不等于原书没有，可能涉及异文、误录或缺文，须继续核查底本。</p>}
              {(witness.whole_book_comparison.matches || []).map(match => <article key={`${match.edition_id}-${match.unit_key}-${match.start}`}>
                <p>{match.edition_label} · {match.chapter} · {match.start + 1}–{match.end} 字符</p>
                <blockquote translate="no" lang="zh-Hant">{match.text_original}</blockquote>
                <p>{match.match_kind === 'verbatim' ? '字面相同' : '字形／标点归一后匹配，异文尚未裁决'} · 不代表语义或规则已核验</p>
                {readingLink(match.reader_href) && <a href={match.reader_href}>打开此版本整卷上下文 →</a>}
              </article>)}
            </details>}
          </div>)}
          {!!rule.conflicts?.length && <><h4>异说与处理原则</h4><StructuredValue value={rule.conflicts} labels={FIELDS} path={`rules.${rule.id}.conflicts`} /></>}
        </details>)}
      </section>}
      {(evidence.limitations || []).length > 0 && <section><h3>尚未完成的核验</h3><ul>{evidence.limitations.map((note, i) => <li key={i}>{note}</li>)}</ul></section>}
      {evidence.run_id && <small className="evidence-run">本次记录 {evidence.run_id} · 生辰和回答不由此工作流另行持久化</small>}
    </div>
  </details>
}

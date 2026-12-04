import React from 'react'
import './ZiweiConditionAnalysis.css'

/** Render concrete condition records, not engine identifiers or a score vote. */
export default function ZiweiConditionAnalysis({ analysis }) {
  if (!analysis?.available) return null
  return <section className="card ziwei-condition-analysis" aria-label="逐宫依据与成破核对">
    <div className="reasoning-card-title">
      <div><span className="decision-kicker">本盘依据</span><h3>逐宫依据与成破核对</h3></div>
      <span>来自本次排盘与条件计算 · 非 AI 已完成解盘</span>
    </div>
    <div className="ziwei-condition-palaces">{(analysis.scope?.palaces || []).map(palace => <article key={palace.palace_idx}>
      <small>{palace.role}</small><h4>{palace.palace} · {palace.branch}</h4>
      <p>{(palace.stars || []).filter(star => star.group === 'major_stars').map(starText).join('、') || '本宫未见正曜记录'}</p>
      <details><summary>辅杂曜与完整记录</summary><p>{(palace.stars || []).filter(star => star.group !== 'major_stars').map(starText).join('、') || '未返回辅杂曜记录'}</p></details>
    </article>)}</div>
    <details className="decision-details"><summary>展开命身、四化与格局的分析次序</summary>
      {(analysis.steps || []).map((step, index) => <div className="ziwei-condition-step" key={index}><h4>{step.title}</h4><p>{step.description}</p></div>)}
    </details>
    {!!analysis.pattern_checks?.length && <div className="ziwei-pattern-checks">
      <h4>格局候选：成立依据与制约同看</h4>
      {analysis.pattern_checks.map((pattern, index) => <details key={`${pattern.name}-${index}`}>
        <summary><strong>{pattern.name}</strong><span>{pattern.status_label}</span></summary>
        <h5>本次命中的条件</h5><ul>{(pattern.evidence || []).map((text, i) => <li key={i}>{text}</li>)}</ul>
        <h5>制约与未决条件</h5>{pattern.break_conditions?.length
          ? <ul>{pattern.break_conditions.map((text, i) => <li key={i}>{text}</li>)}</ul>
          : <p>当前检测未列出破格项，不等于已穷尽所有反例与救应。</p>}
        <p>{pattern.note}</p>
      </details>)}
    </div>}
    {!!analysis.star_clause_conditions?.rules?.length && <div className="ziwei-pattern-checks">
      <h4>专条合参：同宫、会照、夹宫与例外</h4>
      <p>{analysis.star_clause_conditions.coverage}</p>
      {analysis.star_clause_conditions.rules.map((rule, index) => <details key={rule.id + index}>
        <summary><strong>{rule.name}</strong><span>{rule.status_label}</span></summary>
        <ul>{rule.checks.map((check, i) => <li key={i}>
          {check.condition}：{check.observed === true ? '具备' : check.observed === false ? '不符' : '资料未齐'}
        </li>)}</ul>
        <a href={rule.source.url} target="_blank" rel="noopener noreferrer">{rule.source.chapter} ↗</a>
        {rule.source.quote && <blockquote>{rule.source.quote}</blockquote>}
        <p><b>白话解释：</b>{rule.modern_explanation}</p>
        <p>{rule.scope_note || '结构命中不等于最终成格，仍需合参全盘及条文例外。'}</p>
      </details>)}
    </div>}
    {!!analysis.palace_text_contexts?.palaces?.length && <div className="ziwei-pattern-checks">
      <h4>十二宫 · 整章与逐星上下文</h4>
      <p>{analysis.palace_text_contexts.coverage}</p>
      {analysis.palace_text_contexts.palaces.map(palace => <details key={palace.palace_idx}>
        <summary><strong>{palace.palace} · {palace.branch}</strong><span>{palace.star_contexts.length} 条本宫主星正文</span></summary>
        <h5>本盘现代说明</h5><p>{palace.modern_reading}</p>
        {palace.star_contexts.map((context,index) => <article key={index} className="ziwei-method-pair">
          <h5>{context.anchor_names.join('、')} · 原条全文</h5><blockquote lang="zh-Hant" translate="no" style={{whiteSpace:'pre-wrap'}}>{context.original}</blockquote>
          <p><b>对照说明：</b>{context.interpretation}</p>
          <p>本盘相关星位：{context.mentioned_star_locations.map(star => `${star.palace}${star.branch} · ${starText(star)}`).join('；') || '未见相应记录'}。</p>
        </article>)}
        <details><summary>阅读本宫完整章节（含其他星曜与例外）</summary>
          <div style={{maxHeight:'30rem',overflow:'auto',whiteSpace:'pre-wrap',lineHeight:1.9,padding:'1rem'}}>{palace.full_chapter}</div>
        </details>
        <p>{palace.note}</p><small>{palace.source.attribution} · {palace.source.license} · {palace.source.status}</small>
        <p><a href={palace.source.url} target="_blank" rel="noopener noreferrer">固定电子底本 ↗</a></p>
      </details>)}
    </div>}
    <details className="decision-details"><summary>古文方法与现代解释</summary>
      {(analysis.method_basis || []).map((source, index) => <article className="ziwei-method-pair" key={index}>
        <a href={source.url} target="_blank" rel="noopener noreferrer">{source.title} ↗</a>
        <blockquote>{source.quote}</blockquote><p><b>白话解释：</b>{source.plain}</p>
      </article>)}
      <p>{analysis.source_note}</p>
    </details>
  </section>
}

function starText(star) {
  const marks = [star.brightness, star.mutagen].filter(Boolean)
  return star.name + (marks.length ? `（${marks.join('·')}）` : '')
}

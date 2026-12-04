import React, { useEffect, useState } from 'react'
import { knowledgeApi } from '../../api/client'
import StructuredValue from '../../components/UI/StructuredValue'

function RuleDetail({ rule }) {
  const [open, setOpen] = useState(false), [detail, setDetail] = useState(null), [error, setError] = useState('')
  const [attempt, retry] = useState(0)
  useEffect(() => {
    if (!open || detail) return
    let active = true
    knowledgeApi.ruleEvidence(rule.id).then(value => { if(active)setDetail(value) })
      .catch(() => { if(active)setError('证据暂未载入。此时不能把登记引句当作已核全文。') })
    return () => { active = false }
  }, [open, rule.id, detail, attempt])
  return <details className="atlas-rule" onToggle={e => {if(e.currentTarget.open)setError('');setOpen(e.currentTarget.open)}}>
    <summary>{rule.name}</summary>
    <p>{rule.school}</p>
    <h4>适用前提</h4>
    <StructuredValue value={rule.premises || []} path={`rules.${rule.id}.premises`} />
    <h4>例外与未决条件</h4><StructuredValue value={rule.exceptions || []} path={`rules.${rule.id}.exceptions`} />
    {error ? <p role="alert">{error} <button type="button" className="atlas-enter" onClick={()=>{setError('');retry(n=>n+1)}}>重试</button></p>
      : !detail ? <p role="status">读取已绑定原文…</p> : !detail.evidence?.length ? <p>当前规则未返回已绑定的引文。</p> : detail.evidence.map((e,i)=><section key={i}>
      <p><strong>{e.work_title} · {e.chapter||e.volume}</strong></p>
      <blockquote>{e.quote}</blockquote>
      <small>{e.edition_label} · {e.confidence}</small>
      {(e.whole_book_comparison?.matches||[]).map((m,j)=><a key={j} className="atlas-enter" href={m.reader_href}>对读完整篇卷：{m.chapter} ↗</a>)}
      {!(e.whole_book_comparison?.matches||[]).length && <p>此引文尚未定位到本地全卷，不将其标为全书已核。</p>}
    </section>)}
  </details>
}

export default function AtlasRuleEvidence({ node, rules={}, note }) {
  const items = (node.rule_ids||[]).map(id=>rules[id]).filter(Boolean)
  return <section className="atlas-rule-evidence">
    <h3>规则与出处</h3>
    <p>{note||'此节点是概念导航，关系线不表示规则已成立。'}</p>
    {items.map(rule=><RuleDetail key={rule.id} rule={rule}/>)}
  </section>
}

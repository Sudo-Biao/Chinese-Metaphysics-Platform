import React from 'react'
import { resultStatusLabel, xiaoxianMethodLabel } from '../../utils/resultLabels'

export default function ZiweiCurrentFortune({ data, selectedFortune }) {
  const fortune = selectedFortune || data?.current_fortune
  if (!fortune?.available) return null
  return (
    <section className="card current-fortune-card" aria-label="当前大限与流年条件">
      <div className="reasoning-card-title">
        <div><span className="decision-kicker">后天时间层</span><h3>{fortune.current_year} 年 · 虚岁口径 {fortune.age}</h3></div>
        <span>大限、流年、小限分别呈现，不互相混用</span>
      </div>
      <div className="fortune-scope-grid">
        <Scope title="现行大限" fact={fortune.daxian ? `${fortune.daxian.palace} · ${fortune.daxian.branch} · ${(fortune.daxian.major_stars || []).join('、') || '无主星'}` : fortune.decade_note || '未返回'} decision={fortune.daxian_decision} />
        <Scope title="本年流年" fact={fortune.liunian ? `${fortune.liunian.palace} · ${fortune.liunian.branch} · ${(fortune.liunian.major_stars || []).join('、') || '无主星'}` : '未返回'} decision={fortune.liunian_decision} />
        <div className="fortune-scope is-method">
          <span>小限（另列）</span>
          <strong>{fortune.xiaoxian ? `${fortune.xiaoxian.palace} · ${fortune.xiaoxian.branch}` : '未返回'}</strong>
          <p>{xiaoxianMethodLabel(fortune.xiaoxian?.method)}</p>
        </div>
      </div>
      {!!fortune.layer_relations?.length && <details className="decision-details"><summary>大限、流年与小限如何相参</summary>
        {fortune.layer_relations.map((item, index) => <p key={index}>{item.description}</p>)}
        <p>这里列出盘层之间的实际位置关系，不把同宫、相照或相冲直接等同最终吉凶。</p>
      </details>}
      {fortune.methodology && (
        <details className="decision-details">
          <summary>时间口径、规则与限制</summary>
          <p>年龄口径：{fortune.methodology.age_convention}</p>
          {(fortune.methodology.limitations || []).map((item, index) => <p key={index}>· {item}</p>)}
          <div className="rule-id-list">{(fortune.methodology.rules || []).map(rule => <code key={rule}>{rule}</code>)}</div>
        </details>
      )}
    </section>
  )
}

function Scope({ title, fact, decision }) {
  return (
    <div className="fortune-scope">
      <span>{title}</span>
      <strong>{fact}</strong>
      <p>{decision?.verdict || '条件证据不足'}</p>
      {decision?.conditions?.length > 0 && (
        <details><summary>查看 {decision.conditions.length} 项条件</summary>{decision.conditions.map((item, index) => <div className="fortune-condition" key={index}>
          <strong>{item.factor} · {resultStatusLabel(item.status, item.status_label)}</strong>
          <p>{item.description || legacyConditionDetail(item)}</p>
        </div>)}</details>
      )}
    </div>
  )
}

function legacyConditionDetail(item) {
  const parts = []
  for (const [key, label] of [['palaces','核对宫位'], ['supports','助力星曜记录'], ['oppositions','牵制星曜记录'], ['bright','庙旺记录'], ['fallen','落陷记录']]) {
    if (item[key]?.length) parts.push(`${label}：${item[key].join('、')}`)
  }
  if (item.transformations?.length) parts.push(item.transformations.map(h => `${h.target_star || ''}${h.hua_type || ''}入${h.target_palace_name || '待核宫位'}`).join('；'))
  return parts.join('；') || '本次未提供更多盘面明细，不据此作单项定论。'
}

import React from 'react'
import ReadableText from '../../components/UI/ReadableText'
import { resultStatusLabel } from '../../utils/resultLabels'
import '../../components/UI/ReadingLayout.css'

/** Read the engine's conditions, never reconstruct retired weighted scores. */
export default function LiuyaoYongShenSynthesis({ data }) {
  const s = data?.yongshen_strength
  if (!s?.available) return null
  const decision = s.decision_model
  const title = decision ? '用神条件综合' : '用神历史记录'
  return <section className="card reasoning-card" aria-label={title}>
    <div className="reasoning-card-title"><div><span className="decision-kicker">逐项合参</span><h3>{title}</h3></div>
      <span>用神 {s.yong_shen || [s.yong_liuqin, s.yong_branch].filter(Boolean).join('')}</span></div>
    <div className="reasoning-verdict"><strong>{resultStatusLabel(decision?.status, decision?.status_label || s.composite_label, '条件待核')}</strong></div>
    <ReadableText className="reasoning-summary" text={decision?.verdict || s.composite_desc} />
    {!decision && <p className="text-muted">这是旧版已保存记录，未按当前规则重算；不将原有加权分改称为条件裁决。</p>}
    <ol className="reading-condition-steps" aria-label="逐项条件与解释">
      {(s.factors || []).map((factor, index) => <li key={index}>
        <header><strong>{factor.factor || factor.label || factor.source || '条件'}</strong>
          <small>{({ 利: '支持', 害: '制约', 中: '合参' })[factor.polarity] || '待核'}</small></header>
        <ReadableText text={factor.note || factor.label} />
      </li>)}
    </ol>
    {s.chain_text && <details className="reasoning-chain"><summary>核对完整综合记录</summary><ReadableText text={s.chain_text} /></details>}
    {Number.isFinite(s.composite_force) && !decision && <details><summary>历史工程诊断值（非吉凶结论）</summary>
      <p>保存时综合值：{s.composite_force}；不用于替代条件判断。</p></details>}
  </section>
}

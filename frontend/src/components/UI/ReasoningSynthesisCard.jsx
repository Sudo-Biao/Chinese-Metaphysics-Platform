import ReadableText from './ReadableText'
import StructuredValue from './StructuredValue'
import React from 'react'
import SectionInterpretation from './SectionInterpretation'
import { resultStatusLabel } from '../../utils/resultLabels'

const POLARITY_META = {
  利: { sign: '＋', label: '支持条件', className: 'is-support' },
  害: { sign: '－', label: '牵制条件', className: 'is-opposing' },
  中: { sign: '·', label: '中性信息', className: 'is-neutral' },
}

function asList(value) {
  if (!value) return []
  return Array.isArray(value) ? value.filter(Boolean) : [value]
}

function DecisionBoundary({ decision, score, scoreNote, classicalGradeStatus }) {
  if (!decision && score == null && !classicalGradeStatus) return null
  const supporting = asList(decision?.supporting_conditions)
  const opposing = asList(decision?.opposing_conditions)
  const unresolved = asList(decision?.unresolved_conditions || decision?.missing_conditions)
  const limitations = asList(decision?.limitations)
  const rules = asList(decision?.rule_ids || decision?.evidence_rule_ids || decision?.rules)
  const rawStatus = decision?.status || decision?.eligibility || decision?.conclusion_status
  const status = resultStatusLabel(rawStatus, decision?.status_label || decision?.label, '条件规则待补充')
  const reason = decision?.reason || decision?.prohibition || decision?.primary_rule

  return (
    <div className="decision-boundary">
      <div className="decision-boundary-head">
        <div>
          <span className="decision-kicker">适用条件</span>
          <strong>{status || '条件规则待补充'}</strong>
        </div>
      </div>
      {score != null && <details className="decision-details"><summary>工程诊断记录（不作为吉凶结论）</summary>
        <p>{score >= 0 ? '+' : ''}{score} · {scoreNote || '诊断分只用于解释规则覆盖与方向，不是概率、命中率或古籍品级。'}</p>
      </details>}
      {reason && <div className="decision-reason"><ReadableText text={reason} /></div>}
      {(supporting.length > 0 || opposing.length > 0 || unresolved.length > 0) && (
        <div className="decision-columns">
          <DecisionList title="支持条件" items={supporting} tone="support" />
          <DecisionList title="牵制条件" items={opposing} tone="opposing" />
          <DecisionList title="仍待核实" items={unresolved} tone="unresolved" />
        </div>
      )}
      {(limitations.length > 0 || rules.length > 0 || classicalGradeStatus === 'undetermined') && (
        <details className="decision-details">
          <summary>查看适用边界与规则标识</summary>
          {classicalGradeStatus === 'undetermined' && <p>古籍品级：未裁定。当前结果不得显示为上格、中格或下格的最终古籍定级。</p>}
          {limitations.map((item, index) => <div key={`limit-${index}`}><strong>限制</strong><StructuredValue value={item} /></div>)}
          {rules.length > 0 && <div className="rule-id-list">{rules.map(rule => <code key={rule}>{rule}</code>)}</div>}
        </details>
      )}
    </div>
  )
}

function DecisionList({ title, items, tone }) {
  if (!items.length) return null
  return (
    <div className={`decision-list is-${tone}`}>
      <b>{title} · {items.length}</b>
      <ul>{items.map((item, index) => <li key={index}><StructuredValue value={item} /></li>)}</ul>
    </div>
  )
}

export default function ReasoningSynthesisCard({
  title,
  subtitle,
  subject,
  synthesis,
  decision,
  scoreNote,
  classicalGradeStatus,
}) {
  if (!synthesis?.available) return null
  const factors = synthesis.factors || []
  const score = synthesis.diagnostic_score ?? synthesis.composite_score
  const effectiveDecision = decision || synthesis.decision_model || synthesis.selection_decision
  const conditional = synthesis.diagnostic_only || effectiveDecision?.established === false
  const headline = conditional
    ? resultStatusLabel(effectiveDecision?.status, effectiveDecision?.status_label, '逐项条件合参')
    : synthesis.composite_label
  const description = conditional
    ? (effectiveDecision?.reason || effectiveDecision?.verdict || synthesis.composite_desc)
    : synthesis.composite_desc

  return (
    <section className="card reasoning-card" aria-label={title}>
      <div className="reasoning-card-title">
        <div>
          <span className="decision-kicker">条件合参</span>
          <h3>{title}</h3>
        </div>
        {subtitle && <span>{subtitle}</span>}
      </div>

      <div className="reasoning-verdict">
        <span>{subject}</span>
        <strong>{headline}</strong>
      </div>
      {description && <div className="reasoning-summary"><ReadableText text={description} /></div>}

      <DecisionBoundary
        decision={effectiveDecision}
        score={score}
        scoreNote={scoreNote}
        classicalGradeStatus={classicalGradeStatus || synthesis.classical_grade_status}
      />

      {factors.length > 0 && (
        <details className="reasoning-factor-details">
          <summary>查看逐项条件<span> · {factors.length} 项</span></summary>
          <div className="reasoning-factors" aria-label="逐项条件">
          {factors.map((factor, index) => {
            const meta = POLARITY_META[factor.polarity] || POLARITY_META.中
            return (
              <div className={`reasoning-factor ${meta.className}`} key={`${factor.module}-${factor.factor}-${index}`}>
                <span className="reasoning-factor-source">{factor.module}</span>
                <span className="reasoning-factor-sign" aria-label={meta.label}>{meta.sign}</span>
                <div><strong>{factor.factor}</strong>{factor.note && <div><ReadableText text={factor.note} /></div>}</div>
              </div>
            )
          })}
          </div>
        </details>
      )}

      {synthesis.chain_text && (
        <details className="reasoning-chain">
          <summary>阅读完整推理过程</summary>
          <div><ReadableText text={synthesis.chain_text} /></div>
        </details>
      )}
      <SectionInterpretation title={title} />
    </section>
  )
}


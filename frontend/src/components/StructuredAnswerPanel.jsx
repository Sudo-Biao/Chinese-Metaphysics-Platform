/** 条件式回答层：先回答，再把依据、行动和适用边界完整展开。 */
import './StructuredAnswerPanel.css'
import ReadableText from './UI/ReadableText'

export default function StructuredAnswerPanel({ answer }) {
  if (!answer?.available) return null
  const evidence = answer.evidence || []
  const actions = answer.actions || []
  const avoid = answer.avoid || []
  const timing = answer.timing || []

  return (
    <section aria-label="条件解答" className="structured-answer">
      <header className="structured-answer-heading">
        <h3>条件解答</h3>
        {answer.verdict && <span className="structured-answer-verdict">{answer.verdict}</span>}
      </header>
      <p className="structured-answer-origin">根据本次引擎规则整理 · 非古籍原文</p>
      <ReadableText className="structured-answer-direct" text={answer.direct_answer} />

      {evidence.length > 0 && <section className="structured-answer-basis" aria-label="本次判断依据">
        <h4>为什么这样判断</h4>
        <ul>{evidence.map((item, i) => <li key={`${item.dimension}-${i}`}>
          <strong>{item.dimension}{item.quality && `（${item.quality}）`}</strong>
          <ReadableText text={item.fact} />
        </li>)}</ul>
      </section>}

      {actions.length > 0 && (
        <div className="structured-answer-actions">
          <h4>在此前提下可做</h4>
          <ol>
          {actions.map((item, i) => (
            <li key={`${item.priority}-${i}`}>
              <strong>{item.action}</strong>
              {item.reason && <ReadableText text={item.reason} />}
            </li>
          ))}
          </ol>
        </div>
      )}

      {avoid.length > 0 && (
        <aside className="structured-answer-boundary" aria-label="风险边界">
          <h4>风险边界</h4>
          <ul>{avoid.map((item, i) => <li key={`${item.risk}-${i}`}>
            <strong>{item.risk}</strong>{item.action && <ReadableText text={item.action} />}
          </li>)}</ul>
        </aside>
      )}

      {timing.length > 0 && (
        <section className="structured-answer-timing"><h4>时机条件</h4><ul>{timing.map((item,index)=><li key={index}><ReadableText text={item} /></li>)}</ul></section>
      )}

      <p className="structured-answer-scope">结论受输入、流派与未决条件约束；列出引擎记录不等于原典已核验或方法完整。</p>
      <details className="structured-answer-details">
        <summary>查看适用边界与记录口径{evidence.length > 0 && <span> · {evidence.length} 项依据已列于上方</span>}</summary>
        <div className="structured-answer-evidence">
          <p>已整理 {answer.confidence?.evidence_count ?? evidence.length} 项引擎记录；未据此评定完整度或预测概率。</p>
          <ul>
          {(answer.limitations || []).map((item, i) => (
            <li key={`limit-${i}`}><ReadableText text={item} /></li>
          ))}
          </ul>
        </div>
      </details>
    </section>
  )
}

import React from 'react'
import ReadableText from './ReadableText'
import { resultRecordLabel, RESULT_STATUS_LABELS } from '../../utils/resultLabels'

export default function EvidenceFactRecord({ fact, text = '', id }) {
  const raw = fact?.value ?? text
  const value = typeof raw === 'boolean' ? (raw ? '是' : '否')
    : raw !== null && typeof raw === 'object' ? JSON.stringify(raw, null, 2) : String(raw)
  const label = fact?.display?.label || resultRecordLabel(fact?.label)
  const enumLabel = Object.hasOwn(RESULT_STATUS_LABELS, value) ? RESULT_STATUS_LABELS[value] : null
  const technical = fact?.display?.technical ?? (/^[{[]/.test(value.trim()) || /\b[a-z][a-z0-9]*(?:[_-][a-z0-9]+)+\b|\bfunction\b|=>/.test(value) || /^[A-Za-z_][A-Za-z0-9_.-]*$/.test(value))
  const display = fact?.display?.value ?? enumLabel ?? (technical ? '结构化结果，请展开核对原始明细。' : value)
  return <div className="evidence-fact-record">
    <ReadableText text={display} />
    {id && <small>〔{id}〕</small>}
    {technical && <details className="evidence-calculation-record">
      <summary>查看{label}的原始记录</summary>
      <p className="evidence-answer-note">以下仅供追溯程序计算，不是古籍断语或白话结论。</p>
      <pre style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{fact?.text ?? (text || value)}</pre>
    </details>}
  </div>
}

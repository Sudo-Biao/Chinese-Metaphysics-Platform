/** UI labels for machine enums, not a translator for classical source text.
 * Never fall back to rendering an implementation identifier as an explanation. */
import labels from '../../../shared/result-labels.json'

export const RESULT_STATUS_LABELS = labels.statuses

export function resultStatusLabel(value, label, fallback = '状态尚待说明') {
  if (Object.hasOwn(RESULT_STATUS_LABELS, value)) return RESULT_STATUS_LABELS[value]
  // Preserve existing Chinese explanatory text, but not mixed code/prose.
  for (const text of [label, value]) {
    if (typeof text === 'string' && /[\u3400-\u9fff]/u.test(text) && !/[a-z][\w.-]*_[\w.-]+|\bfunction\b|=>/i.test(text)) return text
  }
  return fallback
}

export function xiaoxianMethodLabel(value) {
  if (typeof value === 'string' && /iztro|\bages\b/i.test(value)) return '按本次虚岁查小限所在宫位；与流年太岁宫分别核对。'
  return resultStatusLabel(value, null, '按本次虚岁查小限所在宫位；不与流年太岁宫混用。')
}

export const RESULT_FIELD_LABELS = labels.fields
export function resultFieldLabel(key) {
  return Object.hasOwn(RESULT_FIELD_LABELS, key) ? RESULT_FIELD_LABELS[key] : (/^[A-Za-z_][\w.-]*$/.test(key) ? '补充资料' : key)
}

export function resultRecordLabel(label) {
  // Only generated record headings are normalized, never source text, values,
  // quotations or citations. Raw identifiers remain in the inspection record.
  if (typeof label !== 'string' || !label.trim() || /\bfunction\b|=>/.test(label)) return '原始计算明细'
  return label.replace(/[A-Za-z_][A-Za-z0-9_]*(?:-[A-Za-z0-9_]+)*/g,
    token => ['UTC', 'IANA', 'PDF', 'API'].includes(token) ? token : resultFieldLabel(token))
}

export function resultFieldValue(key, value) {
  // Only declared metadata enums are normalized. Never translate, truncate or
  // rewrite quotations, commentary, names or URLs using a code-like regex.
  if (key === 'model' && typeof value === 'string') {
    const models = {conditional_rule_graph:'条件关系合参',precedence_rule_graph:'按规则优先级裁决',condition_graph:'条件关系核对'}
    if (Object.hasOwn(models,value)) return models[value]
  }
  return ['status', 'implementation_status', 'verification_status', 'source_status', 'conclusion_status'].includes(key)
    ? resultStatusLabel(value) : value
}

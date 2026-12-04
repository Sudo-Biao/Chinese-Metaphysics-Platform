import React from 'react'

export default function BirthBoundaryFields({ value, onChange }) {
  return <details className="birth-boundary-fields" style={{ marginBlock: '0.65rem' }}>
    <summary>精确出生时刻与年界（可选）</summary>
    <p className="muted">填写后按出生地时区换算，以立春交节时刻定命卦年；不填写则仅按所填生年，不补猜生日。</p>
    <label>公历出生时刻<input type="datetime-local" step="1" value={value.birth_datetime || ''}
      onChange={event => onChange({ ...value, birth_datetime: event.target.value || undefined })} /></label>
    <label>出生地时区<input value={value.birth_timezone || 'Asia/Shanghai'} placeholder="如 Asia/Shanghai、Asia/Singapore"
      onChange={event => onChange({ ...value, birth_timezone: event.target.value })} /></label>
  </details>
}

export function BirthBoundaryResult({ data }) {
  const boundary = data?.birth_boundary
  if (!boundary) return null
  return <div className="card" aria-label="命卦年界核算">
    <strong>{boundary.label}</strong>
    <p>所填生年 {boundary.input_year} · 采用命卦年 {boundary.effective_year}</p>
    {boundary.resolved && <p>出生地时刻：{boundary.birth_local} · 当年立春（UTC+8）：{boundary.lichun_china}</p>}
    <p className="muted">{boundary.note}</p>
  </div>
}

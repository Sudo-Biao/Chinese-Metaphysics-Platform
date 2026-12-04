/*
 * ZiweiClassical — 传统文献线索与校勘状态。
 */
import React from 'react'

export default function ZiweiClassical({ data }) {
  const cs = data?.classical_statements
  if (!cs || !cs.available || !cs.statements?.length) return null

  return (
    <div className="card" style={{  }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline',
        flexWrap: 'wrap', gap: '0.4rem', marginBottom: '0.6rem' }}>
        <div className="card-title" style={{ margin: 0 }}>传统文献线索 · 校勘状态</div>
        <span style={{ fontSize: 'var(--text-2xs)', color: 'var(--text-faint)' }}>
          {cs.count} 则 · 已核原文 {cs.evidence_policy?.verified_verbatim_count || 0} 则
        </span>
      </div>
      <p style={{ margin: '0 0 .65rem', fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
        未绑定具体版本与正文段落的内容仅作整理释义，不标作古籍逐字原文。
      </p>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
        {cs.statements.map((s, i) => (
          <div key={i} style={{ padding: '0.45rem 0.65rem', background: 'var(--bg-raised)' }}>
            <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'baseline',
              flexWrap: 'wrap', marginBottom: '0.2rem' }}>
              <span style={{ fontWeight: 700, fontSize: 'var(--text-sm)', color: 'var(--accent)',
                fontFamily: 'var(--font-serif)' }}>{s.title}</span>
              <span style={{ fontSize: 'var(--text-2xs)', color: 'var(--text-faint)' }}>
                {s.display_source || s.source} · {s.text_role_label || '来源待核'} · {s.topic}
                {s.source_fulltext && !s.source_fulltext.inventory_complete && ' · 对应文字全本待补齐'}
              </span>
            </div>
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)',
              fontFamily: 'var(--font-serif)', lineHeight: 1.85 }}>{s.text}</div>
          </div>
        ))}
      </div>
    </div>
  )
}

import ReadableText from '../../components/UI/ReadableText'
import { ReadingSections } from '../../components/UI/ReadingSection'
/*
 * ZiweiOverview — 命盘总论 · 定盘
 * 综合总论层：先呈命宫事实，再呈条件判断；亮度带不冒充古籍命格品级。
 */
import React from 'react'

const QC = { 吉: 'var(--jade)', 中: 'var(--accent)', 凶: 'var(--red)' }

export default function ZiweiOverview({ data }) {
  const ov = data?.overview
  if (!ov || !ov.available) return null
  const pc = QC[ov.quality] || 'var(--accent)'

  return (
    <div className="card card-glow" style={{  }}>
      <div className="card-title">命盘总论 · 定盘</div>

      {/* 亮度诊断带：仅作盘面描述，不作古籍品级 */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.9rem', flexWrap: 'wrap',
        padding: '0.7rem 0.9rem', marginBottom: '0.75rem',
        background: `${pc}10` }}>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', flexShrink: 0 }}>
          <div style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--reading-section, 1.125rem)',
            fontWeight: 700, color: pc, lineHeight: 1.1 }}>{ov.rating?.replace(/格$/, '') || '待核'}</div>
          <div style={{ fontSize: 'var(--text-2xs)', color: 'var(--text-muted)', marginTop: 2 }}>亮度统计带</div>
        </div>
        <div style={{ minWidth: 0, flex: 1 }}>
          <div style={{ fontFamily: 'var(--font-serif)', fontSize: 'var(--text-md)',
            color: 'var(--text-primary)', fontWeight: 600 }}>
            {ov.ming_branch}宫立命 · {ov.ming_stars}
          </div>
          <div style={{ display: 'flex', gap: '0.6rem', marginTop: '0.3rem', flexWrap: 'wrap',
            fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
            {ov.top_pattern && <span style={{ color: pc }}>格局候选 <b>{ov.top_pattern}</b></span>}
            <span>命主{ov.soul_star} · 身主{ov.body_star}</span>
            <span>{ov.five_elements}</span>
          </div>
          {ov.verdict_line && (
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)',
              fontFamily: 'var(--font-serif)', lineHeight: 1.6, marginTop: '0.35rem' }}>
              <ReadableText text={ov.verdict_line} />
            </div>
          )}
          {ov.classical_grade_status === 'undetermined' && (
            <div style={{ marginTop: '0.45rem', fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
              古籍品级未裁定：须继续核对三方守照、生克制化、落宫与成破救应。
            </div>
          )}
        </div>
      </div>

      {/* 逐节详论（去命格总评，已上提 hero） */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
        <ReadingSections sections={ov.paragraphs.filter(p => p.title !== '命格总评')} />
      </div>
    </div>
  )
}

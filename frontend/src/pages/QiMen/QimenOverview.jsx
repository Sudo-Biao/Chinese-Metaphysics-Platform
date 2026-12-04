import ReadableText from '../../components/UI/ReadableText'
import { ReadingSections } from '../../components/UI/ReadingSection'
/*
 * QimenOverview — 局势总论 · 定盘
 * 综合总论层（hero化）：用神落宫吉凶 + 最吉方位第一眼即见，下接逐节详论。
 */
import React from 'react'

const QC = { 吉: '#27ae60', 中: 'var(--accent)', 凶: '#c0392b' }

export default function QimenOverview({ data }) {
  const ov = data?.overview
  if (!ov || !ov.available) return null
  const pc = QC[ov.quality] || 'var(--accent)'

  return (
    <div className="card card-glow" style={{  }}>
      <div className="card-title">局势总论 · 定盘</div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '0.9rem', flexWrap: 'wrap',
        padding: '0.7rem 0.9rem', marginBottom: '0.75rem',
        background: `${pc}10` }}>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', flexShrink: 0 }}>
          <div style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)',
            fontWeight: 700, color: pc, lineHeight: 1 }}>{ov.yongshen_quality || '平'}</div>
          <div style={{ fontSize: 'var(--text-2xs)', color: 'var(--text-faint)', marginTop: 2 }}>用神落宫</div>
        </div>
        <div style={{ minWidth: 0, flex: 1 }}>
          <div style={{ fontFamily: 'var(--font-serif)', fontSize: 'var(--text-md)',
            color: 'var(--text-primary)', fontWeight: 600 }}>
            所问「{ov.topic}」· 用神落{ov.yongshen_palace}
          </div>
          <div style={{ display: 'flex', gap: '0.6rem', marginTop: '0.3rem', flexWrap: 'wrap',
            fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
            <span>{ov.ju}</span>
            {ov.best_direction && <span style={{ color: pc }}>吉方 <b>{ov.best_direction}</b></span>}
          </div>
          {ov.verdict_line && (
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)',
              fontFamily: 'var(--font-serif)', lineHeight: 1.6, marginTop: '0.35rem' }}>
              <ReadableText text={ov.verdict_line} />
            </div>
          )}
        </div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
        <ReadingSections sections={ov.paragraphs.filter(p => p.title !== '综断总评')} />
      </div>
    </div>
  )
}

import ReadableText from '../../components/UI/ReadableText'
import { ReadingSections } from '../../components/UI/ReadingSection'
/*
 * DateOverview — 选期总论 · 定盘
 * 综合总论层（hero化）：吉日数 + 首选吉日第一眼即见，下接逐节详论。
 */
import React from 'react'

const QC = { 吉: '#27ae60', 中: '#e67e22', 凶: '#c0392b' }

export default function DateOverview({ data }) {
  const ov = data?.overview
  if (!ov || !ov.available) return null
  const pc = QC[ov.quality] || '#7f8c8d'

  return (
    <div className="card card-glow" style={{  }}>
      <div className="card-title">选期总论 · 定盘</div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '0.9rem', flexWrap: 'wrap',
        padding: '0.7rem 0.9rem', marginBottom: '0.75rem',
        background: `${pc}14` }}>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', flexShrink: 0 }}>
          <div style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)',
            fontWeight: 700, color: pc, lineHeight: 1 }}>{ov.good_count}</div>
          <div style={{ fontSize: 'var(--text-2xs)', color: 'var(--text-faint)', marginTop: 2 }}>本期候选</div>
        </div>
        <div style={{ minWidth: 0, flex: 1 }}>
          <div style={{ fontFamily: 'var(--font-serif)', fontSize: 'var(--text-md)',
            color: 'var(--text-primary)', fontWeight: 600 }}>
            择「{ov.purpose}」· {ov.top_date ? <>优先候选 {ov.top_date}（{ov.top_ganzhi}）</> : '当前无合资格候选'}
          </div>
          {ov.top_score !== '' && (
            <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: '0.2rem' }}>
              同级诊断分 <b style={{ color: pc }}>{ov.top_score}</b>
              <span style={{ marginLeft: 6 }}>（规则裁决优先，非吉凶概率）</span>
            </div>
          )}
          {ov.verdict_line && (
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)',
              fontFamily: 'var(--font-serif)', lineHeight: 1.6, marginTop: '0.35rem' }}>
              <ReadableText text={ov.verdict_line} />
            </div>
          )}
        </div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
        <ReadingSections sections={ov.paragraphs.filter(p => p.title !== '选期总评')} />
      </div>
    </div>
  )
}

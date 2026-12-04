import ReadableText from '../../components/UI/ReadableText'
/*
 * LiuyaoPerspectives — 多视角整合解读
 * 把全部子模块编为六视角，每视角言明所汇之子模块。
 * 体现「子模块必尽其用、几个拼成一视角」之根本逻辑。
 */
import React, { useState } from 'react'

const ACCENT = 'var(--accent)'

export default function LiuyaoPerspectives({ data }) {
  const pv = data?.perspectives
  const [active, setActive] = useState(0)
  if (!pv || !pv.available || !pv.lenses?.length) return null
  const selected = active < pv.lenses.length ? active : 0
  const lens = pv.lenses[selected]

  return (
    <div className="card" style={{  }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline',
        flexWrap: 'wrap', gap: '0.4rem', marginBottom: '0.6rem' }}>
        <div className="card-title" style={{ margin: 0 }}>多视角整合解读</div>
        <span style={{ fontSize: 'var(--text-2xs)', color: 'var(--text-faint)' }}>
          本次提供 {pv.lenses.length} 个分析视角
        </span>
      </div>

      {/* 视角切换 */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.3rem', marginBottom: '0.6rem' }}>
        {pv.lenses.map((ln, i) => (
          <button key={ln.id} type="button" aria-pressed={i === selected} onClick={() => setActive(i)}
            style={{
              display: 'flex', alignItems: 'center', gap: '0.3rem',
              padding: '0.3rem 0.6rem', cursor: 'pointer',
              fontSize: 'var(--text-xs)', fontFamily: 'var(--font-serif)',
              background: i === selected ? `color-mix(in srgb, ${ACCENT} 10%, transparent)` : 'var(--bg-raised)',
              color: i === selected ? ACCENT : 'var(--text-muted)',
              border: `1px solid ${i === selected ? 'var(--accent-dim)' : 'var(--border)'}`,
              fontWeight: i === selected ? 700 : 400,
            }}>
            <span>{ln.icon}</span>{ln.title}
          </button>
        ))}
      </div>

      {/* 当前视角内容 */}
      <div style={{ padding: '0.7rem 0.85rem', background: 'var(--bg-raised)' }}>
        <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap', marginBottom: '0.45rem' }}>
          {(lens.modules || []).map((m, i) => (
            <span key={i} style={{ fontSize: 'var(--text-2xs)', color: 'var(--text-faint)',
              padding: '1px 6px', border: '1px solid var(--border)', borderRadius: 'var(--r-sm)' }}>
              {m}
            </span>
          ))}
        </div>
        <div style={{ fontFamily: 'var(--font-serif)', fontSize: 'var(--text-base)', lineHeight: 1.9,
          color: 'var(--text-secondary)', margin: 0 }}><ReadableText text={lens.text} /></div>
      </div>

      <div style={{ marginTop: '0.5rem', fontSize: 'var(--text-2xs)', color: 'var(--text-faint)',
        fontFamily: 'var(--font-serif)' }}>
        以上按不同视角组织本次结果；请结合各项依据、成立条件与例外一并阅读。
      </div>
    </div>
  )
}

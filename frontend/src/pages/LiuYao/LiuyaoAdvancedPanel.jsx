/**
 * LiuyaoAdvancedPanel.jsx — 六爻高级特性面板
 *
 * 展示：
 *   1. 月卦身（《卜筮正宗》所载，与《增删卜易》分列）
 *   2. 世身旧法定位（原书批评，不参与主判断）
 *   3. 独发独静（动静格局）
 *   4. 化合/化冲/化进神/化退神
 */
import React from 'react'

const LEVEL_COLOR = {
  'auspicious_great': '#27ae60',
  'auspicious': '#16a085',
  'mixed': '#e67e22',
  'inauspicious': '#c0392b',
  'inauspicious_great': '#8b0000',
  'important': '#3498db',
  'warning': '#e67e22',
  'neutral': '#7f8c8d',
}

export default function LiuyaoAdvancedPanel({ result }) {
  if (!result) return null
  
  const guaShen = result.gua_shen
  const shiShen = result.shi_shen
  const dongJing = result.dong_jing_analysis
  const huaHeChong = result.hua_he_chong || []
  
  if (!guaShen && !shiShen && !dongJing && huaHeChong.length === 0) return null

  return (
    <div className="card" style={{ padding: '1rem 1.15rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        marginBottom: '0.8rem' }}>
        <div className="card-title" style={{ marginBottom: 0, color: '#9b59b6' }}>
          动变分析与学说对读
        </div>
        <div style={{ fontSize:'var(--text-2xs)', color: 'var(--text-faint)', fontStyle: 'italic',
          fontFamily: 'var(--font-serif)' }}>
          《增删卜易》《卜筮正宗》
        </div>
      </div>
      
      <div style={{ fontSize:'var(--text-xs)', color: 'var(--text-muted)', marginBottom: '0.85rem',
        fontFamily: 'var(--font-serif)', lineHeight: 1.7, padding: '0.5rem 0.7rem',
        background: 'rgba(155,89,182,0.06)', borderRadius: 'var(--r-sm)' }}>
        动变关系与用神、世应、日月条件合参。不同典籍对卦身、世身的取舍分开展示，不混作同一断法。
      </div>
      
      {dongJing && <DongJingCard dongJing={dongJing} />}
      {huaHeChong.length > 0 && <HuaHeChongCard items={huaHeChong} />}
      {(guaShen || shiShen) && <details>
        <summary>旧法位置与学说差异（不参与主判断）</summary>
        {guaShen?.adopted_for_judgment === false && <GuaShenCard guaShen={guaShen} />}
        {shiShen?.adopted_for_judgment === false && shiShen.position_in_chart && <ShiShenCard shiShen={shiShen} />}
        {(guaShen && guaShen.adopted_for_judgment !== false || shiShen && shiShen.adopted_for_judgment !== false) &&
          <p>此处为旧版记录，需重新排卦核对方法与出处；不沿用旧版卦身、世身判断。</p>}
      </details>}
    </div>
  )
}

function GuaShenCard({ guaShen }) {
  const inChart = guaShen.in_chart || {}
  const onChart = inChart.on_chart
  
  return (
    <SubCard
      title="月卦身 · 学说对读"
      color="#687c87"
      source={guaShen.source}
    >
      <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', marginBottom: '0.5rem',
        flexWrap: 'wrap' }}>
        <div style={{ padding: '0.5rem 0.85rem',
          background: '#687c8711',
          border: '1px solid #687c8766',
          borderRadius: 'var(--r-sm)' }}>
          <div style={{ fontSize:'var(--text-2xs)', color: 'var(--text-muted)' }}>卦身地支</div>
          <div style={{ fontSize:'var(--text-2xl)', fontWeight: 700,
            color: '#687c87',
            fontFamily: 'var(--font-display)' }}>
            {guaShen.zhi}
          </div>
        </div>
        <div style={{ fontSize:'var(--text-xs)', color: 'var(--text-secondary)',
          fontFamily: 'var(--font-serif)', lineHeight: 1.7, flex: 1, minWidth: '200px' }}>
          {guaShen.rule}（世爻 {guaShen.world_position} 爻 · {guaShen.world_yin_yang}）<br/>
          → 卦身 = <strong style={{ color: '#9b59b6' }}>{guaShen.zhi}</strong>
        </div>
      </div>
      
      <div style={{ padding: '0.55rem 0.75rem',
        background: 'rgba(155,89,182,0.06)',

        borderRadius: 'var(--r-sm)',
        fontSize:'var(--text-xs)', color: 'var(--text-secondary)',
        fontFamily: 'var(--font-serif)', lineHeight: 1.7 }}>
        {inChart.interpretation}
        <p>{guaShen.school_difference}</p>
        <a href="/knowledge?reviewed=bushi-yueguashen-1889">阅读本篇原文与版本说明</a>
        {onChart && inChart.positions && inChart.positions.length > 0 && (
          <div style={{ marginTop: '0.35rem', color: '#9b59b6', fontSize:'var(--text-xs)' }}>
            卦身在第 {inChart.positions.map(p => `${p.line}（${p.yao_name}爻）`).join('、')} 爻
          </div>
        )}
      </div>
    </SubCard>
  )
}

function ShiShenCard({ shiShen }) {
  return (
    <SubCard
      title="世身旧法 · 原书辨误"
      color="#687c87"
      source={shiShen.source}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '1rem',
        padding: '0.5rem 0.75rem', background: 'rgba(52,152,219,0.06)',
         borderRadius: 'var(--r-sm)',
        marginBottom: '0.4rem', flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span style={{ fontSize:'var(--text-2xs)', color: 'var(--text-muted)' }}>世爻</span>
          <span style={{ fontSize:'var(--text-lg)', fontWeight: 700, color: '#3498db',
            fontFamily: 'var(--font-display)' }}>
            {shiShen.world_zhi}
          </span>
          <span style={{ color: 'var(--text-faint)' }}>按旧法定位</span>
          <span style={{ fontSize:'var(--text-lg)', fontWeight: 700, color: '#16a085',
            fontFamily: 'var(--font-display)' }}>
            第 {shiShen.position_in_chart} 爻{shiShen.branch ? `（${shiShen.branch}）` : ''}
          </span>
        </div>
        
      </div>
      
      <div style={{ fontSize:'var(--text-xs)', color: 'var(--text-secondary)',
        fontFamily: 'var(--font-serif)', lineHeight: 1.75,
        padding: '0.4rem 0.65rem', background: 'rgba(52,152,219,0.04)',
        borderRadius: 'var(--r-sm)' }}>
        {shiShen.desc}
        <p><a href="/knowledge?reviewed=bushi-shishen-refutation-1889">阅读原书完整辨误</a></p>
      </div>
    </SubCard>
  )
}

function DongJingCard({ dongJing }) {
  const color = LEVEL_COLOR[dongJing.level] || '#7f8c8d'
  
  return (
    <SubCard
      title="动静分布"
      color={color}
      source={dongJing.source}
    >
      <div style={{ padding: '0.55rem 0.75rem',
        background: `${color}11`, 
        borderRadius: 'var(--r-sm)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline',
          marginBottom: '0.35rem', flexWrap: 'wrap', gap: '0.5rem' }}>
          <span style={{ fontSize:'var(--text-lg)', fontWeight: 700, color,
            fontFamily: 'var(--font-serif)' }}>
            {dongJing.type}
          </span>
          <span style={{ fontSize:'var(--text-2xs)', color: 'var(--text-faint)',
            fontFamily: 'var(--font-mono)' }}>
            动爻 {dongJing.moving_count} / 6
          </span>
        </div>
        <div style={{ fontSize:'var(--text-xs)', color: 'var(--text-secondary)',
          fontFamily: 'var(--font-serif)', lineHeight: 1.75, marginBottom: '0.35rem' }}>
          {dongJing.desc}
        </div>
        {dongJing.advice && (
          <div style={{ fontSize:'var(--text-xs)', color: '#d4a040',
            fontFamily: 'var(--font-serif)', fontStyle: 'italic' }}>
            ▸ 断法：{dongJing.advice}
          </div>
        )}
      </div>
    </SubCard>
  )
}

function HuaHeChongCard({ items }) {
  return (
    <SubCard
      title={`动爻化象（${items.length} 处）`}
      color="#d4a040"
      source="《增删卜易》六合、六冲、进退各章；结构与吉凶取用分开"
    >
      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
        {items.map((it, i) => {
          const c = LEVEL_COLOR[it.level] || '#7f8c8d'
          return (
            <div key={i} style={{ padding: '0.45rem 0.65rem',
              background: `${c}11`, 
              borderRadius: 'var(--r-sm)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline',
                marginBottom: '0.25rem', flexWrap: 'wrap', gap: '0.4rem' }}>
                <span style={{ fontSize:'var(--text-sm)', fontWeight: 700, color: c,
                  fontFamily: 'var(--font-serif)' }}>
                  第 {it.line} 爻 · {it.type}
                </span>
                <span style={{ fontSize:'var(--text-xs)', fontFamily: 'var(--font-display)',
                  color: 'var(--text-secondary)' }}>
                  {it.orig_zhi} → {it.changed_zhi}
                </span>
              </div>
              <div style={{ fontSize:'var(--text-xs)', color: 'var(--text-secondary)',
                fontFamily: 'var(--font-serif)', lineHeight: 1.65 }}>
                {it.desc}
                {(it.role_conditions || []).map((condition, index) => <div key={index} style={{ marginTop: '0.5rem' }}>
                  <strong>{condition.role}：{condition.status_label}</strong>
                  {condition.reasons?.length > 0 && <p>{condition.reasons.join('；')}</p>}
                  {condition.waiting?.length > 0 && <p>待核条件：{condition.waiting.join('；')}</p>}
                </div>)}
                {it.scope && <p>{it.scope}</p>}
              </div>
            </div>
          )
        })}
      </div>
    </SubCard>
  )
}

function SubCard({ title, color, source, children }) {
  return (
    <div style={{ marginBottom: '0.85rem',
      padding: '0.75rem 0.9rem', background: 'var(--bg-raised)',
      border: `1px solid ${color}33`, borderRadius: 'var(--r-md)' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline',
        marginBottom: '0.55rem', borderBottom: `1px dashed ${color}33`, paddingBottom: '0.3rem',
        gap: '0.5rem', flexWrap: 'wrap' }}>
        <span style={{ fontSize:'var(--text-sm)', fontWeight: 700, color,
          fontFamily: 'var(--font-serif)' }}>
          {title}
        </span>
        {source && (
          <span style={{ fontSize:'var(--text-2xs)', color: 'var(--text-faint)',
            fontStyle: 'italic', fontFamily: 'var(--font-serif)' }}>
            {source}
          </span>
        )}
      </div>
      {children}
    </div>
  )
}

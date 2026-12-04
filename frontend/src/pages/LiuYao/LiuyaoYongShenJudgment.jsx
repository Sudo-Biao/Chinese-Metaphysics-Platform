/*
 * LiuyaoYongShenJudgment — 用神落爻多维断
 * 现伏×旺衰×动静化象×空破墓×元神×忌神×世应 七维具体断 + 综合成败。
 * 数据源 data.yongshen_judgment（处理用神现/伏两态）。
 */
import React from 'react'

const POL_COLOR = { 利: '#27ae60', 害: '#c0392b', 中: 'var(--text-muted)' }
const LEVEL_COLOR = { auspicious: '#27ae60', inauspicious: '#c0392b', neutral: 'var(--accent)' }
const LEVEL_LABEL = { auspicious: '见助', inauspicious: '见制', neutral: '合参' }

export default function LiuyaoYongShenJudgment({ data }) {
  const j = data?.yongshen_judgment
  if (!j || !j.available) return null
  const lvColor = LEVEL_COLOR[j.verdict_level] || 'var(--accent)'

  return (
    <div className="card" style={{  }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline',
        flexWrap: 'wrap', gap: '0.4rem', marginBottom: '0.6rem' }}>
        <div className="card-title" style={{ margin: 0 }}>用神落爻 · 多维断</div>
        <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
          用神{j.yong_shen_name}（{j.present_state}）
        </span>
      </div>

      {/* 综合成败条 */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap',
        padding: '0.55rem 0.85rem', marginBottom: '0.7rem',
        background: j.verdict_level === 'neutral' ? 'var(--bg-subtle)' : `${lvColor}12` }}>
        <span style={{ fontFamily: 'var(--font-display)', fontWeight: 700, color: lvColor,
          fontSize: 'var(--text-sm)' }}>{LEVEL_LABEL[j.verdict_level] || ''}</span>
        <span style={{ fontFamily: 'var(--font-serif)', color: 'var(--text-secondary)',
          fontSize: 'var(--text-sm)', lineHeight: 1.7 }}>{j.verdict}</span>
      </div>

      {/* 七维 */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
        {(j.dimensions || []).map((d, i) => (
          <div key={i} style={{ display: 'flex', gap: '0.5rem', alignItems: 'flex-start',
            padding: '0.45rem 0.6rem', background: 'var(--bg-subtle)', borderRadius: 'var(--r-sm)' }}>
            <span style={{ flexShrink: 0, fontSize: 'var(--text-2xs)', fontWeight: 700,
              color: POL_COLOR[d.polarity] || 'var(--text-muted)', minWidth: '4.2em' }}>
              {d.dim}
            </span>
            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)',
              fontFamily: 'var(--font-serif)', lineHeight: 1.7 }}>{d.text}</span>
          </div>
        ))}
      </div>
      {j.decision_model?.hidden_emergence && <details style={{ marginTop:'.7rem' }}>
        <summary>飞伏六用、五不用的实际核对</summary>
        {['positive_conditions','adverse_conditions'].map(group => <div key={group}>
          <h4>{group === 'positive_conditions' ? '出伏扶助' : '飞伏制约'}</h4>
          {(j.decision_model.hidden_emergence[group] || []).map(row => <p key={row.rule_id}>
            {row.label}：{row.matched ? '命中' : '未命中'}{row.evidence?.filter(Boolean).length ? `（${row.evidence.filter(Boolean).join('；')}）` : ''}。
          </p>)}
        </div>)}
        <p>{j.decision_model.hidden_emergence.note}</p>
        <a href={j.decision_model.hidden_emergence.source?.scan_href} target="_blank" rel="noopener noreferrer">《增删卜易》影印底本 · PDF 110—111 页</a>
      </details>}
      {!!data.zonghe_duan?.role_candidates && <details style={{ marginTop:'.7rem' }}>
        <summary>各爻日墓、动墓、化墓与救应</summary>
        {Object.entries(data.zonghe_duan.role_candidates).map(([role, rows]) => <div key={role}>
          <h4>{role}</h4>
          {rows.map((row,index) => <p key={index}>第{row.position}爻{row.branch}：
            {row.tomb_conditions?.conditions?.length
              ? row.tomb_conditions.conditions.map(t => `${t.type}${t.branch}，${t.status_label}；扶助${t.support?.join('、') || '未见'}；冲墓${t.opened_by?.join('、') || '未见'}`).join('。')
              : '本次未见日墓、有效动墓及本爻化墓条件'}。</p>)}
        </div>)}
        <p>日墓、其他动爻墓与本爻化墓分列，不能把所有墓象都压成“冲墓即成”。</p>
      </details>}
    </div>
  )
}

/**
 * BaziTiaohouPanel.jsx — 调候用神 + 子平真诠格局成败救应面板
 *
 * 展示：
 *   1. 调候用神（《穷通宝鉴》— 主用神 + 辅用神是否到位）
 *   2. 格局成败救应（《子平真诠》— 8 大正格）
 */
import React from 'react'

const LEVEL_COLOR = {
  'auspicious_great': '#27ae60',
  'auspicious': '#16a085',
  'mixed': '#e67e22',
  'inauspicious': '#c0392b',
  'inauspicious_great': '#8b0000',
  'neutral': '#7f8c8d',
}

export default function BaziTiaohouPanel({ chart }) {
  if (!chart) return null
  
  const tiaohou = chart.tiaohou
  const geju = chart.geju_cheng_bai
  
  if (!tiaohou?.available && !geju?.available) return null

  return (
    <div className="card" style={{ padding: '1rem 1.15rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        marginBottom: '0.8rem' }}>
        <div className="card-title" style={{ marginBottom: 0, color: '#9b59b6' }}>
          📜 经典派深度分析
        </div>
        <div style={{ fontSize:'var(--text-2xs)', color: 'var(--text-faint)', fontStyle: 'italic',
          fontFamily: 'var(--font-serif)' }}>
          《穷通宝鉴》《子平真诠》
        </div>
      </div>
      
      {tiaohou?.available && <TiaohouCard tiaohou={tiaohou} />}
      {geju?.available && <GejuCard geju={geju} />}
    </div>
  )
}

function TiaohouCard({ tiaohou }) {
  const color = LEVEL_COLOR[tiaohou.level] || '#7f8c8d'
  
  return (
    <SubCard
      title="① 调候用神（《穷通宝鉴》）"
      color={color}
      source="《穷通宝鉴》"
    >
      <div style={{ padding: '0.55rem 0.7rem',
        background: `${color}11`,

        borderRadius: 'var(--r-sm)', marginBottom: '0.5rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline',
          flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.4rem' }}>
          <span style={{ fontSize:'var(--text-xs)', color: 'var(--text-muted)',
            fontFamily: 'var(--font-serif)' }}>
            {tiaohou.day_master}日主 · {tiaohou.month_zhi}月
          </span>
          <span style={{
            padding: '2px 10px', borderRadius: '10px',
            background: color, color: '#fff',
            fontSize:'var(--text-xs)', fontWeight: 700, fontFamily: 'var(--font-serif)',
          }}>
            {tiaohou.grade}
          </span>
        </div>
        
        {/* 用神三层 */}
        <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '0.5rem', flexWrap: 'wrap' }}>
          {tiaohou.primary && (
            <UserShenChip label="通论首用候选" stem={tiaohou.primary} inChart={tiaohou.primary_in_chart} />
          )}
          {tiaohou.secondary && (
            <UserShenChip label="辅用神" stem={tiaohou.secondary} inChart={tiaohou.secondary_in_chart} />
          )}
          {tiaohou.secondary2 && (
            <UserShenChip label="辅 2" stem={tiaohou.secondary2} inChart={tiaohou.secondary2_in_chart} />
          )}
        </div>
        
        <div style={{ fontSize:'var(--text-xs)', color: 'var(--text-secondary)',
          fontFamily: 'var(--font-serif)', lineHeight: 1.75, marginBottom: '0.35rem' }}>
          {tiaohou.verdict}
        </div>
        
        <div style={{ fontSize:'var(--text-2xs)', color: '#9b59b6',
          fontFamily: 'var(--font-serif)', fontStyle: 'italic',
          padding: '0.35rem 0.5rem', background: 'rgba(155,89,182,0.05)',
          borderRadius: '4px' }}>
          篇章对读说明：{tiaohou.desc}
        </div>
        
        {tiaohou.advice && (
          <div style={{ fontSize:'var(--text-xs)', color: '#d4a040', marginTop: '0.35rem',
            fontFamily: 'var(--font-serif)' }}>
            ▸ 合参提示：{tiaohou.advice}
          </div>
        )}
        {tiaohou.stem_locations && <details style={{ marginTop:'0.6rem', fontSize:'var(--text-xs)' }}>
          <summary>透干、藏支与原文条件</summary>
          <div style={{ overflowX:'auto' }}><table style={{ width:'100%', textAlign:'left' }}>
            <thead><tr><th>天干</th><th>透出位置</th><th>藏于地支</th></tr></thead>
            <tbody>{Object.entries(tiaohou.stem_locations).map(([stem, location]) => <tr key={stem}>
              <th scope="row">{stem}</th><td>{location.exposed.join('、') || '未透'}</td><td>{location.hidden.join('、') || '未藏'}</td>
            </tr>)}</tbody>
          </table></div>
          <h5 style={{ marginTop:'.8rem' }}>根位与受冲 · 不等同效力已定</h5>
          {Object.entries(tiaohou.stem_locations).filter(([,location]) => location.roots?.length).map(([stem,location]) =>
            <p key={stem}>{stem}：{location.roots.map(root => {
              const clashes = root.clashed_by?.map(other => `${other.pillar}支${other.branch}`).join('、')
              return `${root.pillar}支${root.branch}（${root.level}）${clashes ? `，与${clashes}有冲` : '，未列冲根结构'}；根气效力${root.effective == null ? '待合参' : root.effective ? '按当前条件判断有效' : '按当前条件判断受阻'}`
            }).join('。')}。</p>)}
          <p>有冲不直接等于拔根，没有冲也不直接等于已经得用。</p>
          {tiaohou.condition_checks?.map((check,index) => <p key={`${check.condition}-${index}`}>
            {check.condition}：{check.matched == null ? '尚待核实' : check.matched ? '结构符合' : '结构不符合'}。{check.scope}
          </p>)}
          {tiaohou.limitations?.map(note => <p key={note}>{note}</p>)}
          {tiaohou.source_chapter_id && <a href={`/knowledge?reviewed=${encodeURIComponent(tiaohou.source_chapter_id)}`}>阅读所据完整篇章与影印页 ↗</a>}
        </details>}
        {tiaohou.branch_routes?.length > 0 && <section style={{ marginTop:'1rem' }}>
          <h4>分支取用 · 不与通论混算</h4>
          {tiaohou.branch_routes.map(route => <details key={route.name} style={{ marginTop:'.6rem' }}>
            <summary>{route.name} · {route.matched == null ? '待核分界' : route.matched ? '前提命中' : '前提未齐'}</summary>
            {route.original && <blockquote>{route.original}</blockquote>}
            <p>{route.interpretation}</p>
            <p>此路候选：{route.candidate_stems.join('、')}。命中前提不代表本盘已经取用成立。</p>
            {route.unresolved_conditions?.length > 0 && <p>还需核对：{route.unresolved_conditions.join('；')}。</p>}
          </details>)}
        </section>}
        {tiaohou.branch_groups && <details style={{ marginTop:'1rem' }}>
          <summary>支局与合干 · 完整结构核对</summary>
          {tiaohou.branch_groups.map(group => <p key={group.name}>{group.name}（{group.branches.join('')}）：
            {group.complete ? '所需支齐，合化另核' : '缺' + group.missing.join('、')}。</p>)}
          {tiaohou.stem_combinations?.map((pair,i) => <p key={i}>{pair.pillars.join('、')}干{pair.stems}：
            {pair.adjacent ? '相邻' : '隔位'}，合绊与合化分开判断。</p>)}
        </details>}
        {tiaohou.chapter_context && <details style={{ marginTop:'1rem' }}>
          <summary>阅读完整{tiaohou.chapter_context.title} · 保留前后条件与命例</summary>
          <p>{tiaohou.chapter_context.status_label}。以下电子传本与上方已校影印页分别署源。</p>
          <div style={{ whiteSpace:'pre-wrap', lineHeight:1.9, maxHeight:'30rem', overflowY:'auto', padding:'.8rem', background:'var(--bg-secondary)' }}>
            {tiaohou.chapter_context.text}
          </div>
          <p>白话说明：{tiaohou.desc} 原文中的历史身份、疾病与富贵断语是文献内容，不直接等同此命盘的现实结论。</p>
          <a href={tiaohou.chapter_context.url} target="_blank" rel="noreferrer">核对固定版本原页面 ↗</a>
          <small style={{ display:'block' }}>{tiaohou.chapter_context.attribution} · {tiaohou.chapter_context.license}</small>
        </details>}
      </div>
    </SubCard>
  )
}

function UserShenChip({ label, stem, inChart }) {
  const present = inChart === true
  const color = present ? '#27ae60' : '#c0392b'
  return (
    <div style={{
      padding: '0.35rem 0.55rem',
      background: `${color}11`, border: `1.5px solid ${color}55`,
      borderRadius: 'var(--r-sm)',
      display: 'flex', alignItems: 'center', gap: '0.35rem',
    }}>
      <span style={{ fontSize:'var(--text-2xs)', color: 'var(--text-muted)',
        fontFamily: 'var(--font-serif)' }}>
        {label}
      </span>
      <span style={{ fontSize:'var(--text-lg)', fontWeight: 700, color,
        fontFamily: 'var(--font-display)' }}>
        {stem}
      </span>
      <span style={{ fontSize:'var(--text-2xs)', color: present ? '#27ae60' : '#c0392b' }}>
        {present ? '盘中有' : '未见'}
      </span>
    </div>
  )
}

function GejuCard({ geju }) {
  const checked = geju.condition_evaluation
  return (
    <SubCard
      title={`② 格局成败救应（${geju.pattern}）`}
      color="#3498db"
      source={geju.source || '《子平真诠·成败救应》'}
    >
      <div style={{ fontSize:'var(--text-xs)', color: 'var(--text-secondary)',
        fontFamily: 'var(--font-serif)', lineHeight: 1.7,
        padding: '0.5rem 0.7rem', background: 'rgba(52,152,219,0.06)',
         borderRadius: 'var(--r-sm)',
        marginBottom: '0.5rem' }}>
        <strong style={{ color: '#3498db' }}>总论：</strong>{geju["总论"]}
      </div>
      {checked?.available && <div className="classical-condition-review" style={{ fontSize: 'var(--text-xs)', lineHeight: 1.75, marginBottom: '0.8rem' }}>
        <strong>{checked.status}</strong>
        <p>{checked.interaction}</p>
        <details>
          <summary>逐项核对透藏结构与不同方法前提</summary>
          <ul>{Object.entries(checked.observed_inputs || {}).map(([name, value]) => <li key={name}>{name}：{value ? '盘中有此结构' : '未见此结构'}</li>)}</ul>
          {(checked.route_checks || []).map(route => <div key={route.route} style={{ marginBlock: '0.6rem' }}>
            <strong>{route.route} · {route.structural_candidate ? '有相关结构，未定成败' : '未齐所列结构'}</strong>
            <p>{route.requires}<br />{route.constraint}</p>
          </div>)}
          <ul>{(checked.limitations || []).map(note => <li key={note}>{note}</li>)}</ul>
        </details>
        {checked.reader_href?.startsWith('/knowledge?reviewed=') && <a href={checked.reader_href}>阅读所据完整篇章 →</a>}
      </div>}
      
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 220px), 1fr))',
        gap: '0.5rem', marginBottom: '0.5rem' }}>
        <div style={{ padding: '0.5rem 0.65rem', background: 'rgba(39,174,96,0.06)',
           borderRadius: 'var(--r-sm)' }}>
          <div style={{ fontSize:'var(--text-xs)', color: '#27ae60', fontWeight: 700, marginBottom: '0.3rem' }}>
            成格所需条件（非本盘已满足）
          </div>
          <ul style={{ margin: 0, paddingLeft: '1.1rem', fontSize:'var(--text-xs)',
            color: 'var(--text-secondary)', fontFamily: 'var(--font-serif)', lineHeight: 1.65 }}>
            {(geju["成格条件"] || []).map((c, i) => <li key={i}>{c}</li>)}
          </ul>
        </div>
        <div style={{ padding: '0.5rem 0.65rem', background: 'rgba(192,57,43,0.06)',
           borderRadius: 'var(--r-sm)' }}>
          <div style={{ fontSize:'var(--text-xs)', color: '#c0392b', fontWeight: 700, marginBottom: '0.3rem' }}>
            破格所需条件（须核前提）
          </div>
          <ul style={{ margin: 0, paddingLeft: '1.1rem', fontSize:'var(--text-xs)',
            color: 'var(--text-secondary)', fontFamily: 'var(--font-serif)', lineHeight: 1.65 }}>
            {(geju["破格条件"] || []).map((c, i) => <li key={i}>{c}</li>)}
          </ul>
        </div>
      </div>
      
      {geju["救应模式"] && geju["救应模式"].length > 0 && (
        <div style={{ padding: '0.5rem 0.65rem', background: 'rgba(212,160,64,0.06)',
           borderRadius: 'var(--r-sm)' }}>
          <div style={{ fontSize:'var(--text-xs)', color: '#d4a040', fontWeight: 700, marginBottom: '0.4rem' }}>
            救应路径（须核是否有效）
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
            {geju["救应模式"].map((r, i) => (
              <div key={i} style={{ fontSize:'var(--text-xs)', fontFamily: 'var(--font-serif)',
                color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                <span style={{ color: '#c0392b' }}>破：{r["破"]}</span>
                <span style={{ color: 'var(--text-faint)' }}> → </span>
                <span style={{ color: '#27ae60' }}>救：{r["救"]}</span>
                <div style={{ fontSize:'var(--text-2xs)', color: 'var(--text-faint)', marginTop: '2px' }}>
                  {r["desc"]}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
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

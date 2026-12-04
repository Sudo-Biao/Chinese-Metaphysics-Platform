import React, { useState } from 'react'
import { resultStatusLabel, resultFieldLabel } from '../../utils/resultLabels'

const LUOSHU_GRID = [4, 9, 2, 3, 5, 7, 8, 1, 6]
const GUA_TO_LUOSHU = { 坎:1, 坤:2, 震:3, 巽:4, 乾:6, 兑:7, 艮:8, 离:9 }
const NATURE_META = {
  neutral: { label:'逐项合参', tone:'is-neutral' },
  auspicious_great: { label:'传统片段偏吉', tone:'is-support' },
  auspicious: { label:'传统片段偏吉', tone:'is-support' },
  mixed: { label:'传统片段相参', tone:'is-neutral' },
  inauspicious: { label:'传统片段偏阻', tone:'is-opposing' },
  inauspicious_great: { label:'传统片段偏阻', tone:'is-opposing' },
}

function asList(value) {
  if (!value) return []
  return Array.isArray(value) ? value.filter(Boolean) : [value]
}

export default function XuankongCellDetail({ data, position, onSelect }) {
  const [localPos, setLocalPos] = useState(null)
  const selectedPos = position === undefined ? localPos : position
  const setSelectedPos = onSelect || setLocalPos
  if (!data?.combined) return null

  const sitting = GUA_TO_LUOSHU[data.sitting_gua]
  const facing = GUA_TO_LUOSHU[data.facing_gua]
  const judgments = data.palace_judgments || {}

  return (
    <section className="card xk-detail-card" aria-label="九宫双星条件判读">
      <div className="reasoning-card-title">
        <div>
          <span className="decision-kicker">双星汇宫</span>
          <h3>九宫条件判读</h3>
        </div>
        <span>点击宫位查看山向、时运、生克、形势与古文依据</span>
      </div>

      <div className="xk-palace-grid">
        {LUOSHU_GRID.map(pos => {
          const cell = data.combined[pos]
          if (!cell) return <span key={pos} />
          const judgment = judgments[pos]
          const meta = NATURE_META[judgment?.nature] || { label:'待判', tone:'is-neutral' }
          const active = selectedPos === pos
          return (
            <button key={pos} className={`xk-palace-cell ${meta.tone} ${active ? 'is-active' : ''}`}
              aria-pressed={active} onClick={() => setSelectedPos(active && !onSelect ? null : pos)}>
              <span>{cell.direction}</span>
              <strong>{cell.mountain} · {cell.facing}</strong>
              <small>{meta.label}</small>
              {(pos === sitting || pos === facing) && <em>{pos === sitting && pos === facing ? '坐与向' : pos === sitting ? '坐山' : '朝向'}</em>}
            </button>
          )
        })}
      </div>

      {data.combined[selectedPos] ? (
        <PalaceJudgment cell={data.combined[selectedPos]} judgment={judgments[selectedPos]} />
      ) : (
        <p className="xk-detail-empty">选择宫位展开实际计算与现场条件；不以双星名称直接推断健康、财富或家庭事件。</p>
      )}

      <div className="evidence-notice">
        <b>判读顺序</b>
        <span>宅盘与分析元运分别记录 → 山向主客与落宫生克 → 实际山水形势 → 用途与年星叠临 → 对照古文条件。</span>
      </div>
    </section>
  )
}

function PalaceJudgment({ cell, judgment }) {
  if (!judgment) {
    return (
      <div className="xk-judgment">
        <h4>{cell.direction} · 山{cell.mountain} 向{cell.facing} 运{cell.yun}</h4>
        <p>后端尚未返回此宫的版本化判语。前端不再用自带断语表补齐，以免把未校勘材料显示成古籍原文。</p>
      </div>
    )
  }
  const meta = NATURE_META[judgment.nature] || { label:'条件待判', tone:'is-neutral' }
  const missing = asList(judgment.missing_conditions)
  const limitations = asList(judgment.limitations)
  const source = judgment.source_claim || judgment.source

  return (
    <div className={`xk-judgment ${meta.tone}`}>
      <div className="xk-judgment-head">
        <div><small>{cell.direction} · 山{cell.mountain} 向{cell.facing} 运{cell.yun}</small><h4>{judgment.short || '组合候选'}</h4></div>
        <span>{meta.label}</span>
      </div>
      {judgment.detailed && <p>{judgment.detailed}</p>}
      {judgment.adjusted && <p className="xk-adjusted">时运校正：{judgment.adjusted}</p>}
      {judgment.reasoning_steps?.length > 0 && <div className="decision-columns">
        {judgment.reasoning_steps.map((step,index) => <div className="decision-list" key={index}>
          <b>{step.name}</b><p>{step.result}</p>
          {'matched' in step && <small>{step.matched === true ? '本项条件相合' : step.matched === false ? '本项条件不合' : '该项尚不能确定'}</small>}
        </div>)}
      </div>}
      {judgment.classical_conditions?.length > 0 && <div className="evidence-notice">
        <b>古文与白话解释</b>
        {judgment.classical_conditions.map((item,index) => <div key={index}>
          <blockquote>{item.source?.quote}</blockquote>
          <small>《{item.source?.work}》{item.source?.chapter} · {item.source?.verification}</small>
          <p>{item.explanation}</p>
        </div>)}
      </div>}

      <div className="decision-columns">
        {judgment.health && <BoundaryItem title="健康关联候选" text={judgment.health} />}
        {judgment.wealth && <BoundaryItem title="财务关联候选" text={judgment.wealth} />}
        {judgment.relationships && <BoundaryItem title="关系关联候选" text={judgment.relationships} />}
      </div>

      <div className="xk-source-status">
        <div><b>方法依据</b><span>{source || '未绑定'}</span></div>
        <div><b>来源状态</b><span>{resultStatusLabel(judgment.source_status)}</span></div>
        <div><b>结论状态</b><span>{resultStatusLabel(judgment.conclusion_status)}</span></div>
      </div>

      {(missing.length > 0 || limitations.length > 0) && (
        <details className="decision-details" open>
          <summary>缺失条件与使用限制</summary>
          {missing.length > 0 && <p>尚缺：{missing.map(resultFieldLabel).join('、')}</p>}
          {limitations.map((item, index) => <p key={index}>· {item}</p>)}
        </details>
      )}
    </div>
  )
}

function BoundaryItem({ title, text }) {
  return <div className="decision-list"><b>{title}</b><p>{text}</p></div>
}

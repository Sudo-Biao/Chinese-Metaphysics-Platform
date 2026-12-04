import React from 'react'
import './BaziChartGuide.css'

const ELEMENTS = ['木','火','土','金','水']
const COLORS = ['var(--wx-wood,#518566)','var(--wx-fire,#b7655a)','var(--wx-earth,#a38a56)','var(--wx-metal,#83868e)','var(--wx-water,#4d7896)']

// No canvas / hidden-element measurement. The numbers, labels and current
// period are readable with the disclosure closed on first render or at zoom.
export default function BaziChartGuide({chart}) {
  const counts = chart.life_aspects?.health?.wx_distribution
  const complete = ELEMENTS.every(e=>Number.isInteger(counts?.[e]) && counts[e]>=0)
  const fortune = chart.current_fortune || {}
  const all = fortune.periods?.length ? fortune.periods : chart.dayun || []
  const current = fortune.current_dayun
  const periods = all.length ? all : current ? [current] : []
  const max = complete ? Math.max(1,...ELEMENTS.map(e=>counts[e])) : 1
  return <div className="bz-chart-guide">
    <section><h3>五行分布</h3><p>四柱天干与各支藏干的出现次数</p>
      {complete ? <dl className="bz-element-rows">{ELEMENTS.map((e,i)=><div key={e}><dt>{e}</dt><dd>
        <span className="bz-element-track" aria-hidden="true"><i style={{width:(100*counts[e]/max)+'%',background:COLORS[i]}}/></span>
        <span>{counts[e]} 次</span></dd></div>)}</dl> :
        <p>本次记录未附五行计数，重新排盘可查看完整分布。</p>}</section>
    <section><h3>大运次序</h3><p>{all.length ? '按起运年份排列；交运年以实际交运时刻为界。' : current ? '这份旧记录只保存了当期大运；重排可查看完整次序。' : '本次记录未附大运，重新排盘可按出生资料计算。'}</p>
      {periods.length>0 && <ol className="bz-periods">{periods.map(p=>{
        const gz=p.ganzhi || p.tiangan+p.dizhi
        const active=current && p.start_year===current.start_year && gz===current.ganzhi
        return <li key={p.start_year+gz} aria-current={active?'step':undefined}>
          <span>{p.start_year} 起</span><strong>{gz}</strong><small>{active?'本期 · ':''}{p.dm_shishen || p.shishen}</small>
        </li>})}</ol>}
      {!current && fortune.time_status==='before_first_period' && <p>所查年份尚未进入首步大运。</p>}
      {!current && fortune.time_status==='outside_calculated_periods' && <p>所查年份在本表范围以外。</p>}
    </section>
  </div>
}

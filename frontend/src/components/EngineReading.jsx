import React from 'react'
import NarrationPanel from './NarrationPanel'
import SectionInterpretation from './UI/SectionInterpretation'
import './EngineReading.css'

/** One reading hierarchy for every calculation module; never rewrites source text. */
export default function EngineReading({ title, ms, fullData, module, companions, children }) {
  if (!ms || ms.available === false) return null
  return <section className="card engine-reading" aria-label={title}>
    <header className="engine-reading-heading"><h3 className="card-title">{title}</h3><span>本次计算的条件解读</span></header>
    <NarrationPanel ms={ms} fullData={fullData} module={module} companions={companions} />
    {children && <details className="engine-reading-details" open={!ms.answer?.available}>
      <summary>查看分项与完整汇总</summary>
      <div className="engine-reading-full">{children}</div>
    </details>}
    <SectionInterpretation title={title} module={module} data={fullData} />
  </section>
}

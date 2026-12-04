import React from 'react'
import ReasoningSynthesisCard from '../../components/UI/ReasoningSynthesisCard'

export default function YangzhaiSynthesis({ data }) {
  const synthesis = data?.zhaixiang_synthesis
  const sourceCase = data?.decision?.classical_case || synthesis?.decision?.classical_case
  return (
    <>
    <ReasoningSynthesisCard
      title="宅相条件综合"
      subtitle="门、主、灶与空间关系分层核验"
      subject={synthesis?.grade || ''}
      synthesis={synthesis}
      scoreNote="方位规则与空间关系是两层证据；未提供坐标、楼层、距离或可见性时，不得由方位分数推断现实结果。"
    />
    {sourceCase && <section className="card" aria-label="对应完整专条">
      <h3>对应完整专条 · {sourceCase.label}</h3>
      <p>{sourceCase.reason}</p>
      <p className="text-muted">{sourceCase.source_limit}</p>
      {sourceCase.source?.reader_href?.startsWith('/knowledge?reviewed=') &&
        <a href={sourceCase.source.reader_href}>阅读《{sourceCase.source.work}》{sourceCase.source.chapter} ↗</a>}
      <p className="text-muted">{sourceCase.scope}</p>
    </section>}
    </>
  )
}

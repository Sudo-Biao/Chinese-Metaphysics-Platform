import React from 'react'
import ReadableText from '../../components/UI/ReadableText'
import SectionInterpretation from '../../components/UI/SectionInterpretation'
import './LiuyaoReading.css'

export default function LiuyaoFullReading({ reading }) {
  if (!reading?.available) return null
  if (reading.source !== 'final_conditional_decision') return <div className="card"><p>这份历史断语尚未按最终条件合参更新，请重新排卦后查看。</p></div>
  const conclusion = reading.paragraphs.find(part => part.title === '结论')
  return <section className="card liuyao-full-reading" aria-label="本盘条件合参">
    <div className="card-title">断卦总论 · 答所问</div>
    <header>
      <p>所问：{reading.question || reading.topic || '综合'}</p>
      <h3>{reading.conclusion}</h3>
      <p>{reading.headline}</p>
    </header>
    {conclusion && <ReadableText text={conclusion.text} />}
    {reading.paragraphs.filter(part => part.title !== '结论').map((part, index) => <section key={index} className="liuyao-reading-section">
      <h4>{part.title}</h4><ReadableText text={part.text} />
    </section>)}
    <SectionInterpretation title="断卦总论 · 答所问" />
  </section>
}

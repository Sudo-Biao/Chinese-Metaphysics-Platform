import React from 'react'
import './LiuyaoReading.css'

export default function LiuyaoMethodSources({ readings }) {
  return <section className="card liuyao-method-sources" aria-label="应期与生克的完整篇章">
    <div className="card-title">回到原章 · 应期与生克</div>
    <p>{readings?.scope || '本份结果未附已核篇章定位，可在典籍库阅读全书；重新排卦后可查看对应篇章。'}</p>
    {readings?.available && <ul>{readings.items.map(item => <li key={item.title}>
      <a href={item.reader_href}>《{item.work_title}》· {item.title} →</a>
      <p>{item.note}</p>
    </li>)}</ul>}
  </section>
}

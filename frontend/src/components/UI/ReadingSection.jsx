import React from 'react'
import ReadableText from './ReadableText'
import './ReadingLayout.css'

/** Group adjacent same-title engine records; keep their order and every text. */
export function ReadingSections({ sections = [] }) {
  const groups=[]
  sections.forEach(section=>{
    const last=groups.at(-1)
    if(last && last.title===section.title && !last.originalItems && !section.items){
      if(!last.items)last.items=[{title:last.subject,text:last.text}]
      last.items.push({title:section.subject,text:section.text})
    }else groups.push({...section,originalItems:!!section.items})
  })
  return groups.map((section,index)=><ReadingSection key={index} section={section}/>)
}

/** Structure supplied by the engine wins; legacy prose remains fully readable. */
export default function ReadingSection({ section }) {
  if (!section) return null
  const items = section.items
  return <section className="reading-section">
    {section.title && <h4>{section.title}</h4>}
    {Array.isArray(items) && items.length > 0 ? <>
      {section.intro && <ReadableText text={section.intro} />}
      <ol className="reading-condition-steps">{items.map((item,index) => <li key={index}>
        {item.title && <header><strong>{item.title}</strong></header>}
        <ReadableText text={typeof item === 'string' ? item : item.text} />
      </li>)}</ol>
    </> : <>{section.subject && <p className="reading-section-subject">{section.subject}</p>}<ReadableText text={section.text} /></>}
  </section>
}

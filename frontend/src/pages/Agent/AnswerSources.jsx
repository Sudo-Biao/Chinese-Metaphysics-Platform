import { useUiCopy } from '../../i18n/useUiCopy'
import React from 'react'

// Only bind the current answer to chapter locators actually supplied by that
// run. A retrieval hit is not evidence that the published answer used it.
const localReader = href => typeof href==='string' && href.startsWith('/knowledge?') ? href : null
export function sourceGroups(evidence) {
  if(!evidence)return []
  const runs=Array.isArray(evidence.module_runs)?evidence.module_runs:[evidence]
  return runs.filter(Boolean).map(run=>{
    const citedIds=new Set(),linked=new Map(),read=new Map()
    const keyOf=s=>JSON.stringify([s.href,s.editionId,s.chapter,s.start,s.end,s.title])
    const remember=(map,source)=>{if(source?.title){const k=keyOf(source);if(!map.has(k))map.set(k,source)}}
    const verified=run.status==='completed' && run.verification?.status==='mechanical_checks_passed'
    const sources=Array.isArray(run.sources)?run.sources:[], byId=new Map(sources.map(s=>[s.id,s]))
    const row=(s,base={})=>({title:s.title||base.title,chapter:s.chapter||base.chapter,edition:s.edition_label||base.edition_label,
      editionId:s.edition_id||base.edition_id,href:localReader(s.reader_href)||localReader(base.reader_href),
      start:s.start_offset??base.start_offset,end:s.end_offset??base.end_offset})
    for(const c of verified && Array.isArray(run.claims)?run.claims:[]) {
      const exact=new Set()
      for(const ref of c.citations||[]){const sourceId=ref.source_id||ref.id,base=byId.get(sourceId);remember(linked,row(ref,base));exact.add(sourceId);citedIds.add(sourceId)}
      for(const id of [c.source_id,...(c.source_ids||[])].filter(Boolean)){citedIds.add(id);if(!exact.has(id)&&byId.has(id))remember(linked,row(byId.get(id)))}
    }
    for(const s of sources)if(!citedIds.has(s.id))remember(read,row(s))
    return {scope:run.workflow?.module_name||run.scope||'',used:[...linked.values()],available:[...read.values()]}
  })
}
function Entries({rows}) {
  const byEdition=new Map()
  for(const s of rows){
    const key=JSON.stringify([s.title,s.editionId||s.edition||''])
    if(!byEdition.has(key))byEdition.set(key,[])
    byEdition.get(key).push(s)
  }
  return <ul>{[...byEdition].map(([key,items])=>{
    const first=items[0],chapters=[...new Set(items.map(s=>s.chapter).filter(Boolean))]
    const header=<><strong>《{first.title}》</strong><small>{chapters.slice(0,2).join('、')||first.edition||'本次未返回篇章定位'}{chapters.length>2?' 等 '+chapters.length+' 篇':''}</small></>
    return <li key={key}>{first.href?<a href={first.href}>{header}</a>:header}
      {items.length>1&&<details className="qa-source-locations"><summary>核对 {items.length} 处定位</summary>
        {first.edition&&<small>{first.edition}</small>}
        <ol>{items.map((s,i)=>{
          const label=(s.chapter||'本篇')+(Number.isInteger(s.start)&&Number.isInteger(s.end)?' · 卷内字符 '+s.start+'–'+s.end:'')
          return <li key={i}>{s.href?<a href={s.href}>{label}</a>:label}</li>
        })}</ol>
      </details>}</li>
  })}</ul>
}
export default function AnswerSources({evidence,pending,id}) {
  const ui=useUiCopy()

  if(pending)return <aside id={id} tabIndex={-1} className="qa-source-rail" aria-label="本次回答的原典与阅读线索"><h3>{ui("原典出处")}</h3><p>正在整理本题的答文与篇章定位。</p></aside>
  const groups=sourceGroups(evidence),hasUsed=groups.some(g=>g.used.length),hasRead=groups.some(g=>g.available.length)
  return <aside id={id} tabIndex={-1} className="qa-source-rail" aria-label="本次回答的原典与阅读线索">
    <h3>{hasUsed?ui('原典依据'):hasRead?ui('阅读线索'):ui('原典出处')}</h3>
    {!hasUsed&&!hasRead&&<p>{ui("本次没有返回可定位的原典，不将这段答文当作古籍引文。")}</p>}
    {groups.map((g,i)=>(g.used.length>0||g.available.length>0)&&<section key={i}>
      {groups.length>1&&<h4>{g.scope||'分项阅读'}</h4>}
      {g.used.length>0&&<Entries rows={g.used}/>}
      {g.available.length>0&&(g.used.length?<details><summary>另有 {g.available.length} 处检索线索</summary><p>检索到的篇章，不等于本答采用的证据。</p><Entries rows={g.available}/></details>:
        <><p>这些篇章可供延伸阅读，不能据此认定答文已经得到支持。</p><Entries rows={g.available}/></>)}
    </section>)}
    <a className="qa-open-library" href="/knowledge?view=books">{ui("前往全本书库")}</a>
  </aside>
}

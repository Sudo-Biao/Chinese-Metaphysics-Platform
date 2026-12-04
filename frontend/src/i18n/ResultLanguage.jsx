import React,{createContext,useContext,useEffect,useMemo,useRef,useState,useSyncExternalStore} from 'react'
import {useSettingsStore} from '../store/settingsStore'
import {apiFetch,llmHeaders,readJsonResponse} from '../api/client'
import {catalogueText} from './catalogue.js'
import {useUiCopy} from './useUiCopy'
import {resultProse,resultQueue} from './resultProse.js'
const Ctx=createContext(null), idle=()=>undefined,noop=()=>()=>{}
export async function requestResultTexts(texts,target_locale,signal){
  const res=await apiFetch('/api/v1/i18n/result-segments',{method:'POST',signal,
    headers:{'Content-Type':'application/json',...llmHeaders(useSettingsStore.getState())},body:JSON.stringify({texts,target_locale})})
  const json=await readJsonResponse(res)
  if(!res.ok||!json.success||json.data?.target_locale!==target_locale){
    const error=Error('translation unavailable');error.integrity=json.detail?.code==='segment_integrity';throw error
  }
  return json.data.texts
}
export function ResultLanguageProvider({data,children}){
  const locale=useSettingsStore(s=>s.locale),enabled=useSettingsStore(s=>s.translationEnabled)
  const queue=useMemo(()=>data&&locale!=='zh-CN'?resultQueue(resultProse(data),locale,requestResultTexts):null,[data,locale])
  useEffect(()=>{queue?.start();return ()=>queue?.dispose()},[queue,enabled])
  const [original,setOriginal]=useState(null)
  const active=enabled&&original!==queue
  const ctx=useMemo(()=>queue?{queue,active,enabled,setOriginal,original}:null,[queue,active,enabled,original])
  return <Ctx.Provider value={ctx}>{children}</Ctx.Provider>
}
export function ResultLanguageTools(){
  const ctx=useContext(Ctx),ui=useUiCopy(),q=ctx?.queue
  const [expanded,setExpanded]=useState(false),[offset,setOffset]=useState(0)
  const failed=useSyncExternalStore(q?.subscribe||noop,q?.failed||idle,idle)
  if(!q||!q.allowed.size)return null
  const all=[...q.allowed],from=Math.min(offset,Math.max(0,Math.floor((all.length-1)/6)*6))
  return <aside className="result-language-tools" aria-label={ui('结果译文')}>
    <span role="status">{ui(!ctx.enabled?'动态翻译已关闭，显示中文原文。':failed?'翻译暂不可用，已保留中文':ctx.active?'译文只解释原结果，未经独立专业审核。':'中文原文与依据')}</span>
    {failed&&ctx.enabled&&<button type="button" onClick={()=>q.retry()}>{ui('重新翻译')}</button>}
    {ctx.enabled&&<button type="button" aria-pressed={!ctx.active} onClick={()=>ctx.setOriginal(ctx.active?q:null)}>{ui(ctx.active?'显示中文原文':'结果译文')}</button>}
    <details className="result-language-index" onToggle={e=>setExpanded(e.currentTarget.open)}><summary>{ui('释文目录')}</summary>
      {expanded&&<><ol start={from+1}>{all.slice(from,from+6).map(s=><li key={s}><ResultValue value={s}/></li>)}</ol>
        {all.length>6&&<nav><button type="button" disabled={!from} onClick={()=>setOffset(from-6)}>{ui('上一页')}</button>
          <span>{from+1}–{Math.min(from+6,all.length)} / {all.length}</span>
          <button type="button" disabled={from+6>=all.length} onClick={()=>setOffset(from+6)}>{ui('下一页')}</button></nav>}</>}
    </details>
  </aside>
}
// Only string values explicitly admitted by the result schema can reach a model.
// Identifiers, React nodes, record values, quotations and unknown fields pass through.
export function ResultValue({value,modern=false}){
  const ctx=useContext(Ctx)
  if(typeof value!=='string'||!ctx?.active||(!modern&&!ctx.queue.allowed.has(value)))return value??null
  const fixed=catalogueText(ctx.queue.locale,value)
  if(fixed)return <span lang={ctx.queue.locale} dir="auto">{fixed}</span>
  return <Requested value={value} queue={ctx.queue} modern={modern}/>
}
function Requested({value,queue,modern}){
  const ref=useRef(),item=useSyncExternalStore(queue.subscribe,()=>queue.read(value),idle)
  useEffect(()=>{
    if(modern&&value.trim()&&value.length<=3600)queue.allowed.add(value)
    const node=ref.current;if(!node)return
    if(typeof IntersectionObserver==='undefined'){queue.watch(value);return}
    const io=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){queue.watch(value);io.disconnect()}},{rootMargin:'220px'})
    io.observe(node);return ()=>io.disconnect()
  },[queue,value,modern])
  return <span ref={ref} data-result-translation={item?.state||'original'} lang={item?.state==='ready'?queue.locale:'zh-CN'} dir="auto">{item?.text||value}</span>
}

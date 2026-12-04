import React, { useEffect, useState, useCallback, useRef } from 'react'
import useDialogFocus from '../../hooks/useDialogFocus'
import PageState from '../../components/UI/PageState'
import { knowledgeApi } from '../../api/client'
import AiInterpretPanel from '../../components/UI/AiInterpretPanel'
import SectionInterpretation from '../../components/UI/SectionInterpretation'
import { DailyHeading, DailySpread, SourceSpread } from './DailyReading'
import { useDailyCopy } from '../../i18n/daily'
import { useSettingsStore } from '../../store/settingsStore'
import { ResultLanguageProvider,ResultLanguageTools,requestResultTexts } from '../../i18n/ResultLanguage'
import { renderDaybookPoster } from './daybookPoster'
import '../../styles/ritual-folio.css'
import './DailyGuardianPage.css'
import './Daybook.css'
import DIZHI_IMG from '../../assets/ruishou-portraits.json'

// Only registered, actually supplied artwork is requested. An empty manifest
// intentionally uses the text motif on screen and in sharing images.
function loadPortrait(src) {
  return new Promise(resolve=>{
    const img=new Image()
    const finish=value=>{clearTimeout(timer);img.onload=null;img.onerror=null;resolve(value)}
    const timer=setTimeout(()=>finish(null),1800)
    img.onload=()=>finish(img.naturalWidth&&img.naturalHeight?img:null)
    img.onerror=()=>finish(null)
    img.src=src
  })
}

const localDateString=()=>{
  const now=new Date()
  const y=now.getFullYear()
  const m=String(now.getMonth()+1).padStart(2,'0')
  const d=String(now.getDate()).padStart(2,'0')
  return [y,m,d].join('-')
}

export default function DailyGuardianPage(){
  const { ui,locale }=useDailyCopy()
  const translationEnabled=useSettingsStore(s=>s.translationEnabled)
  const [data,setData]=useState(null)
  const [loading,setLoading]=useState(true)
  const [dateStr,setDateStr]=useState(()=>{
    const requested=new URLSearchParams(window.location.search).get('date')||''
    const day=new Date(requested+'T12:00:00Z')
    return /^\d{4}-\d\d-\d\d$/.test(requested)&&Number.isFinite(day.getTime())&&day.toISOString().startsWith(requested+'T')?requested:localDateString()
  })
  const [shareUrl,setShareUrl]=useState(null)
  const [sourceDate,setSourceDate]=useState(null)
  const sourceTrigger=useRef(null),backButton=useRef(null),returnFocus=useRef(false)
  const [generating,setGenerating]=useState(false)
  const [error,setError]=useState('')
  const [reloadKey,setReloadKey]=useState(0)
  const [shareError,setShareError]=useState('')
  const lastToday=useRef(localDateString())
  const shareVersion=useRef(0)
  const generatingRef=useRef(false)

  // Default to today, auto-refresh every minute
  useEffect(()=>{
    const today=localDateString
    const timer=setInterval(()=>{
      const now=today()
      const previousToday=lastToday.current
      lastToday.current=now
      if(now!==previousToday)setDateStr(prev=>prev===previousToday?now:prev)
    },60000)
    return()=>clearInterval(timer)
  },[])

  // Load data whenever date changes
  useEffect(()=>{
    if(!dateStr)return
    let dead=false
    shareVersion.current++
    generatingRef.current=false
    setGenerating(false);setShareUrl(null);setShareError('')
    const load=async()=>{
      setLoading(true);setError('');setData(null)
      try {
        const r=await knowledgeApi.dailyGuardian(dateStr)
        if(!dead){setData(r)}
      } catch (e) {
        if(!dead){setData(null);setError(e?.message || '每日历注服务暂不可用')}
      } finally {
        if(!dead)setLoading(false)
      }
    }
    void load()
    const jobVersion=shareVersion
    return()=>{dead=true;jobVersion.current++}
  },[dateStr,reloadKey])

  // Share image
  useEffect(()=>{shareVersion.current++;generatingRef.current=false;setGenerating(false);setShareUrl(null);setShareError('')},[locale,translationEnabled])
  const genShare=useCallback(async ()=>{
    if(!data||generatingRef.current)return
    generatingRef.current=true
    const version=++shareVersion.current
    setGenerating(true);setShareError('')
    try {
      const ruishouFile=DIZHI_IMG[data.day_zhi]
      const [portrait]=await Promise.all([ruishouFile?loadPortrait('/ruishou/'+ruishouFile):null,document.fonts?.ready])
      if(version!==shareVersion.current)return
      const texts=[data.assessment?.statement,data.officer?.detail].filter(x=>typeof x==='string'&&x.trim())
      let derivatives={},notice=''
      if(locale!=='zh-CN'&&texts.length){
        if(!translationEnabled)notice='动态翻译已关闭，显示中文原文。'
        else try {const rows=await requestResultTexts(texts,locale);derivatives=Object.fromEntries(texts.map((v,i)=>[v,rows[i]]))}
          catch {notice='翻译暂不可用，已保留中文'}
      }
      if(version!==shareVersion.current)return
      const canvas=renderDaybookPoster(data,portrait,{ui,locale,derivatives,notice})
      const url=canvas.toDataURL('image/png')
      if(!url.startsWith('data:image/png;'))throw Error('浏览器未能导出完整图像')
      if(version===shareVersion.current)setShareUrl(url)
    } catch {
      if(version===shareVersion.current)setShareError('分享图暂未生成，请重试。日课正文不受影响。')
    } finally {
      if(version===shareVersion.current){generatingRef.current=false;setGenerating(false)}
    }
  },[data,ui,locale,translationEnabled])

  const d=data?.date===dateStr?data:null
  const source=Boolean(d&&sourceDate===dateStr)
  useEffect(()=>{
    if(!returnFocus.current)return
    returnFocus.current=false
    if(source){backButton.current?.focus({preventScroll:true});window.scrollTo({top:0,behavior:'instant'})}
    else sourceTrigger.current?.focus()
  },[source])
  function changeDate(value) {
    returnFocus.current=false;setSourceDate(null);setDateStr(value)
    const url=new URL(window.location.href)
    if(value===localDateString())url.searchParams.delete('date');else url.searchParams.set('date',value)
    window.history.replaceState(window.history.state,'',url.pathname+url.search+url.hash)
  }
  return <div className="ritual-folio daily-guardian-page" data-daybook={source?'source':'overview'}><div className="rf-desk">
    <div className="rf-main-spread">
      <DailyHeading date={dateStr} today={localDateString()} selectDate={changeDate} share={genShare}
        disabled={generating||loading||!d} busy={generating} source={source} backRef={backButton}
        back={()=>{returnFocus.current=true;setSourceDate(null)}}/>
      {shareError&&<p className="daily-share-error" role="alert">{shareError}</p>}
      {loading ? <PageState title="正在计算日课" loading>{dateStr} · 读取项目内历法、规则与读经篇章。</PageState>
        : !d ? <PageState title="每日历注暂未载入" alert onRetry={()=>setReloadKey(v=>v+1)}>{error||'计算服务没有返回所选日期的数据。可重试或选择其他日期。'}</PageState>
        : <ResultLanguageProvider data={d}><div hidden={source}><DailySpread key={dateStr} d={d} linkRef={sourceTrigger} showSource={()=>{returnFocus.current=true;setSourceDate(dateStr)}}/></div>
          {source&&<SourceSpread d={d} back={()=>{returnFocus.current=true;setSourceDate(null)}}/>}<ResultLanguageTools/></ResultLanguageProvider>}
    </div>
    {d&&<section className="folio-supplement" data-type-scope="editorial" aria-label={ui('读经与历注解读')}>
      <h2>{ui('读经与历注解读')}</h2>
      <SectionInterpretation module="daily" data={d} title="今日历法、节气与建除记录"/>
      <SectionInterpretation module="daily" data={d} title="今日宜忌、神煞与适用条件"/>
      {d.classical_reading&&<SectionInterpretation module="daily" data={d} title={'循序读经：'+d.classical_reading.title+'·'+d.classical_reading.chapter}/>}
      <AiInterpretPanel module="daily" data={d} disabled={loading} extraContext="本地日课的历法与周易读章；每日选章不是对个人祸福的断言"/>
    </section>}
    {shareUrl&&d&&<DailyShareDialog url={shareUrl} date={d.date} onClose={()=>setShareUrl(null)}/>}
  </div></div>
}
function DailyShareDialog({url,date,onClose}){
  const {ui}=useDailyCopy()
  const [zoom,setZoom]=useState(false)
  const ref=useRef(null)
  useDialogFocus(ref,onClose)
  return <div className="daily-share-backdrop" onClick={e=>{if(e.target===e.currentTarget)onClose()}}>
    <section className="daily-share-dialog daybook-share-proof" ref={ref} role="dialog" aria-modal="true" aria-labelledby="daybook-proof-name" tabIndex={-1}>
      <header><div><h2 id="daybook-proof-name">{ui('日课分享图')}</h2><time dateTime={date}>{date}</time></div>
        <div className="daily-share-actions"><button type="button" aria-pressed={zoom} onClick={()=>setZoom(v=>!v)}>{ui('放大阅读')}</button>
          <a href={url} download={`每日守护_${date}.png`}>{ui('下载分享图')}</a><button type="button" onClick={onClose}>{ui('关闭')}</button></div>
      </header><div className="daybook-proof-scroll" role="region" aria-label={ui('分享图预览')} tabIndex={0} data-zoom={zoom}>
        <img src={url} alt={date+' · '+ui('日课分享图')} />
      </div>
    </section>
  </div>
}


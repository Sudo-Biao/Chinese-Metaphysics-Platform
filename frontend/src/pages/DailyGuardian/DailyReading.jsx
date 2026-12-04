import React, { useRef, useState } from 'react'
import { useDailyCopy } from '../../i18n/daily'
import { ResultValue } from '../../i18n/ResultLanguage'
import { folioDate } from '../../utils/folioDate'
import DIZHI_IMG from '../../assets/ruishou-portraits.json'
import { adjacentDay, BRANCHES, dialLabels, dialMarks } from './daybookDial'

const list = v => Array.isArray(v) ? v : []
const joined = v => list(v).join('、') || '未载'
const isRestricted = v => list(v).some(s=>['诸事不宜','诸事不宜。'].includes(s))
const hrefFor = r=>'/knowledge?'+new URLSearchParams({edition:r.edition_id,unit:r.unit_key})

export function DailyHeading({date,selectDate,today,share,disabled,busy,source,back,backRef}) {
  const {ui}=useDailyCopy()
  if(source)return <header className="rf-daily-head"><div><h1 id="daily-title">{ui('日课')}</h1><span className="rf-trail">{ui('原条与当日条件')}</span></div>
    <button type="button" ref={backRef} className="folio-action" onClick={back}><i aria-hidden="true">← </i>{ui('返回日课')}</button></header>
  const previous=adjacentDay(date,-1), next=adjacentDay(date,1)
  return <header className="rf-daily-head daybook-head">
    <div className="daybook-heading"><h1 id="daily-title">{ui('日课')}</h1><p>{ui('读今日历注，循次读经。')}</p></div>
    <div className="daybook-tools"><div className="daybook-date-tools"><div className="daybook-pager" role="group" aria-label={ui('翻阅日课')}>
      <button type="button" disabled={!previous} aria-label={ui('前一日')} onClick={()=>selectDate(previous)}><span className="daybook-pager-wide">{ui('前一日')}</span><span className="daybook-pager-compact">{ui('前日')}</span></button>
      <label className="rf-date-select" title={ui('日课日期')}><time dateTime={date}>{date}</time><svg aria-hidden="true" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.45"><rect x="3" y="4.5" width="14" height="12.5" rx="2"/><path d="M6.5 2.5v4m7-4v4M3 9h14"/></svg>
        <input type="date" aria-label={ui('日课日期')} value={date} onChange={e=>{if(e.target.value&&e.target.validity.valid)selectDate(e.target.value)}}
          onClick={e=>{try{e.currentTarget.showPicker?.()}catch{/* Native keyboard/date entry remains available. */}}}/></label>
      <button type="button" disabled={!next} aria-label={ui('后一日')} onClick={()=>selectDate(next)}><span className="daybook-pager-wide">{ui('后一日')}</span><span className="daybook-pager-compact">{ui('次日')}</span></button></div>
      <button type="button" className="folio-action rf-today" disabled={date===today} onClick={()=>selectDate(today)}>{ui('今日')}</button>
    </div><button type="button" className="folio-action daily-guardian-share" disabled={disabled} onClick={share}>{ui(busy?'生成中…':'生成分享图')}</button></div>
  </header>
}

function initialHour(d,now=new Date()) {
  const rows=list(d.hours)
  const parts=Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',hourCycle:'h23'}).formatToParts(now).map(p=>[p.type,p.value]))
  const hr=Number(parts.hour)
  if ([parts.year,parts.month,parts.day].join('-')===d.date && hr<23) return Math.min(rows.length-1,Math.floor((hr+1)/2))
  // Browsing a different day is not a live clock. Prefer an informative sample.
  const idx=rows.findIndex(h=>h.tianshen_type==='黄道'&&isRestricted(h.ji))
  return idx>=0?idx:0
}

function Hours({d,ui}) {
  const rows=list(d.hours),[chosen,setHour]=useState(()=>initialHour(d)), h=rows[chosen]
  const all=useRef(null)
  const keyNav = (e,i)=>{
    const next=({ArrowRight:i+1,ArrowLeft:i-1,Home:0,End:rows.length-1})[e.key]
    if(next==null)return
    e.preventDefault();const n=(next+rows.length)%rows.length;setHour(n);all.current.children[n]?.focus()
  }
  let note='此处为该时辰的记录，不替代全日宜忌。'
  if(h?.shichen==='子')note='子时跨午夜：本条取所选日 00:00，属前日 23 时至本日 01 时，不代表所选日的晚子时。'
  else if(h?.tianshen_type==='黄道'&&isRestricted(h.ji))note='时神虽记为黄道，此时历注仍列「诸事不宜」。两项分别呈现。'
  return <section className="rf-hour-section"><header><h2>{ui('十二时辰')}</h2><span>{ui('选择时辰，查看该时历注')}</span></header>
    <div className="rf-hours" role="group" aria-label={ui('十二时辰')} ref={all}>{rows.map((v,i)=><button key={v.shichen} type="button" aria-label={v.shichen+'时 '+v.hours} aria-controls="rf-hour-result" aria-pressed={i===chosen} onKeyDown={e=>keyNav(e,i)} onClick={()=>setHour(i)}>{v.shichen}</button>)}</div>
    <div id="rf-hour-result" className="rf-hour-reading" role="status" aria-live="polite" aria-atomic="true">{h?<>
      <div className="rf-hour-heading"><strong>{h.shichen}时</strong><span>{h.hours?.replace('-','–')} 时　·　{h.ganzhi||'未载'}</span><span>{[h.tianshen,h.tianshen_type].filter(Boolean).join(' · ')}</span></div>
      {h.calculation_error?<p>该时辰暂未算出，不能将缺项当作没有禁忌。</p>:<><div className="rf-hour-facts"><p><b>{ui('时宜')}</b><span>{list(h.yi).map(ui).join(' · ')||ui('未载')}</span></p><p><b>{ui('时忌')}</b><span>{list(h.ji).map(ui).join(' · ')||ui('未载')}</span></p></div><p className="rf-dim">{ui(note)}</p></>}
    </>:<p>所选日期没有可核对的时辰记录。</p>}</div>
  </section>
}

function CalendarDetails({d,ui}) {
  const prev=d.jieqi?.prev,next=d.jieqi?.next
  const facts=[['节气交接',[prev,next].filter(Boolean).map(s=>s.date+' '+s.name).join('　／　')],['星宿',d.xingxiu?.name&&[d.xingxiu.name+'宿',d.xingxiu.luck].filter(Boolean).join(' · ')],
    ['吉神',joined(d.jishen)],['凶煞',joined(d.xiongsha)],['冲与空亡',[d.chong&&'冲'+d.chong,d.xunkong&&'空亡'+d.xunkong].filter(Boolean).join('，')],
    ['纳音',d.nayin&&[d.nayin.year,d.nayin.month,d.nayin.day].filter(Boolean).join('、')],['方位',Object.entries(d.positions||{}).map(([k,v])=>k+'：'+v).join('　')],['彭祖百忌',d.pengzu]]
  return <details className="rf-disclosure"><summary>{ui('更多历注')}<small>{ui('星宿、神煞、方位与交节')}</small></summary>
    <dl>{facts.filter(([,v])=>v).map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
    <details className="rf-optional"><summary>历法来源与判断边界</summary><p>{d.assessment?.statement}</p><p>{d.officer?.detail}</p><p>{d.officer?.scope}</p><p>{d.provenance?.calendar_engine}　{d.provenance?.network_used===false?'历注取自项目本地，不调用网络黄历。':''}</p></details>
  </details>
}

function Activities({title,items,negative,activity,ui}) {
  const rows=list(items)
  return <section className={'rf-activity '+(negative?'is-ji':'is-yi')}><header><h2>{ui(title)}</h2><span>{rows.length} {ui('项')}</span></header>
    {rows.length ? <ul>{rows.map((item,i)=><li key={i} title={item} className={[item===activity?'pivot':'',/^(?:诸事不宜|諸事不宜|[余餘馀]事[勿不]取)[。！]?$/.test(item)?'is-limit':''].filter(Boolean).join(' ')||undefined}>{ui(item)}</li>)}</ul> : <p>{ui('本栏未载。')}</p>}</section>
}

function Reading({r,ui}) {
  const ref=useRef(null),[open,setOpen]=useState(false)
  if(!r)return <section className="rf-reading"><h2>{ui('循序读经')}</h2><p>所选日期暂无可定位的本地读章。</p></section>
  const guide=r.reading_guide, name=guide?.name||r.chapter
  return <section className="rf-reading"><div className="rf-sub-line"><p className="rf-eyebrow">{ui('循序读经')}</p><small>{ui('轮读')} {r.schedule_index} / {r.schedule_length}</small></div>
    <h2>《{r.title}》 · {name}</h2>{guide?.excerpt&&<blockquote translate="no" lang="zh-Hant">{guide.excerpt}</blockquote>}
    <p>{guide?.plain?<><b>{ui('白话')}</b>　<ResultValue value={guide.plain} modern/></>:<ResultValue value={r.note} modern/>}</p>
    <button type="button" className="folio-link" aria-haspopup="dialog" onClick={()=>{setOpen(true);ref.current?.showModal()}}>{ui('读本篇经传')} <i aria-hidden="true">↗</i></button>
    <dialog ref={ref} className="folio-dialog" aria-labelledby="rf-chapter-title" onClose={()=>setOpen(false)}>
      <div className="folio-dialog-head"><h2 id="rf-chapter-title">《{r.title}》 · {name}</h2><button onClick={()=>ref.current.close()}>{ui('关闭')}</button></div>
      {open&&<div className="rf-dialog-body"><p className="rf-dim">底本：{r.edition_label}　／　{r.chapter}。{guide?.scope}</p>
        <div className="rf-original-text" lang="zh-Hant" translate="no">{(r.text_original||'').trim().split(/\n\s*\n/).map((part,i)=><p key={i}>{part.replace(/\s*\n\s*/g,'')}</p>)}</div>
        {r.next_offset!=null&&<p>此处为本篇首段，后续请在整书中续读。</p>}<p className="rf-dim">{r.attribution}　{r.license}</p><a className="rf-book-link" href={hrefFor(r)}>{ui('前往全本书库阅读')}</a></div>}
    </dialog></section>
}

// Lead with the dated page of the almanac. A missing fact is never a judgement.
function CalendarLeaf({d,ui,locale}) {
  const stems=[['年',d.year_gz],['月',d.month_gz],['日',d.day_gz]].filter(([,v])=>v)
  const nayin=[d.nayin?.year,d.nayin?.month,d.nayin?.day].filter(Boolean)
  const caption=d.caption?.text||d.poem
  return <section className="daybook-leaf" aria-labelledby="daybook-lunar">
    <div className="daybook-leaf-main"><div className="daybook-date">
      <time dateTime={d.date}>{folioDate(d.date,locale)}</time>
      <div className="daybook-lunar-line"><h2 id="daybook-lunar">{d.lunar||ui('农历未载')}</h2><span>{ui('农历')}</span></div>
      {stems.length>0&&<p className="daybook-stems">{stems.map(([unit,v])=><span key={unit}>{v}{unit}</span>)}</p>}
      {nayin.length>0&&<div className="daybook-nayin"><small>{ui('纳音')}</small>{nayin.map((v,i)=><span key={i}>{v}</span>)}</div>}
    </div>{(d.assessment?.label||d.assessment?.statement)&&<aside className="daybook-scope">
      {d.assessment.label&&<strong>{d.assessment.label}</strong>}{d.assessment.statement&&<p>{d.assessment.statement}</p>}
    </aside>}</div>
    {caption&&<div className="daybook-caption"><q>{caption}</q><small>{d.caption?.source||ui('项目题签')}</small></div>}
  </section>
}

function DayIndicators({d,ui}) {
  const facts=[
    ['节气时段',d.jieqi?.current||d.jieqi?.prev?.name,d.jieqi?.next?.name?ui('下一节气')+' · '+d.jieqi.next.name:null],
    ['建除',d.officer?.name&&d.officer.name+'日',d.officer?.nature],
    ['值日天神',d.tianshen?.name,d.tianshen?.type],
    ['星宿',d.xingxiu?.name&&d.xingxiu.name+'宿',d.xingxiu?.luck],
  ]
  return <dl className="rf-date-band daybook-indicators">{facts.map(([k,v,detail])=><div key={k}><dt>{ui(k)}</dt><dd><strong>{v||ui('未载')}</strong>{detail&&<small>{detail}</small>}</dd></div>)}</dl>
}

function DayEmblem({d,ui}) {
  const [failed,setFailed]=useState(false),image=DIZHI_IMG[d.day_zhi]
  const branch=BRANCHES.includes(d.day_zhi)?d.day_zhi:null
  if(!branch&&!d.ruishou&&!image)return null
  return <figure className="daybook-emblem">
    {image&&!failed?<img className="daybook-portrait" src={'/ruishou/'+image} alt={d.ruishou||''} onError={()=>setFailed(true)}/>:branch&&
      <svg className="daybook-dial" viewBox="0 0 160 160" role="img" aria-label={ui('日支')+'：'+branch}>
        <g fill="none" className="daybook-dial-lines"><circle cx="80" cy="80" r="76"/><circle cx="80" cy="80" r="66"/><circle cx="80" cy="80" r="40"/>
          {dialMarks.map(({start,end,major},i)=><line key={i} x1={start[0]} y1={start[1]} x2={end[0]} y2={end[1]} opacity={major?1:.55}/>)}</g>
        {dialLabels.map(({branch:b,at:[x,y],pointer})=><g key={b} data-current={b===branch||undefined}>{b===branch&&<><circle cx={x} cy={y} r="9" className="daybook-dial-highlight"/><circle cx={pointer[0]} cy={pointer[1]} r="2" className="daybook-dial-pointer"/></>}
          <text x={x} y={y} dy=".35em" textAnchor="middle" className="daybook-dial-label">{b}</text></g>)}
        <text x="80" y="84" textAnchor="middle" className="daybook-dial-center">{branch}</text>
        <text x="80" y="102" textAnchor="middle" className="daybook-dial-key">{ui('日支')}</text>
      </svg>}
    <figcaption>{d.ruishou&&<strong>{d.ruishou}</strong>}{d.ruishou&&<small>{ui('项目编辑意象，不作宜忌依据。')}</small>}</figcaption></figure>
}

export function DailySpread({d,showSource,linkRef}) {
  const {ui,locale}=useDailyCopy(), c=d.activity_comparison
  const delta=list(d.yi).length-list(d.ji).length
  return <div className="daybook-edition"><div className="daybook-frontispiece"><CalendarLeaf d={d} ui={ui} locale={locale}/><DayEmblem d={d} ui={ui}/></div>
  <div className="rf-day-columns daily-guardian-layout daybook-columns"><div className="rf-left-reading">
    <DayIndicators d={d} ui={ui}/>
    <div className="rf-activities" data-longer={delta>=8?'yi':delta<=-8?'ji':undefined}><Activities title="宜" items={d.yi} activity={c?.activity} ui={ui}/><Activities title="忌" items={d.ji} negative activity={c?.activity} ui={ui}/></div>
    <Hours d={d} ui={ui}/><CalendarDetails d={d} ui={ui}/>
  </div><aside className="rf-right-reading">
    <section className="rf-case"><p className="rf-eyebrow">{ui('用事对读')}</p>
    <h2>{c?.available?<ResultValue value={c.headline} modern/>:ui('这一天的建除，应当怎样读？')}</h2><p>{c?.available?<ResultValue value={c.summary} modern/>:d.officer?.detail?<ResultValue value={d.officer.detail} modern/>:ui('当前没有可核对的用事专条。日层与时层分别阅读，不从缺项推断宜忌。')}</p>
    {!!(c?.available||d.officer?.source_context?.sections?.length)&&<button type="button" ref={linkRef} className="folio-link" onClick={showSource}>{ui('对照原条与当日条件')} <i aria-hidden="true">→</i></button>}</section>
    <Reading r={d.classical_reading} ui={ui}/>
    {d.xingxiu?.song&&<details className="daybook-verse"><summary>{d.xingxiu.name}{ui('宿歌诀')}</summary><p translate="no">{d.xingxiu.song}</p></details>}
    <p className="rf-scope-note">当日历注据项目本地历法生成；读经按日期轮排。二者不合成个人吉凶分数。</p>
  </aside></div></div>
}

function Passage({s,open,heading,ui}) {
  const pages=list(s.page_locators).map(v=>v.split('-').at(-1)).join('、')
  const chapter=s.unit_key?.includes('_011')?'卷十一':'卷十'
  return <details className="rf-passage" open={open||undefined}><summary>{heading||s.heading}</summary>
    <pre lang="zh-Hant" translate="no">{s.original?.trim()}</pre>
    <small>底本位置：{chapter}{pages?' · '+pages:' · 本段无可核叶码'}　{s.reader_href&&<a href={s.reader_href}>{ui('打开书库原文')}</a>}</small>
  </details>
}

export function SourceSpread({d,back}) {
  const {ui,locale}=useDailyCopy(),c=d.activity_comparison, verified=c?.available===true
  const officer=d.officer?.name||'',sections=list(c?.sources?.officer?.sections||d.officer?.source_context?.sections)
  const states={listed_yi:'开市在「宜」项',listed_ji:'开市在「忌」项',listed_both:'宜、忌两栏均见开市',restricted:'没有明列开市，另有限制语',not_listed:'两栏未明列开市'}
  const compConditions=[...list(c?.concurrent?.against),...list(c?.concurrent?.support)].map(x=>x.name)
  const layerName=({listed_ji:'日忌',listed_yi:'日宜'})[c?.calendar?.state]||'历注'
  return <><div className="rf-source-intro"><p className="rf-eyebrow">{ui('用事对读')}{verified?'　／　'+c.activity:''}</p>
    <h2>{officer}日通条与当天{layerName}，放在一起读。</h2><p>{folioDate(d.date,locale,false)} · {d.month_gz}月 · {d.day_gz}日</p></div>
    <div className="rf-source-cols"><div className="rf-source-book"><div className="rf-sub-line"><h3>《钦定协纪辨方书》</h3><span>卷十 · 宜忌</span></div>
      {sections.map((s,i)=><Passage key={s.start_offset??i} s={s} open={i===0} ui={ui} heading={officer==='满'&&s.heading?.startsWith('滿日')?(s.heading.includes('天巫')?'满日 · 所宜与按语':s.heading.includes('天狗')?'满日 · 所忌与例外':s.heading):s.heading}/>)}
      {c?.sources?.activity&&<Passage s={c.sources.activity} ui={ui} heading={'卷十一 · 用事 · '+c.sources.activity.heading}/>}
      <p className="rf-edition-note">底本定位：四库全书本电子转录。这里可核对连续条文及按语，未标作已逐字影印校勘。</p></div>
    <div className="rf-source-reading"><p className="rf-eyebrow">{ui('现代白话')}</p><h3>{ui('先分清两种记录')}</h3><p>{verified?c.summary:d.officer?.detail}</p>
      <div className="rf-evidence-pair"><div><span>{ui('本日历注')}</span><strong>{verified?states[c.calendar?.state]:officer+'日'}</strong></div>
        <div><span>{ui('本例条件')}</span><strong>{[d.officer?.month_branch&&d.officer.month_branch+'月',...compConditions].filter(Boolean).join(' · ')||'未列'}</strong></div></div>
      <h3>{ui('能解释到哪一步？')}</h3><p>{c?.limitation||d.officer?.scope||'不从建除日名直接推断具体用事。'}</p>
      <button className="folio-link" onClick={back}>{ui('回看当日完整宜忌')} <i aria-hidden="true">→</i></button>
      {compConditions.length>0&&<details className="rf-optional"><summary>核对本例同临条件</summary>
        {[['against','忌项同名'],['support','宜项同名']].map(([key,label])=>list(c.concurrent[key]).map(item=><p key={key+item.name}>{label}：{item.name}。{item.basis}。</p>))}
        <p>{c.concurrent.scope}</p></details>}</div></div></>
}

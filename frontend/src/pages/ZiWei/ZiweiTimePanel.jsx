import React, {useState} from 'react'

const stems=[...'甲乙丙丁戊己庚辛壬癸'], branches=['子','丑','寅','卯','辰','巳','午','未','申','酉','戌','亥']
const cycle=Array.from({length:60},(_,i)=>stems[i%10]+branches[i%12])
function dayLabel(n) {
  const digits='一二三四五六七八九十'
  if(n<=10) return '初'+digits[n-1]
  if(n===20 || n===30) return (n===20?'二':'三')+'十'
  return (n<20?'十':'廿')+digits[(n-1)%10]
}

function LunarCalendar({panel,observation,onObserve}) {
  const [index,setIndex]=useState(0),[day,setDay]=useState(1),[hour,setHour]=useState(0)
  const month=panel.months[index], first=cycle.indexOf(month?.first_day_ganzhi)
  if(!month || first<0) return null
  const dayPillar=cycle[(first+day-1)%60],hourPillar=stems[(stems.indexOf(dayPillar[0])*2+hour)%10]+branches[hour]
  return <div className="zw-calendar">
    <b>{panel.year} 农历月日时对照</b>
    <label>农历月<select aria-label="农历月" value={index} onChange={e=>{setIndex(+e.target.value);setDay(1)}}>{panel.months.map((m,i)=><option key={m.month_index} value={i}>{m.month_name}（{m.days}天）</option>)}</select></label>
    <label>农历日<select aria-label="农历日" value={day} onChange={e=>setDay(+e.target.value)}>{Array.from({length:month.days},(_,i)=><option key={i} value={i+1}>{dayLabel(i+1)}</option>)}</select></label>
    <label>时辰<select aria-label="时辰" value={hour} onChange={e=>setHour(+e.target.value)}>{branches.map((v,i)=><option key={v} value={i}>{v}时</option>)}</select></label>
    <p role="status">{month.month_name}{dayLabel(day)} · {dayPillar}日 · {hourPillar}时</p>
    <small>历法对照：该月初一为公历 {month.first_solar_date}，当日节气月柱为{month.ganzhi}。时柱以所选日计，子时按当日零时。</small>
    <button type="button" className="btn btn-sm" onClick={()=>onObserve(panel.year,{month:month.lunar_month,is_leap:month.is_leap,day,hour_index:hour})}>排此日时的月、日、时盘</button>
    {observation && observation.month===(month.is_leap?-month.lunar_month:month.lunar_month) && observation.day===day && observation.hour_index===hour && <div className="zw-observed" role="status">
      <h4>{observation.solar_date} · {branches[hour]}时 · 所选三层</h4>
      {observation.layers.map(r=><div key={r.layer}><b>{r.layer}命宫</b> · 本命{r.natal_palace}（{r.branch}）<p>{r.stem}干：{r.mutations.map(m=>m.star+'化'+m.hua+'入'+m.palace).join('；')}</p></div>)}
      <small>{observation.method}</small></div>}
  </div>
}

export default function ZiweiTimePanel({palaces=[],timePanel,selectedAge,selectedYear,birthYear,onAgeChange,onYearChange,observation}) {
  const ranges=palaces.filter(p=>p.decadal_range?.length===2).sort((a,b)=>a.decadal_range[0]-b.decadal_range[0])
  const min=Math.max(1900,birthYear||1900),max=Math.min(2100,(birthYear||2100)+119)
  return <section className="zw-time" aria-label="紫微运限选择">
    <h4>十二大限</h4><p>按本盘五行局起限，各宫的十年均为虚岁。</p>
    <div className="zw-decade-list">{ranges.map(p=>{const [a,b]=p.decadal_range;return <button key={p.index} type="button" disabled={a>120} aria-pressed={a<=selectedAge && selectedAge<=b} onClick={()=>onAgeChange(a)}>{p.name}<small>{a}–{b}</small></button>})}</div>
    {min<=max && <label>查看流年 <select aria-label="查看流年" value={selectedYear>=min && selectedYear<=max ? selectedYear : ''} onChange={e=>onYearChange(+e.target.value)}><option value="" disabled>选择农历年号</option>{Array.from({length:max-min+1},(_,i)=>min+i).map(y=><option key={y} value={y}>{y} 年 · {y-birthYear+1} 虚岁</option>)}</select></label>}
    {timePanel?.months?.length>0 && <LunarCalendar key={timePanel.year} panel={timePanel} onObserve={onYearChange} observation={observation}/>}
  </section>
}

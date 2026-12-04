import { useUiCopy } from '../../i18n/useUiCopy'
import React, { useId, useRef } from 'react'
import BirthFillBar from '../../components/UI/BirthFillBar'
import { calendarMonth, validBirthDate } from '../../utils/birthCalendar'

const BRANCHES = '子丑寅卯辰巳午未申酉戌亥'
const MONTHS = ['正月','二月','三月','四月','五月','六月','七月','八月','九月','十月','冬月','腊月']
const REGIONS = '北京 天津 上海 重庆 河北 山西 辽宁 吉林 黑龙江 江苏 浙江 安徽 福建 江西 山东 河南 湖北 湖南 广东 海南 四川 贵州 云南 陕西 甘肃 青海 内蒙古 广西 西藏 宁夏 新疆 香港 澳门 台湾'.split(' ')
const pad = n => String(n).padStart(2,'0')
const number = value => value==='' ? '' : Number(value)

function Segment({label,group,selected,options,change}) {
  const ui=useUiCopy()

  return <div className="bz-choice-row"><span>{ui(label)}</span><div role="group" aria-label={group} className="bz-segment">
    {options.map(([id,name])=><button type="button" key={name} aria-pressed={id===selected} onClick={()=>change(id)}>{ui(name)}</button>)}
  </div></div>
}

// Record in the calendar the user actually entered. Keep independent drafts for
// the two calendars; never silently reinterpret a Gregorian date as a lunar one.
export default function BaziBirthCard({values:v,onChange,title,status,who,onFillProfile}) {
  const ui=useUiCopy()

  const id=useId(), drafts=useRef({}), lunar=v.is_lunar===true
  const fieldName = label => ui(title)===title && ui(label)===label ? title+label : ui(title)+' · '+ui(label)
  const update=(patch)=>onChange({...v,...patch})
  const monthInfo=calendarMonth(v)
  const changeCal=next=>{
    if(next===lunar)return
    drafts.current[String(lunar)]={year:v.year,month:v.month,day:v.day,is_leap_month:!!v.is_leap_month}
    const other=drafts.current[String(next)] || {year:'',month:'',day:'',is_leap_month:false}
    update({...other,is_lunar:next,is_leap_month:next && other.is_leap_month})
  }
  const date=v.year && v.month && v.day ? v.year+'-'+pad(v.month)+'-'+pad(v.day) : ''
  const onDate=raw=>{
    const [y,m,d]=raw.split('-')
    update({year:raw?Number(y):'',month:raw?Number(m):'',day:raw?Number(d):'',is_leap_month:false})
  }
  const gender=['男','male'].includes(v.gender)?'male':['女','female'].includes(v.gender)?'female':null
  return <section data-birth-person={who} className="bz-record" aria-labelledby={id+'-title'}>
    <div className="bz-record-head"><h3 id={id+'-title'}>{ui(title)}</h3><span className={status==='待填写'?'is-empty':''}>{ui(status)}</span></div>
    <Segment label="历法" group={fieldName('历法')} selected={lunar} options={[[false,'公历'],[true,'农历']]} change={changeCal}/>
    <div className="bz-birth-when">
      {!lunar?<label className="bz-field"><span>{ui("出生日期")}</span><span className="bz-date-field">
        <input aria-label={fieldName('出生日期')} type="date" min="1900-01-01" max="2100-12-31" value={date} onChange={e=>onDate(e.target.value)}/>
        <span className={'bz-date-print'+(date?'':' is-empty')} aria-hidden="true">{date||ui('年 / 月 / 日')}</span></span></label>
      :<fieldset className="bz-lunar"><legend>{ui("农历出生日期")}</legend><div>
        <input aria-label={fieldName('农历年')} placeholder={ui("年")} type="number" min="1900" max="2100" value={v.year} onChange={e=>update({year:number(e.target.value)})}/>
        <select aria-label={fieldName('农历月')} value={v.month} onChange={e=>update({month:number(e.target.value),is_leap_month:false})}>
          <option value="">{ui("月")}</option>{MONTHS.map((m,i)=><option key={m} value={i+1}>{ui(m)}</option>)}</select>
        <input aria-label={fieldName('农历日')} placeholder={ui("日")} type="number" min="1" max={monthInfo.known ? monthInfo.days : 30} aria-invalid={!!v.day && !validBirthDate(v)} value={v.day} onChange={e=>update({day:number(e.target.value)})}/>
      </div><label className="bz-leap"><input type="checkbox" disabled={!v.is_leap_month&&!monthInfo.canLeap} checked={v.is_leap_month===true} onChange={e=>update({is_leap_month:e.target.checked})}/>{ui("闰月")}</label>
      {monthInfo.known && v.day && !validBirthDate(v) ? <small role="alert">{monthInfo.days?ui('这个月只有{n}天，请核对日期。').replace('{n}',monthInfo.days):ui('该年没有这个闰月')}</small>:null}</fieldset>}
      <label className="bz-field"><span>{ui("出生时间")}</span><select aria-label={fieldName('出生时间')} value={v.hour} onChange={e=>update({hour:number(e.target.value)})}>
        <option value="">{ui("选择时间")}</option>{Array.from({length:24},(_,h)=><option key={h} value={h}>{pad(h)}:{pad(v.minute||0)} · {BRANCHES[Math.floor((h+1)/2)%12]}时</option>)}
      </select></label>
    </div>
    <Segment label="性别" group={fieldName('性别')} selected={gender} options={[[ 'male','男'],['female','女']]} change={g=>update({gender:g})}/>
    <details className="bz-extra">
      <summary>{ui("出生地与其他设置")}</summary>
      <div className="bz-extra-fields">
        <label className="bz-field"><span>{ui("出生分钟")}</span><input aria-label={fieldName('出生分钟')} type="number" min="0" max="59" value={v.minute??0}
          onChange={e=>update({minute:number(e.target.value)})}/></label>
        <label className="bz-field"><span>{ui("省份 / 地区 · 选填")}</span><select aria-label={fieldName('省份或地区')} value={v.province||''} onChange={e=>update({province:e.target.value||null})}>
          <option value="">{ui("选择地区")}</option>{REGIONS.map(p=><option key={p}>{p}</option>)}</select></label>
        <label className="bz-field"><span>{ui("出生城市 · 选填")}</span><input aria-label={fieldName('出生城市')} value={v.city||''} placeholder={ui("如：成都")} onChange={e=>update({city:e.target.value||null})}/></label>
      </div>
      <p>{ui("出生地用于核对经度及真太阳时。是否校正，以结果中的历法口径为准。")}</p>
      {onFillProfile&&<BirthFillBar currentValues={status==='待填写'?null:v} onFill={data=>{drafts.current={};onFillProfile(data)}}/>}
    </details>
  </section>
}

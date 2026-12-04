import { useUiCopy } from '../../i18n/useUiCopy'
import React, { useRef, useId } from 'react'
import { calendarMonth, validBirthDate } from '../../utils/birthCalendar'
import './BirthForm.css'

const PROVINCES = [
  '北京','天津','上海','重庆',
  '河北','山西','辽宁','吉林','黑龙江',
  '江苏','浙江','安徽','福建','江西','山东',
  '河南','湖北','湖南','广东','海南',
  '四川','贵州','云南','陕西','甘肃','青海',
  '内蒙古','广西','西藏','宁夏','新疆',
  '香港','澳门','台湾',
]

// ─── Lunar months (including leap month option) ───────────────────────────────
const LUNAR_MONTHS = [
  {v:1,  l:'正月（一月）'},
  {v:2,  l:'二月'},
  {v:3,  l:'三月'},
  {v:4,  l:'四月'},
  {v:5,  l:'五月'},
  {v:6,  l:'六月'},
  {v:7,  l:'七月'},
  {v:8,  l:'八月'},
  {v:9,  l:'九月'},
  {v:10, l:'十月'},
  {v:11, l:'十一月'},
  {v:12, l:'腊月（十二月）'},
]


const BRANCHES = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥']

export default function BirthForm({
  values, onChange, showGender = true, showLocation = true, title = '出生信息', compact = false,
}) {
  const ui=useUiCopy()

  const id = useId()
  const isLunar = values.is_lunar !== false
  const drafts = useRef({})
  const monthInfo = calendarMonth(values)
  const maxDay = monthInfo.days || (isLunar ? 30 : 31)
  const setNumber = (key, value) => onChange({ ...values, [key]: value === '' ? '' : Number(value) })
  const changeCalendar = next => {
    if (next===isLunar) return
    const {year,month,day,is_leap_month}=values
    drafts.current[isLunar]={year,month,day,is_leap_month}
    onChange({...values,...(drafts.current[next] || {year:'',month:1,day:'',is_leap_month:false}),is_lunar:next})
  }
  const invalid = monthInfo.known && !!values.day && !validBirthDate(values)

  return <div className={'card birth-form' + (compact ? ' is-compact' : '')}>
    {title && <div className="card-title">{ui(title)}</div>}
    <div className="birth-calendar-row">
      <span>{ui("历法")}</span>
      <div className="birth-segment" role="group" aria-label="出生日期历法">
        {[{ value: true, label: '农历' }, { value: false, label: '公历' }].map(option =>
          <button type="button" key={option.label} aria-pressed={isLunar === option.value}
            onClick={() => changeCalendar(option.value)}>{ui(option.label)}</button>
        )}
      </div>
    </div>
    <div className="birth-date-row">
      <div className="form-group">
        <label htmlFor={id + '-year'}>{isLunar ? ui('农历年') : ui('公历年')}</label>
        <input id={id + '-year'} type="number" required min="1900" max="2100" value={values.year}
          onChange={e => setNumber('year', e.target.value)} />
      </div>
      <div className="form-group">
        <label htmlFor={id + '-month'}>{isLunar ? ui('农历月') : ui('公历月')}</label>
        <select id={id + '-month'} value={values.month} onChange={e => setNumber('month', e.target.value)}>
          {(isLunar ? LUNAR_MONTHS : Array.from({ length: 12 }, (_, i) => ({ v: i + 1, l: (i + 1) + '月' })))
            .map(month => <option key={month.v} value={month.v}>{ui(month.l.replace(/（.*?）/g, ''))}</option>)}
        </select>
      </div>
      <div className="form-group">
        <label htmlFor={id + '-day'}>{isLunar ? ui('农历日') : ui('公历日')}</label>
        <input id={id + '-day'} type="number" required min="1" max={monthInfo.known && !monthInfo.days ? 0 : maxDay} value={values.day} aria-invalid={invalid || undefined}
          onChange={e => setNumber('day', e.target.value)} />
      </div>
    </div>
    {isLunar && <label className="birth-leap">
      <input type="checkbox" checked={values.is_leap_month === true} disabled={!values.is_leap_month && !monthInfo.canLeap}
        onChange={e => onChange({ ...values, is_leap_month: e.target.checked })} />
      {ui("闰月")} <span>{monthInfo.known ? (monthInfo.canLeap ? ui('本月可选普通月或闰月') : ui('该年没有这个闰月')) : ui('请先填写年月')}</span>
    </label>}
    {invalid && <p role="alert">{monthInfo.days ? ui('这个月只有{n}天，请核对日期。').replace('{n}',monthInfo.days) : ui('该年没有这个闰月，请核对历法。')}</p>}
    <div className="birth-time-row">
      <div className="form-group">
        <label htmlFor={id + '-hour'}>{ui("出生时刻")}</label>
        <select id={id + '-hour'} value={values.hour} onChange={e => setNumber('hour', e.target.value)}>
          {Array.from({ length: 24 }, (_, hour) => <option key={hour} value={hour}>
            {String(hour).padStart(2, '0')}:00 · {BRANCHES[Math.floor((hour + 1) / 2) % 12]}时
          </option>)}
        </select>
      </div>
      <div className="form-group">
        <label htmlFor={id + '-minute'}>{ui("分钟")}</label>
        <input id={id + '-minute'} type="number" required min="0" max="59" value={values.minute ?? 0}
          onChange={e => setNumber('minute', e.target.value)} />
      </div>
    </div>
    {showGender && <div className="birth-gender-row">
      <span>{ui("性别")}</span>
      <div className="birth-segment" role="group" aria-label={ui("性别")}>
        {[['male', '男'], ['female', '女']].map(([value, label]) =>
          <button type="button" key={value} aria-pressed={values.gender === value || values.gender === label}
            onClick={() => onChange({ ...values, gender: value })}>{ui(label)}</button>
        )}
      </div>
    </div>}
    {showLocation && <div className="birth-location">
      <div className="birth-location-heading">{ui("出生地")} <span>{ui("选填")}</span></div>
      <div className="birth-date-row two">
        <div className="form-group">
          <label htmlFor={id + '-province'}>{ui("省份 / 地区")}</label>
          <select id={id + '-province'} value={values.province || ''}
            onChange={e => onChange({ ...values, province: e.target.value || null })}>
            <option value="">{ui("选择地区")}</option>
            {PROVINCES.map(province => <option key={province}>{province}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label htmlFor={id + '-city'}>{ui("城市")}</label>
          <input id={id + '-city'} placeholder="如：成都" value={values.city || ''}
            onChange={e => onChange({ ...values, city: e.target.value || null })} />
        </div>
      </div>
      <p>出生地用于经度与真太阳时口径校核，是否校正以当前模块的排盘设置为准。</p>
    </div>}
  </div>
}

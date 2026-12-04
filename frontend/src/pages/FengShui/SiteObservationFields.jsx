import React from 'react'
import './site-observations.css'

const DIRECTIONS = ['北','东北','东','东南','南','西南','西','西北']
const SOLID = [['unknown','未填'],['mountain','山体'],['building','建筑'],['wall','围墙'],['none','未见']]
const WATER = [['unknown','未填'],['water','水体'],['road','道路'],['open','开敞空地'],['none','未见']]

export default function SiteObservationFields({ value = [], onChange }) {
  const change = (direction, key, next) => {
    const current = value.find(row => row.direction === direction) || { direction }
    const updated = { ...current, [key]: next }
    onChange([...value.filter(row => row.direction !== direction), updated])
  }
  return <details className="site-observation-fields">
    <summary>补充现场观察 · 已记录 {value.length} 个方位</summary>
    <p>以同一立极点记录实际环境，不知道的保留“未填”。道路、建筑不自动等同实水、实山；这些输入会参与逐宫判断，但不是专业勘测认证。</p>
    <div className="site-observation-grid">
      {DIRECTIONS.map(direction => {
        const row = value.find(item => item.direction === direction) || {}
        return <fieldset key={direction}>
          <legend>{direction}方</legend>
          {[["solid_form","山体／建筑",SOLID],["water_form","水体／道路",WATER]].map(([key,label,options]) =>
            <label key={key}>{label}<select aria-label={`${direction}方${label}`} value={row[key] || 'unknown'} onChange={e => change(direction,key,e.target.value)}>
              {options.map(([id,name]) => <option key={id} value={id}>{name}</option>)}
            </select></label>)}
          {[["solid_distance_m","山体距离（米）",0],["water_distance_m","水体距离（米）",0],["relative_height_m","相对高度（米）",-10000]].map(([key,label,min]) =>
            <label key={key}>{label}<input type="number" step="any" min={min} max={key === 'relative_height_m' ? 10000 : 100000} value={row[key] ?? ''} placeholder="不明可空着"
              onChange={e => change(direction,key,e.target.value === '' ? null : Number(e.target.value))} /></label>)}
          <label>开口<select value={row.opening == null ? '' : String(row.opening)} onChange={e => change(direction,'opening',e.target.value === '' ? null : e.target.value === 'true')}>
            <option value="">未填</option><option value="true">有门窗开口</option><option value="false">无开口</option>
          </select></label>
          <label>空间用途<input maxLength={80} value={row.use || ''} onChange={e => change(direction,'use',e.target.value)} placeholder="如卧室、院落、道路" /></label>
          <label>补充观察<input maxLength={400} value={row.note || ''} onChange={e => change(direction,'note',e.target.value)} placeholder="水流、路形、遮挡等" /></label>
          {Object.keys(row).length > 0 && <button type="button" onClick={() => onChange(value.filter(item => item.direction !== direction))}>清除此方记录</button>}
        </fieldset>
      })}
    </div>
  </details>
}

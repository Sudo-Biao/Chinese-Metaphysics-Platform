import React from 'react'
import SectionInterpretation from '../../components/UI/SectionInterpretation'
import './ZiweiReading.css'

const CELLS = [['巳',1,1],['午',2,1],['未',3,1],['申',4,1],['辰',1,2],['酉',4,2],['卯',1,3],['戌',4,3],['寅',1,4],['丑',2,4],['子',3,4],['亥',4,4]]
const METHODS = {natal:'本命盘',decade:'大限盘',triple:'三盘叠合'}
const PERIODS = [['changsheng12','长生'],['boshi12','博士'],['jiangqian12','将前'],['suiqian12','岁前']]
const brightnessName = v => v === '不' ? '不得地' : v
const starText = s => s.name + (s.brightness ? '（'+brightnessName(s.brightness)+'）':'') + (s.mutagen ? '化'+s.mutagen:'')
function StarLine({list,empty}) {
  if (!Array.isArray(list)) return <>资料未列</>
  return list.length ? list.map((s,i)=><span className="zw-star" key={s.name+i}>{s.name}{s.brightness && <small title={brightnessName(s.brightness)} aria-label={brightnessName(s.brightness)}>{s.brightness}</small>}{s.mutagen && <em>化{s.mutagen}</em>}</span>) : <>{empty}</>
}
const recordLine = items => Array.isArray(items) ? (items.map(starText).join('、') || '无') : '资料未列'
// Saved charts can predate the per-palace reading. Their original branch and
// star records still give the two trines and opposition without a new forecast.
function recordedPeers(palaces, chosen) {
  const order = [...'子丑寅卯辰巳午未申酉戌亥'], start = order.indexOf(chosen?.earthly_branch)
  if (start < 0) return []
  return [[4,'三合'],[8,'三合'],[6,'对宫']].flatMap(([delta,role])=>{
    const branch = order[(start+delta)%12], p = palaces.find(x=>x.earthly_branch===branch)
    return p ? [{index:p.index,name:p.name,branch,role,stars:Array.isArray(p.major_stars) && !p.major_stars.length ? '无正曜' : recordLine(p.major_stars)}] : []
  })
}

export default function ZiweiFolio({ data, selected, onSelect, layer, decade, annual, overlay, onDetails }) {
  const palaces = data.palaces || [], meta = data.metadata || {}, report = data.palace_readings
  const chosen = selected || palaces.find(p=>p.is_soul) || palaces[0]
  const reading = report?.by_palace?.[chosen?.index], source = report?.source
  const peers = reading?.peers ?? recordedPeers(palaces, chosen)
  const outgoing = data.feihua?.find(r=>r.palace_idx===chosen?.index)?.transformations
  const flow = layer==='triple' ? [['大限',overlay?.decade],['流年',overlay?.annual]] : layer==='decade' ? [['大限',overlay?.decade]] : []
  return <div className="cp-zi-pair">
    <div className="zw-board-column">
    <div className="cp-zi-board" role="group" aria-label="十二宫命盘">
      {CELLS.map(([zhi,col,row])=>{
        const p=palaces.find(v=>v.earthly_branch===zhi), pos={gridColumn:col,gridRow:row}
        if(!p) return <div className="cp-zi-empty" key={zhi} style={pos}/>
        return <button type="button" key={zhi} style={pos} aria-pressed={p.index===chosen?.index} onClick={()=>onSelect(p)}>
          <span className="cp-zi-cell-heading"><b>{p.name}</b><small>{p.heavenly_stem}{zhi}</small></span>
          <strong className="zw-main-stars"><StarLine list={p.major_stars} empty="无正曜"/></strong>
          {!!p.minor_stars?.length && <span className="zw-minor-stars"><StarLine list={p.minor_stars}/></span>}
          <span className="cp-zi-badges">{[p.is_body && '身宫',layer!=='natal' && decade?.[p.index]?.short,layer==='triple' && annual?.[p.index]?.short].filter(Boolean).join(' · ')}</span>
          {p.decadal_range?.length===2 && <span className="zw-range">{p.decadal_range.join('–')} 岁</span>}
        </button>
      })}
      <section className="cp-zi-center"><small>紫微斗数 · {meta.five_elements}</small><h2>{METHODS[layer]}</h2>
        <p>{[meta.lunar_date,meta.birth_hour_name].filter(Boolean).join(' · ')}</p><small>{[meta.solar_date,meta.gender].filter(Boolean).join(' · ')}</small>
        <p>{meta.chinese_date}</p><small>命主 {meta.soul_star || '待核'}　身主 {meta.body_star || '待核'}</small>
        <small>{[meta.earthly_soul && '命宫在'+meta.earthly_soul,meta.earthly_body && '身宫在'+meta.earthly_body].filter(Boolean).join('　')}</small>
      </section>
    </div>
    {data.birth_sihua?.sihua && <section className="zw-birth-hua" aria-label="生年四化总览">
      <h4>{data.birth_sihua.year_stem}年生人 · 生年四化</h4>
      <div>{['禄','权','科','忌'].map(h=>{const v=data.birth_sihua.sihua['化'+h];return v && <button key={h} type="button" onClick={()=>{const p=palaces.find(p=>p.index===v.palace_idx);if(p)onSelect(p)}}><small>化{h}</small><b>{v.star}</b><span>{v.palace} ↗</span></button>})}</div>
      <small>点落宫可对读本宫与会照星系。这里是生年四化，和下方所选年份的四化分列。</small>
    </section>}
    </div>
    {chosen && <aside className="cp-aside cp-zi-aside">
      <span className="cp-kicker">所选宫位 · {METHODS[layer]}</span>
      <h3>{chosen.name} · {chosen.heavenly_stem}{chosen.earthly_branch}</h3>
      <div className="zw-reading" aria-live="polite">{reading && <><p className="zw-literary"><small>据盘今拟</small>{reading.literary}</p><h4>白话解读</h4><p>{reading.plain}</p></>}</div>
      <h4>三方四正</h4>{peers.length ? peers.map(p=><p className="cp-zi-peer" key={p.index}><small>{p.role}</small>{p.name} · {p.branch} · {p.stars}</p>) : <p>会照宫位资料未列。</p>}
      <h4>本宫星系</h4><dl className="zw-ledger">
        <dt>主星</dt><dd>{recordLine(chosen.major_stars)}</dd><dt>辅煞曜</dt><dd>{recordLine(chosen.minor_stars)}</dd>
        <dt>杂曜</dt><dd>{recordLine(chosen.adj_stars)}</dd>
        <dt>四组神曜</dt><dd>{PERIODS.map(([k,n])=>n+'：'+(chosen[k] || '未列')).join(' · ')}</dd>
        <dt>大限</dt><dd>{chosen.decadal_range?.length===2 ? chosen.decadal_range.join('–')+' 虚岁' : '未列'}</dd>
        <dt>小限虚岁</dt><dd>{chosen.ages?.join('、') || '未列'}</dd>
      </dl>
      {outgoing?.length>0 && <><h4>本宫宫干飞化 · {chosen.heavenly_stem}干飞出</h4><p className="zw-transforms">{outgoing.map((t,i)=><span key={i}>{t.target_star}{t.hua_type} → {t.target_palace_name}</span>)}</p></>}
      {flow.map(([name,rec])=><div className="zw-flow" key={name}><b>{name}四化入本宫</b> {rec ? (rec.by_target_idx?.[chosen.index]?.map(t=>t.target_star+t.hua_type).join('、') || '此层无四化飞入') : '此层未取得'}</div>)}
      {reading?.chapter ? <a className="cp-link" href={reading.chapter.href}>读卷二 · {reading.chapter.chapter}原文 ↗</a> : source && <a className="cp-link" href={'/knowledge?view=books&edition='+encodeURIComponent(source.edition)+'&unit='+encodeURIComponent(source.unit)}>{source.title} ↗</a>}
      <button type="button" className="cp-link" onClick={onDetails}>展开传统详盘与校时 ↗</button>
      <SectionInterpretation title={chosen.name+' · 本宫、三方四正与四化'}/>
    </aside>}
  </div>
}

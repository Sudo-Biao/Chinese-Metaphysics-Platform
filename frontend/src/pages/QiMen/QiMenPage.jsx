import { useUiCopy } from '../../i18n/useUiCopy'
import SectionInterpretation from '../../components/UI/SectionInterpretation'
import ResultWorkspace from '../../components/UI/ResultWorkspace'
import React, { useRef, useState } from 'react'
import '../../styles/plates.css'
import './QimenEntry.css'
import { clickable } from '../../utils/a11y'
import AiInterpretPanel from '../../components/UI/AiInterpretPanel'
import ShareImage from '../../components/UI/ShareImage'
import { QimenVis } from '../../components/particles/Visualizations'
import { qimenApi } from '../../api/client'
import { useAsyncAction } from '../../hooks/useAsyncAction'
import QimenOverview from './QimenOverview'
import QimenSynthesis from './QimenSynthesis'
import QimenPerspectives from './QimenPerspectives'
import QimenConsistencyAudit from './QimenConsistencyAudit'
import EngineReading from '../../components/EngineReading'
import CompletenessNotice from '../../components/UI/CompletenessNotice'

/*洛书九宫顺序：4巽、9离、2坤、3震、5中、7兑、8艮、1坎、6乾 */
const GRID_ORDER = [4, 9, 2, 3, 5, 7, 8, 1, 6]
const PATTERN_SOURCE_URLS = new Set([
  'https://zh.wikisource.org/zh-hant/遁甲演義_(四庫全書本)/卷2',
  'https://www.shidianguji.com/book/SDZJ0630/chapter/1lx9g2dlhzvob',
  'https://www.shidianguji.com/zh/book/SK1616/chapter/1l9lopdno29ds',
  'https://www.shidianguji.com/zh/book/SK1616/chapter/1l9lopdno17gg',
])
const PALACE_NAME = {
  1:'坎一宫',2:'坤二宫',3:'震三宫',4:'巽四宫',5:'中五宫',
  6:'乾六宫',7:'兑七宫',8:'艮八宫',9:'离九宫',
}
const PALACE_DIR = {
  1:'北',2:'西南',3:'东',4:'东南',5:'中',6:'西北',7:'西',8:'东北',9:'南',
}

const QUALITY_STYLE = {
  '大吉': { bg:'rgba(26,138,90,0.10)',  border:'rgba(26,138,90,0.40)',  text:'#4a7a5a', dot:'#4a7a5a' },
  '吉':   { bg:'rgba(26,138,90,0.06)',  border:'rgba(26,138,90,0.25)',  text:'#2aaa70', dot:'#2aaa70' },
  '小吉': { bg:'rgba(34,112,168,0.07)', border:'rgba(34,112,168,0.28)', text:'#4a6a8a', dot:'#4a6a8a' },
  '吉凶参半': { bg:'rgba(230,126,34,0.07)', border:'rgba(230,126,34,0.30)', text:'#c97e2a', dot:'#c97e2a' },
  '平':   { bg:'rgba(100,100,100,0.04)',border:'rgba(100,100,100,0.15)',text:'var(--text-muted)', dot:'#aaa' },
  '凶':   { bg:'rgba(196,88,10,0.07)',  border:'rgba(196,88,10,0.28)',  text:'#b5a07a', dot:'#b5a07a' },
  '大凶': { bg:'rgba(200,64,42,0.09)',  border:'rgba(200,64,42,0.40)',  text:'#a85840', dot:'#a85840' },
}

const STEM_COLOR = {
  '乙':'#4a7a5a','丙':'#b5a07a','丁':'#a85840',
  '戊':'#4a6a8a','壬':'#4a6a8a',
  '庚':'#a85840','辛':'#a85840','己':'#8a6a50','癸':'#8a6a50',
}

const PURPOSES = ['求财','事业','感情','婚姻','出行','健康','疾病','学业','官司','谋事','失物','寻人','胜负','买卖']
const twoDigits = n => String(n).padStart(2, '0')
function localClock(date = new Date()) {
  return { year: date.getFullYear(), month: date.getMonth()+1, day: date.getDate(), hour: date.getHours(), minute: date.getMinutes() }
}
function validCivilDate(year, month, day) {
  const d = new Date(year, month-1, day)
  return year >= 1900 && year <= 2100 && d.getFullYear() === year && d.getMonth()+1 === month && d.getDate() === day
}
function QmSegment({ options, value, onChange, label }) {
  const ui=useUiCopy()

  return <div className="qm-segment" role="group" aria-label={ui(label)}>
    {options.map(([id, title]) => <button type="button" key={id} aria-pressed={value === id} onClick={() => onChange(id)}>{ui(title)}</button>)}
  </div>
}

export default function QiMenPage() {
  const ui=useUiCopy()

  const [form, setForm] = useState(() => ({ ...localClock(), question:'', birth_year:'' }))
  const [useNow, setUseNow] = useState(false)
  const [result, setResult] = useState(null)
  const [resultInput, setResultInput] = useState(null)
  const [showShare, setShowShare] = useState(false)
  const [selected, setSelected] = useState(null)
  const [tab, setTab] = useState('chart')
  const [purpose, setPurpose] = useState('求财')
  const [plateType, setPlateType] = useState('flying')
  const [layer, setLayer] = useState('hour')
  const [zejiResult, setZejiResult] = useState(null)
  const inFlight = useRef(false)
  const chartVersion = useRef(0)
  const { loading, error, run: runAsync } = useAsyncAction()
  const { loading: zejiLoading, error: zejiError, run: runZejiAsync } = useAsyncAction()

  const dateValue = form.year && form.month && form.day ? [form.year,twoDigits(form.month),twoDigits(form.day)].join('-') : ''
  const validTime = useNow || (validCivilDate(form.year,form.month,form.day) && Number.isInteger(form.hour) && form.hour >= 0 && form.hour < 24 && Number.isInteger(form.minute) && form.minute>=0 && form.minute<60)
  const validYear = form.birth_year === '' || (/^\d{4}$/.test(form.birth_year) && +form.birth_year >= 1900 && +form.birth_year <= 2100)
  const setField = (key,value) => setForm(f => ({ ...f, [key]:value }))
  const setDate = value => {
    const [year,month,day] = value ? value.split('-').map(Number) : ['','','']
    setForm(f => ({...f,year,month,day}))
  }

  const run = async () => {
    if (inFlight.current || !validTime || !validYear) return
    inFlight.current = true
    const clock = useNow ? localClock() : { year:form.year, month:form.month, day:form.day, hour:form.hour, minute:form.minute }
    const payload = { ...clock, question:form.question, purpose, ...(form.birth_year !== '' ? {birth_year:Number(form.birth_year)} : {}) }
    try {
      const data = await runAsync(() => plateType === 'dual' ? qimenApi.hourLayout(payload) : qimenApi.layout(payload), { successMsg:'排盘完成' })
      if (!data) return
      chartVersion.current += 1
      setResult(data)
      setResultInput({...payload, plate_type:plateType, time_mode:useNow ? 'now' : 'specified'})
      setLayer('hour'); setSelected(null); setTab('chart'); setZejiResult(null); setShowShare(false)
      try { const { useHistoryStore } = await import('../../store/historyStore'); useHistoryStore.getState().addRecord({ module:'qimen', summary:data.note||'奇门排盘' }) } catch{}
    } finally { inFlight.current = false }
  }

  const runZeji = async () => {
    if (!resultInput || zejiLoading) return
    const version = chartVersion.current
    const {year,month,purpose,birth_year} = resultInput
    const data = await runZejiAsync(() => qimenApi.zeji({purpose,year,month,top_n:10,...(birth_year ? {birth_year} : {})}), {successMsg:'择吉完成'})
    if (version === chartVersion.current && data) setZejiResult(data)
  }

  // The two hour-layout plates have different stars, doors and spirits. The
  // backend's combined rows are an analysis join, not displayable palace cells.
  const isDual = Boolean(result?.day_plate?.length && result?.hour_plate?.length)
  const visiblePalaces = (isDual ? (layer === 'day' ? result?.day_plate : result?.hour_plate) : result?.palaces) || []
  const palaceMap = Object.fromEntries(visiblePalaces.map(p => [p.position,p]))
  const sharePlate = isDual ? {...result,ju_number:layer === 'day' ? result?.day_ju : result?.hour_ju,palaces:visiblePalaces} : result
  const isFlying = result?.methodology?.plate_method_id === 'xieji-35-nine-palace-flying-v1'
  const methodLabel = isDual ? ui('日时双盘（实验）') : isFlying ? ui('时家九宫飞布') : ''
  const caption = !result ? '' : isDual ? `日盘${result.ju_type}第${result.day_ju}局 · 时盘${result.ju_type}第${result.hour_ju}局` : result.ju_number != null ? `${result.ju_type||''}第${result.ju_number}局` : '九宫排局'
  const recordDetails = result && (
    <div className="card qm-conditions">
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'flex-start', flexWrap:'wrap', gap:'0.75rem' }}>
        <div>
          <div style={{ fontFamily:'var(--font-display)', fontSize:'var(--text-lg)',
            color:'var(--accent)', letterSpacing:'0.06em', lineHeight:1.2 }}>
            {caption}
            <span style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)',
              fontFamily:'var(--font-sans)', fontWeight:400, marginLeft:'0.6rem' }}>
              {result.yuan}
            </span>
          </div>
          <div style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)',
            marginTop:'0.3rem', fontFamily:'var(--font-mono)' }}>
            {result.datetime}
          </div>
        </div>
        <div style={{ display:'flex', gap:'0.5rem', flexWrap:'wrap' }}>
          {result.auspicious_directions?.slice(0,3).map((d,i) => (
            <span key={i} className="badge badge-jade">{d}</span>
          ))}
          {result.patterns?.filter(p => (p.level||p.severity||'') === '大凶').map((p,i) => (
            <span key={i} className="badge badge-red">{p.name}</span>
          ))}
        </div>
      </div>
      {(result.question || resultInput?.question) && (
        <div style={{ marginTop:'0.65rem', padding:'0.42rem 0.75rem',
          background:'var(--bg-subtle)', borderRadius:'var(--r-sm)',
          fontSize:'var(--text-xs)', color:'var(--text-muted)', fontStyle:'italic',
          fontFamily:'var(--font-serif)' }}>
          占问：{result.question || resultInput?.question}
        </div>
      )}
      {result.methodology && (
        <details style={{ marginTop:'0.75rem', fontSize:'var(--text-xs)', color:'var(--text-muted)', lineHeight:1.7 }}>
          <summary style={{ cursor:'pointer' }}>本盘方法与原典依据 · {result.methodology.plate_method_id ? '九宫飞布' : '方法说明'}</summary>
          <p>{result.methodology.school}</p>
          {['ju_method', 'star_method', 'zhishi_method', 'deity_method'].map(key => (
            result.methodology[key] && <p key={key}>{result.methodology[key]}</p>
          ))}
          {result.methodology.plate_source_url === 'https://www.shidianguji.com/zh/book/SK1619/chapter/1l9lm1lgevsir' && (
            <a href={result.methodology.plate_source_url} target="_blank" rel="noopener noreferrer">{result.methodology.plate_source}</a>
          )}
          {result.methodology.limitations?.map((note, index) => <p key={index}>{note}</p>)}
        </details>
      )}
      {isDual && <p className="qm-model-note">{ui('这是项目的日时双盘对照模型，不等同于《协纪》置闰主盘。')}</p>}
      {result.calendar_trace?.sequence?.length > 0 && (
        <details style={{ marginTop:'0.75rem', fontSize:'var(--text-xs)', lineHeight:1.7 }}>
          <summary style={{ cursor:'pointer' }}>连续三元历序 · {result.is_intercalary ? '本日处于闰奇' : '本日为常规三元'} · 本半岁置闰 {result.calendar_trace.intercalary_days} {ui("日")}</summary>
          <p>{result.calendar_trace.day_boundary}</p>
          {result.calendar_trace.reviewed_source_href && <p><a href={result.calendar_trace.reviewed_source_href}>核对武英殿本原文、置闰按语与异文记录 ↗</a></p>}
          <p>{result.calendar_trace.anchor_term}上元 {result.calendar_trace.anchor_start} → {result.calendar_trace.next_anchor_term}上元 {result.calendar_trace.next_anchor_start}</p>
          <div style={{ overflowX:'auto' }}>
            <table style={{ width:'100%', borderCollapse:'collapse', whiteSpace:'nowrap', textAlign:'left' }}>
              <caption style={{ textAlign:'left', marginBottom:'0.5rem' }}>按所选《协纪》定气规则推排；日期为每元开始日</caption>
              <thead><tr>{['节气 / 闰奇', '上元', '中元', '下元'].map(label => <th key={label} style={{ padding:'0.45rem' }}>{ui(label)}</th>)}</tr></thead>
              <tbody>{result.calendar_trace.sequence.map((block, index) => (
                <tr key={block.start} style={{ background:index === result.calendar_trace.selected_block ? 'var(--bg-subtle)' : undefined, borderTop:'1px solid var(--border)' }} aria-current={index === result.calendar_trace.selected_block ? 'true' : undefined}>
                  <th scope="row" style={{ padding:'0.45rem' }}>{block.jieqi}{block.is_intercalary ? ' · 闰奇' : ''}{index === result.calendar_trace.selected_block ? ' · 本日' : ''}</th>
                  {block.yuan_starts.map(yuan => <td key={yuan.yuan} style={{ padding:'0.45rem' }}>{yuan.date} {yuan.futou}</td>)}
                </tr>
              ))}</tbody>
            </table>
          </div>
        </details>
      )}
    </div>
  )
  const TABS = [
    { id:'chart',    label:'九宫盘', desc:'四盘全局' },
    { id:'analysis', label:'值符值使', desc:'核心断法' },
    { id:'yongshen', label:'用神分析', desc:'14类用法' },
    { id:'timing',   label:'应期推算', desc:'《奇门法穷》' },
    { id:'zeji',     label:'择吉', desc:'择日×时辰×方位' },
  ]

  return (
    <div className="page qm-r4">
      {!result && <header className="qm-mast"><h1>{ui("奇门遁甲")}</h1><p>{ui("先定时间与盘型，再起局。")}</p></header>}
      <div className="qm-body">
        <ResultWorkspace result={result} loading={loading} error={error} title="奇门排局" module="qimen" parameters={resultInput}
          folioHeading={result ? '奇门遁甲' : undefined} folioSubtitle={[methodLabel,caption].filter(Boolean).join(' · ')}>
          <div className="qm-input">
            <div className="qm-editor">
              <section className="qm-half" aria-labelledby="qm-when">
                <header><h2 id="qm-when">{ui("以什么时间起局？")}</h2><p>{ui("即时起局取当前时刻，也可以指定过去或将来。")}</p></header>
                <QmSegment label="起局方式" options={[[true,'即时起局'],[false,'指定时间']]} value={useNow} onChange={setUseNow}/>
                {!useNow ? <div className="qm-when-fields">
                  <label htmlFor="qm-date">{ui("日期")}<span className="qm-date-wrap"><input id="qm-date" type="date" value={dateValue} min="1900-01-01" max="2100-12-31" onChange={e=>setDate(e.target.value)}/>{dateValue && <span aria-hidden="true">{dateValue}</span>}</span></label>
                  <label htmlFor="qm-hour">{ui("小时（0–23）")}<select id="qm-hour" value={form.hour} onChange={e=>setField('hour',Number(e.target.value))}>
                    {Array.from({length:24},(_,h)=><option key={h} value={h}>{h} 时</option>)}
                  </select></label>
                  <label htmlFor="qm-minute">{ui('分钟')}<select id="qm-minute" value={form.minute} onChange={e=>setField('minute',Number(e.target.value))}>
                    {Array.from({length:60},(_,m)=><option key={m} value={m}>{twoDigits(m)} 分</option>)}
                  </select></label>
                </div> : <div className="qm-instant" role="status"><strong>使用本机当前时间</strong><span>点击起局时读取日期、小时与分钟。</span></div>}
                <label htmlFor="qm-birth-year">{ui("求测人生年（选填）")}<input id="qm-birth-year" type="text" inputMode="numeric" maxLength={4} placeholder={ui("仅定年命宫时填写")} value={form.birth_year} aria-invalid={!validYear} aria-describedby={!validYear ? 'qm-year-error' : undefined} onChange={e=>setField('birth_year',e.target.value)}/>{!validYear && <small id="qm-year-error">请填写 1900 至 2100 之间的四位年份。</small>}</label>
              </section>
              <section className="qm-half" aria-labelledby="qm-how">
                <header><h2 id="qm-how">{ui("怎样读这张盘？")}</h2><p>{ui("选择盘型和占问类型，两项并列，不先给断语。")}</p></header>
                <div className="qm-kind"><span>{ui("盘型")}</span><QmSegment label="盘型" options={[[ 'flying','时家九宫飞布'],['dual','日时双盘（实验）']]} value={plateType} onChange={setPlateType}/></div>
                <label htmlFor="qm-topic">{ui("占问类型")}<select id="qm-topic" value={purpose} onChange={e=>setPurpose(e.target.value)}>{PURPOSES.map(p=><option key={p} value={p}>{ui(p)}</option>)}</select></label>
                <label htmlFor="qm-question">{ui("占问事项（选填）")}<textarea rows={1} id="qm-question" placeholder={ui("写下想讨论的具体问题…")} maxLength={500} value={form.question} onChange={e=>setField('question',e.target.value)}/></label>
              </section>
            </div>
            <div className="qm-entry-foot"><span>{validTime ? ui('时间与盘型可以在起局后重新修改。') : ui('请填写 1900 至 2100 年间的有效日期。')}</span>
              <button type="button" className="qm-submit" onClick={run} disabled={!validTime || !validYear || loading}>{loading ? ui('起局中…') : ui('起局排盘')}</button>
            </div>
            {!result && error && <div className="error-box" role="alert">{error}</div>}
          </div>

          {/* ── Right: Result ── */}
          <div>
            {loading && !result && (
              <div className="loading"><div className="spinner"/><p>演算九宫八门中…</p></div>
            )}


            {result && (
              <>

                {/* Tab bar */}
                <div className="tab-bar">
                  {TABS.map(t => (
                    <button key={t.id} className={`tab ${tab===t.id?'active':''}`}
                      onClick={() => setTab(t.id)}>
                      {t.label}
                      <span style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)',
                        marginLeft:'0.3rem', display:'none' /* mobile */ }}>{t.desc}</span>
                    </button>
                  ))}
                </div>

                {/* ═══ TAB: 九宫盘 ═══ */}
                {tab === 'chart' && (
                  <div style={{ display:'flex', flexDirection:'column', gap:'1rem' }}>
                    {/* 9-palace grid */}
                    <div className="card qm-chart-card">
                      <div className="gv-plate">
                        <div className="gv-sec-bar" style={{ marginBottom:'18px' }}>
                          <span className="gv-seal" style={{ background:'#88b0a0', color:'#1a3a2e' }}>门</span>
                          <span className="t">九宫排局</span>
                          <span className="cap">{isDual ? (layer === 'day' ? '日盘九宫' : '时盘九宫') : '四盘叠合'}</span>
                          <button className="btn btn-sm" onClick={() => setShowShare(true)} title={ui("生成分享图")} style={{ marginLeft:10 }}>{ui("分享图")}</button>
                        </div>
                      </div>
                      {isDual && <div className="qm-layers"><QmSegment label="九宫图层" options={[[ 'day','对照日盘'],['hour','查看时盘']]} value={layer} onChange={next=>{ setLayer(next); setSelected(null) }}/></div>}
                      <div className="gv-jg-grid" aria-label={isDual ? (layer === 'day' ? '日盘九宫' : '时盘九宫') : '本盘九宫'}>
                        {GRID_ORDER.map(pos => {
                          const p = palaceMap[pos]
                          if (!p) return <div key={pos} className="qm-missing-cell">{PALACE_NAME[pos]} · 未返回宫位资料</div>
                          const isZhifu  = p.is_zhifu
                          const isZhishi = p.is_zhishi
                          const isCenter = pos === 5
                          const isSelected = selected?.position === pos

                          return (
                            <div key={pos}
                              {...clickable(() => setSelected(isSelected ? null : p), { label:[PALACE_NAME[pos],p.star,p.door].filter(Boolean).join(' ') })}
                              aria-pressed={isSelected}
                              className={`gv-jg-cell${isCenter ? ' center' : ''}${isSelected ? ' selected' : ''}`}>

                              {/* Palace header */}
                              <div className="gv-jg-head">
                                <span className="gv-jg-dir"><strong>{PALACE_NAME[pos]}</strong><span>{PALACE_DIR[pos]}</span></span>
                                <div className="gv-jg-tags">
                                  {isZhifu  && <span className="gv-jg-tag zf">符</span>}
                                  {isZhishi && <span className="gv-jg-tag zs">使</span>}
                                </div>
                              </div>

                              {/* Star (九星 — 天时) */}
                              <div className="gv-jg-star">{p.star}</div>

                              {/* Door (人盘) */}
                              <div className="gv-jg-door">{p.door}</div>

                              {/* 天盘 / 地盘双行（奇仪 — 上动盘 + 下静盘）*/}
                              <div className="gv-jg-gan">
                                {p.tian_pan && p.tian_pan !== p.stem && (
                                  <>
                                    <span className="lbl">天</span>
                                    <span className="tian" style={{ color: STEM_COLOR[p.tian_pan] || 'var(--gv-ink-3)' }}>{p.tian_pan}</span>
                                    <span className="lbl">·地</span>
                                  </>
                                )}
                                <span className="di" style={{ color: STEM_COLOR[p.stem] || 'var(--gv-ink-2)' }}>{p.stem}</span>
                              </div>

                              {/* Deity (神盘) */}
                              <div className="gv-jg-deity">{p.deity}</div>
                            </div>
                          )
                        })}
                      </div>

                      {/* Legend */}
                      <div style={{ display:'flex', gap:'1rem', marginTop:'0.85rem', flexWrap:'wrap',
                        fontSize:'var(--text-xs)', color:'var(--text-muted)' }}>
                        <div>九星（天时）· 八门（人和）· 八神（神助）</div>
                        <div>{isDual ? '切换日盘、时盘可逐宫对照星、门、神、干。' : '天盘与地盘分列时，按宫位核对奇仪。'}</div>
                        <span className="badge badge-red" style={{ fontSize:'var(--text-2xs)' }}>符</span>
                        <span style={{ color:'var(--text-muted)' }}>值符宫</span>
                        <span className="badge badge-cyan" style={{ fontSize:'var(--text-2xs)' }}>使</span>
                        <span style={{ color:'var(--text-muted)' }}>值使门宫</span>
                      </div>
                    </div>

                    {selected && <PalaceDetail palace={selected} />}
                    {recordDetails}
                    <details className="result-workspace-visual">
                      <summary>九宫关系辅助图</summary>
                      {visiblePalaces.length > 0 && <QimenVis palaces={visiblePalaces}/>}
                    </details>

                    <CompletenessNotice data={result} />

                    {/* 多层级 · 特宫总览 */}
                    {result.layer_summary && (
                      <div className="card">
                        <div className="card-title">多层级 · 特宫总览</div>
                        <p style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)',
                          color:'var(--text-secondary)', lineHeight:1.8, marginBottom:'0.5rem' }}>
                          {result.layer_summary.desc}
                        </p>
                        <div style={{ display:'flex', flexWrap:'wrap', gap:'0.4rem' }}>
                          {Object.entries(result.layer_summary.special || {}).map(([k, arr]) => (
                            (arr && arr.length > 0) && (
                              <span key={k} style={{ fontSize:'var(--text-xs)', padding:'2px 8px',
                                borderRadius:'4px', fontFamily:'var(--font-serif)',
                                background: k==='马星宫' ? 'rgba(39,174,96,0.12)' : 'rgba(192,57,43,0.1)',
                                color: k==='马星宫' ? '#27ae60' : '#c0392b',
                                border:`1px solid ${k==='马星宫' ? '#27ae6033' : '#c0392b33'}` }}>
                                {k}：{arr.join('、')}
                              </span>
                            )
                          ))}
                        </div>
                        <SectionInterpretation title={<> 多层级 · 特宫总览 </>} />
                      </div>
                    )}

                    {/* Overall summary */}
                    <div className="card">
                      <div className="card-title">局势总述</div>
                      <p style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-base)',
                        color:'var(--text-secondary)', lineHeight:1.88 }}>
                        {result.summary}
                      </p>
                      {result.advice && (
                        <div style={{ marginTop:'0.75rem', padding:'0.8rem 1rem',
                          background:'var(--accent-bg)', border:'1px solid var(--accent-dim)',
                          borderRadius:'var(--r-md)', fontFamily:'var(--font-serif)',
                          fontSize:'var(--text-sm)', color:'var(--text-primary)', lineHeight:1.82 }}>
                          {result.advice}
                        </div>
                      )}
                      <SectionInterpretation title={<> 局势总述 </>} />
                    </div>

                    {/* Yanbo notes */}
                    {result.yanbo_notes?.length > 0 && (
                      <div className="card">
                        <div className="card-title">《烟波钓叟赋》相关口诀</div>
                        {result.yanbo_notes.map((note, i) => (
                          <div key={i} style={{ display:'flex', gap:'0.6rem',
                            padding:'0.4rem 0', borderBottom:'1px solid var(--border)',
                            fontSize:'var(--text-sm)', fontFamily:'var(--font-serif)',
                            color:'var(--text-secondary)', lineHeight:1.7 }}>
                            <span style={{ color:'var(--accent)', flexShrink:0 }}>「</span>
                            {note}
                            <span style={{ color:'var(--accent)' }}>」</span>
                          </div>
                        ))}
                        <SectionInterpretation title={<> 《烟波钓叟赋》相关口诀 </>} />
                      </div>
                    )}
                  </div>
                )}

                {/* ═══ TAB: 值符值使 ═══ */}
                {tab === 'analysis' && (
                  <div style={{ display:'flex', flexDirection:'column', gap:'1rem' }}>
                    {result.zhifu_analysis ? (
                      <ZhifuZhishiPanel data={result.zhifu_analysis} />
                    ) : (
                      <div className="card">
                        <div className="card-title">值符值使</div>
                        <p style={{ color:'var(--text-muted)', fontSize:'var(--text-sm)' }}>
                          {result.note || '当前盘局暂无值符值使深度分析数据。请切换至日盘模式或重新起局。'}
                        </p>
                        <SectionInterpretation title={<> 值符值使 </>} />
                      </div>
                    )}

                    {/* Patterns */}
                    {result.patterns?.length > 0 && (
                      <div className="card">
                        <div className="card-title">
                          格局与适用条件 <span style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)', fontWeight:400 }}>
                            （{result.patterns.length} 条盘面对应）
                          </span>
                        </div>
                        {result.patterns.map((pat, i) => {
                          // 细致等级映射（按 severity 详细分级）
                          const sev = pat.severity || pat.level || ''
                          let lv = '平'
                          if (sev === 'auspicious_great') lv = '大吉'
                          else if (sev === 'auspicious') lv = '吉'
                          else if (sev === 'mixed') lv = '吉凶参半'
                          else if (sev === 'inauspicious') lv = '凶'
                          else if (sev === 'inauspicious_great') lv = '大凶'
                          else if (sev === '吉') lv = '吉'
                          else if (sev === '凶') lv = '凶'
                          const qs = QUALITY_STYLE[lv] || QUALITY_STYLE['平']
                          return (
                            <div key={i} style={{ marginBottom:'0.75rem', padding:'0.75rem',
                              background: qs.bg, border:`1px solid ${qs.border}` }}>
                              <div style={{ display:'flex', gap:'0.5rem', alignItems:'center',
                                marginBottom:'0.35rem', flexWrap:'wrap' }}>
                                <span style={{ fontWeight:700, color: qs.text, fontFamily:'var(--font-serif)',
                                  fontSize:'var(--text-md)' }}>{pat.name}</span>
                                <span className={`badge ${(lv).includes('吉') ? 'badge-jade' : 'badge-red'}`}>
                                  {lv}</span>
                                {pat.direction && (
                                  <span style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)',
                                    fontFamily:'var(--font-serif)' }}>方位: {pat.direction}</span>
                                )}
                                {pat.source && (
                                  <span style={{ fontSize:'var(--text-2xs)', color:'var(--text-faint)',
                                    fontStyle:'italic', fontFamily:'var(--font-serif)', marginLeft:'auto' }}>
                                    {pat.source}
                                  </span>
                                )}
                              </div>
                              <p style={{ fontSize:'var(--text-sm)', color:'var(--text-secondary)',
                                fontFamily:'var(--font-serif)', lineHeight:1.78 }}>{pat.desc}</p>
                              {pat.source_note && <details style={{ marginTop:'0.4rem', fontSize:'var(--text-xs)' }}>
                                <summary>版本依据与适用条件</summary>
                                {pat.rule_variant && <p>{pat.rule_variant}</p>}
                                <p>{pat.source_note}</p>
                                {PATTERN_SOURCE_URLS.has(pat.source_url) && <a href={pat.source_url} target="_blank" rel="noopener noreferrer">对读原篇 ↗</a>}
                              </details>}
                              {(() => {
                                const link = result.geju_layers?.linked?.find(
                                  l => l.located && l.name === pat.name &&
                                    (!pat.position || l.position === pat.position) &&
                                    (l.rule_variant || '') === (pat.rule_variant || ''))
                                if (!link) return null
                                const xiong = (link.tag||'').startsWith('凶')
                                return (
                                  <div style={{ marginTop:'0.45rem', padding:'0.4rem 0.6rem',
                                    borderRadius:'var(--r-sm)', 
                                    background: xiong ? 'rgba(192,57,43,0.07)' : 'rgba(39,174,96,0.07)',
                                    fontSize:'var(--text-xs)', color:'var(--text-secondary)',
                                    fontFamily:'var(--font-serif)', lineHeight:1.7 }}>
                                    <b style={{ color: xiong ? '#c0392b' : '#27ae60' }}>{link.tag}</b>　{link.joint}
                                  </div>
                                )
                              })()}
                              {pat.kou && (
                                <div style={{ marginTop:'0.4rem', fontSize:'var(--text-xs)',
                                  color:'var(--accent)', fontFamily:'var(--font-serif)',
                                  fontStyle:'italic' }}>「{pat.kou}」</div>
                              )}
                            </div>
                          )
                        })}
                        <SectionInterpretation title={<> 
                          格局与适用条件 <span style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)', fontWeight:400 }}>
                            （{result.patterns.length} 条盘面对应）
                          </span>
                         </>} />
                      </div>
                    )}

                    {/* 4-panel interaction rules */}
                    <div className="card">
                      <div className="card-title">四盘断事要诀</div>
                      {[
                        { rule:'星克门吉', desc:'天盘星五行克人盘门五行 → 天时助人和，主吉', level:'吉', src:'《秘籍大全》' },
                        { rule:'门克星凶', desc:'人盘门五行克天盘星五行 → 逆天时，有阻', level:'凶', src:'《秘籍大全》' },
                        { rule:'门生宫吉', desc:'人盘门生地盘宫五行 → 人和生地利，顺', level:'吉', src:'《秘籍大全》' },
                        { rule:'宫克门凶', desc:'地盘宫克人盘门 → 地利压人和，阻', level:'凶', src:'《秘籍大全》' },
                        { rule:'天生地吉', desc:'天盘奇仪生地盘宫 → 天时助地利，顺', level:'小吉', src:'《奇门一得》' },
                      ].map((item, i) => (
                        <div key={i} style={{ display:'flex', gap:'0.75rem', alignItems:'flex-start',
                          padding:'0.45rem 0', borderBottom:'1px solid var(--border)',
                          fontSize:'var(--text-sm)' }}>
                          <span className={`badge ${item.level.includes('吉') ? 'badge-jade' : 'badge-red'}`}
                            style={{ flexShrink:0, marginTop:'1px' }}>{item.rule}</span>
                          <div>
                            <span style={{ color:'var(--text-secondary)', fontFamily:'var(--font-serif)' }}>{item.desc}</span>
                            <span style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)',
                              marginLeft:'0.5rem' }}>—{item.src}</span>
                          </div>
                        </div>
                      ))}
                      <SectionInterpretation title={<> 四盘断事要诀 </>} />
                    </div>
                  </div>
                )}

                {/* ═══ TAB: 用神分析 ═══ */}
                {tab === 'yongshen' && (
                  <div style={{ display:'flex', flexDirection:'column', gap:'1rem' }}>
                    {/* 用神宫自动定位（值符/值使/日干/时干/年命） */}
                    {result.yongshen_palaces?.items?.length > 0 && (
                      <div className="card">
                        <div className="card-title">用神宫定位 · 值符值使日时年命</div>
                        <div style={{ display:'flex', flexDirection:'column', gap:'0.4rem', marginBottom:'0.6rem' }}>
                          {result.yongshen_palaces.items.map((it, i) => (
                            <div key={i} style={{ display:'grid', gridTemplateColumns:'80px 1fr',
                              gap:'0.5rem', alignItems:'baseline', padding:'0.35rem 0.5rem',
                              background:'var(--surface)', borderRadius:'var(--r-sm)',
                              border:'1px solid var(--border)' }}>
                              <span style={{ fontWeight:700, color:'var(--accent)',
                                fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)' }}>
                                {it.role}
                              </span>
                              <span style={{ fontSize:'var(--text-sm)', color:'var(--text-secondary)',
                                fontFamily:'var(--font-serif)', lineHeight:1.6 }}>
                                <b>{it.symbol}</b> → {it.layer}
                                <span style={{ color:'var(--text-faint)', fontSize:'var(--text-xs)', marginLeft:'6px' }}>
                                  {it.meaning}
                                </span>
                              </span>
                            </div>
                          ))}
                        </div>
                        {result.yongshen_palaces.rg_sg_relation?.desc && (
                          <div style={{ padding:'0.5rem 0.7rem', borderRadius:'var(--r-sm)',
                            background:'var(--accent-bg)', border:'1px solid var(--accent-dim)',
                            fontSize:'var(--text-sm)', color:'var(--text-primary)',
                            fontFamily:'var(--font-serif)', lineHeight:1.7 }}>
                            ⚖ {result.yongshen_palaces.rg_sg_relation.desc}
                          </div>
                        )}
                        <div style={{ marginTop:'0.45rem', fontSize:'var(--text-xs)',
                          color:'var(--text-faint)', fontFamily:'var(--font-serif)',
                          fontStyle:'italic', lineHeight:1.6 }}>
                          {result.yongshen_palaces.note}
                        </div>
                        <SectionInterpretation title={<> 用神宫定位 · 值符值使日时年命 </>} />
                      </div>
                    )}

                    {result.yong_shen && (
                      <div className="card card-glow">
                        <div className="card-title">用神 · {result.yong_shen.topic}</div>
                        <div style={{ display:'grid', gridTemplateColumns:'auto 1fr',
                          gap:'0.5rem 1rem', fontSize:'var(--text-sm)', marginBottom:'0.85rem' }}>
                          <span style={{ color:'var(--text-muted)', fontSize:'var(--text-xs)', fontWeight:600 }}>用神</span>
                          <span style={{ color:'var(--accent)', fontFamily:'var(--font-serif)', fontWeight:500 }}>
                            {result.yong_shen.name}
                          </span>
                          <span style={{ color:'var(--text-muted)', fontSize:'var(--text-xs)', fontWeight:600 }}>所在宫</span>
                          <span style={{ color:'var(--text-primary)' }}>{result.yong_shen.palace}</span>
                          <span style={{ color:'var(--text-muted)', fontSize:'var(--text-xs)', fontWeight:600 }}>格局</span>
                          <span style={{ color: QUALITY_STYLE[result.yong_shen?.quality]?.text || 'var(--text-muted)' }}>
                            {result.yong_shen?.quality}
                          </span>
                        </div>
                        {result.yong_shen.rules && (
                          <div style={{ padding:'0.65rem 0.85rem', background:'var(--bg-subtle)',
                            borderRadius:'var(--r-sm)', fontSize:'var(--text-sm)',
                            fontFamily:'var(--font-serif)', color:'var(--text-secondary)', lineHeight:1.82 }}>
                            {result.yong_shen.rules}
                          </div>
                        )}
                        {result.yong_shen.verdict && (
                          <div style={{ marginTop:'0.6rem', padding:'0.6rem 0.85rem',
                            background:'var(--bg-subtle)', borderRadius:'var(--r-sm)',
                            fontSize:'var(--text-sm)', fontFamily:'var(--font-serif)',
                            color:'var(--text-primary)', lineHeight:1.82 }}>
                            判词：{result.yong_shen.verdict}
                          </div>
                        )}
                        {result.yong_shen.judgment_dimensions && result.yong_shen.judgment_dimensions.length > 0 && (
                          <div style={{ marginTop:'0.6rem', display:'flex', flexDirection:'column', gap:'0.4rem' }}>
                            <div style={{ fontSize:'var(--text-xs)', fontWeight:600, color:'var(--text-muted)' }}>
                              用神落宫多维断
                            </div>
                            {result.yong_shen.judgment_dimensions.map((d, i) => (
                              <div key={i} style={{ padding:'0.5rem 0.7rem', background:'var(--bg-subtle)',
                                borderRadius:'var(--r-sm)', fontSize:'var(--text-xs)',
                                fontFamily:'var(--font-serif)', color:'var(--text-secondary)', lineHeight:1.7 }}>
                                <span style={{ color:'var(--accent)', fontWeight:600 }}>{d.dim}</span>　{d.text}
                              </div>
                            ))}
                          </div>
                        )}
                        {result.yong_shen.best && (
                          <div style={{ marginTop:'0.6rem', padding:'0.55rem 0.75rem',
                            background:'rgba(26,138,90,0.07)', border:'1px solid rgba(26,138,90,0.25)',
                            borderRadius:'var(--r-sm)', fontSize:'var(--text-xs)',
                            color:'var(--jade)', fontFamily:'var(--font-serif)' }}>
                            最吉格局：{result.yong_shen.best}
                          </div>
                        )}
                        <SectionInterpretation title={<> 用神 · {result.yong_shen.topic} </>} />
                      </div>
                    )}

                    <section className="card qm-purpose-results" aria-label="逐项用事">
                      <h3 className="card-title">本盘用事对读</h3>
                      {Object.keys(result.purpose_analyses || {}).length ? <>
                        <p>按本次盘面逐项核对用事条件；当前占问为「{resultInput?.purpose}」。</p>
                        {Object.entries(result.purpose_analyses).map(([key,item])=>item && <details key={key} open={key === resultInput?.purpose}>
                          <summary>{item.purpose || key}{key === resultInput?.purpose?' · 本次占问':''}</summary>
                          {[item.principle,item.advanced,item.recommendation,item.warning].filter(v=>typeof v==='string'&&v).map((text,i)=><p key={i}>{text}</p>)}
                        </details>)}
                        <SectionInterpretation title="本盘用事对读" />
                      </> : <p>{isDual ? ui('本实验盘用于日时两层对照。查看具体用事的用神落宫与条件，请在修改参数中选择时家九宫飞布。') : ui('本次主盘没有返回分项用事解读；可在同页核对九宫星门与用神定位。')}</p>}
                    </section>
                  </div>
                )}

                {/* ═══ TAB: 应期推算 ═══ */}
                {tab === 'timing' && (
                  <div style={{ display:'flex', flexDirection:'column', gap:'1rem' }}>
                    {/* 用神宫应期（具体地支·填实冲空·冲墓开库） */}
                    {result.yingqi?.rows?.length > 0 && (
                      <div className="card card-glow">
                        <div className="card-title">用神宫应期 · 事应何时</div>
                        <div style={{ padding:'0.6rem 0.85rem', background:'var(--bg-subtle)',
                          borderRadius:'var(--r-sm)', 
                          fontFamily:'var(--font-serif)', fontSize:'var(--text-xs)',
                          color:'var(--text-muted)', lineHeight:1.7, marginBottom:'0.7rem' }}>
                          {result.yingqi.summary}
                        </div>
                        <div style={{ display:'flex', flexDirection:'column', gap:'0.5rem' }}>
                          {result.yingqi.rows.map((r, i) => (
                            <div key={i} style={{ padding:'0.55rem 0.75rem',
                              background:'var(--surface)', borderRadius:'var(--r-sm)',
                              border:'1px solid var(--border)' }}>
                              <div style={{ display:'flex', gap:'0.5rem', alignItems:'center',
                                marginBottom:'0.3rem', flexWrap:'wrap' }}>
                                <span style={{ fontWeight:700, color:'var(--accent)',
                                  fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)' }}>
                                  {r.role} {r.symbol}
                                </span>
                                <span style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)' }}>
                                  @ {r.palace} {r.quality}
                                </span>
                                {(r.flags||[]).map((f,j) => (
                                  <span key={j} style={{ fontSize:'var(--text-2xs)', padding:'1px 6px',
                                    borderRadius:'4px', background:'rgba(192,57,43,0.1)',
                                    color:'#c0392b', fontFamily:'var(--font-serif)' }}>{f}</span>
                                ))}
                              </div>
                              <p style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)',
                                color:'var(--text-secondary)', lineHeight:1.78 }}>{r.yingqi}</p>
                            </div>
                          ))}
                        </div>
                        <SectionInterpretation title={<> 用神宫应期 · 事应何时 </>} />
                      </div>
                    )}

                    {result.timing && (
                      <>
                        <div className="card card-glow">
                          <div className="card-title">应期总判</div>
                          <div style={{ padding:'0.75rem 1rem', background:'var(--accent-bg)',
                            border:'1px solid var(--accent-dim)', borderRadius:'var(--r-md)',
                            fontFamily:'var(--font-serif)', fontSize:'var(--text-base)',
                            color:'var(--text-primary)', lineHeight:1.88 }}>
                            {result.timing.speed}
                          </div>
                          <div style={{ marginTop:'0.6rem', fontSize:'var(--text-xs)',
                            color:'var(--text-muted)', fontFamily:'var(--font-serif)' }}>
                            原因：{result.timing.speed_reason}
                          </div>
                          <SectionInterpretation title={<> 应期总判 </>} />
                        </div>

                        <div className="card">
                          <div className="card-title">值符推算法</div>
                          <p style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)',
                            color:'var(--text-secondary)', lineHeight:1.82 }}>
                            {result.timing.fu_method}
                          </p>
                          <p style={{ marginTop:'0.5rem', fontFamily:'var(--font-serif)',
                            fontSize:'var(--text-sm)', color:'var(--text-secondary)', lineHeight:1.82 }}>
                            {result.timing.shi_method}
                          </p>
                          <SectionInterpretation title={<> 值符推算法 </>} />
                        </div>

                        <div className="card">
                          <div className="card-title">《奇门法穷》三法</div>
                          {Object.entries(result.timing.three_methods || {}).map(([k, v]) => (
                            <div key={k} style={{ marginBottom:'0.7rem', padding:'0.65rem 0.85rem',
                              background:'var(--bg-subtle)', borderRadius:'var(--r-sm)' }}>
                              <div style={{ fontWeight:600, color:'var(--accent)',
                                marginBottom:'0.3rem', fontSize:'var(--text-sm)' }}>{k}</div>
                              <p style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)',
                                color:'var(--text-secondary)', lineHeight:1.78 }}>{v}</p>
                            </div>
                          ))}
                          <SectionInterpretation title={<> 《奇门法穷》三法 </>} />
                        </div>

                        <div className="card">
                          <div className="card-title">应期总则</div>
                          <p style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)',
                            color:'var(--text-secondary)', lineHeight:1.88 }}>
                            {result.timing.general}
                          </p>
                          <div style={{ marginTop:'0.75rem', padding:'0.55rem 0.75rem',
                            background:'rgba(196,88,10,0.06)', border:'1px solid rgba(196,88,10,0.22)',
                            borderRadius:'var(--r-sm)', fontSize:'var(--text-xs)',
                            color:'var(--orange)', fontFamily:'var(--font-serif)' }}>
                            {result.timing.fu_shi_order}
                          </div>
                          <SectionInterpretation title={<> 应期总则 </>} />
                        </div>
                      </>
                    )}
                  </div>
                )}

                {/* ═══ TAB: 择吉 ═══ */}
                {tab === 'zeji' && (
                  <div style={{ display:'flex', flexDirection:'column', gap:'1rem' }}>
                    <div className="card">
                      <div className="card-title">奇门择吉 · {resultInput?.purpose}</div>
                      <p style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)',
                        color:'var(--text-muted)', lineHeight:1.8, marginBottom:'0.75rem' }}>
                        合参择日（建除·黄道·宜忌）与奇门时盘（吉门吉星吉奇·吉格），
                        为本次排局的「{resultInput?.year}{ui("年")}{resultInput?.month}月 · {resultInput?.purpose}」筛选「日 × 时辰 × 方位」。
                        左侧可改占问类型与年月。
                      </p>
                      <button className="btn-primary" disabled={zejiLoading} onClick={runZeji}>
                        {zejiLoading ? '排吉中…' : `排吉（${resultInput?.year}年${resultInput?.month}月·${resultInput?.purpose}）`}
                      </button>
                      {zejiError && <div className="error-box">⚠ {zejiError}</div>}
                      <SectionInterpretation title={<> 奇门择吉 · {resultInput?.purpose} </>} />
                    </div>

                    {zejiResult?.best_times?.length > 0 && (
                      <div className="card">
                        <div className="card-title">
                          最佳时空 <span style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)', fontWeight:400 }}>
                            （扫描 {zejiResult.scanned_days} 吉日 × {zejiResult.scanned_times} 时盘）
                          </span>
                        </div>
                        <div style={{ display:'flex', flexDirection:'column', gap:'0.5rem' }}>
                          {zejiResult.best_times.map((c, i) => (
                            <div key={i} style={{ padding:'0.6rem 0.8rem',
                              background: i===0 ? 'var(--accent-bg)' : 'var(--surface)',
                              border:`1px solid ${i===0 ? 'var(--accent-dim)' : 'var(--border)'}`,
                              borderRadius:'var(--r-sm)' }}>
                              <div style={{ display:'flex', gap:'0.5rem', alignItems:'center',
                                flexWrap:'wrap', marginBottom:'0.3rem' }}>
                                <span style={{ fontWeight:700, color:'var(--accent)',
                                  fontFamily:'var(--font-serif)', fontSize:'var(--text-md)' }}>
                                  {i+1}. {c.date} {c.shichen}
                                </span>
                                <span style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)',
                                  fontFamily:'var(--font-serif)' }}>{c.ganzhi}·{c.officer}{ui("日")}{c.huangdao?'·黄道':''}</span>
                                <span style={{ marginLeft:'auto', fontSize:'var(--text-xs)',
                                  color:'var(--text-muted)' }}>
                                  总{c.total_score}（日{c.day_score}+奇{c.qimen_score}）
                                </span>
                              </div>
                              <div style={{ display:'flex', gap:'0.4rem', alignItems:'center', flexWrap:'wrap' }}>
                                <span className="badge badge-jade">吉方 {c.best_dir}</span>
                                <span style={{ fontSize:'var(--text-xs)', color:'var(--text-secondary)',
                                  fontFamily:'var(--font-serif)' }}>
                                  {c.best_palace} · {c.best_door}{c.best_star}
                                </span>
                                {(c.ji_ge||[]).map((g,j) => (
                                  <span key={j} style={{ fontSize:'var(--text-2xs)', padding:'1px 6px',
                                    borderRadius:'4px', background:'rgba(39,174,96,0.1)',
                                    color:'#27ae60', fontFamily:'var(--font-serif)' }}>{g}</span>
                                ))}
                                {(c.xiong_ge||[]).map((g,j) => (
                                  <span key={j} style={{ fontSize:'var(--text-2xs)', padding:'1px 6px',
                                    borderRadius:'4px', background:'rgba(192,57,43,0.1)',
                                    color:'#c0392b', fontFamily:'var(--font-serif)' }}>{g}</span>
                                ))}
                              </div>
                            </div>
                          ))}
                        </div>
                        <div style={{ marginTop:'0.6rem', fontSize:'var(--text-xs)',
                          color:'var(--text-faint)', fontFamily:'var(--font-serif)',
                          fontStyle:'italic', lineHeight:1.6 }}>
                          {zejiResult.note}
                        </div>
                        <SectionInterpretation title={<> 
                          最佳时空 <span style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)', fontWeight:400 }}>
                            （扫描 {zejiResult.scanned_days} 吉日 × {zejiResult.scanned_times} 时盘）
                          </span>
                         </>} />
                      </div>
                    )}
                  </div>
                )}

                {/* AI Interpret */}
                {/* 综合断 · 总汇合参（九宫盘之后） */}
                {tab !== 'chart' && recordDetails}
                {result?.master_synthesis?.available && (() => {
                  const QC = { 吉:'#27ae60', 中:'var(--accent)', 凶:'#c0392b' }
                  const ms = result.master_synthesis
                  const pc = QC[ms.overall_quality] || 'var(--accent)'
                  return (
                    <EngineReading title="局势解读" ms={ms} fullData={result} module="qimen">
                      <div style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-md)', fontWeight:600,
                        color:pc, marginBottom:'0.5rem' }}>
                        {ms.ju} · 占{ms.purpose} · 综断<span style={{ color:pc }}>{ms.overall_quality}</span>
                      </div>
                      <div style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-base)', lineHeight:1.7,
                        color:'var(--text-secondary)', padding:'0.5rem 0.7rem', background:`${pc}10`,
                         marginBottom:'0.7rem' }}>
                        {ms.headline}
                      </div>
                      <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(160px,1fr))', gap:'6px', marginBottom:'0.7rem' }}>
                        {(ms.dimension_verdicts || []).map((dv, i) => {
                          const c = QC[dv.quality] || '#888'
                          return (
                            <div key={i} style={{ padding:'0.4rem 0.6rem', background:'var(--bg-subtle)',
                              borderRadius:'var(--r-sm)' }}>
                              <span style={{ fontWeight:700, fontSize:'var(--text-sm)' }}>{dv.dim}</span>
                              <span style={{ color:c, fontSize:'var(--text-xs)', marginLeft:6 }}>{dv.quality}</span>
                              <div style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)', marginTop:2,
                                fontFamily:'var(--font-serif)', lineHeight:1.5 }}>{dv.verdict}</div>
                            </div>
                          )
                        })}
                      </div>
                      {(ms.integrated_paragraphs || []).map((p, i) => (
                        <p key={i} style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)',
                          lineHeight:1.8, color:'var(--text-secondary)', margin:'0.3rem 0' }}>{ui(p)}</p>
                      ))}
                      {ms.master_advice && (
                        <div style={{ marginTop:'0.5rem', padding:'0.5rem 0.7rem', background:'var(--bg-subtle)',
                          borderRadius:'var(--r-sm)', fontSize:'var(--text-sm)', fontFamily:'var(--font-serif)',
                          color:'var(--text-secondary)' }}>
                          <b style={{ color:pc }}>总建议 · </b>{ms.master_advice}
                        </div>
                      )}
                    </EngineReading>
                  )
                })()}

                {/* 局势总论 · 定盘（综合总论 hero） */}
                <QimenOverview data={result} />
                <QimenSynthesis data={result} />
                <QimenPerspectives data={result} />
                <QimenConsistencyAudit data={result} />

                <div style={{ marginTop:'1rem' }}>
                  <AiInterpretPanel module="qimen" data={result} extraContext={[resultInput?.purpose,resultInput?.question].filter(Boolean).join(' · ')} />
                </div>
              </>
            )}
          </div>
        </ResultWorkspace>
      </div>
      {showShare && <ShareImage data={sharePlate} module="qimen" onClose={() => setShowShare(false)} />}
    </div>
  )
}

/* ── Palace Detail Card (on click) ── */
function PalaceDetail({ palace: p }) {
  const qs = QUALITY_STYLE[p.quality] || QUALITY_STYLE['平']
  return (
    <div className="card" style={{ border:`1.5px solid ${qs.border}`, background: qs.bg }}>
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:'0.75rem' }}>
        <div style={{ fontFamily:'var(--font-title)', fontSize:'var(--text-md)', color: qs.text }}>
          {p.palace_name} · {PALACE_DIR[p.position]}方
        </div>
        {p.quality && <span className={`badge ${p.is_auspicious ? 'badge-jade' : p.quality==='大凶' ? 'badge-red' : 'badge-muted'}`}>
          {p.quality}
        </span>}
      </div>

      {/* Four-panel breakdown */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:'0.5rem', marginBottom:'0.85rem' }}>
        {[
          { label:'天·九星', val:p.star, sub:p.star_meaning, color:'#b5a07a' },
          { label:'人·八门', val:p.door, sub:p.door_meaning, color:'#4a7a5a' },
          { label:'地·宫位', val:p.gong_wx||'', sub:p.palace_name?.slice(0,2), color:'#4a6a8a' },
          { label:'神·八神', val:p.deity, sub:p.deity_meaning, color:'#a85840' },
        ].map(item => (
          <div key={item.label} style={{ textAlign:'center', padding:'0.5rem 0.3rem',
            background:'var(--surface)', borderRadius:'var(--r-sm)', border:'1px solid var(--border)' }}>
            <div style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)', marginBottom:'4px' }}>{item.label}</div>
            <div style={{ fontWeight:700, color:item.color, fontSize:'var(--text-sm)' }}>{item.val}</div>
            <div style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)', lineHeight:1.4, marginTop:'2px' }}>{item.sub}</div>
          </div>
        ))}
      </div>

      {/* Stem info */}
      {p.stem && (
        <div style={{ display:'flex', gap:'0.5rem', alignItems:'center', marginBottom:'0.6rem' }}>
          <span style={{ fontFamily:'var(--font-display)', fontSize:'var(--text-xl)',
            color: STEM_COLOR[p.stem] || 'var(--text-muted)' }}>{p.stem}</span>
          {p.stem_info && (
            <span style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)',
              fontFamily:'var(--font-serif)' }}>{p.stem_info}</span>
          )}
        </div>
      )}

      {/* 天地盘奇仪生克：不将关系直接着色为最终吉凶 */}
      {p.sd_rel && (
        <div style={{ padding:'0.4rem 0.65rem', borderRadius:'var(--r-sm)',
          background: 'var(--surface)',
          border: '1px solid var(--border)',
          fontSize:'var(--text-xs)', color: 'var(--text-muted)',
          fontFamily:'var(--font-serif)', marginBottom:'0.55rem' }}>
          {p.sd_rel}
        </div>
      )}

      {p.layers?.star_season?.available && <details style={{ marginBottom:'0.65rem', fontSize:'var(--text-xs)', lineHeight:1.7 }}>
        <summary>九星得时 · {p.layers.star_season.month_branch}月 · 分法对照</summary>
        {p.layers.star_season.variants.map(v => <p key={v.method_id}>{v.source}：{v.state}。{v.basis}</p>)}
        <p>{p.layers.star_season.note}</p>
      </details>}

      {/* 多层级格态：明确门克宫/宫克门、值符击刑的条件与出处 */}
      {p.layers?.flags?.length > 0 && (
        <div style={{ display:'flex', flexDirection:'column', gap:'0.3rem', marginBottom:'0.55rem' }}>
          {p.layers.flags.map((f, i) => {
            const col = f.nature==='吉' ? '#27ae60' : f.nature==='中' ? '#b5a07a' : '#c0392b'
            return (
              <div key={i} style={{ display:'grid', gridTemplateColumns:'auto 1fr', gap:'0.4rem',
                alignItems:'start', fontSize:'var(--text-xs)', fontFamily:'var(--font-serif)',
                lineHeight:1.55 }}>
                <span style={{ fontWeight:700, color:col, whiteSpace:'nowrap' }}>{f.type}</span>
                <div style={{ color:'var(--text-muted)' }}>
                  <span>{f.desc}</span>
                  {f.source && <details style={{ marginTop:'0.2rem' }}>
                    <summary>所据篇章与适用范围</summary>
                    <p>{f.source} · {f.source_note}</p>
                    {PATTERN_SOURCE_URLS.has(f.source_url) &&
                      <a href={f.source_url} target="_blank" rel="noopener noreferrer">对读原篇 ↗</a>}
                  </details>}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Door yi/ji */}
      {(p.door_yi?.length > 0 || p.door_ji?.length > 0) && (
        <div style={{ display:'flex', gap:'0.75rem', fontSize:'var(--text-xs)',
          color:'var(--text-muted)', flexWrap:'wrap' }}>
          {p.door_yi?.length > 0 && (
            <div>
              <span style={{ color:'#4a7a5a', fontWeight:600 }}>宜：</span>
              {p.door_yi.slice(0,3).join('·')}
            </div>
          )}
          {p.door_ji?.length > 0 && (
            <div>
              <span style={{ color:'#a85840', fontWeight:600 }}>忌：</span>
              {p.door_ji.slice(0,2).join('·')}
            </div>
          )}
        </div>
      )}

      {/* Yanbo */}
      {p.door_yanbo && (
        <div style={{ marginTop:'0.55rem', fontSize:'var(--text-xs)', color:'var(--accent)',
          fontFamily:'var(--font-serif)', fontStyle:'italic', borderTop:'1px solid var(--border)',
          paddingTop:'0.5rem' }}>
          《烟波》：{p.door_yanbo}
        </div>
      )}
    </div>
  )
}

/* ── Zhifu Zhishi Panel ── */
function ZhifuZhishiPanel({ data: d }) {
  if (!d) return <div className="card"><p style={{ color:'var(--text-muted)' }}>无数据</p></div>
  const relStyle = d.relationship?.level === '大凶' ? 'badge-red'
                  : d.relationship?.level?.includes('吉') ? 'badge-jade' : 'badge-muted'
  return (
    <div style={{ display:'flex', flexDirection:'column', gap:'0.9rem' }}>
      {/* Verdict */}
      <div className="card card-glow">
        <div className="card-title">值符值使综合判断</div>
        <div style={{ padding:'0.75rem 1rem', background:'var(--accent-bg)',
          border:'1px solid var(--accent-dim)', borderRadius:'var(--r-md)',
          fontFamily:'var(--font-serif)', fontSize:'var(--text-base)',
          color:'var(--text-primary)', lineHeight:1.9 }}>
          {d.verdict}
        </div>
        <div style={{ marginTop:'0.55rem', fontSize:'var(--text-xs)',
          color:'var(--text-faint)', fontFamily:'var(--font-serif)' }}>
          {d.priority}
        </div>
        <SectionInterpretation title={<> 值符值使综合判断 </>} />
      </div>

      {/* Zhifu + Zhishi side by side */}
      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:'0.85rem' }}>
        {/* 值符 */}
        <div className="card" style={{ borderColor:'rgba(196,88,10,0.28)' }}>
          <div style={{ fontFamily:'var(--font-title)', color:'#b5a07a',
            fontSize:'var(--text-md)', marginBottom:'0.65rem', letterSpacing:'0.06em' }}>
            值符（{d.zhifu?.star}）
          </div>
          <div style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)',
            marginBottom:'0.5rem', fontFamily:'var(--font-serif)' }}>{d.zhifu?.role}</div>
          <div style={{ display:'flex', flexDirection:'column', gap:'0.35rem', fontSize:'var(--text-xs)' }}>
            <div><span style={{ color:'var(--text-faint)' }}>宫位：</span>
              <span style={{ color:'var(--text-primary)' }}>{d.zhifu?.palace}</span></div>
            <div><span style={{ color:'var(--text-faint)' }}>奇仪：</span>
              <span style={{ color: STEM_COLOR[d.zhifu?.stem] || 'var(--text-muted)',
                fontFamily:'var(--font-display)', fontSize:'var(--text-md)' }}>{d.zhifu?.stem}</span></div>
            <div><span style={{ color:'var(--text-faint)' }}>八神：</span>
              <span style={{ color:'var(--text-secondary)' }}>{d.zhifu?.deity}</span></div>
            <div><span style={{ color:'var(--text-faint)' }}>旺衰：</span>
              <span style={{ color: d.zhifu?.wangshuai==='旺' ? '#4a7a5a' : '#a85840' }}>
                {d.zhifu?.wangshuai}</span></div>
          </div>
          {d.zhifu?.desc && (
            <div style={{ marginTop:'0.55rem', fontSize:'var(--text-xs)', color:'var(--text-muted)',
              fontFamily:'var(--font-serif)', lineHeight:1.7,
              borderTop:'1px solid var(--border)', paddingTop:'0.45rem' }}>
              {d.zhifu?.desc}
            </div>
          )}
        </div>

        {/* 值使 */}
        <div className="card" style={{ borderColor:'rgba(34,112,168,0.28)' }}>
          <div style={{ fontFamily:'var(--font-title)', color:'#4a6a8a',
            fontSize:'var(--text-md)', marginBottom:'0.65rem', letterSpacing:'0.06em' }}>
            值使（{d.zhishi?.door}）
          </div>
          <div style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)',
            marginBottom:'0.5rem', fontFamily:'var(--font-serif)' }}>{d.zhishi?.role}</div>
          <div style={{ display:'flex', flexDirection:'column', gap:'0.35rem', fontSize:'var(--text-xs)' }}>
            <div><span style={{ color:'var(--text-faint)' }}>宫位：</span>
              <span style={{ color:'var(--text-primary)' }}>{d.zhishi?.palace}</span></div>
            <div><span style={{ color:'var(--text-faint)' }}>奇仪：</span>
              <span style={{ color: STEM_COLOR[d.zhishi?.stem] || 'var(--text-muted)',
                fontFamily:'var(--font-display)', fontSize:'var(--text-md)' }}>{d.zhishi?.stem}</span></div>
            <div><span style={{ color:'var(--text-faint)' }}>九星：</span>
              <span style={{ color:'var(--text-secondary)' }}>{d.zhishi?.star}</span></div>
            <div><span style={{ color:'var(--text-faint)' }}>吉凶：</span>
              <span style={{ color: d.zhishi?.auspicious ? '#4a7a5a' : '#a85840' }}>
                {d.zhishi?.auspicious ? '值使吉门' : '值使凶门'}</span></div>
          </div>
          {d.zhishi?.yanbo && (
            <div style={{ marginTop:'0.55rem', fontSize:'var(--text-xs)', color:'var(--accent)',
              fontFamily:'var(--font-serif)', fontStyle:'italic',
              borderTop:'1px solid var(--border)', paddingTop:'0.45rem' }}>
              《烟波》：{d.zhishi?.yanbo}
            </div>
          )}
        </div>
      </div>

      {/* Relationship card */}
      <div className="card">
        <div className="card-title">符使关系</div>
        <div style={{ display:'flex', gap:'0.65rem', alignItems:'center', marginBottom:'0.65rem' }}>
          <span className={`badge ${relStyle}`} style={{ fontSize:'var(--text-sm)', padding:'0.2rem 0.65rem' }}>
            {d.relationship?.name}
          </span>
          <span className={`badge ${relStyle}`}>{d.relationship?.level}</span>
        </div>
        <p style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)',
          color:'var(--text-secondary)', lineHeight:1.85 }}>
          {d.relationship?.detail}
        </p>
        <div style={{ marginTop:'0.6rem', padding:'0.5rem 0.75rem',
          background:'var(--bg-subtle)', borderRadius:'var(--r-sm)',
          fontSize:'var(--text-xs)', color:'var(--text-muted)', fontFamily:'var(--font-serif)' }}>
          引：{d.classical_ref}
        </div>
        <SectionInterpretation title={<> 符使关系 </>} />
      </div>

      {/* Zhifu-zhishi rules table */}
      <div className="card">
        <div className="card-title">符使断法要诀</div>
        {[
          { cond:'符使同宫', level:'大吉', desc:'方向与执行一致，大事可成' },
          { cond:'符生使',   level:'吉',   desc:'贵人支持执行，顺' },
          { cond:'使生符',   level:'次吉', desc:'费力可成，需主动推动' },
          { cond:'符克使',   level:'吉',   desc:'有阻力但正常，可成' },
          { cond:'使克符',   level:'大凶', desc:'执行逆方向，极难成功' },
          { cond:'值使逢空', level:'凶',   desc:'执行无力，停滞不了了之' },
        ].map((item, i) => {
          const isGood = item.level.includes('吉') && item.level !== '大凶'
          return (
            <div key={i} style={{ display:'grid', gridTemplateColumns:'72px 48px 1fr',
              gap:'0.6rem', padding:'0.42rem 0', borderBottom:'1px solid var(--border)',
              fontSize:'var(--text-xs)', alignItems:'center' }}>
              <span style={{ fontWeight:600, color: isGood ? '#4a7a5a' : '#a85840' }}>{item.cond}</span>
              <span className={`badge ${isGood ? 'badge-jade' : 'badge-red'}`}>{item.level}</span>
              <span style={{ color:'var(--text-muted)', fontFamily:'var(--font-serif)' }}>{item.desc}</span>
            </div>
          )
        })}
        <SectionInterpretation title={<> 符使断法要诀 </>} />
      </div>
    </div>
  )
}

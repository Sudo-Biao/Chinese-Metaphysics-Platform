import { useUiCopy } from '../../i18n/useUiCopy'
import ReadableText from '../../components/UI/ReadableText'
import { ReadingSections } from '../../components/UI/ReadingSection'
import SectionInterpretation from '../../components/UI/SectionInterpretation'
import ResultWorkspace from '../../components/UI/ResultWorkspace'
import { clickable } from '../../utils/a11y'
import React, { useEffect, useRef, useState, Component } from 'react'
import BaziBirthCard from './BirthForm'
import { validBirthDate } from '../../utils/birthCalendar'
import BaziChartGuide from './BaziChartGuide'
import AiInterpretPanel from '../../components/UI/AiInterpretPanel'
import BaziInsightsBar from './BaziInsightsBar'
import BaziMingjuSynthesis from './BaziMingjuSynthesis'
import BaziPerspectives from './BaziPerspectives'
import BaziConsistencyAudit from './BaziConsistencyAudit'
import BaziTiaohouPanel from './BaziTiaohouPanel'
import BaziSizhuPlate from './BaziSizhuPlate'
import BaziNatalReport from './BaziNatalReport'
import BaziMethodBasis from './BaziMethodBasis'
import ChengguCalendarBasis from './ChengguCalendarBasis'
import { resultStatusLabel } from '../../utils/resultLabels'
import { baziApi, ziweiApi }  from '../../api/client'
import { useNotifyStore } from '../../store/settingsStore'
import { useHistoryStore } from '../../store/historyStore'
import ShareImage from '../../components/UI/ShareImage'
import EngineReading from '../../components/EngineReading'
import CompletenessNotice from '../../components/UI/CompletenessNotice'
import './BaziPage.css'

/* ── Error Boundary — prevents blank screen on any render crash ── */
class ErrorBoundary extends Component {
  constructor(props) { super(props); this.state = { error: null } }
  static getDerivedStateFromError(e) { return { error: e } }
  componentDidCatch(e, info) { console.error('BaZi render error:', e, info) }
  render() {
    if (this.state.error) return (
      <div className="card card-danger" style={{ textAlign:'center', padding:'2rem' }}>
        <div style={{ fontSize:'var(--reading-mark, 1.1875rem)', marginBottom:'0.75rem' }}>⚠</div>
        <p style={{ color:'var(--red-light)', fontFamily:'var(--font-serif)', marginBottom:'0.75rem' }}>
          显示结果时发生错误，请重新点击推算。
        </p>
        <div style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)', fontFamily:'var(--font-mono)' }}>
          {this.state.error.message}
        </div>
        <button className="btn btn-sm" style={{ marginTop:'1rem' }}
          onClick={() => this.setState({ error: null })}>重试</button>
      </div>
    )
    return this.props.children
  }
}

const TABS = [
  { id: 'chart',    label: '命盘' },
  { id: 'profile',  label: '日主' },
  { id: 'fortune',  label: '运势' },
  { id: 'career',   label: '事业' },
  { id: 'marriage', label: '婚姻' },
  { id: 'health',   label: '健康' },
  { id: 'wealth',   label: '财运' },
  { id: 'compat',   label: '合婚' },
  { id: 'chenggu',  label: '称骨' },
]

const WX_COLOR = { 木:'#27ae60', 火:'#e74c3c', 土:'#f39c12', 金:'#95a5a6', 水:'#3498db' }
const defaultBirth = () => ({
  year:1990, month:6, day:14, hour:8, minute:0, gender:'male',
  is_lunar:false, is_leap_month:false, province:null, city:null,
})
const blankBirth = () => ({year:'',month:'',day:'',hour:'',minute:0,gender:'',is_lunar:false,is_leap_month:false,province:null,city:null})
const ANALYSES = {
  chart:['四柱命盘','先排出四柱，再读日主、月令与十神。'],
  profile:['日主分析','从日干与月令入手，核对得令、得地与生扶。'],
  fortune:['大运流年','先确认出生时刻，再按本次查询日期排大运与流年。'],
  career:['事业分析','从命盘中的十神与月令讨论传统职业象义。'],
  marriage:['婚姻分析','区分夫妻宫、配偶星和具体成立条件。'],
  health:['五行与养生文化','分看天干、藏干与月令，再读五行的传统对应。'],
  wealth:['财星分析','看看财星在哪里，盘中有哪些生财、分财与财生官的联系。'],
  compat:['双人合婚','先分别录入两人的出生资料，再比较两组四柱。'],
  chenggu:['称骨','按农历年月日与时辰核对称骨条目；不与四柱格局混算。'],
}
function birthReady(v) {
  const integer=(n,min,max)=>n!==''&&n!=null&&Number.isInteger(Number(n))&&Number(n)>=min&&Number(n)<=max
  return validBirthDate(v)&&
    integer(v.hour,0,23)&&integer(v.minute??0,0,59)&&['male','female','男','女'].includes(v.gender)
}

function localCivilDate() {
  const now = new Date()
  return [now.getFullYear(), now.getMonth()+1, now.getDate()].map(n=>String(n).padStart(2,'0')).join('-')
}
function fortunePeriod(isoDate) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(isoDate)) return null
  const [year, month, day] = isoDate.split('-').map(Number)
  return validBirthDate({year, month, day, is_lunar:false}) ? {query_year:year, query_month:month, query_day:day} : null
}

export default function BaziPage() {
  const ui=useUiCopy()

  const [tab, setTab]       = useState('chart')
  const [birth, setBirth]   = useState(defaultBirth())
  const [birth2, setBirth2] = useState(blankBirth)
  const [fortuneDate, setFortuneDate] = useState(localCivilDate)
  const [origin, setOrigin] = useState('示例资料')
  const [result, setResult] = useState(null)
  const [resultBirth, setResultBirth] = useState(null)
  const [resultParameters, setResultParameters] = useState(null)
  const [withReportAI, setWithReportAI] = useState(false)
  const [reportRun, setReportRun] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError]   = useState(null)
  const { notify }          = useNotifyStore()
  const { addRecord }       = useHistoryStore()
  const [showShare, setShowShare] = useState(false)
  const requestVersion = useRef(0)
  const inFlight = useRef(null)
  const navRef = useRef(null)
  useEffect(() => {
    const nav=navRef.current
    if (!nav) return
    const reveal=()=>{
      const selected=nav.querySelector('button[aria-pressed=true]')
      if (!selected || nav.scrollWidth <= nav.clientWidth) return
      const item=selected.getBoundingClientRect(), viewport=nav.getBoundingClientRect()
      if(item.left<viewport.left) nav.scrollLeft+=item.left-viewport.left
      else if(item.right>viewport.right) nav.scrollLeft+=item.right-viewport.right
    }
    reveal()
    if (typeof ResizeObserver!=='function') return
    const observer=new ResizeObserver(reveal);observer.observe(nav)
    return ()=>observer.disconnect()
  },[tab])

  useEffect(() => () => { requestVersion.current += 1; inFlight.current = null }, [])

  const selectTab = next => {
    if (next === tab) return
    // A previous analysis may still be calculating. It no longer owns this view.
    requestVersion.current += 1
    inFlight.current = null
    setTab(next); setResult(null); setResultBirth(null); setResultParameters(null)
    setLoading(false); setError(null); setShowShare(false)
  }

  const period=fortunePeriod(fortuneDate)
  const readyA=birthReady(birth),readyB=birthReady(birth2),paired=tab==='compat',ready=readyA&&(!paired||readyB)&&(tab!=='fortune'||!!period)
  const setPrimary=value=>{setBirth(value);setOrigin('已填写')}
  const supplyProfile=value=>{setBirth({...blankBirth(),...value});setOrigin('账号资料')}
  const run = async () => {
    if (!ready || inFlight.current !== null) return
    const version = ++requestVersion.current
    inFlight.current = version
    const isCurrent = () => version === requestVersion.current
    setLoading(true); setError(null)
    try {
      const natalInput={...birth,use_true_solar_time:!!(birth.province || birth.city)}
      let data, parameters = natalInput
      if (tab === 'chart' || tab === 'profile') {
        data = await baziApi.chart(parameters)
      }
      else if (tab === 'fortune') {
        parameters = {birth: natalInput, ...period}
        data = await baziApi.fortune(parameters)
      }
      else if (tab === 'career')  data = await baziApi.career(parameters)
      else if (tab === 'marriage') data = await baziApi.marriage(parameters)
      else if (tab === 'health')  data = await baziApi.health(parameters)
      else if (tab === 'wealth')  data = await baziApi.wealth(parameters)
      else if (tab === 'chenggu') {parameters={...birth};data = await baziApi.chenggu(parameters)}
      else if (tab === 'compat') {
        parameters = { person_a: { ...birth }, person_b: { ...birth2 } }
        data = await baziApi.compatibility(parameters)
      }
      if (!isCurrent()) return
      setReportRun(tab === 'chart' ? { version, auto: withReportAI } : null)
      setResult(data)
      setResultBirth({ ...birth })
      setResultParameters({ analysis: tab, ...parameters })
      // Auto-save to history
      if (data && (tab === 'chart' || tab === 'profile') && data.day_master) {
        addRecord({
          module: 'bazi', tab,
          birth: { year:birth.year, month:birth.month, day:birth.day, hour:birth.hour, gender:birth.gender },
          summary: `${data.day_master}日主 · ${data.strength} · ${data.pattern}`,
          pillars: `${data.year_pillar?.tiangan||''}${data.year_pillar?.dizhi||''} ${data.month_pillar?.tiangan||''}${data.month_pillar?.dizhi||''} ${data.day_pillar?.tiangan||''}${data.day_pillar?.dizhi||''} ${data.hour_pillar?.tiangan||''}${data.hour_pillar?.dizhi||''}`,
        })
      }
      notify('计算完成', 'success')
    } catch (e) { if (isCurrent()) { setError(e.message); notify(e.message, 'error') } }
    finally { if (isCurrent()) { inFlight.current = null; setLoading(false) } }
  }

  const exportText = () => {
    if (!result) return
    const lines = [
      '════════ 八字命盘 ════════',
      `四柱：${result.year_pillar?.tiangan||''}${result.year_pillar?.dizhi||''} ${result.month_pillar?.tiangan||''}${result.month_pillar?.dizhi||''} ${result.day_pillar?.tiangan||''}${result.day_pillar?.dizhi||''} ${result.hour_pillar?.tiangan||''}${result.hour_pillar?.dizhi||''}`,
      `日主：${result.day_master}（${result.day_master_wuxing}）· ${result.strength}`,
      `格局：${result.pattern} — ${result.pattern_desc||''}`,
      result.taiyuan ? `胎元：${result.taiyuan.label}` : '',
      result.minggong ? `命宫：${result.minggong.label}` : '',
      result.shengong ? `身宫：${result.shengong.label}` : '',
      result.renyuan_siling?.phase ? `人元司令：${result.renyuan_siling.phase}` : '',
      result.true_solar_time ? `真太阳时：${result.true_solar_time.corrected}（校正${result.true_solar_time.diff_minutes}分钟）` : '',
      '',
      `神煞：${(result.shensha||[]).map(s=>s.name).join('、')}`,
      '',
      '═══════════════════════════',
      `生成时间：${new Date().toLocaleString()}`,
      '八卦推演系统',
    ].filter(Boolean).join('\n')
    navigator.clipboard.writeText(lines).then(() => notify('命盘已复制到剪贴板', 'success'))
  }

  return (
    <div className="page bazi-page bz-r4">
      <header className="bz-mast">
        <div>
          <h1>{ui("八字")}</h1>
          <p>{ui("四柱命理与条件合参")}</p>
        </div>
        {result && result.day_master && (
          <div className="bazi-page-actions">
            <button className="btn btn-sm" onClick={exportText} title="复制命盘文本">{ui("复制命盘")}</button>
            <button className="btn btn-sm" onClick={() => setShowShare(true)} title={ui("生成分享图")}>{ui("分享图")}</button>
          </div>
        )}
      </header>
      {showShare && <ShareImage data={result} module="bazi" onClose={() => setShowShare(false)} />}
      <div className="bz-body">
        <div className="bazi-workspace-nav" ref={navRef} role="group" aria-label="八字分析类型">
          {TABS.map(t => <button type="button" key={t.id} onClick={() => selectTab(t.id)}
            aria-pressed={tab === t.id}>{ui(t.label)}</button>)}
        </div>
        <ResultWorkspace result={result} loading={loading} error={error} title={`八字${TABS.find(item => item.id === tab)?.label || ''}结果`} module="bazi" parameters={resultParameters}>
          <div className="bz-entry">
            <div className="bz-intro"><h2>{ui(ANALYSES[tab][0])}</h2><p>{ui(ANALYSES[tab][1])}</p></div>
            <div className="bz-pair">
              <BaziBirthCard who="a" values={birth} onChange={setPrimary} onFillProfile={supplyProfile} title={paired?'甲方资料':'出生资料'} status={readyA?origin:'待填写'}/>
              {paired?<BaziBirthCard who="b" values={birth2} onChange={setBirth2} title="乙方资料" status={readyB?'已填写':'待填写'}/>:
                <BirthReview tab={tab} birth={birth} ready={readyA}/>}
            </div>
            {tab === 'fortune' && <label className="bz-field bz-period-field">
              <span>{ui('岁运查询日期（公历）')}</span>
              <input type="date" value={fortuneDate} min="1900-01-01" max="2100-12-31" required onChange={e=>setFortuneDate(e.target.value)} />
            </label>}
            {tab === 'chart' && <label className="bz-natal-opt"><input type="checkbox" checked={withReportAI} onChange={e => setWithReportAI(e.target.checked)} />
              <span>{ui('排盘后同时请 DeepSeek 解读')}<small>{ui('可选，仅发送命盘依据。未勾选也会生成完整的本命详解。')}</small></span></label>}
            <div className="bz-entry-footer"><p role="status">{!readyA?'还需填写'+(paired?'甲方的':'')+'出生日期、时间及性别。':paired&&!readyB?'还需填写乙方的出生资料。':tab==='fortune'&&!period?ui('请选择 1900 至 2100 年内的有效查询日期。'):paired?ui('双方资料齐全，可开始合参。'):origin==='示例资料'?ui('当前为示例资料，可直接试排，或改为自己的生辰。'):ui('出生资料已就绪，请核对后推算。')}</p>
              <button type="button" className="bz-submit" onClick={run} disabled={loading||!ready}>{loading?ui('推算中…'):paired?ui('开始合参'):ui('开始推算')}</button></div>
            {error&&!result&&<p className="error-box" role="alert">{error}</p>}
            <ReverseToolCard />
          </div>
          {/* Right: results */}
          <div>
            {loading && !result && <div className="loading"><div className="spinner"/><p>正在推演命盘…</p></div>}
            {(!loading || result) && (
              <ErrorBoundary key={tab}>
                {result && <BaziResult tab={tab} data={result} birth={resultBirth} reportRun={reportRun} />}
              </ErrorBoundary>
            )}
          </div>
        </ResultWorkspace>
      </div>
    </div>
  )
}

function BirthReview({tab,birth,ready}) {
  const ui=useUiCopy()

  const two=n=>String(n).padStart(2,'0')
  const calendar=birth.is_lunar?'农历':'公历'
  const rows=[
    ['出生日期',birth.year&&birth.month&&birth.day ? ui(calendar)+' '+ui('{y}年{leap}{m}月{d}日').replace('{y}',birth.year).replace('{leap}',birth.is_lunar&&birth.is_leap_month?ui('闰'):'').replace('{m}',birth.month).replace('{d}',birth.day):'尚未填全'],
    ['出生时刻',birth.hour!==''&&birth.minute!=='' ? two(birth.hour)+':'+two(birth.minute??0) : '尚未填全'],
    ['出生地',[birth.province,birth.city].filter(Boolean).join(' · ')||'未指定'],
    ['本次分析',ANALYSES[tab][0]],
  ]
  return <section className="bz-record bz-review" aria-label="本次排盘资料核对">
    <div className="bz-record-head"><h3>{ui("排盘前核对")}</h3><span className={!ready?'is-empty':''}>{ready?ui('资料齐全'):ui('等待资料')}</span></div>
    <dl>{rows.map(([label,value])=><div key={label}><dt>{ui(label)}</dt><dd>{label==='出生地' && (birth.province||birth.city) ? value : ui(value)}</dd></div>)}</dl>
    <p>{ui(tab==='chenggu'?'先核对历法换算，再读逐项重量及对应歌诀。':'先看盘面事实，再读成立条件、反例与未决项。神煞与诊断分不单独决定结论。')}</p>
  </section>
}

function BaziResult({ tab, data, birth, reportRun }) {
  const withStatus = content => <><CompletenessNotice data={data} />{content}</>
  if (tab === 'chart')    return withStatus(<><ChartResult data={data} birth={birth} reportRun={reportRun} /><AiInterpretPanel module="bazi" data={data} extraContext="命盘" /></>)
  if (tab === 'profile')  return withStatus(<><ProfileResult data={data} /><AiInterpretPanel module="bazi" data={data} extraContext="日主性格" /></>)
  if (tab === 'fortune')  return withStatus(<><FortuneResult key={JSON.stringify(data.calculation_input?.values)} data={data} /><AiInterpretPanel module="bazi" data={data} extraContext="运势" /></>)
  if (tab === 'career')   return withStatus(<><CareerResult data={data} /><AiInterpretPanel module="bazi" data={data} extraContext="事业" /></>)
  if (tab === 'marriage') return withStatus(<><MarriageResult data={data} /><AiInterpretPanel module="bazi" data={data} extraContext="婚姻" /></>)
  if (tab === 'health')   return withStatus(<><HealthResult data={data} /><AiInterpretPanel module="bazi" data={data} extraContext="健康" /></>)
  if (tab === 'wealth')   return withStatus(<><WealthResult data={data} /><AiInterpretPanel module="bazi" data={data} extraContext="财运" /></>)
  if (tab === 'compat')   return withStatus(<><CompatResult data={data} /><AiInterpretPanel module="bazi" data={data} extraContext="合婚" /></>)
  if (tab === 'chenggu')  return withStatus(<><ChengguResult data={data} /><AiInterpretPanel module="bazi" data={data} extraContext="称骨民俗记录；与四柱格局分析分开，不能据此推断命运" /></>)
  return null
}

/* ── Chart ── */
function ChartResult({ data, birth, reportRun }) {
  const ui=useUiCopy()

  const q = data.strength_info?.monthly_status
  const shensha = data.shensha || []
  return (
    <div className="result-section">
      <div className="card">
        <BaziSizhuPlate chart={data} />
        <details className="bazi-calculation-details">
          <summary>命盘概要与历法口径 <span>{data.day_master}日主 · {data.strength}</span></summary>
          <div className="kv-grid">
            <span className="kv-label">{ui("日主")}</span>
            <span className="kv-value accent">{data.day_master}（{data.day_master_wuxing}）</span>
            <span className="kv-label">旺衰候选</span>
            <span className="kv-value">
              {data.strength}
              {q && <span className="badge badge-muted" style={{ marginLeft:'0.5rem', fontSize:'var(--text-xs)' }}>{q}</span>}
            </span>
            <span className="kv-label">四时背景</span>
            <span className="kv-value">
              {data.strength_info?.deling ? (
                <>✓ <strong style={{ color:'var(--jade)' }}>得令</strong>（{q}）</>
              ) : data.strength_info?.deqi ? (
                <>◐ <strong style={{ color:'var(--gold)' }}>得气</strong>（{q} — 月令生身但非同气）</>
              ) : (
                <>✗ 不得令（{q}）</>
              )}
              <span style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)', marginLeft:'0.5rem' }}>
                引擎计数：帮{data.strength_info?.help_score || 0}/泄{data.strength_info?.drain_score || 0}
              </span>
            </span>
            <span className="kv-label">格局</span>
            <span className="kv-value accent">{data.pattern}</span>
            <span className="kv-label">格局解</span>
            <span className="kv-value" style={{ fontSize:'var(--text-sm)', color:'var(--text-secondary)' }}>{data.pattern_desc}</span>
          </div>
        </details>
        <BaziMethodBasis strengthInfo={data.strength_info} commander={data.renyuan_siling} />

        {/* ── 胎元·命宫·身宫·人元司令 ── */}
        <div style={{ display:'flex', flexWrap:'wrap', gap:'0.5rem', marginTop:'0.75rem' }}>
          {data.taiyuan && <span className="badge badge-gold">胎元 {data.taiyuan.label}</span>}
          {data.minggong && <span className="badge badge-jade">命宫 {data.minggong.label}</span>}
          {data.shengong && <span className="badge badge-muted">身宫 {data.shengong.label}</span>}
          {data.renyuan_siling?.phase && <span className="badge" style={{ background:'rgba(207,59,44,0.1)', color:'var(--accent)', border:'1px solid var(--accent-dim)' }}>人元 {data.renyuan_siling.phase}</span>}
        </div>

        {/* ── 真太阳时校正 ── */}
        {data.true_solar_time && (
          <div style={{ marginTop:'0.5rem', fontSize:'var(--text-xs)', color:'var(--text-muted)', fontFamily:'var(--font-mono)', padding:'0.4rem 0.6rem', background:'var(--bg-subtle)' }}>
            真太阳时：{data.true_solar_time.original} → {data.true_solar_time.corrected}（{data.true_solar_time.city} {data.true_solar_time.longitude}°E，校正{data.true_solar_time.diff_minutes>0?'+':''}{data.true_solar_time.diff_minutes}分钟）
            {data.time_basis?.note && <p style={{ margin:'0.4rem 0 0', lineHeight:1.7 }}>{data.time_basis.note}</p>}
          </div>
        )}
      </div>

      <BaziNatalReport key={reportRun?.version ?? data.natal_report?.report_id} chart={data} autoRead={reportRun?.auto} />
      <details className="result-workspace-visual">
        <summary>五行与大运辅助图</summary>
        <BaziChartGuide chart={data}/>
      </details>

      {/* ── 命局总论（连贯叙述，串起各项·非词条罗列）── */}
      {/* ── 综合论断 · 总汇合参（四柱命盘之后）── */}
      {data.master_synthesis?.available && (() => {
        const QC = { 吉:'#27ae60', 中:'var(--accent)', 凶:'#c0392b' }
        const ms = data.master_synthesis
        const pc = QC[ms.overall_quality] || 'var(--accent)'
        return (
          <EngineReading title="命盘解读" ms={ms} fullData={data} module="bazi"
            companions={[{ module:'ziwei', label:'紫微', fetch: () => ziweiApi.chart({ year:+birth.year, month:+birth.month, day:+birth.day, hour:+birth.hour, minute:+birth.minute || 0, gender:birth.gender, is_lunar:birth.is_lunar, is_leap_month:!!birth.is_leap_month }) }]}>
            <div style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-md)', fontWeight:600,
              color:pc, marginBottom:'0.6rem' }}>
              {ms.day_master}日主 · {ms.ming_label} · 综评<span style={{ color:pc }}>{ms.overall_quality}</span>
            </div>
            <div style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-base)', lineHeight:1.7,
              color:'var(--text-secondary)', padding:'0.5rem 0.7rem', background:`${pc}10`,
               marginBottom:'0.7rem' }}>
              {ms.headline}
            </div>
            {/* 单点：分域速览 */}
            <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(150px,1fr))', gap:'6px', marginBottom:'0.7rem' }}>
              {(ms.dimension_verdicts || []).map((dv, i) => {
                const c = QC[dv.quality] || '#888'
                return (
                  <div key={i} style={{ padding:'0.4rem 0.6rem', background:'var(--bg-subtle)',
                    borderRadius:'var(--r-sm)' }}>
                    <span style={{ fontWeight:700, fontSize:'var(--text-sm)' }}>{dv.domain}</span>
                    <span style={{ color:c, fontSize:'var(--text-xs)', marginLeft:6 }}>{dv.quality}</span>
                    <div style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)', marginTop:2,
                      fontFamily:'var(--font-serif)', lineHeight:1.5 }}>{dv.verdict}</div>
                  </div>
                )
              })}
            </div>
            {/* 组合：汇总段落 */}
            {(ms.integrated_paragraphs || []).map((p, i) => (
              <ReadableText key={i} text={p} />
            ))}
            {/* 汇总：总建议 */}
            {ms.master_advice && (
              <div style={{ marginTop:'0.5rem', padding:'0.5rem 0.7rem', background:'var(--bg-subtle)',
                borderRadius:'var(--r-sm)', fontSize:'var(--text-sm)', fontFamily:'var(--font-serif)',
                color:'var(--text-secondary)' }}>
                <b style={{ color:pc }}>总建议 · </b><ReadableText text={ms.master_advice} />
              </div>
            )}
          </EngineReading>
        )
      })()}

      {data.overview?.available && (() => {
        const QC = { 吉:'#27ae60', 中:'var(--accent)', 凶:'#c0392b' }
        const ov = data.overview
        const pc = QC[ov.quality] || 'var(--accent)'
        const WXC = { 木:'#27ae60', 火:'#e74c3c', 土:'#f39c12', 金:'#95a5a6', 水:'#3498db' }
        return (
          <div className="card card-glow" style={{  }}>
            <div className="card-title">命局总论 · 定盘</div>

            {/* 命局定盘·第一眼即见 */}
            <div style={{ display:'flex', alignItems:'center', gap:'0.9rem', flexWrap:'wrap',
              padding:'0.7rem 0.9rem', marginBottom:'0.75rem',
              background:`${pc}10` }}>
              <div style={{ display:'flex', flexDirection:'column', alignItems:'center', flexShrink:0 }}>
                <div style={{ fontFamily:'var(--font-display)', fontSize:'var(--reading-key, 1.375rem)',
                  fontWeight:700, color:WXC[data.day_master_wuxing]||'var(--accent)', lineHeight:1 }}>
                  {data.day_master}
                </div>
                <div style={{ fontSize:'var(--text-2xs)', color:'var(--text-faint)', marginTop:2 }}>{ui("日主")}</div>
              </div>
              <div style={{ minWidth:0, flex:1 }}>
                <div style={{ display:'flex', alignItems:'center', gap:'0.45rem', flexWrap:'wrap' }}>
                  <span style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-md)',
                    color:'var(--text-primary)', fontWeight:600 }}>{ov.pattern || data.pattern}</span>
                  {ov.pattern_status && (
                    <span style={{ fontSize:'var(--text-xs)', fontWeight:700, color:pc,
                      padding:'1px 8px', background:`${pc}1a`, border:`1px solid ${pc}55` }}>
                      {ov.pattern_status}
                    </span>
                  )}
                  <span style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)' }}>· {data.strength}</span>
                </div>
                <div style={{ display:'flex', gap:'0.6rem', marginTop:'0.35rem', flexWrap:'wrap',
                  fontSize:'var(--text-xs)' }}>
                  {ov.yong_shen_wx && <span style={{ color:WXC[ov.yong_shen_wx] }}>用神 <b>{ov.yong_shen_wx}</b></span>}
                  {ov.ji_shen_wx && <span style={{ color:WXC[ov.ji_shen_wx] }}>忌神 <b>{ov.ji_shen_wx}</b></span>}
                </div>
                {ov.verdict_line && (
                  <div style={{ fontSize:'var(--text-sm)', color:'var(--text-secondary)',
                    fontFamily:'var(--font-serif)', lineHeight:1.6, marginTop:'0.35rem' }}>
                    <ReadableText text={ov.verdict_line} />
                  </div>
                )}
              </div>
            </div>

            {/* 逐节详论 */}
            <div style={{ display:'flex', flexDirection:'column', gap:'0.55rem' }}>
              <ReadingSections sections={ov.paragraphs.filter(p => p.title !== '一生大局')} />
            </div>
            <SectionInterpretation title={<> 命局总论 · 定盘 </>} />
          </div>
        )
      })()}

      <BaziMingjuSynthesis data={data} />
      <BaziPerspectives data={data} />
      <BaziConsistencyAudit data={data} />
      <BaziInsightsBar data={data} />
      <BaziTiaohouPanel chart={data} />
      {shensha.length > 0 && (
        <div className="card">
          <div className="card-title">神煞 · 单项传统释义</div>
          <div style={{ display:'flex', flexWrap:'wrap', gap:'0.5rem', marginBottom:'0.75rem' }}>
            {shensha.map((s, i) => (
              <span key={i} className="badge badge-gold">{s.name} · {s.pillar}</span>
            ))}
          </div>
          <div style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)', fontFamily:'var(--font-serif)', lineHeight:1.7 }}>
            <div style={{ marginBottom:6, color:'var(--text-faint)' }}>以下只释单项象义，不离四柱旺衰、喜忌、刑冲与成破救应单独下断。</div>
            {shensha.some(s=>s.name==='天乙贵人') && <div>◆ 天乙贵人：古法多取贵人扶助之象，是否得力仍看落柱、旺衰与冲合。</div>}
            {shensha.some(s=>s.name==='文昌贵人') && <div>◆ 文昌贵人：古法多取文思与学业之象，须与印星、食伤及格局同参。</div>}
            {shensha.some(s=>s.name==='驿马') && <div>◆ 驿马：多取迁动奔走之象；为利为劳，须看其所临十神与喜忌。</div>}
            {shensha.some(s=>s.name==='华盖') && <div>◆ 华盖：多取清高、技艺或宗教之象，不据一星直接断孤独。</div>}
            {shensha.some(s=>s.name==='羊刃') && <div>◆ 羊刃：多取刚健急烈之象；得制与否、是否为忌，须随全局判断。</div>}
            {/* ── 新增 8 神煞断语（《三命通会》《滴天髓》）── */}
            {shensha.some(s=>s.name==='天德贵人') && <div>◆ 天德贵人：传统取德助与缓解之象，不能替代全局成败判断。</div>}
            {shensha.some(s=>s.name==='月德贵人') && <div>◆ 月德贵人：传统取柔和与助缘之象，效力须随月令和组合核验。</div>}
            {shensha.some(s=>s.name==='学堂') && <div>◆ 学堂：传统取学习与文教之象，须与印食配置同参。</div>}
            {shensha.some(s=>s.name==='词馆') && <div>◆ 词馆：传统取文辞才艺之象，不直接等同功名结果。</div>}
            {shensha.some(s=>s.name==='国印') && <div>◆ 国印：传统取印信、秩序与责任之象，是否显用仍看格局。</div>}
            {shensha.some(s=>s.name==='天罗') && <div>◆ 天罗：传统取拘滞之象；性别、日干与组合口径随流派而异。</div>}
            {shensha.some(s=>s.name==='地网') && <div>◆ 地网：传统取牵滞之象；不得由单项推断婚姻或现实灾害。</div>}
            {shensha.some(s=>s.name==='灾煞') && <div>◆ 灾煞：传统取突发与扰动之象，仅作风险提醒，不作事件预言。</div>}
            {shensha.some(s=>s.name==='魁罡') && <div>◆ 魁罡：传统取刚决之象；成格、破格与喜忌须另行核验。</div>}
            {shensha.some(s=>s.name==='金舆') && <div>◆ 金舆：传统取安享与资助之象，不能单独推出财富结论。</div>}
            {shensha.some(s=>s.name==='红艳煞') && <div>◆ 红艳煞：传统取情感吸引之象，不对人格或关系结果作定性。</div>}
            {shensha.some(s=>s.name==='天厨贵人') && <div>◆ 天厨贵人：食禄丰厚，衣食无忧</div>}
            {shensha.some(s=>s.name==='桃花') && <div>◆ 桃花星：异性缘佳，多才多艺，但需防色困</div>}
            {shensha.some(s=>s.name==='将星') && <div>◆ 将星：领袖之才，主威权统率</div>}
            {shensha.some(s=>s.name==='孤辰') && <div>◆ 孤辰：易孤独清冷，男命忌见</div>}
            {shensha.some(s=>s.name==='寡宿') && <div>◆ 寡宿：易孤独寡居，女命忌见</div>}
            {shensha.some(s=>s.name==='劫煞') && <div>◆ 劫煞：主破财、灾祸，需谨慎理财</div>}
            {shensha.some(s=>s.name==='亡神') && <div>◆ 亡神：主消耗失去，但亦主谋略</div>}
            {shensha.some(s=>s.name==='咸池') && <div>◆ 咸池（桃花）：异性缘重，需防淫煞</div>}
          </div>
          <SectionInterpretation title={<> 神煞 · 单项传统释义 </>} />
        </div>
      )}

      {/* 人生四域详断（全功能激活：事业/财运/婚姻/健康 各专域单点专断） */}
      {data.life_aspects && (() => {
        const la = data.life_aspects
        const domains = [
          ['career', '事业', la.career, (c) => ({
            line: c.analysis,
            tags: c.career_fields || [],
          })],
          ['wealth', '财运', la.wealth, (w) => ({
            line: w.analysis, sub: w.level,
            tags: w.wealth_wx ? [`财星五行·${w.wealth_wx}`] : [],
          })],
          ['marriage', '婚姻', la.marriage, (m) => ({
            line: m.analysis, sub: m.quality,
            tags: (m.spouse_stars || []).length ? [`配偶星·${(m.spouse_stars||[]).join('')}`] : [],
          })],
          ['health', '五行与养生文化', la.health, (h) => ({
            line: h.analysis,
            tags: [],
          })],
        ].filter(([, , v]) => v)
        if (!domains.length) return null
        return (
          <div className="card">
            <div className="card-title">人生四域详断 · 事业 / 财运 / 婚姻 / 健康</div>
            <div className="bz-domain-cards">
              {domains.map(([key, label, v, fn]) => {
                const info = fn(v)
                return (
                  <div key={key} style={{ padding:'0.7rem 0.8rem', background:'var(--bg-subtle)',
                    borderRadius:'var(--r-md)' }}>
                    <div style={{ fontWeight:700, fontSize:'var(--text-base)', marginBottom:'0.3rem' }}>{label}</div>
                    {info.sub && <div style={{ fontSize:'var(--text-xs)', color:'var(--accent)', marginBottom:4 }}>{info.sub}</div>}
                    <div style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)', lineHeight:1.7,
                      color:'var(--text-secondary)' }}>{info.line}</div>
                    {(info.tags || []).length > 0 && (
                      <div style={{ display:'flex', flexWrap:'wrap', gap:4, margin:'0.4rem 0' }}>
                        {info.tags.map((t, i) => (
                          <span key={i} style={{ fontSize:'var(--text-xs)', padding:'1px 7px',
                            background:'var(--bg-card)', borderRadius:'var(--r-sm)', color:'var(--text-faint)' }}>{t}</span>
                        ))}
                      </div>
                    )}
                    {v.reading_sections?.length>0 && <details className="bz-domain-evidence"><summary>看本盘依据</summary><ReadingPoints rows={v.reading_sections}/></details>}
                  </div>
                )
              })}
            </div>
            <SectionInterpretation title={<> 人生四域详断 · 事业 / 财运 / 婚姻 / 健康 </>} />
          </div>
        )
      })()}

      {/* D: 组合断（神煞组合 + 格局成破评断） */}
      {data.combos && (
        <div className="card">
          <div className="card-title">组合断 · 格局成破 / 神煞相会</div>
          {data.combos.geju_evaluation?.verdict && (
            <div style={{ marginBottom:'0.7rem', padding:'0.6rem 0.85rem',
              borderRadius:'var(--r-sm)', background:'var(--accent-glow)',

              fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)',
              color:'var(--text-secondary)', lineHeight:1.75 }}>
              <b style={{ color:'var(--accent)' }}>
                {data.combos.geju_evaluation.status || '格局'}
              </b>　{data.combos.geju_evaluation.verdict}
            </div>
          )}
          {data.combos.shensha_combos?.combos?.length > 0 && (
            <div style={{ display:'flex', flexDirection:'column', gap:'0.4rem' }}>
              {data.combos.shensha_combos.combos.map((cb, i) => {
                const col = cb.nature==='吉' ? '#27ae60' : cb.nature==='凶' ? '#c0392b' : 'var(--accent-dim)'
                return (
                  <div key={i} style={{ display:'grid', gridTemplateColumns:'auto 1fr',
                    gap:'0.5rem', alignItems:'start', padding:'0.35rem 0.5rem',
                    background:'var(--bg-raised)', 
                    borderRadius:'var(--r-sm)' }}>
                    <span style={{ fontSize:'var(--text-sm)', fontWeight:700, color:col,
                      fontFamily:'var(--font-serif)', whiteSpace:'nowrap' }}>{cb.name}</span>
                    <span style={{ fontSize:'var(--text-sm)', color:'var(--text-secondary)',
                      fontFamily:'var(--font-serif)', lineHeight:1.6 }}>{cb.desc}</span>
                  </div>
                )
              })}
              <div style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)',
                fontFamily:'var(--font-serif)', fontStyle:'italic', marginTop:'0.2rem' }}>
                {data.combos.shensha_combos.summary}
              </div>
            </div>
          )}
          <SectionInterpretation title={<> 组合断 · 格局成破 / 神煞相会 </>} />
        </div>
      )}

      {data.shishen_summary?.length > 0 && (
        <div className="card">
          <div className="card-title">十神分布 · 五行力量</div>
          <div style={{ display:'flex', flexDirection:'column', gap:'0.5rem' }}>
            {data.shishen_summary?.map((s, i) => {
              const SHISHEN_MEANING = {
                '比肩':'同类帮扶，主自立独立', '劫财':'竞争争财，主决断魄力',
                '食神':'发泄才华，主口福享乐', '伤官':'才华过人，主创新突破',
                '正财':'踏实求财，主正职薪资', '偏财':'意外之财，主投资偏业',
                '正官':'约束规范，主仕途地位', '七杀':'权威魄力，主竞争压力',
                '正印':'学问贵人，主文化修养', '偏印':'偏门技艺，主独特才能',
              }
              return (
                <div key={i} style={{ padding:'0.5rem 0.75rem', background:'var(--bg-raised)', borderRadius:'var(--radius-sm)', border:'1px solid var(--border)' }}>
                  <div style={{ display:'flex', alignItems:'center', gap:'0.75rem', marginBottom:'0.25rem' }}>
                    <span style={{ width:'48px', color:'var(--accent)', fontFamily:'var(--font-display)', fontWeight:600 }}>{s.shishen}</span>
                    <div style={{ flex:1, background:'var(--bg-overlay)', borderRadius:0, height:'6px', overflow:'hidden' }}>
                      <div style={{ width:`${Math.min(100,s.count*22)}%`, height:'100%', background:'var(--accent)', borderRadius:0 }} />
                    </div>
                    <span style={{ width:'24px', textAlign:'right', color:'var(--text-muted)', fontSize:'var(--text-sm)' }}>{s.count}</span>
                    <span className="badge badge-muted" style={{ fontSize:'var(--text-xs)' }}>{s.strength}</span>
                  </div>
                  <div style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)', paddingLeft:'56px' }}>{SHISHEN_MEANING[s.shishen]||''}</div>
                </div>
              )
            })}
          </div>
          <SectionInterpretation title={<> 十神分布 · 五行力量 </>} />
        </div>
      )}
      {/* 文献归属不等于逐字原文；校勘状态由后端证据契约决定。 */}
      {data.classical_statements?.available && (
        <div className="card" style={{  }}>
          <div className="card-title">传统文献线索 · 校勘状态</div>
          <p className="text-muted" style={{ margin:'0 0 .65rem', fontSize:'var(--text-xs)' }}>
            未绑定具体版本与正文段落的内容仅作整理释义，不标作古籍逐字原文。
          </p>
          <div style={{ display:'flex', flexDirection:'column', gap:'0.55rem' }}>
            {data.classical_statements.statements.map((s,i) => (
              <div key={i} style={{ padding:'0.5rem 0.7rem', background:'var(--bg-raised)' }}>
                <div style={{ display:'flex', gap:'0.4rem', alignItems:'baseline', marginBottom:'2px', flexWrap:'wrap' }}>
                  <span style={{ fontSize:'var(--text-xs)', fontWeight:700, color:'#a8741a',
                    fontFamily:'var(--font-serif)' }}>{s.display_source || s.source}</span>
                  <span style={{ fontSize:'var(--text-2xs)', color:'var(--text-faint)' }}>{s.text_role_label || '来源待核'} · {s.topic} · {s.title}</span>
                  {s.source_fulltext && !s.source_fulltext.inventory_complete && <span className="text-muted" style={{ fontSize:'var(--text-2xs)' }}>对应文字全本待补齐</span>}
                </div>
                <div style={{ fontSize:'var(--text-sm)', color:'var(--text-secondary)',
                  fontFamily:'var(--font-serif)', lineHeight:1.8 }}>{s.text}</div>
              </div>
            ))}
          </div>
          <SectionInterpretation title={<> 传统文献线索 · 校勘状态 </>} />
        </div>
      )}
    </div>
  )
}

/* ── Profile (日主深度) ── */
function ProfileResult({ data }) {
  const p = data.day_master_profile || {}
  const y = data.yong_shen || {}
  const si = data.strength_info || {}
  return <div className="result-section">
    <section className="card">
      <div className="card-title">日主与全盘条件</div>
      <h2>{data.day_master}{data.day_master_wuxing} · {data.pattern}</h2>
      <p>{p.symbol}是日干的传统象义，不是个人性格、疾病或伴侣标签。以下按本盘月令、根气与各条取用路线核对。</p>
      <div><ReadableText text={si.assessment_note} /></div>
      <ApplicationConditions context={{ relevant_stems:y.stem_evidence || [], rule_routes:data.geju_cheng_bai?.condition_evaluation?.route_checks || [],
        source_chapter_ids:data.geju_cheng_bai?.condition_evaluation?.source_chapter_ids || [] }} />
      <SectionInterpretation title={<> 日主与全盘条件 </>} />
    </section>
    <section className="card">
      <div className="card-title">分路取用 · 不混同不同方法</div>
      <div><ReadableText text={y.analysis} /></div>
      {(y.routes || []).map(route => <article key={route.method} style={{ borderTop:'1px solid var(--border)', padding:'14px 0' }}>
        <h3>{route.method}</h3><div><ReadableText text={route.reason} /></div>
        {route.candidate_stems?.length > 0 && <p>调候候选：{route.candidate_stems.join('、')}；出现与可用须分别核查。</p>}
        {route.candidate_pattern && <p>月令候选：{route.candidate_pattern}</p>}
        {route.day_master_roots && <p>根气位置：{route.day_master_roots.map(r => r.location + r.stem + '（' + r.root_level + '）').join('、') || '本盘未见同五行藏根'}</p>}
      </article>)}
      <SectionInterpretation title={<> 分路取用 · 不混同不同方法 </>} />
    </section>
  </div>
}

/* ── Fortune ── */
function FortuneResult({ data }) {
  const ui=useUiCopy()

  const queriedDay=data.calculation_input?.values?.query_day
  const initialDay=queriedDay ? (data.liuri||[]).findIndex(row=>row.day===queriedDay) : -1
  const [view, setView] = useState(initialDay>=0?'liuri':'dayun')
  const [selectedLn, setSelectedLn] = useState(null)
  const [selectedLy, setSelectedLy] = useState(null)
  const [selectedLr, setSelectedLr] = useState(initialDay>=0?initialDay:null)
  const Q_COLOR = { 吉:'#27ae60', 凶:'var(--red-light)', 平:'var(--text-muted)' }
  return (
    <div className="result-section">
      <div className="tab-bar">
        {[['dayun','大运'],['liunian','流年'],['liuyue','流月'],['liuri','流日'],['liushi','流时']].map(([v,l]) => (
          <button key={v} className={`tab ${view===v?'active':''}`} onClick={() => setView(v)}>{l}</button>
        ))}
      </div>

      {view === 'dayun' && (
        <div className="card">
          <div className="card-title">大运十年周期</div>
          <div style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)', marginBottom:'0.75rem', fontFamily:'var(--font-serif)' }}>
            大运按十年列示。《三命通会·论大运》先论四柱根基，再核运气与岁运作用；不以运干一项代断全运。
          </div>
          <div style={{ display:'flex', flexDirection:'column', gap:'0.5rem' }}>
            {data.dayun?.map((dy, i) => (
              <div key={i} style={{
                display:'flex', alignItems:'center', gap:'1rem',
                padding:'0.65rem 0.9rem',
                background: dy.quality==='吉' ? 'var(--accent-glow)' : dy.quality==='凶' ? 'var(--red-glow)' : 'var(--bg-raised)',
                border:`1px solid ${dy.quality==='吉'?'var(--accent-dim)':dy.quality==='凶'?'var(--red-glow)':'var(--border)'}`,
              }}>
                <span style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-lg)', color:'var(--accent)', width:'44px', fontWeight:600 }}>
                  {dy.tiangan}{dy.dizhi}
                </span>
                <div style={{ flex:1 }}>
                  <div style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)' }}>
                    {dy.start_year} 年起，至 {dy.end_year} 年交下一运 · 约 {dy.start_age} 岁起
                  </div>
                  <div style={{ fontSize:'var(--text-sm)', color:'var(--text-secondary)', marginTop:'0.1rem' }}>
                    <TransitReading row={dy}/>
                  </div>
                </div>
                <span className="badge badge-muted">{dy.transit_decision?.display_label || dy.dm_shishen}</span>
              </div>
            ))}
          </div>
          <SectionInterpretation title={<> 大运十年周期 </>} />
        </div>
      )}

      {view === 'liunian' && (
        <div className="card">
          <div className="card-title">流年运势</div>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fill,minmax(110px,1fr))', gap:'0.4rem' }}>
            {data.liunian?.slice(0,40).map((ly,i) => {
              const hasWarning = ly.warnings && ly.warnings.length > 0
              const suiyunTags = (ly.suiyun?.tags || []).filter(t =>
                t.includes('并临') || t.includes('相战')
              )
              const tagsBrief = (ly.tags || []).filter(t =>
                t.includes('冲') || t.includes('伏吟') || t.includes('反吟')
              ).concat(suiyunTags)
              return (
              <div key={i} {...clickable(() => setSelectedLn(selectedLn===i?null:i))} style={{
                padding:'0.5rem 0.4rem', textAlign:'center', cursor:'pointer',
                background: ly.quality==='吉'?'var(--accent-glow)':ly.quality==='凶'?'var(--red-glow)':'var(--bg-raised)',
                border:`1px solid ${selectedLn===i?'var(--accent)':ly.quality==='吉'?'var(--accent-dim)':ly.quality==='凶'?'var(--red-glow)':'var(--border)'}`,
                position: 'relative',
              }}
              title={(ly.warnings || []).concat(ly.auspicious || []).concat(ly.suiyun?.notes || []).join('；') || ''}
              >
                <div style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)' }}>{ly.year}{ui("年")}</div>
                <div style={{ fontFamily:'var(--font-serif)', color:'var(--accent)', fontSize:'var(--text-md)', fontWeight:600 }}>{ly.tiangan}{ly.dizhi}</div>
                <div style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)' }}>{ly.age}岁</div>
                <div style={{ fontSize:'var(--text-xs)', color: Q_COLOR[ly.quality]||'var(--text-muted)', marginTop:'2px' }}>{ly.shishen_gan}</div>
                {tagsBrief.length > 0 && (
                  <div style={{ marginTop: '3px',
                    display: 'flex', flexWrap: 'wrap', gap: '2px', justifyContent: 'center' }}>
                    {tagsBrief.slice(0,2).map((t,j) => (
                      <span key={j} style={{
                        padding: '1px 4px', fontSize:'var(--text-2xs)',
                        background: 'rgba(192,57,43,0.15)', color: '#c0392b',
                        borderRadius: '4px', fontFamily: 'var(--font-serif)',
                      }}>{t}</span>
                    ))}
                  </div>
                )}
                {hasWarning && (
                  <div style={{ position: 'absolute', top: '2px', right: '4px',
                    color: '#e67e22', fontSize:'var(--text-xs)' }}>⚠</div>
                )}
              </div>
            )})}
          </div>

          {/* 选中流年 · 逐年组合断详解 */}
          {selectedLn !== null && data.liunian?.[selectedLn]?.liunian_combo && (() => {
            const ly = data.liunian[selectedLn]
            const lc = ly.liunian_combo
            const col = lc.quality==='吉'?'#27ae60':lc.quality==='凶'?'#c0392b':'var(--accent)'
            return (
              <div style={{ marginTop:'0.8rem', padding:'0.75rem 1rem', borderRadius:'var(--r-sm)',
                background:'var(--bg-raised)' }}>
                <div style={{ display:'flex', gap:'0.6rem', alignItems:'center', marginBottom:'0.5rem', flexWrap:'wrap' }}>
                  <span style={{ fontFamily:'var(--font-serif)', fontWeight:700, fontSize:'var(--text-lg)', color:'var(--accent)' }}>
                    {ly.year}{ui("年")} {lc.ganzhi}
                  </span>
                  <span style={{ fontSize:'var(--text-xs)', padding:'2px 8px', borderRadius:'4px',
                    background:`${col}22`, color:col, fontWeight:700 }}>
                    {lc.shishen_gan}{lc.shishen_zhi?`/${lc.shishen_zhi}`:''} · {ly.transit_decision?.display_label || '干支对读'}
                  </span>
                </div>
                <p style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)',
                  color:'var(--text-primary)', lineHeight:1.85, marginBottom:'0.5rem' }}>
                  {lc.verdict}
                </p>
                {lc.themes?.length > 0 && (
                  <div style={{ display:'flex', flexDirection:'column', gap:'0.25rem' }}>
                    {lc.themes.map((t,j) => (
                      <div key={j} style={{ fontSize:'var(--text-xs)', color:'var(--text-secondary)',
                        fontFamily:'var(--font-serif)', lineHeight:1.6 }}>· 应事 {t}</div>
                    ))}
                  </div>
                )}
                {ly.suiyun?.notes?.length > 0 && (
                  <div style={{ marginTop:'0.4rem', fontSize:'var(--text-xs)', color:'var(--text-muted)',
                    fontFamily:'var(--font-serif)', lineHeight:1.6 }}>
                    岁运：{ly.suiyun.notes.join('；')}
                  </div>
                )}
              </div>
            )
          })()}
          {selectedLn!==null && data.liunian?.[selectedLn] && !data.liunian[selectedLn].liunian_combo &&
            <TransitReading row={data.liunian[selectedLn]}/>}
          {data.liunian?.some(ly => ly.warnings && ly.warnings.length > 0) && (
            <details style={{ marginTop: '0.75rem', padding: '0.5rem 0.75rem',
              background: 'var(--bg-raised)', borderRadius: 'var(--r-sm)' }}>
              <summary>近年支干作用明细</summary>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)',
                fontFamily: 'var(--font-serif)', lineHeight: 1.7 }}>
                {data.liunian.filter(ly => ly.warnings && ly.warnings.length > 0).slice(0, 8).map((ly, i) => (
                  <div key={i} style={{ marginBottom: '0.35rem',
                    paddingBottom: '0.35rem',
                    borderBottom: '1px dashed var(--border)' }}>
                    <strong style={{ color: 'var(--accent)' }}>
                      {ly.year}年（{ly.tiangan}{ly.dizhi}）{ly.age}岁
                    </strong>
                    {(ly.warnings || []).map((w, j) => (
                      <div key={j} style={{ marginLeft: '0.5rem', marginTop: '2px' }}>
                        · {w}
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            </details>
          )}
          <SectionInterpretation title={<> 流年运势 </>} />
        </div>
      )}

      {view === 'liuyue' && data.liuyue && (
        <div className="card">
          <div className="card-title">流月运势</div>
          <p className="text-muted">从立春后的寅月起排，以下是十二个节月，并非公历一月至十二月。</p>
          {data.liuyue.map((lm,i) => (
            <div key={i}>
              <div {...clickable(()=>setSelectedLy(selectedLy===i?null:i))} style={{
                display:'flex', alignItems:'center', gap:'0.75rem', cursor:'pointer',
                padding:'0.5rem 0.75rem', borderBottom:'1px solid var(--border)',
                background: selectedLy===i?'var(--accent-bg)':'transparent',
              }}>
                <span style={{ whiteSpace:'nowrap', color:'var(--text-muted)', fontSize:'var(--text-sm)' }}>{lm.dizhi}月</span>
                <span style={{ fontFamily:'var(--font-serif)', color:'var(--accent)', width:'40px', fontWeight:600 }}>{lm.tiangan}{lm.dizhi}</span>
                <span style={{ flex:1, fontSize:'var(--text-sm)', color:'var(--text-secondary)' }}>{lm.summary}</span>
                <span style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)' }}>{lm.season_status}</span>
                <span className="badge badge-muted">{lm.transit_decision?.display_label || lm.shishen_gan}</span>
              </div>
              {selectedLy===i && lm.combo && (
                <div style={{ padding:'0.6rem 0.9rem', background:'var(--bg-raised)',
                  borderBottom:'1px solid var(--border)', fontFamily:'var(--font-serif)' }}>
                  <div style={{ fontSize:'var(--text-xs)', color:'var(--accent)', fontWeight:700, marginBottom:'3px' }}>
                    干见{lm.combo.shishen_gan}{lm.combo.shishen_zhi?` · 支本气见${lm.combo.shishen_zhi}`:''}
                  </div>
                  <div style={{ fontSize:'var(--text-sm)', color:'var(--text-secondary)', lineHeight:1.8 }}>{lm.combo.verdict}</div>
                  {lm.combo.themes?.map((t,j)=>(
                    <div key={j} style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)', marginTop:'2px' }}>· 应事 {t}</div>
                  ))}
                </div>
              )}
            </div>
          ))}
          <SectionInterpretation title={<> 流月运势 </>} />
        </div>
      )}

      {view === 'liuri' && (
        <div className="card">
          <div className="card-title">流日运势</div>
          {data.liuri ? (
            <>
            <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fill,minmax(80px,1fr))', gap:'0.3rem' }}>
              {data.liuri.map((ld,i) => (
                <div key={i} {...clickable(()=>setSelectedLr(selectedLr===i?null:i))} style={{
                  padding:'0.35rem', textAlign:'center', fontSize:'var(--text-xs)', cursor:'pointer',
                  background: ld.quality==='吉'?'var(--accent-glow)':ld.quality==='凶'?'var(--red-glow)':'var(--bg-raised)',
                  border:`1px solid ${selectedLr===i?'var(--accent)':ld.quality==='吉'?'var(--accent-dim)':ld.quality==='凶'?'var(--red-glow)':'var(--border)'}`,
                }}>
                  <div style={{ color:'var(--text-muted)' }}>{ld.day}{ui("日")}</div>
                  <div style={{ fontFamily:'var(--font-serif)', color:'var(--accent)', fontSize:'var(--text-sm)', fontWeight:600 }}>{ld.tiangan}{ld.dizhi}</div>
                  <div style={{ color:Q_COLOR[ld.quality]||'var(--text-muted)' }}>{ld.shishen_gan}</div>
                </div>
              ))}
            </div>
            {selectedLr !== null && data.liuri[selectedLr]?.combo && (
              <div aria-label="所选流日的合参" role="region" style={{ marginTop:'0.7rem', padding:'0.6rem 0.9rem', background:'var(--bg-raised)',
                borderRadius:'var(--r-sm)',  fontFamily:'var(--font-serif)' }}>
                <div style={{ fontSize:'var(--text-sm)', fontWeight:700, color:'var(--accent)', marginBottom:'3px' }}>
                  {data.liuri[selectedLr].date} {data.liuri[selectedLr].combo.ganzhi}
                  <span style={{ fontSize:'var(--text-xs)', fontWeight:400, marginLeft:'6px', color:'var(--text-muted)' }}>
                    {data.liuri[selectedLr].combo.shishen_gan} · {data.liuri[selectedLr].transit_decision?.display_label || '干支对读'}
                  </span>
                </div>
                <div style={{ fontSize:'var(--text-sm)', color:'var(--text-secondary)', lineHeight:1.8 }}>
                  {data.liuri[selectedLr].combo.verdict}
                </div>
                {data.liuri[selectedLr].jie_month_segments?.map(seg => <p key={seg.start_inclusive}>
                  <strong>{seg.parent_month}月</strong> · {seg.start_inclusive.slice(11)} 至 {seg.end_exclusive.slice(11) === '00:00:00' ? '次日零时' : seg.end_exclusive.slice(11)}（北京时间，含起点）{seg.combo && <><br/>{seg.combo.verdict}</>}
                </p>)}
              </div>
            )}
            </>
          ) : (
            <div style={{ color:'var(--text-muted)', fontSize:'var(--text-sm)', padding:'1rem', fontFamily:'var(--font-serif)' }}>
              在上方选择要查看的公历年份和月份，即可逐日查看干支与所属节月。
            </div>
          )}
          <SectionInterpretation title={<> 流日运势 </>} />
        </div>
      )}

      {view === 'liushi' && (
        <div className="card">
          <div className="card-title">流时运势 · 十二时辰</div>
          {data.liushi ? (
            <div style={{ display:'flex', flexDirection:'column', gap:'0.35rem' }}>
              {data.liushi.map((ls,i) => (
                <div key={i} className="bz-hour-transit" style={{
                  display:'flex', alignItems:'center', gap:'0.6rem',
                  padding:'0.4rem 0.6rem',
                  background: ls.quality==='吉'?'var(--accent-glow)':ls.quality==='凶'?'var(--red-glow)':'var(--bg-raised)',
                  border:`1px solid ${ls.quality==='吉'?'var(--accent-dim)':ls.quality==='凶'?'var(--red-glow)':'var(--border)'}`,
                }}>
                  <span style={{ width:70, fontFamily:'var(--font-mono)', fontSize:'var(--text-xs)', color:'var(--text-muted)' }}>{ls.time_range}</span>
                  <span style={{ fontFamily:'var(--font-serif)', color:'var(--accent)', width:36, fontWeight:600 }}>{ls.tiangan}{ls.dizhi}</span>
                  <span style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)' }}>{ls.dizhi}时</span>
                  <span style={{ flex:1, fontSize:'var(--text-xs)', color:'var(--text-secondary)' }}>{ls.shishen_gan}</span>
                  <details><summary className="badge badge-muted">{ls.transit_decision?.display_label || '本时作用'}</summary><TransitReading row={ls}/></details>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ color:'var(--text-muted)', fontSize:'var(--text-sm)', padding:'1rem', fontFamily:'var(--font-serif)' }}>
              本次记录只排到了日期之前的层次。重新推算运势，可查看所查当天的十二时辰。
            </div>
          )}
          <SectionInterpretation title={<> 流时运势 · 十二时辰 </>} />
        </div>
      )}
    </div>
  )
}

/* ── Career ── */
function ReadingPoints({rows}) {
  if (!rows?.length) return null
  return <dl className="bz-reading-points">{rows.map(p=><div key={p.title}><dt>{p.title}</dt><dd>{p.text}</dd></div>)}</dl>
}

function TransitReading({row}) {
  const d=row.transit_decision||{}, p=d.pillar_reading
  if(!p) return <ReadableText text={d.reason || row.summary || row.dm_shishen}/>
  return <div className="bz-transit-reading"><strong>{p.lead}</strong><p>{p.interaction}{p.plain}</p>
    <details><summary>月令与根气</summary><p>{p.month}{p.roots}</p>{d.stem_assessment?.reason&&<p>{d.stem_assessment.reason}</p>}</details></div>
}

function ApplicationConditions({ value }) {
  if (!value) return null
  return <div className="card">
    <div className="card-title">本盘条件与作用路径</div>
    <p className="text-muted">{value.pattern} · {value.status_label}</p>
    <div className="kv-grid">
      {(value.relevant_stems || []).map((item, index) => <React.Fragment key={index}>
        <span className="kv-label">{item.location} · {item.exposure}</span>
        <span className="kv-value">{item.stem} · {item.ten_god}{item.root_level ? ` · ${item.root_level}` : ''}
          {item.same_stem_roots?.length ? ` · 根见${item.same_stem_roots.join('、')}` : ''}</span>
      </React.Fragment>)}
    </div>
    {(value.palace_relations || []).map((item, index) => <p key={index}>{item.from}—{item.to}：{item.type}。{item.note}</p>)}
    {(value.route_checks || []).map((route, index) => <details key={index} style={{ marginTop: '.65rem' }}>
      <summary>{route.route} · {route.status_label || (route.structural_candidate ? '结构具备，作用待核' : '前提未齐')}</summary>
      {(route.premises || []).map((condition, i) => <p key={i}>{condition.condition}：{condition.matched ? '已见结构' : '未具备'}
        {condition.evidence?.length ? `（${condition.evidence.map(e => e.location + e.stem).join('、')}）` : ''}</p>)}
      {(route.counter_checks || []).filter(c => c.matched).map((condition, i) => <p key={`counter-${i}`}>制约：{condition.condition}</p>)}
      {(route.unresolved_conditions || [route.requires]).filter(Boolean).map((text, i) => <p key={`pending-${i}`}>须核：{text}</p>)}
    </details>)}
    {(value.source_chapter_ids || []).map(id => <a key={id} className="badge badge-muted" href={`/knowledge?reviewed=${encodeURIComponent(id)}`}>打开所据完整篇章</a>)}
    <p className="text-muted" style={{ marginTop: '.75rem' }}>{value.scope}</p>
    <SectionInterpretation title={<> 本盘条件与作用路径 </>} />
  </div>
}

function CareerResult({ data }) {
  const pc = data.profile_career || {}
  return (
    <div className="result-section">
      <div className="card">
        <div className="card-title">事业条件分析</div>
        <div style={{ fontFamily:'var(--font-serif)', lineHeight:1.85, marginBottom:'1rem' }}><ReadableText text={data.analysis} /></div>
        <ReadingPoints rows={data.reading_sections}/>
        {data.career_fields?.length > 0 && (
          <div style={{ marginBottom:'1rem' }}>
            <div style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)', marginBottom:'0.4rem' }}>推荐行业</div>
            <div style={{ display:'flex', flexWrap:'wrap', gap:'0.4rem' }}>
              {data.career_fields?.map((f,i) => <span key={i} className="badge badge-gold">{f}</span>)}
            </div>
          </div>
        )}
        {data.shishen_advice?.map((a,i) => (
          <div key={i} style={{ display:'flex', gap:'0.5rem', fontSize:'var(--text-base)', color:'var(--text-secondary)', marginTop:'0.4rem' }}>
            <span style={{ color:'var(--accent)', flexShrink:0 }}>◆</span><span>{a}</span>
          </div>
        ))}
        <SectionInterpretation title={<> 事业条件分析 </>} />
      </div>
      <ApplicationConditions value={data.conditional_analysis} />
      {pc.best_fields && (
        <div className="card">
          <div className="card-title">日主性格与职场风格</div>
          <div style={{ marginBottom:'0.75rem' }}>
            <div style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)', marginBottom:'0.35rem' }}>适合行业</div>
            <div style={{ display:'flex', flexWrap:'wrap', gap:'0.4rem' }}>
              {pc.best_fields?.map((f,i) => <span key={i} className="badge badge-muted">{f}</span>)}
            </div>
          </div>
          <div style={{ fontSize:'var(--text-sm)', color:'var(--text-secondary)', fontFamily:'var(--font-serif)', lineHeight:1.7 }}><ReadableText text={pc.work_style} /></div>
          <p style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)', marginTop:'0.5rem' }}>财富观：{pc.wealth_approach}</p>
          <SectionInterpretation title={<> 日主性格与职场风格 </>} />
        </div>
      )}
      {data.personality_traits?.length > 0 && (
        <div className="card">
          <div className="card-title">核心性格优势</div>
          {data.personality_traits?.map((t,i) => (
            <div key={i} style={{ display:'flex', gap:'0.5rem', fontSize:'var(--text-base)', color:'var(--text-secondary)', marginBottom:'0.35rem' }}>
              <span style={{ color:'#27ae60', flexShrink:0 }}>✦</span><span>{t}</span>
            </div>
          ))}
          {data.weaknesses?.length > 0 && (
            <div style={{ marginTop:'0.75rem', paddingTop:'0.6rem', borderTop:'1px dashed var(--border)' }}>
              <div style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)', marginBottom:'0.4rem' }}>需留意的短板</div>
              {data.weaknesses.map((t,i) => (
                <div key={i} style={{ display:'flex', gap:'0.5rem', fontSize:'var(--text-base)', color:'var(--text-secondary)', marginBottom:'0.35rem' }}>
                  <span style={{ color:'#c0392b', flexShrink:0 }}>△</span><span>{t}</span>
                </div>
              ))}
            </div>
          )}
          <SectionInterpretation title={<> 核心性格优势 </>} />
        </div>
      )}
    </div>
  )
}

/* ── Marriage ── */
function MarriageResult({ data }) {
  return (
    <div className="result-section">
      <div className="card">
        <div className="card-title">婚姻感情分析</div>
        <ReadableText text={data.analysis}/><ReadingPoints rows={data.reading_sections}/>
        <div style={{ display:'flex', gap:'0.5rem', marginBottom:'0.75rem', flexWrap:'wrap' }}>
          {data.clash_present && <span className="badge badge-red">日支六冲结构</span>}
          {data.harmony_present && <span className="badge badge-jade">日支六合结构</span>}
          {data.spouse_stars?.length > 0 && <span className="badge badge-gold">配偶星 {data.spouse_stars.join('·')}</span>}
        </div>
        <div className="kv-grid">
          <span className="kv-label">婚姻宫（日支）</span>
          <span className="kv-value accent">{data.spouse_palace}</span>
          <span className="kv-label">配偶星</span>
          <span className="kv-value">{data.spouse_stars?.join('、') || '未见'}</span>
          <span className="kv-label">综合论断</span>
          <span className="kv-value" style={{ fontFamily:'var(--font-serif)', color:'var(--text-secondary)' }}>{data.quality}</span>
        </div>
        <SectionInterpretation title={<> 婚姻感情分析 </>} />
      </div>
      <ApplicationConditions value={data.conditional_analysis} />
      {data.advice?.length > 0 && (
        <div className="card">
          <div className="card-title">感情建议</div>
          {data.advice?.filter(Boolean).map((a,i) => (
            <div key={i} style={{ display:'flex', gap:'0.5rem', fontSize:'var(--text-base)', color:'var(--text-secondary)', marginBottom:'0.4rem' }}>
              <span style={{ color:'var(--accent)', flexShrink:0 }}>◆</span><span>{a}</span>
            </div>
          ))}
          <SectionInterpretation title={<> 感情建议 </>} />
        </div>
      )}
    </div>
  )
}

/* ── Health ── */
function HealthResult({ data }) {
  const wx = data.wx_distribution || {}
  const WX_COLOR = { 木:'#27ae60', 火:'#e74c3c', 土:'#f39c12', 金:'#95a5a6', 水:'#3498db' }
  return (
    <div className="result-section">
      <div className="card">
        <div className="card-title">五行记录与传统养生文化</div>
        <div style={{ fontFamily:'var(--font-serif)', lineHeight:1.85, marginBottom:'1rem' }}><ReadableText text={data.analysis} /></div>
        <ReadingPoints rows={data.reading_sections}/>
        <div style={{ marginBottom:'1rem' }}>
          <div style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)', marginBottom:'0.5rem' }}>命局五行分布</div>
          <div style={{ display:'flex', gap:'3px', height:'28px', borderRadius:0, overflow:'hidden' }}>
            {Object.entries(wx).map(([el,cnt]) => cnt > 0 && (
              <div key={el} title={`${el}: ${cnt}`}
                style={{ flex:cnt, background:WX_COLOR[el], display:'flex', alignItems:'center',
                  justifyContent:'center', fontSize:'var(--text-xs)', color:'#fff', fontWeight:600 }}>
                {cnt >= 2 ? el : ''}
              </div>
            ))}
          </div>
          <div style={{ display:'flex', gap:'1rem', marginTop:'0.4rem', flexWrap:'wrap' }}>
            {Object.entries(wx).map(([el,cnt]) => (
              <span key={el} style={{ fontSize:'var(--text-sm)', color:WX_COLOR[el], fontWeight:600 }}>{el}：{cnt}</span>
            ))}
          </div>
        </div>
        <div className="kv-grid">
          {(data.cultural_correspondences || []).map(item => <React.Fragment key={item.element}>
            <span className="kv-label">{item.element} · 传统对应</span>
            <span className="kv-value">{item.traditional_organ}</span>
          </React.Fragment>)}
        </div>
        <SectionInterpretation title={<> 五行记录与传统养生文化 </>} />
      </div>
      <div className="card">
        <div className="card-title">健康信息的使用边界</div>
        {data.advice?.filter(Boolean).map((a,i) => (
          <div key={i} style={{ display:'flex', gap:'0.5rem', fontSize:'var(--text-base)', color:'var(--text-secondary)', marginBottom:'0.35rem' }}>
            <span style={{ color:'#27ae60', flexShrink:0 }}>◆</span><span>{a}</span>
          </div>
        ))}

        <SectionInterpretation title={<> 健康信息的使用边界 </>} />
      </div>
    </div>
  )
}

/* ── Wealth ── */
function WealthResult({ data }) {
  return (
    <div className="result-section">
      <div className="card">
        <div className="card-title">财星条件分析</div>
        <div style={{ fontFamily:'var(--font-serif)', color:'var(--text-secondary)', lineHeight:1.8, marginBottom:'1rem' }}><ReadableText text={data.analysis} /></div>
        <ReadingPoints rows={data.reading_sections}/>
        <div style={{ display:'flex', gap:'0.5rem', justifyContent:'center', flexWrap:'wrap' }}>
          {data.wealth_stems?.map((s,i) => <span key={i} className="badge badge-gold">{s}</span>)}
        </div>
        <SectionInterpretation title={<> 财星条件分析 </>} />
      </div>
      <ApplicationConditions value={data.conditional_analysis} />
      <div className="card">
        <div className="card-title">解读边界</div>
        {data.advice?.filter(Boolean).map((a,i) => (
          <div key={i} style={{ display:'flex', gap:'0.5rem', fontSize:'var(--text-base)', color:'var(--text-secondary)', marginBottom:'0.4rem' }}>
            <span style={{ color:'var(--accent)', flexShrink:0 }}>◆</span><span>{a}</span>
          </div>
        ))}
        <SectionInterpretation title={<> 解读边界 </>} />
      </div>
    </div>
  )
}

/* ── Compat ── */
function CompatResult({ data }) {
  const score = data.diagnostic_score ?? data.score
  return <div className="result-section bz-compat-result">
    <section className="card">
      <h3 className="card-title">双方命盘对读</h3>
      <div className="bz-compat-pair">{['person_a','person_b'].map((key,i)=><div key={key}>
        <span>{i===0?'甲方':'乙方'}</span><strong>{data[key]?.day_master ? data[key].day_master+'日主' : '未载日主'}</strong>
        {data[key]?.pattern && <p>{data[key].pattern}</p>}
      </div>)}</div>
      <ReadableText text={data.summary}/>
      <SectionInterpretation title="合婚分析"/>
    </section>
    {data.factors?.length>0 && <section className="card"><h3 className="card-title">本次比较的条件</h3>
      <dl className="bz-compat-factors">{data.factors.map((row,i)=><div key={i}><dt>{row.factor} · {row.relation}</dt><dd><ReadableText text={row.detail}/></dd></div>)}</dl>
      <SectionInterpretation title="双方日主与日支关系"/>
    </section>}
    {(data.required_checks?.length>0 || data.source_status || score!=null) && <section className="card">
      <h3 className="card-title">结论边界与待核条件</h3>
      {data.conclusion_status && <p>{resultStatusLabel(data.conclusion_status,null,'本次未说明可下何种结论。')}</p>}
      {data.required_checks?.length>0 && <ul>{data.required_checks.map((item,i)=><li key={i}>{item}</li>)}</ul>}
      {data.source_status && <p>典籍依据：{resultStatusLabel(data.source_status,null,'尚未说明这项规则对应的原文。')}</p>}
      {score!=null && <details className="bz-diagnostic"><summary>规则覆盖诊断</summary><p>{score} / 100，仅表示当前规则的覆盖情况，不是婚姻质量评分或关系成功率。</p></details>}
      <SectionInterpretation title="结论边界与待核条件"/>
    </section>}
  </div>
}

/* ── 称骨 Result ── */
function ChengguResult({ data }) {
  const LEVEL_COLOR = { '上上':'#b5361e', '中上':'var(--accent)', '中等':'var(--text-secondary)', '中下':'#b5a07a', '下等':'var(--text-muted)' }
  return (
    <div className="result-section">
      <div className="card" style={{ borderColor:'var(--accent-dim)', background:'var(--accent-glow)' }}>
        <div className="card-title">袁天罡称骨</div>
        <div style={{ display:'flex', alignItems:'center', gap:'1.5rem', marginBottom:'1rem' }}>
          <div style={{ textAlign:'center' }}>
            <div style={{ fontSize:'var(--text-display)', fontWeight:700, fontFamily:'var(--font-serif)', color:LEVEL_COLOR[data.level]||'var(--accent)' }}>
              {data.total_weight}两
            </div>
            <span className={`badge ${data.level==='上上'||data.level==='中上'?'badge-jade':'badge-muted'}`} style={{ marginTop:4 }}>
              {data.level}
            </span>
          </div>
          <div style={{ flex:1 }}>
            <div style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-md)', color:'var(--text-primary)', fontWeight:600, marginBottom:4 }}>
              {data.verse_title}
            </div>
            <div style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-sm)', color:'var(--text-secondary)', lineHeight:1.8 }}>
              {data.verse}
            </div>
          </div>
        </div>
        <div style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)', fontFamily:'var(--font-mono)', padding:'0.4rem 0.6rem', background:'var(--bg-subtle)' }}>
          {data.breakdown}
        </div>
        <div style={{ fontSize:'var(--text-sm)', color:'var(--text-secondary)', marginTop:'0.75rem', fontFamily:'var(--font-serif)' }}>
          {data.level_desc}
        </div>
        <SectionInterpretation title={<> 袁天罡称骨 </>} />
      </div>

      <div className="card">
        <div className="card-title">称骨说明</div>
        <div style={{ fontSize:'var(--text-sm)', color:'var(--text-muted)', fontFamily:'var(--font-serif)', lineHeight:1.8 }}>
          <p>称骨法以出生年月日时查表合计，再对应歌诀。民间多托名袁天罡，版本、表值与歌诀存在传承差异，不能把数值高低直接等同现实人生优劣。</p>
          <p style={{ marginTop:'0.5rem' }}>本页保留当前版本的分档与歌诀，作为民俗模型展示；请同时核对历法换算口径与所用底本。</p>
          <ChengguCalendarBasis basis={data.calendar_basis} />
        </div>
        <SectionInterpretation title={<> 称骨说明 </>} />
      </div>
    </div>
  )
}

/* ── 八字反查工具 ── */
function ReverseToolCard() {
  const ui=useUiCopy()

  const [open, setOpen] = React.useState(false)
  const [yearGz, setYearGz] = React.useState('')
  const [dayGz, setDayGz] = React.useState('')
  const [results, setResults] = React.useState(null)
  const [loading, setLoading] = React.useState(false)
  const [reverseError,setReverseError]=React.useState('')

  const doReverse = async () => {
    if (!yearGz || !dayGz) return
    setLoading(true);setReverseError('');setResults(null)
    try {
      const data = await baziApi.reverse({ year_gz: yearGz, day_gz: dayGz, from_year: 1960, to_year: 2030 })
      setResults(data.matches || [])
    } catch (error) {
      setReverseError(error?.message||'反查未完成，请稍后重试。')
    }
    setLoading(false)
  }

  const TIANGAN = ['甲','乙','丙','丁','戊','己','庚','辛','壬','癸']
  const DIZHI = ['子','丑','寅','卯','辰','巳','午','未','申','酉','戌','亥']
  const gzOptions = []
  for (let i = 0; i < 60; i++) gzOptions.push(TIANGAN[i%10] + DIZHI[i%12])

  return (
    <div className="bz-reverse">
      <button type="button" aria-expanded={open} onClick={()=>setOpen(v=>!v)}>八字反查</button>
      {open && (
        <div style={{ marginTop:'0.5rem' }}>
          <div style={{ fontSize:'var(--text-xs)', color:'var(--text-faint)', marginBottom:6, lineHeight:1.5 }}>
            输入年柱+日柱干支，反查所有匹配的出生日期
          </div>
          <div style={{ display:'flex', gap:6, marginBottom:6 }}>
            <select aria-label="反查年柱" value={yearGz} onChange={e => setYearGz(e.target.value)}
              style={{ flex:1, padding:'4px 6px', fontSize:'var(--text-xs)', border:'1px solid var(--border)', background:'var(--surface)' }}>
              <option value="">年柱</option>
              {gzOptions.map(gz => <option key={gz} value={gz}>{gz}</option>)}
            </select>
            <select aria-label="反查日柱" value={dayGz} onChange={e => setDayGz(e.target.value)}
              style={{ flex:1, padding:'4px 6px', fontSize:'var(--text-xs)', border:'1px solid var(--border)', background:'var(--surface)' }}>
              <option value="">日柱</option>
              {gzOptions.map(gz => <option key={gz} value={gz}>{gz}</option>)}
            </select>
          </div>
          <button className="btn btn-sm btn-full" onClick={doReverse} disabled={loading || !yearGz || !dayGz}>
            {loading ? '查找中…' : '反查'}
          </button>
          {reverseError&&<p role="alert">{reverseError}</p>}
          {results && (
            <div style={{ marginTop:6, maxHeight:160, overflowY:'auto' }}>
              {results.length === 0 ? (
                <div style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)', textAlign:'center', padding:8 }}>未找到匹配</div>
              ) : (
                <div style={{ display:'flex', flexDirection:'column', gap:2 }}>
                  <div style={{ fontSize:'var(--text-2xs)', color:'var(--text-faint)', marginBottom:2 }}>找到 {results.length} 个匹配：</div>
                  {results.slice(0, 20).map((r, i) => (
                    <div key={i} style={{ display:'flex', gap:6, fontSize:'var(--text-xs)', padding:'3px 6px', background:'var(--bg-subtle)', alignItems:'center' }}>
                      <span style={{ color:'var(--accent)', fontFamily:'var(--font-mono)', fontWeight:600 }}>{r.date}</span>
                      <span style={{ color:'var(--text-muted)' }}>{r.month_gz}{ui("月")}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

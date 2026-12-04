import { useUiCopy } from '../../i18n/useUiCopy'
import { useSettingsStore } from '../../store/settingsStore'
import SectionInterpretation from '../../components/UI/SectionInterpretation'
import ResultWorkspace from '../../components/UI/ResultWorkspace'
import React, { useState } from 'react'
import { clickable } from '../../utils/a11y'
import '../../styles/plates.css'
import AiInterpretPanel from '../../components/UI/AiInterpretPanel'
import ShareImage from '../../components/UI/ShareImage'
import { dateApi } from '../../api/client'
import { useAsyncAction } from '../../hooks/useAsyncAction'
import DateOverview from './DateOverview'
import DateSynthesis from './DateSynthesis'
import DatePerspectives from './DatePerspectives'
import DateConsistencyAudit from './DateConsistencyAudit'
import DateConditionSummary from './DateConditionSummary'
import { buildCalendar, dateDecisionLabel, listCandidateDays } from './datePresentation'
import '../ChartPlates/Folio.css'
import EngineReading from '../../components/EngineReading'
import CompletenessNotice from '../../components/UI/CompletenessNotice'

const PURPOSES = ['婚嫁','开业','动土','搬家','出行','求医','祭祀','签约','安床','剃胎发']
const PURPOSE_ICONS = { 婚嫁:'💍',开业:'🏪',动土:'🏗',搬家:'📦',出行:'✈',求医:'🏥',祭祀:'🕯',签约:'📝',安床:'🛏',剃胎发:'👶' }
const WEEKDAY = ['一','二','三','四','五','六','日']

const THEORY = [
  { icon:'📅', t:'建除十二神', d:'先看建除与具体用事是否相应；同一建除不宜脱离月份、事项与其余神煞作固定吉凶。' },
  { icon:'☀', t:'黄黑道', d:'黄黑道是择日的一层条件，不单独覆盖专宜、专忌、月破、岁破与个人冲克。' },
  { icon:'⭐', t:'天德月德', d:'传统多取助益条件；能否解忌须看具体规则与流派，不作“化尽百煞”的无条件承诺。' },
  { icon:'🔺', t:'高优先级避忌', d:'动土修造须优先核太岁、岁破、三煞等方位条件；是否否决取决于用事与规则层级。' },
  { icon:'🌙', t:'二十八宿', d:'宿值须与所办事项合参；前端不再用一张固定“吉宿/凶宿”名单替代用事判断。' },
]

export default function DateSelectPage() {
  const ui=useUiCopy()
  const locale=useSettingsStore(s=>s.locale)

  const now = new Date()
  const [form, setForm] = useState({
    purpose:'婚嫁', year:now.getFullYear(), month:now.getMonth()+1,
    birth_year:'', birth_month:'', birth_day:'', birth_hour:'12',
  })
  const y=Number(form.year),m=Number(form.month)
  const selectedMonth=Number.isInteger(y)&&y>=1000&&y<=9999&&Number.isInteger(m)&&m>=1&&m<=12
    ?new Intl.DateTimeFormat(typeof locale==='string'?locale:'zh-CN',{year:'numeric',month:'long',timeZone:'UTC'}).format(new Date(Date.UTC(y,m-1,15))):''
  const [result, setResult]     = useState(null)
  const [resultForm, setResultForm] = useState(null)
  const [showShare, setShowShare] = useState(false)
  const [selected, setSelected] = useState(null)
  const [viewMode, setViewMode] = useState('calendar')
  const { loading, error, run: runAsync } = useAsyncAction()

  const run = async () => {
    const req = { ...form }
    if (!req.birth_year && (req.birth_month || req.birth_day)) {
      await runAsync(() => Promise.reject(new Error('出生资料不完整：填写月、日时也需要年份。')))
      return
    }
    if (!req.birth_year) {
      delete req.birth_year; delete req.birth_month; delete req.birth_day; delete req.birth_hour
    } else {
      req.birth_year=Number(req.birth_year)
      req.birth_month=Number(req.birth_month)
      req.birth_day=Number(req.birth_day)
      req.birth_hour=Number(req.birth_hour)
    }
    const data = await runAsync(() => dateApi.select(req), { successMsg: '择日完成' })
    if (data) {
      const preferred = listCandidateDays(data)[0] || data.all_days?.[0]
      setSelected(data.all_days?.find(row => row.day === preferred?.day) || preferred || null)
      setViewMode('calendar')
      setResult(data)
      setResultForm({ ...form })
    }
  }

  const set = (k, v) => setForm(f => ({...f,[k]:v}))
  const calDays = result && resultForm && buildCalendar(resultForm.year, resultForm.month, result)
  const selectedDate = selected && resultForm ? [resultForm.year,String(resultForm.month).padStart(2,'0'),String(selected.day).padStart(2,'0')].join('-') : null

  return (
    <div className="page cp-folio cp-date">
      <div className="page-body">
        <ResultWorkspace result={result} loading={loading} error={error} title="择日结果" module="date" parameters={resultForm}
          folioHeading="择日" folioSubtitle="按用事比选一月中的日子。" settingsLabel="修改条件">
          {/* ── Left ── */}
          <div style={{ display:'flex', flexDirection:'column', gap:'1rem' }}>
            <div className="card">
              <div className="card-title">{ui("占问事项")}</div>
              <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:'0.4rem' }}>
                {PURPOSES.map(p => (
                  <button key={p}
                    onClick={() => set('purpose', p)}
                    style={{
                      padding:'0.48rem 0.55rem', borderRadius:'var(--r-sm)',
                      border:`1px solid ${form.purpose===p?'var(--accent-dim)':'var(--border)'}`,
                      background:form.purpose===p?'var(--accent-bg)':'var(--bg-subtle)',
                      cursor:'pointer', display:'flex', alignItems:'center', gap:'0.4rem',
                      fontSize:'var(--text-sm)', fontWeight:form.purpose===p?600:400,
                      color:form.purpose===p?'var(--accent)':'var(--text-muted)',
                      transition:'all var(--t-fast)',
                    }}>
                    <span>{PURPOSE_ICONS[p]}</span>
                    <span>{ui(p)}</span>
                  </button>
                ))}
              </div>
              <SectionInterpretation title={<> 占问事项 </>} />
            </div>

            <div className="card">
              <div className="card-title">{ui("查询月份")}</div>
              <div className="form-row-2">
                <div className="form-group">
                  <label>{ui("年份")}</label>
                  <input type="number" min="1900" max="2100" value={form.year} onChange={e=>set('year',Number(e.target.value))} />
                </div>
                <div className="form-group">
                  <label>月份</label>
                  <input type="number" min="1" max="12" value={form.month} onChange={e=>set('month',Number(e.target.value))} />
                </div>
              </div>
              <SectionInterpretation title={<> 查询月份 </>} />
            </div>

            <div className="card">
              <div className="card-title">{ui("个人生辰（可选）")}</div>
              <p style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)', marginBottom:'0.5rem', fontFamily:'var(--font-serif)' }}>
                填入后补充本命关系核查；各路取用仍须条件成立，不以五行加减分保证可用
              </p>
              <div style={{ display:'grid', gridTemplateColumns:'repeat(2,minmax(0,1fr))', gap:'.65rem' }}>
                <div className="form-group"><label>出生年（公历）</label><input type="number" min="1900" max="2100" placeholder="如1990" value={form.birth_year} onChange={e=>set('birth_year',e.target.value)} /></div>
                <div className="form-group"><label>出生月（公历）</label><input type="number" min="1" max="12" placeholder="1-12" value={form.birth_month} onChange={e=>set('birth_month',e.target.value)} /></div>
                <div className="form-group"><label>出生日（公历）</label><input type="number" min="1" max="31" placeholder="1-31" value={form.birth_day} onChange={e=>set('birth_day',e.target.value)} /></div>
                <div className="form-group"><label>出生时（0—23时）</label><input type="number" min="0" max="23" value={form.birth_hour} onChange={e=>set('birth_hour',e.target.value)} /></div>
              </div>
              <SectionInterpretation title={<> 个人生辰（可选） </>} />
            </div>

            <button className="btn btn-primary btn-full btn-lg" onClick={run} disabled={loading}>
              {loading ? ui('推算中…') : ui('推算吉日 ▶')}
            </button>
            {error && <div className="error-box">⚠ {error}</div>}

            {/* Theory sidebar */}
            <div className="card">
              <div className="card-title">{ui("择日理论精要")}</div>
              {THEORY.map((t, i) => (
                <div key={i} style={{ display:'flex', gap:'0.65rem', padding:'0.5rem 0',
                  borderBottom:'1px solid var(--border)' }}>
                  <span style={{ fontSize:'0.95rem', flexShrink:0 }}>{t.icon}</span>
                  <div>
                    <div style={{ fontSize:'var(--text-xs)', fontWeight:700, color:'var(--accent)', marginBottom:'2px' }}>{t.t}</div>
                    <p style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)', margin:0, fontFamily:'var(--font-serif)', lineHeight:1.65 }}>{t.d}</p>
                  </div>
                </div>
              ))}
              <SectionInterpretation title={<> 择日理论精要 </>} />
            </div>

          </div>

          {/* ── Right ── */}
          <div>
            {loading && !result && <div className="loading"><div className="spinner"/><p>推算吉日中…</p></div>}

            {!loading && !result && (
              <aside className="cp-setup"><span className="cp-kicker">本次用事</span><h2>{[selectedMonth,ui(form.purpose)].filter(Boolean).join(' · ')}</h2>
                <ol><li>按所选用事核月内每一日，不把同一日的宜忌套给所有事项。</li>
                  <li>历中标出候选日；选任一天，都可核查它的条件、专忌与依据。</li>
                  <li>{form.birth_year ? '本次将附核所填出生资料与日期的关系。' : '未填写生辰时，只核通用历法与用事条件。'}</li></ol>
              </aside>
            )}

            {result && resultForm && (
              <>
                {viewMode === 'calendar' && calDays && <section className="cp-month" data-result-plate aria-label="择日历">
                  <div>
                    <div className="cp-month-title"><h2 className="card-title">{resultForm.year}{ui("年")}{resultForm.month}{ui("月")}<span className="cp-sr"> 择日历</span></h2>
                      <span>{resultForm.purpose}</span><small>优先候选 {(result.best_days || []).length} {ui("日")}</small></div>
                    <div className="cp-week">{WEEKDAY.map(d => <span key={d}>{d}</span>)}</div>
                    <div className="cp-days">{calDays.map((cell, i) => !cell ? <span key={i}/> :
                      <button key={i} type="button" disabled={!cell.info} aria-pressed={selected?.day === cell.day}
                        className={cell.best ? 'is-candidate' : undefined}
                        aria-label={cell.day+'日：'+dateDecisionLabel(cell.info?.selection_decision?.eligibility)}
                        onClick={() => setSelected(cell.info)}>
                        <b>{cell.day}</b><small>{cell.best && cell.info?.officer ? cell.info.officer+'日' : cell.info?.ganzhi || cell.info?.four_de?.day_ganzhi || '—'}</small>
                      </button>)}</div>
                    <p className="cp-legend">{result.best_days?.length ? '本月优先候选：'+result.best_days.map(d=>d.day).sort((a,b)=>a-b).map(d=>d+'日').join('、')+'。' : '本月没有优先候选，可选择日期核查条件。'}</p>
                  </div>
                  <aside className="cp-aside" aria-live="polite">
                    <span className="cp-kicker">{listCandidateDays(result).some(d => d.day === selected?.day) ? ui('所选候选日') : ui('所选日期')}</span>
                    <h3>{selected ? resultForm.month+'月'+selected.day+'日' : '尚无日期明细'}</h3>
                    {selected && <><p>{['星期'+WEEKDAY[(new Date(resultForm.year,resultForm.month-1,selected.day).getDay()+6)%7], selected.ganzhi || selected.four_de?.day_ganzhi, selected.officer && selected.officer+'日'].filter(Boolean).join(' · ')}</p>
                      <hr/><h4>{listCandidateDays(result).some(d => d.day === selected.day) ? ui('为什么列入候选') : ui('本日的用事条件')}</h4>
                      <p>{selected.selection_decision?.reason || '当前返回的日期记录没有裁定理由，不能仅凭诊断分选用。'}</p>
                      <h4 className="cp-aside-next">{ui("再核对什么")}</h4><p>{selected.officer_condition?.note || '核对当日与本事的同临条件及相应卷次，不以单个宜忌标签作结。'}</p>
                      <a className="cp-link" href="#date-conditions">{ui("查看用事条件与依据 ↗")}</a></>}
                  </aside>
                </section>}
                <div className="cp-tools" role="group" aria-label="择日视图">
                  <button type="button" aria-pressed={viewMode === 'calendar'} onClick={() => setViewMode('calendar')}>{ui("日历")}</button>
                  <button type="button" aria-pressed={viewMode === 'list'} onClick={() => setViewMode('list')}>{ui("候选列表")}</button>
                  <button type="button" onClick={() => setShowShare(true)}>{ui("生成分享图")}</button>
                </div>
                <CompletenessNotice data={result} />
                <SectionInterpretation title={<> {resultForm.year}年{resultForm.month}月 择日历 </>} />

                {/* Selected day detail */}
                {selected && (
                  <div className="card card-glow" id="date-conditions" tabIndex={-1} style={{ marginTop:'0.85rem' }}>
                    <AiInterpretPanel key={selectedDate} module="date" data={result} selectedDate={selectedDate}
                      sectionTitle={selectedDate+' · 当日用事条件'} extraContext={resultForm.purpose}/>
                    <div className="gv-plate">
                      <div className="gv-almanac-head">
                        <span className="gv-seal" style={{ background:'#d8ab3c', color:'#473205' }}>历</span>
                        <span className="dt">{resultForm.year}{ui("年")}{resultForm.month}{ui("月")}{selected.day || ''}{ui("日")}</span>
                      </div>

                      <div className="gv-almanac-tags">
                        {selected.officer && (
                          <span className="gv-almanac-tag">{selected.officer}日 · 按用事合参</span>
                        )}
                        {selected.star && <span className="gv-almanac-tag" style={{ color:'var(--gv-shui)' }}>{selected.star}宿</span>}
                        {selected.score !== undefined && (
                          <span className="gv-almanac-tag" style={{ color: selected.score>0?'var(--gv-mu)':selected.score<0?'var(--gv-vermilion)':'var(--gv-ink-3)' }}>
                            同级诊断分 {selected.score>0?'+':''}{selected.score}
                          </span>
                        )}
                      </div>

                      <DateConditionSummary day={selected} fourDeSource={result?.methodology?.four_de} pardonSource={result?.methodology?.pardon_wish} officerSources={result?.methodology?.officers} />
                      {selected.reasons?.length > 0 && (
                        <div className="gv-almanac-list">
                          {selected.reasons.map((r,i) => (
                            <div key={i} className="gv-almanac-item">
                              <span className="mk" aria-hidden="true">·</span>
                              <span>{r}</span>
                            </div>
                          ))}
                        </div>
                      )}

                      {selected.shensha_purpose && (
                        <div className="gv-almanac-note">
                          <div className="lbl" style={{ color:'var(--gv-ink-3)' }}>
                            用事专条 · {selected.shensha_purpose.purpose} · {selected.shensha_purpose.level}
                          </div>
                          <div className="row">{selected.shensha_purpose.verdict}</div>
                        </div>
                      )}

                      {selected.shensha_annotated?.ji_shen_explained?.length > 0 && (
                        <details className="gv-almanac-note">
                          <summary className="lbl good">旧版吉神释义（待校，不参与裁决）</summary>
                          {selected.shensha_annotated.ji_shen_explained.filter(e=>e.meaning).map((e,i)=>(
                            <div key={i} className="row">
                              <span className="nm good">{e.name}</span>
                              <span className="lv">（{e.level}）</span>　{e.meaning}
                            </div>
                          ))}
                        </details>
                      )}

                      {selected.shensha_annotated?.xiong_sha_explained?.length > 0 && (
                        <details className="gv-almanac-note">
                          <summary className="lbl bad">旧版凶煞释义（待校，不参与裁决）</summary>
                          {selected.shensha_annotated.xiong_sha_explained.filter(e=>e.meaning).map((e,i)=>(
                            <div key={i} className="row">
                              <span className="nm bad">{e.name}</span>
                              <span className="lv">（{e.level}）</span>　{e.meaning}
                            </div>
                          ))}
                        </details>
                      )}
                    </div>
                  </div>
                )}

                {viewMode === 'list' && (
                  <div style={{ display:'flex', flexDirection:'column', gap:'0.5rem', marginTop:'0.85rem' }}>
                    {listCandidateDays(result).map((d,i) => (
                      <div key={i} className="card" style={{ padding:'0.75rem 1rem', cursor:'pointer',
                        borderColor: i < (result.best_days||[]).length ? 'var(--accent-dim)' : 'var(--border)' }}
                        {...clickable(() => { setSelected(result.all_days?.find(row=>row.day===d.day) || d); setViewMode('calendar'); requestAnimationFrame(()=>document.getElementById('date-conditions')?.focus()) }, { label:`${resultForm.year}年${resultForm.month}月${d.day}日` })}>
                        <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center' }}>
                          <span style={{ fontFamily:'var(--font-display)', fontSize:'var(--text-md)',
                            color: i<(result.best_days||[]).length?'var(--accent)':'var(--text-primary)' }}>
                            {resultForm.year}{ui("年")}{resultForm.month}{ui("月")}{d.day}{ui("日")}
                          </span>
                          <div style={{ display:'flex', gap:'0.3rem' }}>
                            {d.officer && <span className="badge badge-gold">{d.officer}</span>}
                            {d.star && <span className="badge badge-cyan">{d.star}</span>}
                          </div>
                        </div>
                        {d.reasons?.slice(0,2).map((r,j) => (
                          <div key={j} style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)',
                            fontFamily:'var(--font-serif)', marginTop:'3px' }}>· {r}</div>
                        ))}
                      </div>
                    ))}
                  </div>
                )}

                {/* 综合总论 · 总汇合参（择日历与候选日期之后）*/}
                {result?.master_synthesis?.available && (() => {
                  const QC = { 吉:'#27ae60', 中:'var(--accent)', 凶:'#c0392b' }
                  const ms = result.master_synthesis
                  const pc = QC[ms.overall_quality] || 'var(--accent)'
                  return (
                    <EngineReading title="择日解读" ms={ms} fullData={result} module="date">
                      <div style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-md)', fontWeight:600,
                        color:pc, marginBottom:'0.5rem' }}>
                        为「{ms.purpose}」择期 · 综评<span style={{ color:pc }}>{ms.overall_quality}</span>
                      </div>
                      <div style={{ fontFamily:'var(--font-serif)', fontSize:'var(--text-base)', lineHeight:1.7,
                        color:'var(--text-secondary)', padding:'0.5rem 0.7rem', background:`${pc}10`,
                         marginBottom:'0.7rem' }}>
                        {ms.headline}
                      </div>
                      <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(150px,1fr))', gap:'6px', marginBottom:'0.7rem' }}>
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

                {/* 本月择日概览统计 */}
                <div className="card card-glow" style={{ marginBottom:'1rem' }}>
                  <div className="card-title">本月择日概览</div>
                  <div style={{ display:'flex', gap:'0.75rem', justifyContent:'space-around' }}>
                    {[
                      ['吉日', (result.auspicious_days||[]).length, 'var(--jade)'],
                      ['最佳', (result.best_days||[]).length, 'var(--accent)'],
                      ['凶日', (result.inauspicious_days||[]).length, 'var(--red-light)'],
                    ].map(([l,n,c]) => (
                      <div key={l} style={{ textAlign:'center' }}>
                        <div style={{ fontFamily:'var(--font-display)', fontSize:'var(--reading-key, 1.375rem)', color:c, lineHeight:1 }}>{n}</div>
                        <div style={{ fontSize:'var(--text-xs)', color:'var(--text-muted)' }}>{l}</div>
                      </div>
                    ))}
                  </div>
                  {result.three_killings && (
                    <div style={{ marginTop:'0.65rem', padding:'0.45rem 0.7rem',
                      background:'rgba(207,59,44,0.07)', border:'1px solid var(--accent-dim)',
                      borderRadius:'var(--r-sm)', fontSize:'var(--text-xs)', color:'var(--accent)',
                      fontFamily:'var(--font-serif)' }}>
                      ⚠ 三煞方位：{result.three_killings} — 本月动土忌此方向
                    </div>
                  )}
                  <SectionInterpretation title={<> 本月择日概览 </>} />
                </div>

                <DateOverview data={result} />
                <DateSynthesis data={result} />
                <DatePerspectives data={result} />
                <DateConsistencyAudit data={result} />

                <div style={{ marginTop:'1rem' }}>
                  <AiInterpretPanel module="date" data={result} selectedDate={selectedDate} extraContext={`${resultForm.year}年${resultForm.month}月 · ${resultForm.purpose}`} />
                </div>
              </>
            )}
          </div>
        </ResultWorkspace>
      </div>
      {showShare && result && resultForm && <ShareImage data={{ ...result, year: resultForm.year, month: resultForm.month, purpose: resultForm.purpose }} module="date" onClose={() => setShowShare(false)} />}
    </div>
  )
}

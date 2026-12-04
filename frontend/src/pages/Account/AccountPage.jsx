import { useUiCopy } from '../../i18n/useUiCopy'
import React, { useEffect, useRef, useState } from 'react'
import { useAuthStore } from '../../store/authStore'
import { useBirthStore } from '../../store/birthStore'
import { useHistoryStore } from '../../store/historyStore'
import { MODULES } from '../../components/UI/Shared'
import BirthForm from '../../components/UI/BirthForm'
import ArchivePlate from './ArchivePlate'
import ArchiveReading from './ArchiveReading'
import {ResultLanguageProvider,ResultLanguageTools} from '../../i18n/ResultLanguage'
import {useSettingsStore} from '../../store/settingsStore'
import ReadableText from '../../components/UI/ReadableText'
import StructuredValue from '../../components/UI/StructuredValue'
import './AccountPage.css'

const NAMES = Object.fromEntries([...MODULES.map(m => [m.id, m.name]), ['date', '择日'], ['xuankong', '玄空'], ['yangzhai', '阳宅三要']])
const dateText = value => {
  if (!value) return '未记录时间'
  // SQLite timestamps are UTC; explicitly interpret them instead of assuming local time.
  const iso = /^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$/.test(value) ? value.replace(' ', 'T') + 'Z' : value
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString(globalThis.document?.documentElement?.lang || 'zh-CN')
}

// An archive is a historical original. Do not start translation on opening an
// archive; admit only displayable engine fields, never the account's own notes.
function ArchiveTranslations({data}){
  const locale=useSettingsStore(s=>s.locale), ui=useUiCopy(), [open,setOpen]=useState(false)
  if(!locale||locale==='zh-CN')return null
  return <section><button type="button" aria-expanded={open} onClick={()=>setOpen(v=>!v)}>{ui(open?'关闭':'结果译文')}</button>
    {open&&<ResultLanguageProvider data={data}><ResultLanguageTools/></ResultLanguageProvider>}</section>
}

function ArchiveDetail({ chart, saving, onNotes, message }) {
  const ui=useUiCopy()

  const [notes, setNotes] = useState(chart.notes || '')
  const data = chart.chart_data || {}
  function download() {
    // Export only this record, never the auth store or token.
    const snapshot = { module: chart.module, title: chart.title, summary: chart.summary, created_at: chart.created_at,
      birth_info: chart.birth_info, chart_data: chart.chart_data, notes: chart.notes }
    const url = URL.createObjectURL(new Blob([JSON.stringify(snapshot, null, 2)], { type: 'application/json;charset=utf-8' }))
    const link = document.createElement('a'); link.href = url; link.download = `命盘存档-${chart.id}.json`
    link.click(); window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return <>
    <header className="account-detail-heading"><div><span>{NAMES[chart.module] || '其他模块'} · 存档快照</span><h2>{chart.title || '未命名记录'}</h2></div>
      <button className="btn btn-sm" onClick={download}>导出存档</button></header>
    <p className="account-note">{dateText(chart.created_at)} · 展示保存时的结果，不自动重算，也不以当前规则覆盖旧盘。</p>
    {chart.summary && <ReadableText text={chart.summary} />}
    <ArchivePlate module={chart.module} data={data} />
    <ArchiveReading data={data} />
    <ArchiveTranslations key={chart.id} data={data}/>
    <details className="account-snapshot"><summary>保存时的输入参数</summary><StructuredValue value={chart.birth_info || {}} /></details>
    <details className="account-snapshot"><summary>查看完整排盘数据与保存参数</summary>
      <p className="account-note">上方是保存字段的阅读视图，不重新判断。以下保留所有原始字段、分项分析和参数；历史结果的可信度仍取决于当时的方法与证据。</p>
      <h3>保存参数</h3><pre>{JSON.stringify(chart.birth_info || {}, null, 2)}</pre>
      <h3>完整结果</h3><pre>{JSON.stringify(data, null, 2)}</pre>
    </details>
    <form className="account-notes" onSubmit={event => { event.preventDefault(); onNotes(notes) }}>
      <label htmlFor="archive-notes">断事笔记</label>
      <textarea id="archive-notes" value={notes} maxLength={20000} rows={4} onChange={event => setNotes(event.target.value)} disabled={saving} placeholder="记录实际情况与后续核对，不改动原始命盘。" />
      <div><span role="status">{message}</span><button className="btn btn-primary btn-sm" disabled={saving || notes === (chart.notes || '')}>{saving ? ui('保存中…') : '保存笔记'}</button></div>
    </form>
  </>
}

export default function AccountPage() {
  const ui=useUiCopy()

  const { user, listCharts, getChart, updateNotes } = useAuthStore()
  const { birth, loaded, error: birthError, saveBirth, loadFromServer, getBirthOrDefault } = useBirthStore()
  const records = useHistoryStore(state => state.records)
  const [tab, setTab] = useState('charts')
  const [module, setModule] = useState('')
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [hasMore, setHasMore] = useState(false)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const [selected, setSelected] = useState(null)
  const [chart, setChart] = useState(null)
  const [reading, setReading] = useState(false)
  const [detailError, setDetailError] = useState('')
  const [notesMessage, setNotesMessage] = useState('')
  const [saving, setSaving] = useState(false)
  const [draft, setDraft] = useState(null)
  const [profileMessage, setProfileMessage] = useState('')
  const [savingBirth, setSavingBirth] = useState(false)
  const detailRef = useRef(null)
  const requestRef = useRef(0)
  const listRevision = useRef(0)
  const morePending = useRef(false)
  const nextOffset = useRef(0)
  const saveRef = useRef(false)
  const birthSaveRef = useRef(false)

  useEffect(() => {
    const tracker = listRevision
    tracker.current++
    let active = true
    setHasMore(false); setLoadingMore(false); morePending.current = false; nextOffset.current = 0
    setLoading(true); setError(''); setItems([]); setSelected(null); setChart(null)
    listCharts(module).then(data => {
      if (!Array.isArray(data)) throw new Error('服务端返回的档案列表格式不正确')
      if (active) { setItems(data); setHasMore(data.length === 50); nextOffset.current = data.length }
    })
      .catch(failure => { if (active) setError(failure.message) }).finally(() => { if (active) setLoading(false) })
    return () => { active = false; tracker.current++ }
  }, [listCharts, module, reload, user?.token])

  useEffect(() => {
    const tracker = requestRef
    const request = ++requestRef.current
    setChart(null); setDetailError(''); setNotesMessage(''); setSaving(false); saveRef.current = false
    if (selected == null) { setReading(false); return }
    setReading(true)
    getChart(selected).then(data => {
      if (request !== requestRef.current) return
      setChart(data)
      detailRef.current?.scrollIntoView({ block: 'start', behavior: 'instant' })
      detailRef.current?.focus({ preventScroll: true })
    }).catch(failure => { if (request === requestRef.current) setDetailError(failure.message) })
      .finally(() => { if (request === requestRef.current) setReading(false) })
    return () => { tracker.current++ }
  }, [selected, getChart, reload, user?.token])

  async function loadMore() {
    if (morePending.current || !hasMore) return
    const request = listRevision.current
    morePending.current = true; setLoadingMore(true); setError('')
    try {
      const next = await listCharts(module, nextOffset.current)
      if (request !== listRevision.current) return
      if (!Array.isArray(next)) throw new Error('服务端返回的档案列表格式不正确')
      nextOffset.current += next.length
      setItems(previous => [...previous, ...next.filter(item => !previous.some(row => row.id === item.id))]); setHasMore(next.length === 50)
    } catch (failure) { if (request === listRevision.current) setError(failure.message) }
    finally { if (request === listRevision.current) { setLoadingMore(false); morePending.current = false } }
  }

  async function saveNotes(notes) {
    if (!chart || saveRef.current) return
    const request = requestRef.current, id = chart.id
    saveRef.current = true; setSaving(true); setNotesMessage('')
    try {
      await updateNotes(id, notes)
      if (request !== requestRef.current) return
      setChart(value => ({ ...value, notes })); setItems(values => values.map(item => item.id === id ? { ...item, notes } : item)); setNotesMessage('笔记已保存')
    } catch (failure) { if (request === requestRef.current) setNotesMessage('未能保存：' + failure.message) }
    finally { if (request === requestRef.current) { setSaving(false); saveRef.current = false } }
  }

  async function saveProfile(event) {
    event.preventDefault()
    if (birthSaveRef.current || !draft) return
    birthSaveRef.current = true; setSavingBirth(true); setProfileMessage('')
    const ok = await saveBirth(draft)
    setSavingBirth(false); birthSaveRef.current = false
    if (ok) { setDraft(null); setProfileMessage('账号资料已更新；已有命盘存档不会被重新计算。') }
    else setProfileMessage(useBirthStore.getState().error || '未能保存，原有资料未改变。')
  }

  return <div className="page account-page">
    <header className="account-heading"><div><h1>{ui("我的资料与命盘")}</h1><p>{user?.display_name || user?.username} · @{user?.username}</p></div><a href="/settings">模型、语言与系统设置 →</a></header>
    <nav className="account-tabs" aria-label="个人资料分类">
      <button aria-pressed={tab === 'charts'} onClick={() => setTab('charts')}>命盘档案</button>
      <button aria-pressed={tab === 'profile'} onClick={() => setTab('profile')}>账号与生辰</button>
    </nav>
    {tab === 'charts' ? <>
      <div className="account-toolbar"><label>存档模块<select aria-label="存档模块" value={module} onChange={event => setModule(event.target.value)}><option value="">全部模块</option>
        {['bazi', 'ziwei', 'qimen', 'liuyao', 'date', 'fengshui', 'xuankong', 'yangzhai'].map(id => <option key={id} value={id}>{NAMES[id]}</option>)}</select></label>
        <button className="btn btn-sm" disabled={loading || saving} onClick={() => setReload(v => v + 1)}>刷新档案</button></div>
      <p className="account-note">读取当前账号的服务端存档，每页 50 条，可继续加载较早记录。本机操作摘要另列，不冒充已保存的命盘。</p>
      {error && <p role="alert" className="error-box">档案读取失败：{error}</p>}
      {loading && <p role="status">正在读取命盘档案…</p>}
      <div className={'account-archive-layout' + (selected != null ? ' has-selection' : '')}>
        <section aria-label="命盘存档列表" className="account-archive-list">
          {!loading && !error && !items.length && <div className="account-empty"><h2>还没有此类命盘存档</h2><p>在排盘结果上点击“保存结果”或“保存”，即可在此查阅完整快照并记录笔记。</p><a href="/bazi">前往排盘 →</a></div>}
          {items.map(item => <button className="account-archive-item" key={item.id} aria-pressed={selected === item.id} onClick={() => setSelected(item.id)}>
            <span>{NAMES[item.module] || '其他模块'}</span><strong>{item.title || '未命名记录'}</strong><p>{item.summary}</p><small>{dateText(item.created_at)}</small>
          </button>)}
          {hasMore && <button className="btn btn-sm" disabled={loadingMore} onClick={loadMore}>{loadingMore ? '正在读取…' : '加载较早存档'}</button>}
        </section>
        {selected != null && <article ref={detailRef} tabIndex={-1} className="account-archive-detail" aria-label="命盘存档详情" aria-busy={reading}>
          <button className="account-back" onClick={() => setSelected(null)}>← 返回档案列表</button>
          {reading && <p role="status">正在读取完整存档…</p>}
          {detailError && <p role="alert" className="error-box">{detailError}</p>}
          {chart && <ArchiveDetail key={chart.id} chart={chart} onNotes={saveNotes} saving={saving} message={notesMessage} />}
        </article>}
      </div>
      <details className="account-local-history"><summary>本账号在此浏览器的最近操作 · {records.length} 条</summary><p className="account-note">仅为操作摘要，不包含完整命盘；切换账号不会显示其他账号的记录。旧版未标明归属的本机缓存保留原样，不自动并入任何账号。</p>
        {records.length ? records.map(record => <div key={record.id}><span>{NAMES[record.module] || '其他模块'}</span><p>{record.summary}</p><small>{dateText(record.ts)}</small></div>) : <p>暂无本机操作记录。</p>}
      </details>
    </> : <section className="account-profile">
      <div className="account-profile-summary"><h2>{ui("账号资料")}</h2><dl><dt>账号</dt><dd>{user?.username}</dd><dt>显示名称</dt><dd>{user?.display_name || user?.username}</dd></dl>
        <p className="account-note">此处不显示密码或登录令牌。生辰是选填资料，普通读书与问答无需填写。</p></div>
      <div><h2>默认生辰</h2>{!loaded && <p role="status">正在同步账号资料…</p>}
        {birthError && <p className="error-box" role="alert">{birthError} <button className="btn btn-sm" onClick={loadFromServer}>重新读取</button></p>}
        {!draft ? <><p>{birth ? `${birth.is_lunar ? '农历' : '公历'} ${birth.year}年${birth.is_leap_month ? '闰' : ''}${birth.month}月${birth.day}日 ${String(birth.hour).padStart(2, '0')}:${String(birth.minute ?? 0).padStart(2, '0')}` : '尚未保存生辰资料'}</p>
          <button className="btn btn-sm" disabled={!loaded} onClick={() => { setDraft({ ...getBirthOrDefault() }); setProfileMessage('') }}>{birth ? '编辑资料' : '填写资料'}</button></>
          : <form onSubmit={saveProfile}><BirthForm values={draft} onChange={setDraft} title="" />
            <div className="account-form-actions"><button type="button" className="btn btn-sm" disabled={savingBirth} onClick={() => setDraft(null)}>取消</button><button className="btn btn-primary btn-sm" disabled={savingBirth}>{savingBirth ? ui('保存中…') : '保存到账号'}</button></div></form>}
        {profileMessage && <p role="status">{profileMessage}</p>}
      </div>
    </section>}
  </div>
}

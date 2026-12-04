import React, { useCallback, useEffect, useRef, useState } from 'react'
import { useAuthStore } from '../../store/authStore'
import { useI18n } from '../../i18n/index.js'
import { folioDate } from '../../utils/folioDate'
import AiInterpretPanel from '../../components/UI/AiInterpretPanel'
import SectionInterpretation from '../../components/UI/SectionInterpretation'
import sanqingOriginal from '../../assets/sanqing/sanqing-original.png'
import sanqingFaithfulHd from '../../assets/sanqing/sanqing-faithful-hd.webp'
import altarPlate from '../../assets/sanqing/sanqing-hall-r5.webp'
import incenseStick from '../../assets/sanqing/sanqing-stick-r5.webp'
import { IncenseSmoke, useSceneMotion } from './SceneMotion'
import { chooseCopperQingRecording, playCopperQing } from './copperQing'
import '../../styles/ritual-folio.css'
import './SanqingPage.css'

const OFFERING_PREFIX = 'bagua-sanqing-offering'
const READING_CONTEXT = Object.freeze({})

function getLocalDateKey(date = new Date()) {
  const pad = value => String(value).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

function getNextMidnightDelay() {
  const now = new Date()
  const next = new Date(now)
  next.setHours(24, 0, 1, 0)
  return Math.max(1000, next.getTime() - now.getTime())
}

function readOfferingRecord(storageKey) {
  try {
    const saved = window.localStorage.getItem(storageKey)
    const record = saved ? JSON.parse(saved) : null
    return record && typeof record.offeredAt === 'string' && Number.isFinite(Date.parse(record.offeredAt)) ? record : null
  } catch {
    return null
  }
}

function Mark({ name }) {
  const paths = {
    expand: <path d="M8 3H3v5m9-5h5v5M3 12v5h5m9-5v5h-5" />,
    close: <path d="m5 5 10 10M15 5 5 15" />,
    sound: <><path d="M3 8h3l4-3v10l-4-3H3Z"/><path d="M13 7a5 5 0 0 1 0 6m2-8a8 8 0 0 1 0 10"/></>,
    mute: <><path d="M3 8h3l4-3v10l-4-3H3Z"/><path d="m13 8 4 4m0-4-4 4"/></>,
    incense: <><path d="M10 2v10M4 12h12a6 5 0 0 1-12 0ZM7 17l-1 1m7-1 1 1"/></>,
    check: <path d="m3.5 10 4 4 9-9" />,
  }
  return <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>
}

function Gallery({ phase, motion, t }) {
  const stage = useRef(null)
  const running = useSceneMotion(stage, motion)
  const [artSource,setArtSource] = useState(sanqingOriginal)
  const [artFailed,setArtFailed] = useState(false), [plateFailed,setPlateFailed] = useState(false)
  return <figure className="sanqing-stage" ref={stage} data-phase={phase} data-motion={running ? 'running' : 'still'} aria-label={t('sq.artTitle')}>
    <div className="sanqing-room" dir="ltr">
      {!plateFailed && <img className="sanqing-plate" src={altarPlate} width="1672" height="941" alt="" onError={()=>setPlateFailed(true)}/>}
      <div className="sanqing-daylight" aria-hidden="true"><i/><i/></div>
      <div className="sanqing-mount">
        {!artFailed ? <img className="sanqing-artwork-original" src={artSource} alt={t('sq.artAlt')} width="1024" height="589" fetchPriority="high"
          onError={()=>artSource===sanqingOriginal?setArtSource(sanqingFaithfulHd):setArtFailed(true)}/>
          : <span className="sanqing-image-notice" role="status">{t('sq.artUnavailable')}</span>}
      </div>
      {plateFailed && <span className="sanqing-censer-fallback" aria-hidden="true"/>}
      {phase !== 'unlit' && <div className="sanqing-incense" aria-hidden="true">
        <img className="sanqing-live-stick" src={incenseStick} width="32" height="764" alt=""/>
        {phase === 'lighting' && <span className="sanqing-ui-flame"/>}
        <IncenseSmoke running={running}/>
      </div>}
    </div>
  </figure>
}

function OriginalPainting({ t }) {
  const dialog = useRef(null)
  const [viewing,setViewing] = useState(false)
  function expand(event) {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || !dialog.current?.showModal) return
    event.preventDefault(); setViewing(true); dialog.current.showModal()
  }
  return <div className="sanqing-caption"><span>{t('sq.artTitle')}</span>
    <a href={sanqingOriginal} target="_blank" rel="noopener noreferrer" aria-haspopup="dialog" onClick={expand}>{t('sq.expand')} <Mark name="expand"/></a>
    <dialog ref={dialog} className="folio-dialog sanqing-lightbox" aria-labelledby="sanqing-lightbox-title" aria-describedby="sanqing-lightbox-caption" onClose={()=>setViewing(false)}>
      <div className="folio-dialog-head"><h2 id="sanqing-lightbox-title">{t('sq.artTitle')}</h2><button type="button" onClick={()=>dialog.current?.close()} aria-label={t('sq.close')}><Mark name="close"/></button></div>
      {viewing && <img src={sanqingOriginal} alt={t('sq.artAlt')} width="1024" height="589"/>}
      <p id="sanqing-lightbox-caption">{t('sq.artPersons')}</p>
    </dialog>
  </div>
}
function Observance({ storageKey, today, locale, t }) {
  const [offeringRecord, setRecord] = useState(() => readOfferingRecord(storageKey))
  const [isOffering, setIsOffering] = useState(false)
  const [sessionOnly, setSessionOnly] = useState(false)
  const [soundEnabled, setSoundEnabled] = useState(true)
  const [motionEnabled, setMotionEnabled] = useState(true)
  const completionTimer = useRef(0)
  const offeringInFlight = useRef(false)

  useEffect(() => {
    const syncRecord = event => {
      if (event.key === storageKey || event.key === null) setRecord(readOfferingRecord(storageKey))
    }
    let preloader
    try {
      preloader = new Audio()
      preloader.preload = 'auto'
      preloader.src = chooseCopperQingRecording(preloader)
      preloader.load()
    } catch { /* 预取不可用时仍可礼敬 */ }
    window.addEventListener('storage', syncRecord)
    return () => {
      window.removeEventListener('storage', syncRecord)
      window.clearTimeout(completionTimer.current)
      preloader?.pause()
      preloader?.removeAttribute('src')
    }
  }, [storageKey])

  const offerIncense = useCallback(() => {
    if (offeringRecord || offeringInFlight.current) return
    const existing = readOfferingRecord(storageKey)
    if (existing) { setRecord(existing); return }
    offeringInFlight.current = true
    setIsOffering(true)
    const soundPlayed = soundEnabled ? playCopperQing() : false
    const record = { offeredAt: new Date().toISOString(), soundPlayed }
    try { window.localStorage.setItem(storageKey, JSON.stringify(record)) } catch { setSessionOnly(true) }
    completionTimer.current = window.setTimeout(() => {
      setRecord(record)
      setIsOffering(false)
      offeringInFlight.current = false
    }, 1500)
  }, [offeringRecord, storageKey, soundEnabled])

  const phase = isOffering ? 'lighting' : offeringRecord ? 'burning' : 'unlit'
  const dateLabel = folioDate(today,locale)
  const timeLabel = offeringRecord ? new Intl.DateTimeFormat(locale, { hour:'2-digit', minute:'2-digit' }).format(new Date(offeringRecord.offeredAt)) : ''
  return <section className="sanqing-page" aria-labelledby="sanqing-title">
    <header className="sanqing-mast"><h1 id="sanqing-title">{t('sq.title')}</h1><time dateTime={today}>{dateLabel}</time></header>
    <div className="sanqing-layout">
      <Gallery phase={phase} motion={motionEnabled} t={t}/>
      <section className="sanqing-ritual" aria-label={t('sq.altar')}>
        <OriginalPainting t={t}/>
        <div className="sanqing-offer-center">
          <button type="button" className="sanqing-offer-button" onClick={offerIncense} disabled={Boolean(offeringRecord || isOffering)}>
            <Mark name={phase==='burning'?'check':'incense'}/><span id="sanqing-ritual-title">{t(phase==='burning'?'sq.done':phase==='lighting'?'sq.lighting':'sq.offer')}</span>
          </button>
          <p className="sanqing-local-note" role="status" aria-live="polite">{sessionOnly?t('sq.sessionOnly'):phase==='burning'?t('sq.recorded',{time:timeLabel}):t(phase==='lighting'?'sq.kindling':'sq.invite')}</p>
        </div>
        <div className="sanqing-sound"><button type="button" className="sanqing-sound-toggle" aria-label={t('sq.qing')} aria-pressed={soundEnabled} disabled={isOffering} onClick={()=>setSoundEnabled(v=>!v)}>
          <Mark name={soundEnabled?'sound':'mute'}/><span>{t('sq.qing')}</span><i aria-hidden="true"/></button></div>
      </section>
    </div>
    <details className="sanqing-notes"><summary>{t('sq.about')}</summary>
      <p>{t('sq.local')}</p><p>{t('sq.boundary')}</p><p>{t('sq.credit')}</p>
      <label><input type="checkbox" checked={motionEnabled} onChange={e=>setMotionEnabled(e.target.checked)}/>{t('sq.motion')}</label>
    </details>
  </section>
}
export default function SanqingPage() {
  const user = useAuthStore(state => state.user)
  const { locale, t } = useI18n()
  const [today, setToday] = useState(() => getLocalDateKey())
  const userKey = user?.id ?? user?.username ?? 'session-user'
  const storageKey = `${OFFERING_PREFIX}:${userKey}:${today}`

  useEffect(() => {
    const sync = () => setToday(getLocalDateKey())
    const onVisible = () => { if (!document.hidden) sync() }
    const timer = window.setTimeout(sync, getNextMidnightDelay())
    document.addEventListener('visibilitychange', onVisible)
    window.addEventListener('focus', sync)
    return () => { window.clearTimeout(timer); document.removeEventListener('visibilitychange', onVisible); window.removeEventListener('focus', sync) }
  }, [today])

  return <div className="ritual-folio sanqing-shell">
    <Observance key={storageKey} storageKey={storageKey} today={today} locale={locale} t={t} />
    <section className="sanqing-reading folio-supplement" data-type-scope="editorial" aria-labelledby="sanqing-reading-title">
      <h2 id="sanqing-reading-title">{t('sq.reading')}</h2>
      <SectionInterpretation module="sanqing" data={READING_CONTEXT} title="清静与日常修养的经典义理" extraContext="按道德经与清静经的实际篇章解释；不将现代数字礼敬当作古代科仪或祸福保证" />
      <AiInterpretPanel module="sanqing" data={READING_CONTEXT} extraContext="道德经与清静经的义理；数字礼敬不等同古代科仪" />
    </section>
  </div>
}

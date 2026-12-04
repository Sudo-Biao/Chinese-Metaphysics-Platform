import React, { useState, useEffect, useRef, lazy, Suspense } from 'react'
import { useSettingsStore } from './store/settingsStore'
import { useAuthStore } from './store/authStore'
import { useBirthStore } from './store/birthStore'
import { localizationApi, systemApi } from './api/client'
import TaijiBg from './components/TaijiBg'
import { MODULES, STONES } from './components/UI/Shared'
import { AuthGate, UserMenu } from './components/UI/AuthModal'
import Notifications from './components/UI/Notifications'
import LineIcon from './components/UI/LineIcon'
import ModuleBookSupport from './components/UI/ModuleBookSupport'
import ModuleErrorBoundary from './components/UI/ModuleErrorBoundary'
import SourceReaderDialog, { sourceLocation } from './components/UI/SourceReaderDialog'
import { parseRoute, routeToPath } from './router'
import { localizeModules, SUPPORTED_LOCALES, useI18n } from './i18n'
import { workbenchText } from './i18n/workbenchCopy'

// 页面按需懒加载（code-splitting）：首屏只加载外壳，各页在首次进入时才拉取自身 chunk。
const BaziPage       = lazy(() => import('./pages/Bazi/BaziPage'))
const LiuYaoPage     = lazy(() => import('./pages/LiuYao/LiuYaoPage'))
const QiMenPage      = lazy(() => import('./pages/QiMen/QiMenPage'))
const FengShuiPage   = lazy(() => import('./pages/FengShui/FengShuiPage'))
const DateSelectPage = lazy(() => import('./pages/DateSelection/DateSelectPage'))
const ZiWeiPage      = lazy(() => import('./pages/ZiWei/ZiWeiPage'))
const KnowledgePage  = lazy(() => import('./pages/Knowledge/KnowledgePage'))
const AgentPage      = lazy(() => import('./pages/Agent/AgentPage'))
const YiJingPage     = lazy(() => import('./pages/YiJing/YiJingPage'))
const DailyGuardianPage = lazy(() => import('./pages/DailyGuardian/DailyGuardianPage'))
const SanqingPage      = lazy(() => import('./pages/Sanqing/SanqingPage'))
const SettingsPage   = lazy(() => import('./pages/Settings/SettingsPage'))
const AccountPage    = lazy(() => import('./pages/Account/AccountPage'))

const PAGE_MAP = {
  agent:     AgentPage,
  bazi:      BaziPage,
  ziwei:     ZiWeiPage,
  dayun:     DateSelectPage,
  qimen:     QiMenPage,
  liuyao:    LiuYaoPage,
  fengshui:  FengShuiPage,
  knowledge: KnowledgePage,
  yijing:    YiJingPage,
  guardian:   DailyGuardianPage,
  sanqing:    SanqingPage,
  account:    AccountPage,
}

// 懒加载页面的加载占位
function PageFallback() {
  const { t } = useI18n()
  return (
    <div className="loading page-fallback">
      <div className="spinner" />
      <p>{t('common.loading')}</p>
    </div>
  )
}

export default function App() {
  const { theme, accentColor, apiBaseUrl, locale, setLocale, autoDetectLocale, applyDetectedLocale } = useSettingsStore()
  const { t, direction, ready:localeReady } = useI18n()
  const modules = localizeModules(MODULES, t)
  const [initialRoute] = useState(() => parseRoute(window.location.pathname))
  const [active, setActive] = useState(() => initialRoute?.active ?? null)
  const [showSettings, setShowSettings] = useState(() => initialRoute?.settings || false)
  const [folioMenu, setFolioMenu] = useState(false)
  const folioMenuButton = useRef(null)
  const mastRef = useRef(null)
  const readerOrigin = useRef(null)
  const [sourceReader, setSourceReader] = useState(null)
  function openLocalSource(event) {
    const next=sourceLocation(event)
    if(!next || sourceReader)return
    event.preventDefault()
    readerOrigin.current=next.link
    window.history.pushState({active,settings:showSettings,sourceReader:true},'',next.href)
    setSourceReader(next.href)
  }
  const sealTrack = useRef(null)
  const [status, setStatus] = useState('checking')
  const { user, logout, sessionChecked, sessionUnavailable, checkSession, invalidateSession } = useAuthStore()
  const { loadFromServer: loadBirth } = useBirthStore()

  // Focused results and in-page source links should clear the actual header,
  // including the second seal row on phones and larger user-selected fonts.
  const signedIn = Boolean(user?.token)
  useEffect(() => {
    if (!signedIn) { readerOrigin.current = null; setSourceReader(null) }
  }, [signedIn])
  useEffect(() => {
    const mast=mastRef.current, shell=mast?.parentElement
    if(!signedIn||!mast||!shell)return
    const measure=()=>{const h=mast.getBoundingClientRect().height;if(h>0)shell.style.setProperty('--folio-mast-clearance',(Math.ceil(h)+8)+'px')}
    measure()
    if(typeof ResizeObserver!=='function')return
    const observer=new ResizeObserver(measure);observer.observe(mast)
    return ()=>observer.disconnect()
  },[signedIn,sessionChecked])
  useEffect(()=>{
    const track=sealTrack.current
    if(!track||showSettings||!active)return
    const revealCurrent=()=>{
      const button=track.querySelector('[aria-current="page"]')
      if(!button||track.clientWidth<1||track.scrollWidth<=track.clientWidth+1)return
      const r=track.getBoundingClientRect(),b=button.getBoundingClientRect()
      if(b.left<r.left+3||b.right>r.right-3)track.scrollBy?.({left:(b.left+b.right-r.left-r.right)/2,behavior:'instant'})
    }
    revealCurrent()
    if(typeof ResizeObserver!=='function')return
    const observer=new ResizeObserver(revealCurrent);observer.observe(track)
    return ()=>observer.disconnect()
  },[active,showSettings,signedIn,sessionChecked,folioMenu,locale])

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    document.documentElement.setAttribute('data-accent', accentColor)
  }, [theme, accentColor])

  useEffect(() => {
    if (!localeReady) return
    document.documentElement.lang = locale || 'zh-CN'
    document.documentElement.dir = direction
    document.title=t('app.title')
  }, [locale, direction, localeReady,t])

  useEffect(() => { checkSession() }, [checkSession])

  useEffect(() => {
    const expire = () => invalidateSession()
    window.addEventListener('bagua:session-expired', expire)
    return () => window.removeEventListener('bagua:session-expired', expire)
  }, [invalidateSession])

  useEffect(() => {
    if (!autoDetectLocale) return undefined
    let active = true
    const browserLocale = navigator.languages?.[0] || navigator.language || ''
    const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone || ''
    localizationApi.detect(browserLocale, timezone)
      .then(result => { if (active && result?.locale) applyDetectedLocale(result) })
      .catch(() => {})
    return () => { active = false }
  }, [apiBaseUrl, autoDetectLocale, applyDetectedLocale])

  useEffect(() => {
    let m = true
    const ck = async () => {
      try { const r = await systemApi.health(); if(m) setStatus(r.status==='ok'?'online':'offline') }
      catch { if(m) setStatus('offline') }
    }
    ck(); const id = setInterval(ck, 30000)
    return () => { m=false; clearInterval(id) }
  }, [apiBaseUrl])

  // Load saved birth info when user logs in
  useEffect(() => { if (sessionChecked && user?.token) loadBirth() }, [sessionChecked, user?.token, loadBirth])

  // ── URL 路由同步 ──────────────────────────────────────
  // ① 挂载时按当前 URL 设初始页（深链接 / 刷新可还原）
  useEffect(() => {
    const r = parseRoute(window.location.pathname)
    // 用 replaceState 规范化首个 URL（不新增历史项）
    const firstActive = r?.active ?? initialRoute?.active ?? null
    const firstSettings = r?.settings || false
    window.history.replaceState({ active: firstActive, settings: firstSettings },
                                '', routeToPath(firstActive, firstSettings) + window.location.search + window.location.hash)
  }, [initialRoute])

  // ② 前进/后退（popstate）→ 按 URL 还原状态
  useEffect(() => {
    const onPop = () => {
      if(window.history.state?.sourceReader && readerOrigin.current?.isConnected){
        setSourceReader(location.pathname+location.search+location.hash);return
      }
      setSourceReader(null)
      const r = parseRoute(window.location.pathname)
      setFolioMenu(false)
      setActive(r ? r.active : null)
      setShowSettings(r ? r.settings : false)
    }
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [])

  // ③ active/showSettings 变化 → pushState 更新 URL（仅在与当前 URL 不同时）
  useEffect(() => {
    const desired = routeToPath(active, showSettings)
    if (window.location.pathname !== desired) {
      window.history.pushState({ active, settings: showSettings }, '', desired)
    }
  }, [active, showSettings])

  const toggle = id => { setFolioMenu(false); setShowSettings(false); setActive(id) }
  const goHome = () => { setFolioMenu(false); setShowSettings(false); setActive(null) }
  const activeMod = active === 'account' ? { name: '我的资料与命盘', desc: '账号资料 · 完整存档 · 断事笔记', stone: 'yushan', glyph: '藏' }
    : active ? modules.find(m => m.id === active) : null
  const activeSt  = activeMod ? STONES[activeMod.stone] : null
  const PageComp  = active ? PAGE_MAP[active] : null
  const usesRitualFolio = !showSettings && (active === 'sanqing' || active === 'guardian')
  const designPlate = !showSettings && !usesRitualFolio && (!active || modules.some(m=>m.id===active)) ? active || 'home' : null

  if (!sessionChecked || !user) {
    return (
      <div className="auth-entry-shell">
        <TaijiBg />
        <Notifications />
        <AuthGate checking={!sessionChecked} unavailable={sessionUnavailable} onRetry={checkSession} />
      </div>
    )
  }

  return (
    <div style={{ position:'relative', minHeight:'100vh' }}>
      <Notifications />

      <div className="app-shell" onClickCapture={openLocalSource}>
        {sourceReader && <SourceReaderDialog key={sourceReader} onClose={()=>window.history.back()}/>}
        <header ref={mastRef} className={'app-header'+(usesRitualFolio?' has-ritual-folio':designPlate?' has-design-plate':'')} data-folio-menu={usesRitualFolio && folioMenu?'open':undefined}
          onKeyDown={e=>{if(usesRitualFolio && folioMenu && e.key==='Escape' && !e.defaultPrevented){setFolioMenu(false);folioMenuButton.current?.focus()}}}>
          {usesRitualFolio && <div className="folio-mobile-mast">
            <button className="folio-mobile-brand" onClick={goHome}>{t('app.title')}</button>
            <nav aria-label={t('nav.label')}>{modules.filter(m=>m.id==='sanqing'||m.id==='guardian').map(m=>
              <button key={m.id} onClick={()=>toggle(m.id)} aria-current={active===m.id?'page':undefined}><i aria-hidden="true">{m.glyph}</i>{m.name}</button>)}
              <button className="folio-menu-trigger" ref={folioMenuButton} aria-label={t('nav.label')} title={t('nav.label')} aria-expanded={folioMenu} aria-controls="app-full-mast"
                onClick={()=>setFolioMenu(v=>!v)}><svg viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true"><path d="M3 5h14M3 10h14M3 15h14"/></svg></button>
            </nav>
          </div>}
          <div id="app-full-mast" className="app-header-main">
            <button className="brand-button gv-focus-ring" onClick={goHome} aria-label={t('app.title')}>
              <span className="brand-seal" aria-hidden="true"><span>☯</span></span>
              <span className="brand-copy">
                <strong>{t('app.title')}</strong>
                <small>{t('app.subtitle')}</small>
              </span>
            </button>

            <nav className="module-nav" aria-label={t('nav.label')}>
            <div className="module-nav-track" ref={sealTrack}>
              {modules.map(m => {
                const st = STONES[m.stone]
                const isAct = active === m.id
                return (
                  <button key={m.id} onClick={() => toggle(m.id)} aria-current={isAct ? 'page' : undefined}
                    aria-label={`${m.name}：${m.desc}`} title={`${m.name} · ${st.name}`}
                    className={`module-nav-item gv-focus-ring ${isAct ? 'is-active' : ''}`}
                    style={{ '--module-color': st.ink, '--module-bg': st.bg, '--module-vein': st.vein }}>
                    <span className="module-nav-glyph" aria-hidden="true">{m.glyph}</span>
                    <span className="module-nav-copy"><strong>{m.name}</strong></span>
                  </button>
                )
              })}
            </div>
            </nav>

            <div className="app-utilities">
              <span className={`service-status is-${status}`} role="status" title={status === 'online' ? t('service.onlineTitle') : status === 'offline' ? t('service.offlineTitle') : t('service.checkingTitle')}>
                <span className="service-status-dot" aria-hidden="true" />
                <span className="service-status-label">{status === 'online' ? t('service.online') : status === 'offline' ? t('service.offline') : t('service.checking')}</span>
              </span>
              <label className="app-locale-select" title={t('common.language')}>
                <LineIcon name="globe" size={16} />
                <select value={locale} onChange={event => setLocale(event.target.value)} aria-label={t('common.language')}>
                  {SUPPORTED_LOCALES.map(item => <option key={item.code} value={item.code}>{item.nativeName}</option>)}
                </select>
              </label>
              <UserMenu onLogout={logout} />
              <button type="button" aria-pressed={showSettings} className={`utility-button utility-icon ${showSettings ? 'is-active' : ''}`}
                onClick={() => { setFolioMenu(false); setShowSettings(!showSettings); setActive(null) }} aria-label={t('common.settings')} title={t('common.settings')}><LineIcon name="settings" /></button>
            </div>
          </div>
        </header>

        {/* ═══ Main content ═══ */}
        <main className="main-area" data-design-plate={designPlate || undefined}
          data-type-scope={!showSettings && active === 'agent' ? 'reference' : usesRitualFolio ? 'ritual-folio' : designPlate ? 'design-plate' : 'editorial'}>
          {showSettings ? (
            <div className="page"><div className="page-body">
              <ModuleErrorBoundary key="settings" name="设置"><Suspense fallback={<PageFallback />}><SettingsPage /></Suspense></ModuleErrorBoundary>
            </div></div>
          ) : active && PageComp ? (
            <div className={`module-view module-${active} ${active === 'yijing' || active === 'sanqing' ? 'is-immersive' : 'is-workbench'}`}>
              {!usesRitualFolio && !designPlate && <div className="module-context">
                <span className="module-context-mark" style={{ background:activeSt.bg }} aria-hidden="true" />
                <div>
                  <strong>{activeMod.name}</strong>
                  <span>{activeMod.desc} · {activeSt.name}</span>
                </div>
                <span className="module-context-glyph" style={{ color:activeSt.inkLight }} aria-hidden="true">{activeMod.glyph}</span>
                {active !== 'account' && <ModuleBookSupport key={active} moduleId={active} />}
              </div>}
              <ModuleErrorBoundary key={active} name={activeMod.name}><Suspense fallback={<PageFallback />}><PageComp key={active === 'account' ? user.id || user.username : active} /></Suspense></ModuleErrorBoundary>
              {(usesRitualFolio || designPlate) && <div className="folio-book-tools"><ModuleBookSupport key={active} moduleId={active}/></div>}
            </div>
          ) : (
            /* ═══ 首页：意境化落地页 ═══ */
            <div className="home-view">
              {/* 诗句题头 */}
              <section className="home-hero" aria-labelledby="home-hero-title">
                <TaijiBg inHero />
                <h1 id="home-hero-title">
                  观天之道，执天之行，尽矣
                </h1>
                <div className="home-citation">
                  《黄帝阴符经》首章
                </div>
              </section>

              {/* 功能模块 */}
              <div className="home-module-grid">
                {modules.map(m => {
                  const st = STONES[m.stone]
                  return (
                    <a key={m.id} href={routeToPath(m.id,false)} aria-label={`${m.name}：${m.desc}`} title={`${m.name} · ${st.name}`}
                      onClick={e=>{if(e.button===0 && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey){e.preventDefault();toggle(m.id)}}}
                      className="home-module-card gv-focus-ring" style={{ '--module-color': st.ink, '--module-bg': st.bg, '--module-vein':st.vein }}>
                      <span className="home-module-glyph" aria-hidden="true">{m.glyph}</span>
                      <span className="home-card-copy"><strong className="home-module-name">{m.name}</strong><small className="home-module-desc">{m.desc}</small></span>
                      <span className="home-module-footer"><small className="home-module-material" lang="zh">{st.name}</small></span>
                    </a>
                  )
                })}
              </div>

              {/* 底部点题 */}
              <footer className="home-sources">
                <div className="home-source-list" aria-label="知识来源示例">
                  {['穷通宝鉴','滴天髓','子平真诠','增删卜易','紫微斗数全书'].map(t => (
                    <span key={t}>《{t}》</span>
                  ))}
                </div>
                <p className="home-developer">
                  <span>{workbenchText(locale, '开发者')}</span>
                  <a href="https://github.com/Sudo-Biao" rel="me noopener noreferrer" target="_blank"><bdi dir="ltr">@Sudo-Biao</bdi></a>
                </p>
              </footer>
            </div>
          )}
        </main>
        <footer className="app-footer">
          <strong>阅读边界：</strong>系统呈现古籍原文、条件规则与工程推导；诊断分用于检查证据结构，不是命中概率，也不替代古籍品级判断。
          涉及健康、安全、法律与资金的决定，请以可核验事实及具资质专业意见为准。
        </footer>
      </div>

      <style>{`@keyframes fadeIn{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
        .gv-focus-ring:focus-visible{outline:2px solid var(--accent);outline-offset:2px;}`}</style>
    </div>
  )
}

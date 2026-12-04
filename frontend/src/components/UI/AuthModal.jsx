import React, { useEffect, useRef, useState } from 'react'
import useDialogFocus from '../../hooks/useDialogFocus'
import { useAuthStore } from '../../store/authStore'
import { useSettingsStore } from '../../store/settingsStore'
import { SUPPORTED_LOCALES, useI18n } from '../../i18n'

function LanguagePicker() {
  const locale = useSettingsStore(state => state.locale)
  const setLocale = useSettingsStore(state => state.setLocale)
  const { t } = useI18n()
  return (
    <label className="auth-language-picker">
      <span>{t('common.language')}</span>
      <select value={locale} onChange={event => setLocale(event.target.value)}>
        {SUPPORTED_LOCALES.map(item => <option key={item.code} value={item.code}>{item.nativeName}</option>)}
      </select>
    </label>
  )
}

function AuthForm({ onSuccess, mode, setMode }) {
  const { t } = useI18n()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [displayName, setDisplayName] = useState('')
  const [error, setError] = useState('')
  const { login, register, loading } = useAuthStore()
  const submitting = useRef(false)

  const pwHasUpper = /[A-Z]/.test(password)
  const pwHasLower = /[a-z]/.test(password)
  const pwHasDigit = /[0-9]/.test(password)
  const pwLenOk = password.length >= 6
  const pwValid = pwHasUpper && pwHasLower && pwHasDigit && pwLenOk
  const passwordsMatch = mode !== 'register' || (confirmPassword.length > 0 && password === confirmPassword)
  const passwordHasOuterWhitespace = password !== password.trim()

  const submit = async event => {
    event?.preventDefault()
    if (loading || submitting.current || !username.trim() || !password) return
    setError('')
    if (mode === 'register' && !pwValid) {
      setError(t('auth.passwordInvalid'))
      return
    }
    if (mode === 'register' && passwordHasOuterWhitespace) {
      setError(t('auth.passwordWhitespace'))
      return
    }
    if (mode === 'register' && !passwordsMatch) {
      setError(t('auth.passwordMismatch'))
      return
    }
    submitting.current = true
    try {
      const result = mode === 'login'
        ? await login(username.trim(), password)
        : await register(username.trim(), password, displayName.trim())
      if (result.success) onSuccess?.()
      else setError(result.error || t('auth.failed'))
    } catch { setError(t('auth.failed')) }
    finally { submitting.current = false }
  }

  return (
    <form className="auth-form" onSubmit={submit} aria-busy={loading}>
      <div className="auth-mode-tabs" role="group" aria-label={t('auth.accountActions')}>
        <button type="button" disabled={loading} aria-pressed={mode === 'login'} className={mode === 'login' ? 'is-active' : ''}
          onClick={() => { setMode('login'); setConfirmPassword(''); setError('') }}>{t('auth.login')}</button>
        <button type="button" disabled={loading} aria-pressed={mode === 'register'} className={mode === 'register' ? 'is-active' : ''}
          onClick={() => { setMode('register'); setError('') }}>{t('auth.register')}</button>
      </div>

      <label className="auth-field">
        <span>{t('auth.username')}</span>
        <input autoFocus required disabled={loading} autoCapitalize="none" spellCheck={false} autoComplete="username" placeholder={t('auth.usernamePlaceholder')} value={username}
          onChange={e => setUsername(e.target.value)} />
      </label>
      <label className="auth-field">
        <span>{t('auth.password')}</span>
        <div className="auth-password-input">
          <input required disabled={loading} placeholder={t('auth.passwordPlaceholder')} type={showPassword ? 'text' : 'password'} value={password}
            autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
            onChange={e => setPassword(e.target.value)} />
          <button type="button" onClick={() => setShowPassword(value => !value)}
            aria-label={t(showPassword ? 'auth.hidePassword' : 'auth.showPassword')}>
            {t(showPassword ? 'auth.hide' : 'auth.show')}
          </button>
        </div>
      </label>

      {mode === 'register' && (
        <label className="auth-field">
          <span>{t('auth.confirmPassword')}</span>
          <input required disabled={loading} placeholder={t('auth.confirmPasswordPlaceholder')} type={showPassword ? 'text' : 'password'}
            value={confirmPassword} autoComplete="new-password" onChange={e => setConfirmPassword(e.target.value)} />
        </label>
      )}

      {mode === 'register' && password.length > 0 && (
        <div className="auth-password-rules" aria-label="密码强度要求">
          <span className={pwLenOk ? 'is-valid' : ''}>{t('auth.lengthRule')}{pwLenOk?' ✓':''}</span>
          <span className={pwHasUpper ? 'is-valid' : ''}>{t('auth.upperRule')}{pwHasUpper?' ✓':''}</span>
          <span className={pwHasLower ? 'is-valid' : ''}>{t('auth.lowerRule')}{pwHasLower?' ✓':''}</span>
          <span className={pwHasDigit ? 'is-valid' : ''}>{t('auth.numberRule')}{pwHasDigit?' ✓':''}</span>
          <span className={passwordsMatch ? 'is-valid' : ''}>{t('auth.matchRule')}{passwordsMatch?' ✓':''}</span>
        </div>
      )}

      {mode === 'register' && (
        <label className="auth-field">
          <span>{t('auth.displayName')} <small>{t('auth.optional')}</small></span>
          <input disabled={loading} placeholder={t('auth.displayNamePlaceholder')} value={displayName} autoComplete="nickname"
            onChange={e => setDisplayName(e.target.value)} />
        </label>
      )}

      {error && <div className="auth-error" role="alert">{error}</div>}
      <button className="auth-submit" type="submit"
        disabled={loading || !username.trim() || !password || (mode==='register' && (!pwValid || !passwordsMatch || passwordHasOuterWhitespace))}>
        {loading ? t('auth.verifying') : mode === 'login' ? t('auth.enter') : t('auth.create')}
      </button>
      <p className="auth-session-note">{t('auth.sessionNote')}</p>
    </form>
  )
}

export function AuthModal({ onClose }) {
  const { t } = useI18n()
  const [mode, setMode] = useState('login')
  const ref = useRef(null)
  useDialogFocus(ref, onClose)
  return (
    <div className="auth-modal-backdrop" onClick={e => e.target === e.currentTarget && onClose()}>
      <div className="auth-modal-card" ref={ref} role="dialog" aria-modal="true" aria-label={t(mode === 'register' ? 'auth.register' : 'auth.loginPanel')} tabIndex={-1}>
        <button className="auth-modal-close" onClick={onClose} aria-label={t('auth.close')}>×</button>
        <AuthForm mode={mode} setMode={setMode} onSuccess={onClose} />
      </div>
    </div>
  )
}

export function AuthGate({ checking = false, unavailable = false, onRetry }) {
  const { t } = useI18n()
  const [mode, setMode] = useState('login')
  return (
    <main className="auth-gate" data-type-scope="editorial">
      <section className="auth-gate-intro" aria-labelledby="auth-gate-title">
        <LanguagePicker />
        <div className="auth-gate-seal" aria-hidden="true">☯</div>
        <div className="auth-gate-eyebrow">{t('auth.eyebrow')}</div>
        <h1 id="auth-gate-title">{t('app.title')}</h1>
        <p className="auth-gate-lead">{t('auth.lead')}</p>
        <div className="auth-gate-principles">
          <span><b>{t('auth.source')}</b> {t('auth.sourceDesc')}</span>
          <span><b>{t('auth.rules')}</b> {t('auth.rulesDesc')}</span>
          <span><b>{t('auth.conclusion')}</b> {t('auth.conclusionDesc')}</span>
        </div>
        <blockquote>观天之道，执天之行，尽矣。</blockquote>
        <cite>《黄帝阴符经》</cite>
      </section>

      <section className="auth-gate-panel" aria-labelledby="auth-mode-heading">
        <div className="auth-gate-panel-head">
          <span className="auth-gate-step">{t('auth.identity')}</span>
          <h2 id="auth-mode-heading">{t(unavailable ? 'auth.temporarilyUnavailable' : checking ? 'auth.restoring' : mode === 'register' ? 'auth.register' : 'auth.start')}</h2>
          <p>{t(unavailable ? 'auth.retrySessionDesc' : checking ? 'auth.restoringDesc' : 'auth.startDesc')}</p>
        </div>
        {unavailable ? <button type="button" className="auth-submit" onClick={onRetry}>{t('auth.retrySession')}</button> : checking ? (
          <div className="auth-session-check" role="status">
            <span className="spinner" aria-hidden="true" />
            <span>{t('auth.verifySession')}</span>
          </div>
        ) : <AuthForm mode={mode} setMode={setMode} />}
      </section>
    </main>
  )
}

export function UserMenu({ onLogout }) {
  const { t } = useI18n()
  const { user } = useAuthStore()
  const [open, setOpen] = useState(false)
  const menuRef = useRef(null)
  const triggerRef = useRef(null)
  const logoutRef = useRef(null)
  const accountRef = useRef(null)
  useEffect(() => {
    if (!open) return
    accountRef.current?.focus()
    const dismiss = event => { if (!menuRef.current?.contains(event.target)) setOpen(false) }
    const escape = event => { if (event.key === 'Escape') { setOpen(false); triggerRef.current?.focus() } }
    document.addEventListener('pointerdown', dismiss)
    document.addEventListener('focusin', dismiss)
    document.addEventListener('keydown', escape)
    return () => { document.removeEventListener('pointerdown', dismiss); document.removeEventListener('focusin', dismiss); document.removeEventListener('keydown', escape) }
  }, [open])
  if (!user) return null
  const accountName = user.display_name || user.username
  return (
    <div className="user-menu" ref={menuRef}>
      <button type="button" ref={triggerRef} onClick={() => setOpen(!open)} title={accountName}
        className="user-menu-trigger" aria-label={accountName} aria-expanded={open} aria-controls="user-account-popover">
        <span className="user-menu-monogram" aria-hidden="true">{Array.from(accountName)[0]?.toUpperCase()}</span>
      </button>
      {open && (
        <div className="user-menu-popover" id="user-account-popover">
          <div className="user-menu-name">{user.display_name || user.username}</div>
          <div className="user-menu-handle">@{user.username}</div>
          <a ref={accountRef} href="/account" className="user-menu-account">我的资料与命盘 →</a>
          <button ref={logoutRef} onClick={() => { setOpen(false); onLogout() }}
            className="user-menu-logout">{t('auth.logout')}</button>
        </div>
      )}
    </div>
  )
}

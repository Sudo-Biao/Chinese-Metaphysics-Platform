(() => {
  'use strict'

  const API = '/api/v1/admin'
  const STORAGE_KEY = 'bagua_admin_auth'
  const state = { token: '', admin: null, view: 'overview', confirmAction: null, searchTimer: null,
    requests: {}, offsets: { users:0, audit:0 }, totals: { users:0, audit:0 }, busy: {}, mutating:false, dialogTrigger:null }
  const PAGE_SIZE = 50
  const $ = selector => document.querySelector(selector)
  const $$ = selector => [...document.querySelectorAll(selector)]

  function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>'"]/g, char => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;'
    })[char])
  }

  function formatDate(value) {
    if (!value) return '—'
    const raw = String(value).includes('T') ? value : String(value).replace(' ', 'T') + 'Z'
    const date = new Date(raw)
    return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString('zh-CN', { hour12: false })
  }

  function formatBytes(bytes) {
    const n = Number(bytes || 0)
    if (n < 1024) return `${n} B`
    if (n < 1024 ** 2) return `${(n / 1024).toFixed(1)} KB`
    return `${(n / 1024 ** 2).toFixed(2)} MB`
  }

  function toast(message, type = 'success') {
    const item = document.createElement('div')
    item.className = `toast ${type}`
    item.textContent = message
    $('#toastRegion').appendChild(item)
    setTimeout(() => item.remove(), 3600)
  }

  async function api(path, options = {}) {
    const token = state.token
    const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) }
    if (state.token) headers['X-Admin-Token'] = state.token
    let response
    try {
      response = await fetch(API + path, { ...options, headers })
    } catch {
      throw new Error('无法连接管理服务，请确认后端已经启动')
    }
    const payload = await response.json().catch(() => ({}))
    if (state.token !== token) throw new DOMException('会话已切换', 'AbortError')
    if (!response.ok || payload.success === false) {
      if ((response.status === 401 || response.status === 403) && path !== '/auth/login') {
        clearSession()
        $('#loginError').textContent = '管理会话已失效或权限不足，请重新登录。'
        $('#loginError').hidden = false
      }
      const detail = payload.detail || payload.message
      throw new Error(typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map(item => item.msg || '参数不正确').join('；') : `请求失败（${response.status}）`)
    }
    return payload.data
  }

  function saveSession(user) {
    state.token = user.token
    state.admin = user
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(user))
  }

  function clearSession() {
    clearTimeout(state.searchTimer)
    state.requests = {}; state.offsets = { users:0, audit:0 }; state.totals = { users:0, audit:0 }
    state.mutating = false; closeDialog()
    state.token = ''
    state.admin = null
    sessionStorage.removeItem(STORAGE_KEY)
    $('#consoleView').hidden = true
    $('#loginView').hidden = false
  }

  function showConsole() {
    $('#loginView').hidden = true
    $('#consoleView').hidden = false
    const name = state.admin.display_name || state.admin.username
    $('#adminName').textContent = name
    $('#adminUsername').textContent = `@${state.admin.username}`
    $('#adminAvatar').textContent = name.slice(0, 1).toUpperCase()
    switchView('overview')
  }

  async function initialize() {
    let restored = null
    try { restored = JSON.parse(sessionStorage.getItem(STORAGE_KEY)) } catch { restored = null }
    if (!restored?.token) return clearSession()
    state.token = restored.token
    try {
      const profile = await api('/auth/me')
      saveSession({ ...restored, ...profile })
      showConsole()
    } catch {
      clearSession()
    }
  }

  async function handleLogin(event) {
    event.preventDefault()
    const button = $('#loginButton')
    if (button.disabled) return
    const error = $('#loginError')
    error.hidden = true
    button.disabled = true
    button.textContent = '正在验证身份…'
    try {
      const user = await api('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username: $('#loginUsername').value.trim(), password: $('#loginPassword').value })
      })
      saveSession(user)
      $('#loginPassword').value = ''
      showConsole()
    } catch (err) {
      error.textContent = err.message
      error.hidden = false
    } finally {
      button.disabled = false
      button.textContent = '进入管理控制台'
    }
  }

  async function logout() {
    try { await api('/auth/logout', { method: 'POST', body: '{}' }) } catch { /* Always clear local session. */ }
    clearSession()
  }

  const titles = { overview: '运行概览', users: '用户与权限', audit: '操作审计', system: '系统状态' }
  function switchView(view) {
    state.view = view
    $$('.view').forEach(item => item.classList.toggle('is-active', item.id === `view-${view}`))
    $$('.nav-item').forEach(item => { item.classList.toggle('is-active', item.dataset.view === view); if(item.dataset.view === view)item.setAttribute('aria-current','page');else item.removeAttribute('aria-current') })
    $('#pageTitle').textContent = titles[view]
    $('.sidebar').classList.remove('is-open')
    $('#mobileMenu').setAttribute('aria-expanded','false')
    loadView(view)
  }

  async function loadView(view) {
    const request = (state.requests[view] || 0) + 1, token = state.token
    state.requests[view] = request
    const current = () => state.requests[view] === request && token === state.token && !!state.admin
    const status = $(`[data-status="${view}"]`)
    status.textContent = '正在读取…'; status.classList.remove('is-error'); status.setAttribute('role','status')
    setBusy(view, true)
    try {
      if (view === 'overview') await loadOverview(current)
      if (view === 'users') await loadUsers(current)
      if (view === 'audit') await loadAudit(current)
      if (view === 'system') await loadSystem(current)
      if(current())status.textContent = '已更新 · ' + new Date().toLocaleTimeString('zh-CN',{hour12:false})
    } catch (err) {
      if(current() && err.name !== 'AbortError') { status.textContent = '未更新：' + err.message + '。下方如有旧数据，仅供参考，请点击刷新重试。'; status.classList.add('is-error'); status.setAttribute('role','alert') }
    } finally { if(current())setBusy(view, false) }
  }

  function setBusy(view, busy) {
    state.busy[view] = busy
    $(`#view-${view}`).setAttribute('aria-busy',String(busy))
    $$(`[data-refresh="${view}"]`).forEach(button => { button.disabled = busy })
    if(view === 'users') $$('#usersBody button').forEach(button => { button.disabled = busy || state.mutating })
    if(view === 'users' || view === 'audit')updatePagination(view)
  }

  function updatePagination(view) {
    const offset = state.offsets[view], total = state.totals[view]
    $(`[data-page-label="${view}"]`).textContent = total ? `${offset + 1}–${Math.min(offset + PAGE_SIZE,total)} / ${total}` : '0 条记录'
    $$(`[data-page="${view}"]`).forEach(button => { button.disabled = !!state.busy[view] || (button.dataset.step === '-1' ? offset === 0 : offset + PAGE_SIZE >= total) })
  }

  async function loadOverview(current) {
    const data = await api('/dashboard')
    if(!current())return
    const metrics = [
      ['账户总数', data.users.total, `${data.users.active} 个账户处于启用状态`, '户'],
      ['有效会话', data.users.sessions, '已签发且尚未主动撤销', '钥'],
      ['管理员', data.users.admins, '具备管理端访问权限', '权'],
      ['保存命盘', data.charts.total, `${data.charts.owners} 位用户拥有云端记录`, '盘']
    ]
    $('#metricGrid').classList.remove('loading-grid')
    $('#metricGrid').innerHTML = metrics.map(([label, value, foot, mark]) => `
      <article class="metric-card" data-mark="${mark}"><div class="metric-label"><span>${escapeHtml(label)}</span><i></i></div>
      <div class="metric-value">${Number(value || 0).toLocaleString()}</div><div class="metric-foot">${escapeHtml(foot)}</div></article>`).join('')
    $('#recentUsers').innerHTML = data.recent_users.length ? data.recent_users.map(user => `
      <div class="compact-row"><div class="user-identity"><span class="user-avatar">${escapeHtml((user.display_name || user.username).slice(0, 1))}</span>
      <div><b>${escapeHtml(user.display_name || user.username)}</b><small>@${escapeHtml(user.username)} · ${formatDate(user.created_at)}</small></div></div>
      <span class="badge ${user.role === 'admin' ? 'admin' : ''}">${user.role === 'admin' ? '管理员' : '普通用户'}</span>
      <span class="badge ${user.is_active ? 'active' : 'disabled'}">${user.is_active ? '启用' : '停用'}</span></div>`).join('') : '<div class="empty-state">暂无账户</div>'
  }

  async function loadUsers(current) {
    const search = $('#userSearch').value.trim()
    const data = await api(`/users?limit=${PAGE_SIZE}&offset=${state.offsets.users}&search=${encodeURIComponent(search)}`)
    if(!current())return
    state.totals.users = data.total
    $('#userCount').textContent = `共 ${data.total} 个账户`
    $('#usersBody').innerHTML = data.items.length ? data.items.map(user => {
      const self = user.id === state.admin.id
      const actions = self ? '<span class="badge">受保护</span>' : `
        <button data-action="status" data-id="${Number(user.id)}" data-active="${Boolean(user.is_active)}">${user.is_active ? '停用' : '启用'}</button>
        <button data-action="role" data-id="${Number(user.id)}" data-role="${escapeHtml(user.role)}">${user.role === 'admin' ? '降为用户' : '设为管理员'}</button>
        ${user.has_session ? `<button data-action="revoke" data-id="${Number(user.id)}">撤销会话</button>` : ''}`
      return `<tr><td><div class="table-user"><span class="user-avatar">${escapeHtml((user.display_name || user.username).slice(0, 1))}</span><div><b>${escapeHtml(user.display_name || user.username)}</b><small>@${escapeHtml(user.username)}${self ? ' · 当前账号' : ''}</small></div></div></td>
        <td><span class="badge ${user.role === 'admin' ? 'admin' : ''}">${user.role === 'admin' ? '管理员' : '普通用户'}</span></td>
        <td><span class="badge ${user.is_active ? 'active' : 'disabled'}">${user.is_active ? '启用' : '停用'}</span></td>
        <td>${Number(user.chart_count || 0)}</td><td>${user.has_session ? '<span class="badge active">在线令牌</span>' : '—'}</td>
        <td>${escapeHtml(formatDate(user.created_at))}</td><td><div class="row-actions">
        ${actions}</div></td></tr>`
    }).join('') : '<tr><td colspan="7" class="empty-state">没有符合条件的账户</td></tr>'
  }

  const actionLabels = {
    'admin.login': '管理员登录', 'user.enable': '启用账户', 'user.disable': '停用账户',
    'user.role.change': '变更用户角色', 'user.session.revoke': '撤销用户会话'
  }
  async function loadAudit(current) {
    const data = await api(`/audit?limit=${PAGE_SIZE}&offset=${state.offsets.audit}`)
    if(!current())return
    state.totals.audit = data.total
    $('#auditList').innerHTML = data.items.length ? data.items.map(item => {
      const details = Object.entries(item.detail || {}).map(([key, value]) => `${key}: ${value}`).join(' · ')
      return `<div class="audit-row"><div class="audit-time">${escapeHtml(formatDate(item.created_at))}</div><div class="audit-main"><b>${escapeHtml(actionLabels[item.action] || item.action)}</b>
        <span>${escapeHtml(item.target_type || 'system')} ${escapeHtml(item.target_id || '')}${details ? ` · ${escapeHtml(details)}` : ''}</span></div>
        <div class="audit-admin">${escapeHtml(item.admin_display_name || item.admin_username)}<br>@${escapeHtml(item.admin_username)}</div></div>`
    }).join('') : '<div class="empty-state">暂无审计记录</div>'
  }

  async function loadSystem(current) {
    const data = await api('/system')
    if(!current())return
    const cards = [
      ['服务状态', data.status === 'online' ? '运行正常' : data.status, 'API SERVICE'],
      ['应用版本', data.version, 'BACKEND VERSION'],
      ['Python', data.python, 'RUNTIME'],
      ['接口路由', data.route_count, 'REGISTERED ROUTES'],
      ['账户数据库', formatBytes(data.database_bytes), 'SQLITE STORAGE'],
      ['知识资源', `${data.knowledge_files} 个文件`, formatBytes(data.knowledge_bytes)]
    ]
    $('#systemGrid').innerHTML = cards.map(([label, value, foot]) => `<article class="system-card"><span>${escapeHtml(label)}</span><b>${escapeHtml(value)}</b><small>${escapeHtml(foot)}</small></article>`).join('')
  }

  function confirmAction(title, message, action) {
    if(state.mutating)return
    state.confirmAction = action
    state.dialogTrigger = document.activeElement
    $('#dialogTitle').textContent = title
    $('#dialogMessage').textContent = message
    $('#confirmDialog').hidden = false
    $('#dialogError').hidden = true
    $('#dialogConfirm').disabled = false; $('#dialogCancel').disabled = false
    $('#dialogConfirm').textContent = '确认执行'
    $('#consoleView').inert = true
    $('#dialogCancel').focus()
  }

  function closeDialog() {
    if(state.mutating)return
    state.confirmAction = null
    $('#confirmDialog').hidden = true
    $('#consoleView').inert = false
    state.dialogTrigger?.focus()
  }

  async function executeUserAction(button) {
    if(state.mutating || state.busy.users)return
    const id = Number(button.dataset.id)
    if(!Number.isSafeInteger(id))return
    const target = button.closest('tr').querySelector('.table-user small').textContent
    const describe = message => `操作对象：${target}\n${message}`
    if (button.dataset.action === 'status') {
      const active = button.dataset.active !== 'true'
      confirmAction(active ? '启用账户' : '停用账户', describe(active ? '该账户将恢复登录和数据访问权限。' : '该账户会立即退出，之后无法登录，数据仍将保留。'), async () => {
        await api(`/users/${id}/status`, { method: 'PATCH', body: JSON.stringify({ is_active: active }) })
        toast(active ? '账户已启用' : '账户已停用并撤销会话')
      })
    }
    if (button.dataset.action === 'role') {
      const role = button.dataset.role === 'admin' ? 'user' : 'admin'
      confirmAction(role === 'admin' ? '授予管理员权限' : '移除管理员权限', describe('角色变更会撤销该账户现有会话，用户必须重新登录。'), async () => {
        await api(`/users/${id}/role`, { method: 'PATCH', body: JSON.stringify({ role }) })
        toast('用户角色已更新，会话已撤销')
      })
    }
    if (button.dataset.action === 'revoke') {
      confirmAction('撤销用户会话', describe('该用户当前令牌将立即失效，需要重新登录。'), async () => {
        await api(`/users/${id}/revoke-session`, { method: 'POST', body: '{}' })
        toast('用户会话已撤销')
      })
    }
  }

  $('#loginForm').addEventListener('submit', handleLogin)
  $('#logoutButton').addEventListener('click', logout)
  $('#mobileMenu').addEventListener('click', () => { const open = $('.sidebar').classList.toggle('is-open'); $('#mobileMenu').setAttribute('aria-expanded',String(open)); if(open)$('#adminNav button').focus() })
  $('#adminNav').addEventListener('click', event => {
    const button = event.target.closest('[data-view]')
    if (button) switchView(button.dataset.view)
  })
  document.addEventListener('click', event => {
    const opener = event.target.closest('[data-open-view]')
    if (opener) switchView(opener.dataset.openView)
    const refresh = event.target.closest('[data-refresh]')
    if (refresh) loadView(refresh.dataset.refresh)
    const pager = event.target.closest('[data-page]')
    if(pager && !pager.disabled) { const view = pager.dataset.page; state.offsets[view] = Math.max(0,state.offsets[view] + Number(pager.dataset.step) * PAGE_SIZE); loadView(view) }
  })
  $('#usersBody').addEventListener('click', event => {
    const button = event.target.closest('[data-action]')
    if (button) executeUserAction(button)
  })
  $('#userSearch').addEventListener('input', () => {
    clearTimeout(state.searchTimer)
    state.requests.users = (state.requests.users || 0) + 1
    state.offsets.users = 0
    setBusy('users',true)
    state.searchTimer = setTimeout(() => loadView('users'), 280)
  })
  $('#dialogCancel').addEventListener('click', closeDialog)
  $('#confirmDialog').addEventListener('click', event => { if (event.target === $('#confirmDialog')) closeDialog() })
  $('#dialogConfirm').addEventListener('click', async () => {
    const action = state.confirmAction
    if (!action || state.mutating) return
    state.mutating = true
    $('#dialogConfirm').disabled = true; $('#dialogCancel').disabled = true; $('#dialogConfirm').textContent = '正在执行…'
    try {
      await action()
      state.mutating = false; closeDialog()
      await Promise.all([loadView('users'),loadView('overview')])
    } catch (err) {
      state.mutating = false
      $('#dialogError').textContent = err.message; $('#dialogError').hidden = false
      $('#dialogConfirm').disabled = false; $('#dialogCancel').disabled = false; $('#dialogConfirm').textContent = '重试执行'
      $('#dialogCancel').focus()
    }
  })
  document.addEventListener('keydown', event => {
    if(!$('#confirmDialog').hidden) {
      if(event.key === 'Escape')closeDialog()
      if(event.key === 'Tab') {
        const controls = [...$('#confirmDialog').querySelectorAll('button:not(:disabled)')]
        if(!controls.length){event.preventDefault();return}
        if(event.shiftKey && document.activeElement === controls[0]){event.preventDefault();controls.at(-1).focus()}
        if(!event.shiftKey && document.activeElement === controls.at(-1)){event.preventDefault();controls[0].focus()}
      }
    } else if(event.key === 'Escape' && $('.sidebar').classList.contains('is-open')) {
      $('.sidebar').classList.remove('is-open'); $('#mobileMenu').setAttribute('aria-expanded','false'); $('#mobileMenu').focus()
    }
  })

  initialize()
})()

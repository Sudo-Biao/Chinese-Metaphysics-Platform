import { create } from 'zustand'
import { apiErrorMessage, apiFetch, readJsonResponse } from '../api/client'

const STORAGE_KEY = 'bagua_auth'

function loadAuth() {
  try {
    // 旧版曾把令牌长期留在 localStorage；启动时清除，现仅维持当前标签页会话。
    localStorage.removeItem(STORAGE_KEY)
    return JSON.parse(sessionStorage.getItem(STORAGE_KEY))
  } catch { return null }
}

function saveAuth(data) {
  if (data) sessionStorage.setItem(STORAGE_KEY, JSON.stringify(data))
  else sessionStorage.removeItem(STORAGE_KEY)
}

async function api(path, body = null, token = null) {
  const opts = { method: body ? 'POST' : 'GET', headers: { 'Content-Type': 'application/json' } }
  if (token) opts.headers['X-User-Token'] = token
  if (body) opts.body = JSON.stringify(body)
  let res
  try {
    res = await apiFetch(`/api/v1/user${path}`, opts,
      path === '/login' || path === '/register' ? { auth: false, locale: false } : undefined)
  } catch {
    throw new Error('登录服务暂不可用，请确认计算服务已经启动')
  }
  const data = await readJsonResponse(res).catch(() => ({}))
  if (!res.ok || data.success === false) {
    const error = new Error(apiErrorMessage(data, res.status))
    error.status = res.status
    throw error
  }
  if (!Object.hasOwn(data, 'data')) throw new Error('服务端未返回完整数据，请稍后重试')
  return data.data
}

const restoredUser = loadAuth()

export const useAuthStore = create((set, get) => ({
  user: restoredUser,
  loading: false,
  sessionChecked: !restoredUser?.token,
  sessionUnavailable: false,

  invalidateSession: () => {
    saveAuth(null)
    set({ user: null, loading: false, sessionChecked: true, sessionUnavailable: false })
  },

  checkSession: async () => {
    const { user } = get()
    if (!user?.token) {
      set({ user: null, sessionChecked: true, sessionUnavailable: false })
      return false
    }
    set({ sessionUnavailable: false, sessionChecked: false })
    try {
      const profile = await api('/me', null, user.token)
      if (get().user?.token !== user.token) return false
      if (typeof profile?.username !== 'string' || !profile.username || (user.username && profile.username !== user.username)) {
        throw new Error('账户资料未能验证，请重试')
      }
      const verifiedUser = { ...user, ...profile, token:user.token }
      saveAuth(verifiedUser)
      set({ user: verifiedUser, sessionChecked: true, sessionUnavailable: false })
      return true
    } catch (e) {
      if (get().user?.token !== user.token) return false
      if (e.status === 401 || e.status === 403) get().invalidateSession()
      else set({ sessionChecked: false, sessionUnavailable: true })
      return false
    }
  },

  register: async (username, password, displayName) => {
    set({ loading: true })
    try {
      const user = await api('/register', { username, password, display_name: displayName })
      saveAuth(user)
      set({ user, loading: false, sessionChecked: true, sessionUnavailable: false })
      return { success: true }
    } catch (e) {
      set({ loading: false })
      return { success: false, error: e.message }
    }
  },

  login: async (username, password) => {
    set({ loading: true })
    try {
      const user = await api('/login', { username, password })
      saveAuth(user)
      set({ user, loading: false, sessionChecked: true, sessionUnavailable: false })
      return { success: true }
    } catch (e) {
      set({ loading: false })
      return { success: false, error: e.message }
    }
  },

  logout: async () => {
    const { user } = get()
    saveAuth(null)
    set({ user: null, sessionChecked: true, sessionUnavailable: false })
    try {
      if (user?.token) await api('/logout', {}, user.token)
    } catch { /* 本地会话已清除；服务不可用时仍应立即退出。 */ }
  },

  saveChart: async (module, title, summary, birthInfo, chartData, notes) => {
    const { user } = get()
    if (!user?.token) return { success: false, error: '未登录' }
    return await api('/charts', { module, title, summary, birth_info: birthInfo, chart_data: chartData, notes }, user.token)
  },

  listCharts: async (module, offset = 0) => {
    const { user } = get()
    if (!user?.token) return []
    const query = new URLSearchParams()
    if (module) query.set('module', module)
    if (offset) query.set('offset', String(offset))
    return await api(`/charts${query.size ? '?' + query : ''}`, null, user.token)
  },

  getChart: async (chartId) => {
    const { user } = get()
    if (!user?.token) throw new Error('请先登录')
    return api(`/charts/${encodeURIComponent(chartId)}`, null, user.token)
  },

  updateNotes: async (chartId, notes) => {
    const { user } = get()
    if (!user?.token) throw new Error('请先登录')
    const response = await apiFetch(`/api/v1/user/charts/${chartId}/notes`, {
      method: 'PUT', headers: { 'Content-Type': 'application/json', 'X-User-Token': user.token },
      body: JSON.stringify({ notes })
    })
    const data = await readJsonResponse(response).catch(() => ({}))
    if (!response.ok || data.success === false || data.data?.updated !== true) throw new Error(apiErrorMessage(data, response.status, '更新笔记失败'))
    return data.data
  },

  deleteChart: async (chartId) => {
    const { user } = get()
    if (!user?.token) return
    const response = await apiFetch(`/api/v1/user/charts/${chartId}`, {
      method: 'DELETE', headers: { 'X-User-Token': user.token }
    })
    const data = await readJsonResponse(response).catch(() => ({}))
    if (!response.ok) throw new Error(apiErrorMessage(data, response.status, '删除命盘失败'))
    return data.data
  },
}))

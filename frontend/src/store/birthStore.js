import { create } from 'zustand'
import { useAuthStore } from './authStore'
import { apiErrorMessage, apiFetch, readJsonResponse } from '../api/client'
import { accountOwner, readAccountCache, writeAccountCache } from './accountStorage'

const STORAGE_KEY = 'bagua_birth'
const DEFAULT_BIRTH = { year: 1990, month: 5, day: 22, hour: 8, minute: 0,
  gender: 'male', is_lunar: true, is_leap_month: false, province: null, city: null }
let revision = 0
const validBirth = value => value && typeof value === 'object' && !Array.isArray(value) &&
  Number.isInteger(value.year) && Number.isInteger(value.month) && Number.isInteger(value.day)
const cachedBirth = user => {
  const value = readAccountCache(STORAGE_KEY, user, null)
  return validBirth(value) ? value : null
}

export const useBirthStore = create((set, get) => ({
  birth: cachedBirth(useAuthStore.getState().user),
  loaded: false,
  error: '',

  loadFromServer: async () => {
    const user = useAuthStore.getState().user
    if (!user?.token) return
    const request = ++revision
    const current = () => request === revision && useAuthStore.getState().user?.token === user.token
    set({ loaded: false, error: '' })
    try {
      const res = await apiFetch('/api/v1/user/birth-info', { headers: { 'X-User-Token': user.token } })
      const data = await readJsonResponse(res)
      if (!res.ok || data.success === false) throw new Error(apiErrorMessage(data, res.status, '读取出生信息失败'))
      const empty = data.data === null || (data.data && typeof data.data === 'object' && !Array.isArray(data.data) && !Object.keys(data.data).length)
      if (!Object.hasOwn(data, 'data') || (!empty && !validBirth(data.data))) throw new Error('出生资料格式不完整，已保留本机原有资料')
      if (!current()) return
      const birth = data.data && Object.keys(data.data).length ? data.data : null
      set({ birth, loaded: true })
      writeAccountCache(STORAGE_KEY, user, birth)
    } catch (error) {
      if (current()) set({ loaded: true, error: error.message })
    }
  },

  saveBirth: async (birthInfo) => {
    const user = useAuthStore.getState().user
    if (!user?.token) { set({ error: '请登录后保存资料' }); return false }
    const request = ++revision
    const current = () => request === revision && useAuthStore.getState().user?.token === user.token
    // Analysis-only form fields must not leak into the strict profile API.
    const payload = Object.fromEntries(Object.keys(DEFAULT_BIRTH).map(key => [key, birthInfo[key] ?? DEFAULT_BIRTH[key]]))
    if (!['男', 'male', '女', 'female'].includes(payload.gender)) { set({ error: '请选择有效的性别资料，未保存更改' }); return false }
    payload.gender = ['女', 'female'].includes(payload.gender) ? 'female' : 'male'
    if (!payload.is_lunar) payload.is_leap_month = false
    try {
      const response = await apiFetch('/api/v1/user/birth-info', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-User-Token': user.token }, body: JSON.stringify(payload),
      })
      const data = await readJsonResponse(response)
      if (!response.ok || data.success === false) throw new Error(apiErrorMessage(data, response.status, '保存出生信息失败'))
      if (!validBirth(data.data)) throw new Error('服务端未确认保存后的完整资料，请重新读取核对')
      if (!current()) return false
      const saved = data.data || payload
      set({ birth: saved, loaded: true, error: '' })
      writeAccountCache(STORAGE_KEY, user, saved)
      return true
    } catch (error) {
      if (current()) set({ error: error.message })
      return false
    }
  },

  // This clears this account's local cache only, not the server record.
  clear: () => { revision++; set({ birth: null, error: '' }); writeAccountCache(STORAGE_KEY, useAuthStore.getState().user, null) },
  getBirthOrDefault: () => get().birth || { ...DEFAULT_BIRTH },
}))

useAuthStore.subscribe((state, previous) => {
  if (accountOwner(state.user) === accountOwner(previous.user) && state.user?.token === previous.user?.token) return
  revision++
  useBirthStore.setState({ birth: cachedBirth(state.user), loaded: false, error: '' })
})

/**
 * store/historyStore.js
 * =====================
 * 断事笔记 + 排盘历史 — localStorage persistence
 */
import { create } from 'zustand'
import { useAuthStore } from './authStore'
import { accountOwner, readAccountCache, writeAccountCache } from './accountStorage'

const STORAGE_KEY = 'bagua_history'
const MAX_RECORDS = 100

function loadHistory() {
  const items = readAccountCache(STORAGE_KEY, useAuthStore.getState().user, [])
  return Array.isArray(items) ? items : []
}

function saveHistory(records) {
  writeAccountCache(STORAGE_KEY, useAuthStore.getState().user, records.slice(0, MAX_RECORDS))
}

export const useHistoryStore = create((set, get) => ({
  records: loadHistory(),

  addRecord: (record) => {
    const r = {
      id: Date.now().toString(36) + Math.random().toString(36).slice(2,6),
      ts: new Date().toISOString(),
      ...record,
      notes: '',
    }
    const updated = [r, ...get().records].slice(0, MAX_RECORDS)
    saveHistory(updated)
    set({ records: updated })
    return r.id
  },

  updateNote: (id, notes) => {
    const updated = get().records.map(r => r.id === id ? { ...r, notes } : r)
    saveHistory(updated)
    set({ records: updated })
  },

  deleteRecord: (id) => {
    const updated = get().records.filter(r => r.id !== id)
    saveHistory(updated)
    set({ records: updated })
  },

  clearAll: () => {
    saveHistory([])
    set({ records: [] })
  },
}))

useAuthStore.subscribe((state, previous) => {
  if (accountOwner(state.user) !== accountOwner(previous.user)) useHistoryStore.setState({ records: loadHistory() })
})

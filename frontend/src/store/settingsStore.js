/**
 * store/settingsStore.js
 * Global application state using Zustand.
 * Persisted to localStorage automatically.
 */
import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export const useSettingsStore = create(
  persist(
    (set) => ({
      // API
      apiBaseUrl: 'http://localhost:8888',

      // LLM configuration
      llmProvider: 'server',     // server = administrator-configured credential, never sent to the browser
      llmKey: '',                  // 仅保存在内存；禁止写入 localStorage
      llmBaseUrl: '',              // override base URL (empty = use provider default)
      llmModel: '',
      llmStyle: '',
      llmCustomName: '',                // display name for custom provider

      // Theme
      theme: 'light',
      accentColor: 'red',

      // Locale / defaults
      locale: 'zh-CN',
      autoDetectLocale: true,
      localeDetection: null,
      translationEnabled: true,
      showOriginalClassics: true,
      defaultGender: 'male',

      // Display
      compactMode: false,
      animationsEnabled: true,

      // Actions
      setApiBaseUrl:    (url) => set({ apiBaseUrl: url.replace(/\/$/, '') }),
      setLlmProvider:   (p)   => set({ llmProvider: p }),
      setLlmKey:        (k)   => set({ llmKey: k }),
      setLlmBaseUrl:    (u)   => set({ llmBaseUrl: u }),
      setLlmModel:      (m)   => set({ llmModel: m }),
      setLlmStyle:      (v)   => set({ llmStyle: v }),
      setLlmCustomName: (n)   => set({ llmCustomName: n }),
      confirmLlmSettings: (value) => set({
        llmProvider: value.llmProvider, llmKey: value.llmKey,
        llmBaseUrl: value.llmBaseUrl, llmModel: value.llmModel,
        llmStyle: value.llmStyle, llmCustomName: value.llmCustomName,
      }),
      setTheme:         (t)   => set({ theme: t }),
      setAccentColor:   (c)   => set({ accentColor: c }),
      setLocale:        (v)   => set({
        locale: v,
        autoDetectLocale: false,
        localeDetection: { locale: v, source: 'manual', country_code: null, confidence: 1, is_ip_based: false },
      }),
      setAutoDetectLocale: (v) => set({ autoDetectLocale: v, localeDetection: v ? null : undefined }),
      applyDetectedLocale: (detection) => set((state) => state.autoDetectLocale
        ? { locale: detection.locale || 'zh-CN', localeDetection: detection }
        : {}),
      setTranslationEnabled: (v) => set({ translationEnabled: v }),
      setShowOriginalClassics: (v) => set({ showOriginalClassics: v }),
      setDefaultGender: (g)   => set({ defaultGender: g }),
      setCompactMode:   (v)   => set({ compactMode: v }),
      setAnimationsEnabled: (v) => set({ animationsEnabled: v }),
      resetAll: () => set({
        apiBaseUrl: 'http://localhost:8888',
        llmProvider: 'server', llmKey: '', llmBaseUrl: '', llmModel: '', llmStyle: '', llmCustomName: '',
        theme: 'light', accentColor: 'red',
        locale: 'zh-CN', autoDetectLocale: true, localeDetection: null,
        translationEnabled: true, showOriginalClassics: true,
        defaultGender: 'male', compactMode: false, animationsEnabled: true,
      }),
    }),
    {
      name: 'bagua-settings',
      partialize: (state) => Object.fromEntries(
        Object.entries(state).filter(([key]) => key !== 'llmKey')
      ),
    }
  )
);

// ── Notification store (transient, not persisted) ─────────
export const useNotifyStore = create((set) => ({
  notifications: [],
  notify: (message, type = 'info') => {
    const id = Date.now();
    set((s) => ({ notifications: [...s.notifications, { id, message, type }] }));
    setTimeout(() => {
      set((s) => ({ notifications: s.notifications.filter((n) => n.id !== id) }));
    }, 4000);
  },
}));

import React, { useState, useEffect, useCallback, useRef } from 'react'
import { useSettingsStore, useNotifyStore } from '../../store/settingsStore'
import { apiFetch, apiErrorMessage, systemApi } from '../../api/client'
import ApiTestPanel from './ApiTestPanel'
import { displayCopy } from '../../i18n/displayCopy'
import ServerModelStatus from '../../components/UI/ServerModelStatus'
import { modelDraft, sameModel, confirmedModel } from '../../utils/modelSettings'
import { SUPPORTED_LOCALES, useI18n } from '../../i18n'
import './SettingsPage.css'

const BUILTIN_PROVIDERS = [
  { id: 'server', name: '使用服务端模型', color: '#397458', icon: '服', defaultModel: '', style: '' },
  { id: 'anthropic', name: 'Anthropic Claude', color: '#c8a04a', icon: '✦',
    placeholder: 'sk-ant-api03-…', hint: 'console.anthropic.com',
    defaultModel: 'claude-sonnet-4-6', style: 'anthropic' },
  { id: 'openai',    name: 'OpenAI',            color: '#10a37f', icon: '◎',
    placeholder: 'sk-…',            hint: 'platform.openai.com',
    defaultModel: 'gpt-4o',          style: 'openai' },
  { id: 'deepseek',  name: 'DeepSeek',           color: '#3498db', icon: '◈',
    placeholder: 'sk-…',            hint: 'platform.deepseek.com',
    defaultModel: 'deepseek-flash',   style: 'openai' },
  { id: 'moonshot',  name: 'Moonshot Kimi',       color: '#9b59b6', icon: '☽',
    placeholder: 'sk-…',            hint: 'platform.moonshot.cn',
    defaultModel: 'moonshot-v1-8k',  style: 'openai' },
  { id: 'gemini',    name: 'Google Gemini',        color: '#4285f4', icon: '✧',
    placeholder: 'AIza…',           hint: 'aistudio.google.com',
    defaultModel: 'gemini-2.0-flash', style: 'gemini' },
]

const QUICK_CUSTOM = [
  { id: 'glm',      name: '智谱 GLM',      color: '#00aaff', icon: '智',
    baseUrl: 'https://open.bigmodel.cn/api/paas/v4',
    placeholder: 'sk-…', hint: 'open.bigmodel.cn', defaultModel: 'glm-4-plus', style: 'openai' },
  { id: 'qwen',     name: '阿里 Qwen',     color: '#ff6a00', icon: '通',
    baseUrl: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
    placeholder: 'sk-…', hint: 'dashscope.aliyuncs.com', defaultModel: 'qwen-max', style: 'openai' },
  { id: 'yi',       name: '零一万物 Yi',   color: '#6c63ff', icon: 'Yi',
    baseUrl: 'https://api.lingyiwanwu.com/v1',
    placeholder: 'sk-…', hint: 'platform.lingyiwanwu.com', defaultModel: 'yi-lightning', style: 'openai' },
  { id: 'baichuan', name: '百川',           color: '#e07b39', icon: '百',
    baseUrl: 'https://api.baichuan-ai.com/v1',
    placeholder: 'sk-…', hint: 'platform.baichuan-ai.com', defaultModel: 'Baichuan4', style: 'openai' },
  { id: 'doubao',   name: '字节 豆包',     color: '#1664ff', icon: '豆',
    baseUrl: 'https://ark.cn-beijing.volces.com/api/v3',
    placeholder: 'sk-…', hint: 'console.volcengine.com', defaultModel: 'doubao-pro-32k', style: 'openai' },
  { id: 'hunyuan',  name: '腾讯 混元',     color: '#07c160', icon: '元',
    baseUrl: 'https://api.hunyuan.cloud.tencent.com/v1',
    placeholder: 'sk-…', hint: 'cloud.tencent.com', defaultModel: 'hunyuan-turbos', style: 'openai' },
  { id: 'spark',    name: '讯飞 星火',     color: '#0066ff', icon: '火',
    baseUrl: 'https://spark-api-open.xf-yun.com/v1',
    placeholder: 'sk-…', hint: 'xinghuo.xfyun.cn', defaultModel: '4.0Ultra', style: 'openai' },
  { id: 'minimax',  name: 'MiniMax',        color: '#8b5cf6', icon: 'M',
    baseUrl: 'https://api.minimaxi.com/v1',
    placeholder: 'sk-…', hint: 'minimaxi.com', defaultModel: 'abab6.5s-chat', style: 'openai' },
  { id: 'ollama',   name: 'Ollama (本地)',  color: '#555', icon: '⬡',
    baseUrl: 'http://localhost:11434/v1',
    placeholder: '（无需 Key）', hint: 'localhost:11434', defaultModel: 'llama3.3:latest', style: 'openai' },
]

const ACCENT_OPTIONS = [
  { value: 'red',  label: '朱砂红', hex: '#b5361e', desc: '朱砂正色，驱邪辟煞' },
  { value: 'gold', label: '琥珀橙', hex: '#b85c00', desc: '橙红暖色，活力进取' },
  { value: 'jade', label: '青碧绿', hex: '#1a7a52', desc: '青绿生机，清新雅致' },
]

const SETTING_TABS = [
  { id: 'language', label: '多语言', icon: '文' },
  { id: 'api',   label: 'API 连接', icon: '接' },
  { id: 'model', label: 'AI 模型',  icon: '智' },
  { id: 'theme', label: '外观主题', icon: '色' },
  { id: 'test',  label: '接口测试', icon: '验' },
]

function useModelList(provider, apiKey, baseUrl, apiStyle, apiBaseUrl) {
  const [models,    setModels]    = useState([])
  const [loading,   setLoading]   = useState(false)
  const [source,    setSource]    = useState('')
  const [message,   setMessage]   = useState('')
  const [lastFetch, setLastFetch] = useState(null)
  const version = useRef(0)
  const controller = useRef(null)

  useEffect(() => {
    const current = ++version.current
    const request = new AbortController()
    controller.current?.abort()
    controller.current = request
    setModels([]); setSource(''); setMessage(''); setLastFetch(null); setLoading(false)
    if (!provider || provider === 'server') return
    ;(async () => {
      try {
        const res  = await apiFetch('/api/v1/models/fallback?provider=' + encodeURIComponent(provider), { signal: request.signal })
        const json = await res.json()
        if (!res.ok || json.success === false) throw new Error(apiErrorMessage(json, res.status))
        if (current !== version.current) return
        const list = (json.data && json.data[provider]) || []
        if (list.length) {
          setModels(list)
          setSource('fallback')
          setMessage('预置列表（点击「拉取最新」获取官方列表）')
        }
      } catch (error) { if (current === version.current && error.name !== 'AbortError') setMessage('预置列表暂不可用，可手动填写模型名称。') }
    })()
    const requestVersion = version
    return () => { requestVersion.current++; request.abort(); controller.current?.abort() }
  }, [provider, apiBaseUrl, apiKey, baseUrl, apiStyle])

  const refresh = useCallback(async () => {
    if (!provider || provider === 'server') return
    const current = ++version.current
    controller.current?.abort()
    const request = new AbortController()
    controller.current = request
    setLoading(true)
    try {
      const res  = await apiFetch(
        '/api/v1/models?provider=' + encodeURIComponent(provider),
        {
          signal: request.signal,
          headers: {
            'X-LLM-Key':      apiKey  || '',
            'X-LLM-Base-Url': baseUrl || '',
            'X-LLM-Style':    apiStyle || 'openai',
          },
        }
      )
      const json = await res.json()
      if (!res.ok || json.success === false) throw new Error(apiErrorMessage(json, res.status))
      if (current !== version.current) return
      if (json.success && json.data && json.data.models && json.data.models.length) {
        setModels(json.data.models)
        setSource(json.data.source || 'live')
        setMessage(json.data.message || '')
        setLastFetch(new Date())
      } else {
        setMessage((json.data && json.data.message) || '未获取到模型列表')
      }
    } catch (e) {
      if (current === version.current && e.name !== 'AbortError') setMessage('模型列表未更新：' + e.message)
    } finally {
      if (current === version.current) setLoading(false)
    }
  }, [provider, apiKey, baseUrl, apiStyle])

  return { models, loading, source, message, lastFetch, refresh }
}

export default function SettingsPage() {
  const s = useSettingsStore()
  const { notify } = useNotifyStore()
  const { t } = useI18n()
  const [draft, setDraft] = useState(() => modelDraft(s))
  const [modelSaved, setModelSaved] = useState(false)
  const changeModel = patch => { setDraft(value => ({ ...value, ...patch })); setModelSaved(false) }
  const modelState = { ...draft,
    setLlmKey: value => changeModel({ llmKey: value }),
    setLlmBaseUrl: value => changeModel({ llmBaseUrl: value }),
  }

  const [apiStatus, setApiStatus] = useState(null)
  const [urlDraft,  setUrlDraft]  = useState(s.apiBaseUrl)
  const [showKey,   setShowKey]   = useState(false)
  const [tab,       setTab]       = useState('api')
  const [providerPane, setProviderPane] = useState('builtin')
  const apiTesting = useRef(false)
  const apiVersion = useRef(0)
  useEffect(() => { apiVersion.current++; apiTesting.current = false; setApiStatus(null) }, [s.apiBaseUrl])
  useEffect(() => () => { apiVersion.current++ }, [])

  const [customForm, setCustomForm] = useState({
    name:    s.llmCustomName || '',
    baseUrl: s.llmBaseUrl    || '',
    style:   s.llmStyle      || 'openai',
    model:   s.llmModel      || '',
  })
  const [customModelInput, setCustomModelInput] = useState('')

  const builtinMeta = BUILTIN_PROVIDERS.find(function(p) { return p.id === draft.llmProvider })
  const quickMeta   = QUICK_CUSTOM.find(function(p) { return p.id === draft.llmProvider })
  const isBuiltin   = !!builtinMeta
  const effectiveStyle = draft.llmStyle || (builtinMeta && builtinMeta.style) || (quickMeta && quickMeta.style) || 'openai'

  const { models, loading: modelLoading, source, message: modelMsg, lastFetch, refresh } =
    useModelList(draft.llmProvider, draft.llmKey, draft.llmBaseUrl, effectiveStyle, s.apiBaseUrl)

  function applyBuiltin(p) {
    changeModel({ llmProvider: p.id, llmModel: p.defaultModel, llmBaseUrl: '',
      llmStyle: p.style, llmCustomName: '', llmKey: p.id === draft.llmProvider ? draft.llmKey : '' })
    setCustomModelInput('')
    setProviderPane('builtin')
  }

  function applyQuick(p) {
    changeModel({ llmProvider: p.id, llmModel: p.defaultModel, llmBaseUrl: p.baseUrl,
      llmStyle: p.style, llmCustomName: p.name, llmKey: p.id === draft.llmProvider ? draft.llmKey : '' })
    setCustomModelInput('')
    setCustomForm({ name: p.name, baseUrl: p.baseUrl, style: p.style, model: p.defaultModel })
    setProviderPane('quick')
  }

  function applyManual() {
    var name = customForm.name, baseUrl = customForm.baseUrl,
        style = customForm.style, model = customForm.model
    if (!baseUrl.trim()) { notify('请填写 Base URL', 'error'); return }
    if (!model.trim())   { notify('请填写模型名称', 'error'); return }
    var id = (name.toLowerCase().replace(/\s+/g, '-')) || 'custom'
    changeModel({ llmProvider: id, llmModel: model.trim(), llmBaseUrl: baseUrl.trim(),
      llmStyle: style, llmCustomName: name.trim() || '自定义供应商',
      llmKey: id === draft.llmProvider ? draft.llmKey : '' })
    setCustomModelInput('')
    notify('已填写供应商草稿，请填写密钥并点击「确认并保存」。', 'info')
  }

  function selectModel(m) {
    changeModel({ llmModel: m })
    setCustomModelInput('')
  }

  function applyCustomModel() {
    var m = customModelInput.trim()
    if (!m) return
    changeModel({ llmModel: m })
    setCustomModelInput('')
    notify('模型草稿已更新，确认保存后生效。', 'info')
  }

  function saveModel() {
    try {
      const value = confirmedModel({ ...draft, ...(customModelInput.trim() ? { llmModel: customModelInput.trim() } : {}) })
      s.confirmLlmSettings(value)
      setDraft(value); setCustomModelInput(''); setModelSaved(true)
      notify('AI 配置已确认保存，之后的解读将使用此配置。', 'success')
    } catch (error) { notify(error.message, 'error') }
  }

  function discardModel() {
    setDraft(modelDraft(s)); setCustomModelInput(''); setModelSaved(false); setShowKey(false)
    setCustomForm({ name: s.llmCustomName || '', baseUrl: s.llmBaseUrl || '', style: s.llmStyle || 'openai', model: s.llmModel || '' })
  }

  async function testApi() {
    if (apiTesting.current) return
    apiTesting.current = true
    const current = ++apiVersion.current
    setApiStatus('testing')
    try {
      var r = await systemApi.health()
      if (current !== apiVersion.current) return
      setApiStatus(r.status === 'ok' ? 'ok' : 'fail')
      notify(r.status === 'ok' ? '后端连接正常 ✓' : '后端异常', r.status === 'ok' ? 'success' : 'error')
    } catch {
      if (current !== apiVersion.current) return
      setApiStatus('fail'); notify('无法连接后端', 'error')
    } finally { if (current === apiVersion.current) apiTesting.current = false }
  }

  var currentLabel = (builtinMeta && builtinMeta.name)
    || (quickMeta && quickMeta.name)
    || draft.llmCustomName || draft.llmProvider || '未选择'

  var keyHint = (builtinMeta && builtinMeta.hint)
    || (quickMeta && quickMeta.hint)
    || (draft.llmBaseUrl ? draft.llmBaseUrl.replace(/https?:\/\//, '').split('/')[0] : '')

  return (
    React.createElement('div', { className: 'page sp-page' },
      React.createElement('div', { className: 'page-header' },
        React.createElement('div', null,
          React.createElement('h1', { className: 'page-title' }, t('common.settings')),
          React.createElement('div', { className: 'page-subtitle' }, '连接与模型 · 语言 · 外观')
        )
      ),
      React.createElement('div', { className: 'sp-body' },
        React.createElement('nav', { className: 'sp-tabs', 'aria-label': '设置分类' },
          SETTING_TABS.map(function(t) {
            return React.createElement('button', {
              key: t.id,
              className: 'sp-tab-btn' + (tab === t.id ? ' active' : ''),
              'aria-current': tab === t.id ? 'page' : undefined,
              onClick: function() { setTab(t.id) }
            },
              React.createElement('span', null, t.icon),
              React.createElement('span', null, displayCopy(t.label))
            )
          })
        ),
        React.createElement('div', { className: 'sp-content' },
          tab === 'language' && LanguageSection({ s, t }),
          tab === 'api' && ApiSection({ urlDraft, setUrlDraft, s, notify, testApi, apiStatus }),
          tab === 'model' && ModelSection({
            s: modelState, notify, providerPane, setProviderPane,
            customForm, setCustomForm,
            customModelInput, setCustomModelInput,
            builtinMeta, quickMeta, isBuiltin,
            effectiveStyle, models, modelLoading, source, modelMsg, lastFetch, refresh,
            showKey, setShowKey,
            applyBuiltin, applyQuick, applyManual, selectModel, applyCustomModel,
            currentLabel, keyHint,
            saveModel, discardModel, modelSaved,
            modelUnsaved: !sameModel(draft, s) || !!customModelInput.trim(),
            activeLabel: s.llmCustomName || BUILTIN_PROVIDERS.find(p => p.id === s.llmProvider)?.name || s.llmProvider,
          }),
          tab === 'theme' && ThemeSection({ s }),
          tab === 'test'  && React.createElement('div', { className: 'sp-section' },
            React.createElement('div', { className: 'sp-section-title' }, '接口测试'),
            React.createElement('div', { className: 'sp-section-desc' }, '测试各模块 API 端点是否正常工作'),
            React.createElement(ApiTestPanel)
          )
        )
      )
    )
  )
}

function LanguageSection({ s, t }) {
  const detection = s.localeDetection
  const sourceLabel = !detection ? t('settings.detectingLocale')
    : detection.is_ip_based ? t('settings.sourceIp')
    : detection.source === 'browser' ? t('settings.sourceBrowser')
    : detection.source === 'accept-language' ? t('settings.sourceHeader')
    : detection.source === 'timezone' ? t('settings.sourceTimezone')
    : detection.source === 'manual' ? t('settings.sourceManual')
    : t('settings.sourceDefault')
  return React.createElement('div', { className: 'sp-section' },
    React.createElement('div', { className: 'sp-section-title' }, t('settings.languageTitle')),
    React.createElement('div', { className: 'sp-section-desc' }, t('settings.languageDesc')),
    React.createElement('div', { className: 'sp-field-group' },
      React.createElement('div', { className: 'sp-auto-locale' },
        React.createElement('div', null,
          React.createElement('strong', null, t('settings.autoLocale')),
          React.createElement('small', null, t('settings.autoLocaleDesc'))
        ),
        React.createElement('button', {
          type: 'button', className: 'sp-inline-toggle' + (s.autoDetectLocale ? ' active' : ''),
          onClick: function() { s.setAutoDetectLocale(!s.autoDetectLocale) },
          'aria-pressed': s.autoDetectLocale,
        }, s.autoDetectLocale ? 'AUTO' : 'OFF')
      ),
      React.createElement('div', { className: 'sp-detection-result' },
        React.createElement('span', null, t('settings.detectedLocale')),
        React.createElement('strong', null, sourceLabel),
        detection?.country_code && React.createElement('code', null, detection.country_code),
        detection?.confidence != null && React.createElement('small', null, Math.round(detection.confidence * 100) + '%')
      )
    ),
    React.createElement('div', { className: 'sp-field-group' },
      React.createElement('label', null, t('settings.interfaceLanguage')),
      React.createElement('div', { className: 'sp-language-grid' },
        SUPPORTED_LOCALES.map(function(locale) {
          return React.createElement('button', {
            type: 'button', key: locale.code,
            className: 'sp-language-card' + (s.locale === locale.code ? ' active' : ''),
            onClick: function() { s.setLocale(locale.code) },
          },
            React.createElement('strong', null, locale.nativeName),
            React.createElement('small', null, locale.englishName),
            s.locale === locale.code && React.createElement('span', null, '✓')
          )
        })
      )
    ),
    React.createElement('div', { className: 'sp-config-preview' },
      React.createElement('div', { className: 'sp-cfg-row' },
        React.createElement('span', null, t('settings.canonicalCore')),
        React.createElement('code', null, t('settings.canonicalValue'))
      ),
      React.createElement('div', { className: 'sp-cfg-row' },
        React.createElement('span', null, t('settings.translationAgent')),
        React.createElement('button', {
          type: 'button', className: 'sp-inline-toggle' + (s.translationEnabled ? ' active' : ''),
          onClick: function() { s.setTranslationEnabled(!s.translationEnabled) },
          'aria-pressed': s.translationEnabled,
        }, s.translationEnabled ? 'ON' : 'OFF')
      ),
      React.createElement('div', { className: 'sp-cfg-row' },
        React.createElement('span', null, t('settings.classicalOriginal')),
        React.createElement('button', {
          type: 'button', className: 'sp-inline-toggle' + (s.showOriginalClassics ? ' active' : ''),
          onClick: function() { s.setShowOriginalClassics(!s.showOriginalClassics) },
          'aria-pressed': s.showOriginalClassics,
        }, s.showOriginalClassics ? 'ON' : 'OFF')
      )
    ),
    React.createElement('p', { className: 'sp-architecture-note' }, t('settings.translationAgentDesc')),
    React.createElement('p', { className: 'sp-architecture-note' }, t('settings.classicalOriginalDesc')),
    React.createElement('p', { className: 'sp-hint' }, t('settings.modelRequired'))
  )
}

function ApiSection({ urlDraft, setUrlDraft, s, notify, testApi, apiStatus }) {
  const unsaved = urlDraft.trim().replace(/\/+$/, '') !== (s.apiBaseUrl || '').replace(/\/+$/, '')
  const save = () => {
    const value = urlDraft.trim().replace(/\/+$/, '')
    if (value) {
      try {
        const url = new URL(value)
        if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password || url.search || url.hash) throw new Error()
      } catch { notify('请填写完整的 HTTP / HTTPS 地址，不含账号、查询参数或片段；留空使用当前站点。', 'error'); return }
    }
    s.setApiBaseUrl(value); setUrlDraft(value); notify('连接地址已保存', 'success')
  }
  return React.createElement('div', { className: 'sp-section' },
    React.createElement('div', { className: 'sp-section-title' }, '后端 API 连接'),
    React.createElement('div', { className: 'sp-section-desc' }, '先保存地址，再测试已保存的连接。留空使用当前站点。'),
    React.createElement('div', { className: 'sp-field-group' },
      React.createElement('label', { htmlFor: 'settings-api-url' }, 'API 地址'),
      React.createElement('div', { className: 'sp-input-row' },
        React.createElement('input', {
          value: urlDraft,
          id: 'settings-api-url', autoComplete: 'url', spellCheck: false,
          onChange: function(e) { setUrlDraft(e.target.value) },
          placeholder: 'http://localhost:8888'
        }),
        React.createElement('button', {
          className: 'btn btn-primary',
          onClick: save, disabled: !unsaved || apiStatus === 'testing',
        }, '确认并保存'),
        React.createElement('button', { className: 'btn', onClick: testApi, disabled: unsaved || apiStatus === 'testing' }, apiStatus === 'testing' ? '连接中…' : '测试连接')
      ),
      unsaved && React.createElement('p', { className: 'sp-hint', role: 'status' }, '地址尚未保存，测试连接暂不可用。'),
      apiStatus && !unsaved && React.createElement('div', { className: 'sp-status ' + apiStatus, role: 'status' },
        apiStatus === 'testing' ? '正在测试已保存的连接…' : apiStatus === 'ok' ? '✓ 连接正常' : '✕ 连接失败，请检查后端服务'
      ),
      React.createElement('div', { className: 'sp-hint' },
        React.createElement('code', null, s.apiBaseUrl || '当前站点（同源）'), ' 当前地址'
      )
    )
  )
}

function ModelSection(props) {
  var {
    s, providerPane, setProviderPane,
    customForm, setCustomForm, customModelInput, setCustomModelInput,
    builtinMeta, isBuiltin, effectiveStyle,
    models, modelLoading, source, modelMsg, lastFetch, refresh,
    showKey, setShowKey,
    applyBuiltin, applyQuick, applyManual, selectModel, applyCustomModel,
    currentLabel, keyHint,
    saveModel, discardModel, modelSaved, modelUnsaved, activeLabel,
  } = props

  return React.createElement('div', { className: 'sp-section' },
    React.createElement('div', { className: 'sp-section-title' }, 'AI 模型配置'),
    React.createElement('div', { className: 'sp-section-desc' },
      '选择供应商、填写密钥和模型后，点击「确认并保存」才生效。编辑期间仍使用已确认的配置。'
    ),

    // Provider pane selector
    React.createElement('div', { className: 'sp-field-group' },
      React.createElement('label', null, '供应商来源'),
      React.createElement('div', { className:'sp-provider-mode', style: { display: 'flex', gap: '0.4rem', marginBottom: '0.75rem' } },
        [
          { id: 'builtin', label: '内置供应商' },
          { id: 'quick',   label: '国内/常用' },
          { id: 'manual',  label: '手动配置' },
        ].map(function(p) {
          return React.createElement('button', {
            key: p.id,
            className: 'btn btn-sm' + (providerPane === p.id ? ' btn-primary' : ''),
            'aria-pressed': providerPane === p.id,
            onClick: function() { setProviderPane(p.id) }
          }, p.label)
        })
      ),

      // Built-in grid
      providerPane === 'builtin' && React.createElement('div', { className: 'sp-provider-grid' },
        BUILTIN_PROVIDERS.map(function(p) {
          return React.createElement('button', {
            key: p.id,
            className: 'sp-provider-card' + (s.llmProvider === p.id ? ' active' : ''),
            'aria-pressed': s.llmProvider === p.id,
            style: { '--pc': p.color },
            onClick: function() { applyBuiltin(p) }
          },
            React.createElement('span', { className: 'sp-prov-icon' }, p.icon),
            React.createElement('span', { className: 'sp-prov-name' }, p.name),
            s.llmProvider === p.id && React.createElement('span', { className: 'sp-prov-check' }, '✓')
          )
        })
      ),

      // Quick custom grid
      providerPane === 'quick' && React.createElement('div', {
        className: 'sp-provider-grid sp-provider-quick',
      },
        QUICK_CUSTOM.map(function(p) {
          return React.createElement('button', {
            key: p.id,
            className: 'sp-provider-card' + (s.llmProvider === p.id ? ' active' : ''),
            'aria-pressed': s.llmProvider === p.id,
            style: { '--pc': p.color },
            onClick: function() { applyQuick(p) }
          },
            React.createElement('span', {
              className: 'sp-prov-icon',
              style: { fontSize: '0.7rem', fontWeight: 700 }
            }, p.icon),
            React.createElement('span', {
              className: 'sp-prov-name',
              style: { fontSize: 'var(--text-xs)' }
            }, p.name),
            s.llmProvider === p.id && React.createElement('span', { className: 'sp-prov-check' }, '✓')
          )
        })
      ),

      // Manual form
      providerPane === 'manual' && React.createElement('div', {
        style: {
          display: 'flex', flexDirection: 'column', gap: '0.65rem',
          padding: '0.75rem', background: 'var(--bg-subtle)',
          border: '1px solid var(--border)', borderRadius: 'var(--r-sm)'
        }
      },
        React.createElement('div', { className: 'form-row-2' },
          React.createElement('div', { className: 'form-group' },
            React.createElement('label', null, '供应商名称（展示用）'),
            React.createElement('input', {
              value: customForm.name,
              'aria-label': '供应商名称',
              onChange: function(e) { setCustomForm(function(f) { return Object.assign({}, f, { name: e.target.value }) }) },
              placeholder: '如：My LLM'
            })
          ),
          React.createElement('div', { className: 'form-group' },
            React.createElement('label', null, 'API 风格'),
            React.createElement('select', {
              value: customForm.style,
              'aria-label': 'API 风格',
              onChange: function(e) { setCustomForm(function(f) { return Object.assign({}, f, { style: e.target.value }) }) }
            },
              React.createElement('option', { value: 'openai' }, 'OpenAI 兼容（绝大多数）'),
              React.createElement('option', { value: 'anthropic' }, 'Anthropic 原生'),
              React.createElement('option', { value: 'gemini' }, 'Google Gemini')
            )
          )
        ),
        React.createElement('div', { className: 'form-group' },
          React.createElement('label', null,
            'Base URL ',
            React.createElement('span', { style: { color: 'var(--accent)', fontSize: '0.7rem' } }, '必填')
          ),
          React.createElement('input', {
            value: customForm.baseUrl,
            'aria-label': '自定义服务 Base URL',
            onChange: function(e) { setCustomForm(function(f) { return Object.assign({}, f, { baseUrl: e.target.value }) }) },
            placeholder: 'https://open.bigmodel.cn/api/paas/v4'
          }),
          React.createElement('div', { className: 'sp-hint' },
            'OpenAI 兼容接口填到 /v1 层级，不含 /chat/completions'
          )
        ),
        React.createElement('div', { className: 'form-group' },
          React.createElement('label', null,
            '默认模型名称 ',
            React.createElement('span', { style: { color: 'var(--accent)', fontSize: '0.7rem' } }, '必填')
          ),
          React.createElement('input', {
            value: customForm.model,
            'aria-label': '默认模型名称',
            onChange: function(e) { setCustomForm(function(f) { return Object.assign({}, f, { model: e.target.value }) }) },
            placeholder: '如：glm-4-plus'
          })
        ),
        React.createElement('button', {
          className: 'btn btn-primary',
          onClick: applyManual,
          style: { alignSelf: 'flex-start' }
        }, '填入下方配置草稿')
      )
    ),

    s.llmProvider === 'server' && React.createElement(ServerModelStatus),
    // Server credentials and endpoint are never exposed as editable browser fields.
    s.llmProvider !== 'server' && React.createElement('div', { className: 'sp-field-group' },
      React.createElement('label', null,
        'API Key',
        keyHint && React.createElement('span', {
          style: { fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginLeft: '0.5rem' }
        }, '— ' + keyHint)
      ),
      React.createElement('div', { className: 'sp-input-row' },
        React.createElement('input', {
          type: showKey ? 'text' : 'password',
          value: s.llmKey,
          'aria-label': 'AI 服务 API Key',
          onChange: function(e) { s.setLlmKey(e.target.value) },
          placeholder: (builtinMeta && builtinMeta.placeholder)
            || (QUICK_CUSTOM.find(function(p) { return p.id === s.llmProvider }) || {}).placeholder
            || 'API Key'
        }),
        React.createElement('button', {
          className: 'btn btn-icon',
          onClick: function() { setShowKey(function(v) { return !v }) }
        }, showKey ? '🙈' : '👁')
      ),
      isBuiltin && builtinMeta && React.createElement('div', { className: 'sp-hint' },
        '从 ',
        React.createElement('a', { href: 'https://' + builtinMeta.hint, target: '_blank', rel: 'noreferrer' }, builtinMeta.hint),
        ' 获取'
      ),
      !isBuiltin && s.llmBaseUrl && React.createElement('div', { className: 'sp-hint' },
        'Base URL：',
        React.createElement('code', { style: { wordBreak: 'break-all' } }, s.llmBaseUrl)
      )
    ),

    // Proxy URL (built-in only)
    isBuiltin && s.llmProvider !== 'server' && React.createElement('div', { className: 'sp-field-group' },
      React.createElement('label', null, '代理 / 镜像地址（可选）'),
      React.createElement('input', {
        value: s.llmBaseUrl,
        'aria-label': 'AI 服务代理地址',
        onChange: function(e) { s.setLlmBaseUrl(e.target.value) },
        placeholder: '留空使用官方地址；填写可用于国内代理或自建镜像'
      })
    ),

    // Model selector
    s.llmProvider !== 'server' && React.createElement('div', { className: 'sp-field-group' },
      React.createElement('div', {
        className:'sp-model-toolbar',
        style: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.4rem' }
      },
        React.createElement('label', { htmlFor:'settings-model-version', style: { margin: 0 } }, '模型版本'),
        React.createElement('button', {
          className: 'btn btn-sm',
          onClick: refresh,
          disabled: modelLoading,
          style: { display: 'flex', alignItems: 'center', gap: '0.3rem', fontSize: 'var(--text-xs)' }
        },
          modelLoading
            ? React.createElement(React.Fragment, null,
                React.createElement('span', { className: 'btn-spinner', style: { width: '10px', height: '10px' } }),
                '获取中…'
              )
            : '🔄 拉取最新列表'
        )
      ),

      modelMsg && React.createElement('div', {
        style: {
          fontSize: 'var(--text-xs)',
          color: source === 'live' ? 'var(--jade)' : 'var(--text-muted)',
          marginBottom: '0.4rem', display: 'flex', alignItems: 'center', gap: '0.35rem'
        }
      },
        React.createElement('span', null, source === 'live' ? '✓' : '○'),
        React.createElement('span', null, modelMsg),
        lastFetch && React.createElement('span', { style: { marginLeft: 'auto', opacity: 0.5 } },
          lastFetch.toLocaleTimeString()
        )
      ),

      models.length > 0 && React.createElement('select', {
        id:'settings-model-version',
        value: s.llmModel,
        onChange: function(e) { selectModel(e.target.value) },
        style: { marginBottom: '0.5rem' }
      },
        s.llmModel && !models.includes(s.llmModel) && React.createElement('option', { value:s.llmModel }, '当前配置 · ' + s.llmModel),
        models.map(function(m) { return React.createElement('option', { key: m, value: m }, m) })
      ),

      // Free-text override
      React.createElement('div', {
        className:'sp-model-override',
        style: {
          display: 'flex', gap: '0.5rem', alignItems: 'center',
          padding: '0.55rem 0.75rem',
          background: 'var(--bg-subtle)',
          border: '1px solid ' + (customModelInput ? 'var(--accent-dim)' : 'var(--border)'),
          borderRadius: 'var(--r-sm)',
        }
      },
        React.createElement('input', {
          value: customModelInput,
          'aria-label':'自定义模型 ID',
          onChange: function(e) { setCustomModelInput(e.target.value) },
          placeholder: '直接输入任意模型 ID（优先级最高）',
          style: {
            flex: 1, minWidth:0, background: 'transparent', border: 'none',
            outline: 'none', fontSize: 'var(--text-sm)', color: 'var(--text-primary)'
          },
          onKeyDown: function(e) { if (e.key === 'Enter') applyCustomModel() }
        }),
        customModelInput && React.createElement('button', {
          className: 'btn btn-sm btn-primary',
          onClick: applyCustomModel
        }, '应用')
      ),
      React.createElement('div', { className: 'sp-hint', style: { marginTop: '0.3rem' } },
        '手动输入任意模型 ID 后按 Enter 或点「应用」，可覆盖下拉选项'
      )
    ),

    // Config summary
    s.llmProvider !== 'server' && React.createElement('div', { className: 'sp-config-preview' },
      ...[
        ['供应商', currentLabel, null],
        ['待确认模型', s.llmModel || '未设置', 'var(--accent)'],
        ['API Key', s.llmKey ? '已填写（不显示密钥）' : '未配置', null],
        ['Base URL', s.llmBaseUrl || (isBuiltin ? '官方默认' : '未填写'), null],
        ['API 风格', effectiveStyle, null],
        ['模型来源', source === 'live' ? '官方 API 实时' : '预置列表',
          source === 'live' ? 'var(--jade)' : 'var(--text-muted)'],
      ].map(function(row) {
        return React.createElement('div', { key: row[0], className: 'sp-cfg-row' },
          React.createElement('span', null, row[0]),
          React.createElement('code', {
            style: row[2] ? { color: row[2], wordBreak: 'break-all', fontSize: '0.68rem' } : { wordBreak: 'break-all', fontSize: '0.68rem' }
          }, row[1])
        )
      })
    ),
    React.createElement('div', { className: 'sp-model-confirm', role: 'region', 'aria-label': '确认 AI 配置' },
      React.createElement('div', null,
        React.createElement('strong', { role: 'status' }, modelUnsaved ? '有未保存的配置' : modelSaved ? '配置已确认保存' : '当前配置已生效'),
        React.createElement('p', null, '当前生效：' + activeLabel + '。密钥仅保留在本次页面会话内，刷新后需重新填写；服务端配置不受影响。'),
        React.createElement('small', null, '保存不等于连接测试成功，也不会自动发起付费解读。')
      ),
      React.createElement('div', { className: 'sp-confirm-actions' },
        React.createElement('button', { type: 'button', className: 'btn', onClick: discardModel, disabled: !modelUnsaved }, '放弃修改'),
        React.createElement('button', { type: 'button', className: 'btn btn-primary', onClick: saveModel }, '确认并保存')
      )
    )
  )
}

function ThemeSection({ s }) {
  return React.createElement('div', { className: 'sp-section' },
    React.createElement('div', { className: 'sp-section-title' }, '外观主题'),
    React.createElement('div', { className: 'sp-section-desc' }, '调整界面配色和显示模式'),
    React.createElement('div', { className: 'sp-field-group' },
      React.createElement('label', null, '主题色'),
      React.createElement('div', { className: 'sp-accent-grid' },
        ACCENT_OPTIONS.map(function(a) {
          return React.createElement('button', {
            key: a.value,
            className: 'sp-accent-card' + (s.accentColor === a.value ? ' active' : ''),
            style: { '--ac': a.hex },
            onClick: function() {
              s.setAccentColor(a.value)
              document.documentElement.setAttribute('data-accent', a.value)
            }
          },
            React.createElement('span', { className: 'sp-accent-dot' }),
            React.createElement('div', null,
              React.createElement('div', { className: 'sp-accent-name' }, a.label),
              React.createElement('div', { className: 'sp-accent-desc' }, a.desc)
            ),
            s.accentColor === a.value && React.createElement('span', { className: 'sp-accent-check' }, '✓')
          )
        })
      )
    ),
    React.createElement('div', { className: 'sp-field-group' },
      React.createElement('label', null, '颜色主题'),
      React.createElement('div', { className: 'sp-theme-toggle' },
        [{ v: '', l: '自动' }, { v: 'light', l: '浅色 宣纸' }, { v: 'dark', l: '深色 靛青' }].map(function(t) {
          return React.createElement('button', {
            key: t.v,
            className: 'sp-theme-btn' + ((s.theme || '') === t.v ? ' active' : ''),
            onClick: function() {
              s.setTheme(t.v)
              document.documentElement.setAttribute('data-theme', t.v)
            }
          }, t.l)
        })
      )
    )
  )
}

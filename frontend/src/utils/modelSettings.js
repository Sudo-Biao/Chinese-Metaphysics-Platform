// Editing a model is a transaction. Only confirmation changes request headers.
export const MODEL_FIELDS = ['llmProvider', 'llmKey', 'llmBaseUrl', 'llmModel', 'llmStyle', 'llmCustomName']

export function modelDraft(settings) {
  return Object.fromEntries(MODEL_FIELDS.map(key => [key, settings[key] || (key === 'llmProvider' ? 'server' : '')]))
}

export function sameModel(left, right) {
  return MODEL_FIELDS.every(key => (left[key] || '') === (right[key] || ''))
}

export function confirmedModel(draft) {
  const value = Object.fromEntries(MODEL_FIELDS.map(key => [key, String(draft[key] || '').trim()]))
  if (value.llmProvider === 'server') return { ...modelDraft({}), llmProvider: 'server' }
  if (!value.llmProvider || !value.llmModel) throw new Error('请选择供应商并填写模型名称。')
  if (!value.llmKey && value.llmProvider !== 'ollama') throw new Error('请填写 API Key，再确认保存。')
  if (value.llmBaseUrl) {
    let url
    try { url = new URL(value.llmBaseUrl) } catch { throw new Error('模型服务地址必须是完整的 HTTP / HTTPS 地址。') }
    if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password || url.search || url.hash) {
      throw new Error('模型服务地址不能包含账号密码、查询参数或片段。')
    }
    value.llmBaseUrl = value.llmBaseUrl.replace(/\/+$/, '')
  }
  return value
}

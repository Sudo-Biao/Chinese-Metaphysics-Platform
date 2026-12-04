// Shared SSE reader: retain metadata and UTF-8 across arbitrary network chunks.
export async function readAgentStream(response, onEvent) {
  if (!response.body) throw new Error('服务未返回可读取的回答')
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let completed = false
  function line(value) {
    if (!value.startsWith('data:')) return
    const raw = value.slice(5).trim()
    if (!raw) return
    if (raw === '[DONE]') { completed = true; return }
    if (completed) return
    let event
    try { event = JSON.parse(raw) } catch { throw new Error('回答数据格式异常，请重试') }
    if (!event || typeof event !== 'object') throw new Error('回答数据格式异常')
    if (event.error) throw new Error(typeof event.error === 'string' ? event.error : '回答生成失败')
    onEvent(event)
  }
  try {
    while (!completed) {
      const { done, value } = await reader.read()
      buffer += done ? decoder.decode() : decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''
      lines.forEach(line)
      if (done) { line(buffer); break }
      if (buffer.length > 1000000) throw new Error('回答数据超出单次限制')
    }
    if (!completed) throw new Error('回答连接已中断，结果可能不完整')
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}

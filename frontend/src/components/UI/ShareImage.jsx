import React, { useRef, useEffect, useState } from 'react'
import useDialogFocus from '../../hooks/useDialogFocus'
import { initCanvas } from '../../utils/shareCanvasKit'
import { RENDERERS } from '../../utils/shareRenderers'

const SIZE = { bazi: [640, 560], liuyao: [640, 520], ziwei: [640, 520], qimen: [640, 460],
  xuankong: [640, 440], yangzhai: [640, 460], date: [640, 480] }

const FILE_PREFIX = { bazi: '命盘', liuyao: '卦象', ziwei: '紫微', qimen: '奇门',
  xuankong: '玄空', yangzhai: '阳宅', date: '择日' }

// 各模块判断"是否有数据可分享"的最小必要字段
const HAS_DATA = {
  bazi: d => !!d?.day_master,
  liuyao: d => !!d?.original,
  ziwei: d => !!d?.soul_palace || !!d?.palaces,
  qimen: d => !!d?.palaces?.length,
  xuankong: d => !!d?.combined,
  yangzhai: d => !!d?.men,
  date: d => !!(d?.best_days?.length || d?.auspicious_days?.length),
}

export default function ShareImage({ data, module = 'bazi', onClose }) {
  const canvasRef = useRef(null)
  const renderer = RENDERERS[module]
  const hasData = HAS_DATA[module]?.(data)
  const dialogRef = useRef(null)
  const [renderError, setRenderError] = useState(false)
  useDialogFocus(dialogRef, onClose, hasData)

  useEffect(() => {
    if (!canvasRef.current || !data || !renderer || !hasData) return
    const [W, H] = SIZE[module] || [640, 480]
    try {
      const ctx = initCanvas(canvasRef.current, W, H)
      renderer(ctx, data, W, H)
      canvasRef.current.style.width = `min(90vw, ${W}px, calc(80vh * ${W / H}))`
      // Report the outcome of synchronizing the external canvas renderer.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setRenderError(false)
    } catch (e) {
      // 静默失败保护：某一模块字段缺失不应白屏崩溃，仅不生成分享图
      console.error('ShareImage render failed:', module, e)
      setRenderError(true)
    }
  }, [data, module, renderer, hasData])

  const download = () => {
    try {
      const link = document.createElement('a')
      link.download = `${FILE_PREFIX[module] || '排盘'}_${Date.now()}.png`
      link.href = canvasRef.current.toDataURL('image/png')
      link.click()
    } catch { setRenderError(true) }
  }

  if (!hasData) return null

  return (
    <div ref={dialogRef} role="dialog" aria-modal="true" aria-label="排盘分享图" tabIndex={-1} style={{ position:'fixed', inset:0, zIndex:9999, background:'rgba(0,0,0,0.5)', display:'flex', alignItems:'center', justifyContent:'center', flexDirection:'column', gap:12 }}
      onClick={e => e.target === e.currentTarget && onClose()}>
      {renderError && <p role="alert" style={{ color:'#fff', padding:16 }}>分享图生成失败，请关闭后重新生成。原始排盘结果不受影响。</p>}
      <canvas ref={canvasRef} aria-label="当前排盘结果分享图" style={{ display:renderError ? 'none' : 'block', maxWidth:'90vw', maxHeight:'80vh', border:'1px solid rgba(255,255,255,0.2)' }} />
      <div style={{ display:'flex', gap:8 }}>
        <button onClick={download} disabled={renderError} style={{ padding:'8px 20px', background:'var(--accent)', color:'#fff', border:'none', fontSize:13, fontWeight:600, cursor:'pointer' }}>
          ⬇ 下载图片
        </button>
        <button onClick={onClose} style={{ padding:'8px 20px', background:'rgba(255,255,255,0.15)', color:'#fff', border:'1px solid rgba(255,255,255,0.3)', fontSize:13, cursor:'pointer' }}>
          关闭
        </button>
      </div>
    </div>
  )
}

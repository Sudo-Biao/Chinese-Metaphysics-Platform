// Paint this local, text-only chart from its actual layout. No screenshot
// service, external fonts/images, or SVG foreignObject is involved.
export async function exportElementToPng(element, filename = 'ziwei-chart', options = {}) {
  if (!element) throw new Error('找不到命盘')
  await document.fonts?.ready
  const frame = element.getBoundingClientRect(), {scale=2, background='#fff'} = options
  if (frame.width < 1 || frame.height < 1) throw new Error('请先展开要导出的命盘')
  const canvas = document.createElement('canvas')
  canvas.width = Math.ceil(frame.width*scale); canvas.height = Math.ceil(frame.height*scale)
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new Error('浏览器不支持图像导出')
  ctx.scale(scale,scale); ctx.fillStyle=background; ctx.fillRect(0,0,frame.width,frame.height)
  const selection = document.createRange()
  function paint(node) {
    const style=getComputedStyle(node), box=node.getBoundingClientRect()
    if (!box.width || !box.height || style.visibility==='hidden' || style.display==='none') return
    const x=box.left-frame.left, y=box.top-frame.top
    ctx.save(); ctx.globalAlpha*=Number(style.opacity)
    ctx.fillStyle=style.backgroundColor; ctx.fillRect(x,y,box.width,box.height)
    for (const [side,dx,dy,w,h] of [
      ['Top',0,0,box.width,parseFloat(style.borderTopWidth)],
      ['Bottom',0,box.height-parseFloat(style.borderBottomWidth),box.width,parseFloat(style.borderBottomWidth)],
      ['Left',0,0,parseFloat(style.borderLeftWidth),box.height],
      ['Right',box.width-parseFloat(style.borderRightWidth),0,parseFloat(style.borderRightWidth),box.height],
    ]) {
      if (w>0 && h>0 && style['border'+side+'Style']!=='none') {
        ctx.fillStyle=style['border'+side+'Color'];ctx.fillRect(x+dx,y+dy,w,h)
      }
    }
    ctx.font=[style.fontStyle,style.fontWeight,style.fontSize,style.fontFamily].join(' ')
    ctx.fillStyle=style.color;ctx.textBaseline='alphabetic'
    const metrics=ctx.measureText('国Mg')
    const ascent=metrics.fontBoundingBoxAscent ?? metrics.actualBoundingBoxAscent
    const descent=metrics.fontBoundingBoxDescent ?? metrics.actualBoundingBoxDescent
    for(const child of node.childNodes) {
      if(child.nodeType===Node.ELEMENT_NODE) {paint(child);continue}
      if(child.nodeType!==Node.TEXT_NODE || !child.textContent.trim()) continue
      let offset=0
      for(const glyph of child.textContent) {
        const next=offset+glyph.length
        if(glyph.trim()) {
          selection.setStart(child,offset); selection.setEnd(child,next)
          const r=selection.getBoundingClientRect()
          if(r.width>0 && r.height>0) ctx.fillText(glyph,r.left-frame.left,r.top-frame.top+(r.height+ascent-descent)/2)
        }
        offset=next
      }
    }
    ctx.restore()
  }
  paint(element)
  const blob=await new Promise((resolve,reject)=>canvas.toBlob(data=>data?resolve(data):reject(new Error('未生成 PNG')),'image/png'))
  const url=URL.createObjectURL(blob), a=document.createElement('a')
  try {a.href=url;a.download=filename+'.png';document.body.appendChild(a);a.click()}
  finally {a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500)}
}

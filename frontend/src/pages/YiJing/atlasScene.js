import { layoutAtlas, graphForView, fitAtlas } from './atlasLayout.js'
import { endpointName, nodeType } from './atlasReading.js'
export { CATEGORY_LABELS } from './atlasLayout.js'

const NS = 'http://www.w3.org/2000/svg'
const make = (tag, attrs = {}) => {
  const element = document.createElementNS(NS, tag)
  Object.entries(attrs).forEach(([key, value]) => element.setAttribute(key, value))
  return element
}

function linkOffsets(edges) {
  const groups=new Map(), offsets=new Map()
  for (const e of edges) {
    const key=JSON.stringify([e.source,e.target].sort())
    if(!groups.has(key))groups.set(key,[])
    groups.get(key).push(e)
  }
  for(const parallel of groups.values()) {
    parallel.forEach((e,i)=>offsets.set(e,(i-(parallel.length-1)/2)*24*(e.source<=e.target?1:-1)))
  }
  return offsets
}

// Project the live force layout onto the measured chart inner bounds of plate 04.
// At overview the projection spans each axis. Thereafter pan and zoom are uniform.
// This preserves the approved composition at other aspect ratios without stretching text.
export function plateProjection(nodes,w,h) {
  const xs=nodes.map(n=>n.x),ys=nodes.map(n=>n.y), minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys)
  const padX=Math.min(29,w*.055),padY=Math.min(23,h*.055), map=new Map()
  for(const n of nodes)map.set(n.id,{x:maxX===minX?w/2:padX+(n.x-minX)/(maxX-minX)*(w-padX*2),
    y:maxY===minY?h/2:padY+(n.y-minY)/(maxY-minY)*(h-padY*2),radius:2.1+Math.sqrt(n.degree)*1.1})
  return map
}

// Crisp, accessible SVG; redraw only on input or resize, never on an idle timer.
export function createAtlasScene({ mount, graph, initialView = 'full', initialNodeId, onSelect = () => {}, onCount = () => {}, onZoom = () => {} }) {
  const svg = make('svg', { class: 'atlas-network', role: 'group', 'aria-label': '易学知识图谱。可搜索或按回车选择节点；方向键平移，加减键缩放，0 复位。', tabindex: '0' })
  const background = make('rect', { width: '100%', height: '100%', fill: '#ffffff', class:'atlas-sheet' })
  const edgesLayer = make('g', { class: 'atlas-edges', 'aria-hidden': 'true' })
  const nodesLayer = make('g', { class: 'atlas-nodes' })
  const textLayer = make('g', { class: 'atlas-texts', 'aria-hidden': 'true', 'pointer-events': 'none' })
  svg.append(background, edgesLayer, nodesLayer, textLayer)
  mount.replaceChildren(svg)
  let activeView = initialView, selectedId = null, hoveredId = null, dense = false
  let width = 1000, height = 650, camera = { x: 0, y: 0, k: 1 }, lastZoom
  let model, projection, nodeElements = [], edgeElements = [], gesture = null
  const pointers = new Map(), cache = new Map()
  let moved = false, destroyed = false

  function render() {
    if (destroyed || !model || !projection) return
    const activeId=selectedId||hoveredId
    const neighbors=model.neighbors.get(activeId)||new Set()
    const project=n=>{const p=projection.get(n.id);return{x:p.x*camera.k+camera.x,y:p.y*camera.k+camera.y}}
    for(const {edge,element,off} of edgeElements) {
      const a=project(edge.a),b=project(edge.b),highlight=Boolean(activeId && (edge.source===activeId||edge.target===activeId))
      if(off || edge.source===edge.target) {
        const dx=b.x-a.x,dy=b.y-a.y,len=Math.hypot(dx,dy)||1
        const cx=(a.x+b.x)/2-dy/len*off,cy=(a.y+b.y)/2+dx/len*off
        element.setAttribute('d',edge.source===edge.target?`M${a.x},${a.y}c-18,-26 18,-26 0,0`:`M${a.x},${a.y} Q${cx},${cy} ${b.x},${b.y}`)
      } else {
        element.setAttribute('x1',a.x);element.setAttribute('y1',a.y);element.setAttribute('x2',b.x);element.setAttribute('y2',b.y)
      }
      element.setAttribute('stroke',highlight?'#874B62':edge.a.color)
      element.setAttribute('stroke-opacity',highlight?'1':edge.a.cluster===edge.b.cluster?'.32':'.17')
      element.setAttribute('stroke-width',highlight?'1.55':'.65')
      element.setAttribute('data-highlight',String(highlight))
    }
    const boxes=[],limit=dense?Math.max(45,Math.floor(width/8)):Math.min(30,Math.max(12,Math.floor(width*height/9300)))*Math.max(1,Math.min(3,camera.k))
    const order=nodeElements.slice().sort((a,b)=>
      Number(b.node.id===activeId)-Number(a.node.id===activeId)||
      Number(neighbors.has(b.node.id))-Number(neighbors.has(a.node.id))||
      Number(b.node.id===hoveredId)-Number(a.node.id===hoveredId)||b.node.degree-a.node.degree)
    for(const {node,group,circle,halo,text,hit,labelBack} of order) {
      const p=project(node),active=node.id===activeId,isSelected=node.id===selectedId
      const r=projection.get(node.id).radius*Math.sqrt(camera.k)
      group.setAttribute('transform',`translate(${p.x},${p.y})`)
      group.setAttribute('aria-pressed',String(isSelected))
      circle.setAttribute('r',active?Math.max(5,r):r);hit.setAttribute('r',Math.max(8,r+2))
      circle.setAttribute('fill-opacity',node.degree<3&&!active?'.77':'1')
      halo.setAttribute('r',Math.max(9,r+4));halo.setAttribute('opacity',active||node.id===hoveredId?'1':'0')
      const label=(isSelected||neighbors.has(node.id))&&(node.category==='bagua'||node.category==='hexagram64')?endpointName(node):node.label
      const base=active?16:node.degree>8?13:11,fs=base*Math.min(1.25,Math.max(1,Math.pow(camera.k,.18)))
      const labelWidth=Array.from(label).reduce((sum,c)=>sum+(c.codePointAt(0)>255?1:.62),0)*fs+10
      const x=p.x+7+labelWidth<=width?p.x+7:p.x-labelWidth-5
      const y=p.y-fs-2>=0?p.y-fs-2:p.y+6
      const box={x,y,w:labelWidth,h:fs+5}
      const outside=x<0||x+box.w>width||y<0||y+box.h>height
      const overlap=boxes.some(b=>box.x<b.x+b.w&&box.x+box.w>b.x&&box.y<b.y+b.h&&box.y+box.h>b.y)
      const show=!outside && (active || (boxes.length<limit&&!overlap))
      text.setAttribute('display',show?'block':'none');labelBack.setAttribute('display',show?'block':'none');group.setAttribute('tabindex',show?'0':'-1')
      if(show){
        boxes.push(box)
        if(text.textContent!==label)text.textContent=label
        text.setAttribute('x',x+4);text.setAttribute('y',y+fs);text.setAttribute('font-size',fs);text.setAttribute('font-weight',active||node.degree>=13?'700':'400')
        text.setAttribute('fill',active?'var(--atlas-jade,#22694F)':'var(--atlas-ink,#1D2825)')
        labelBack.setAttribute('x',x);labelBack.setAttribute('y',y);labelBack.setAttribute('width',box.w);labelBack.setAttribute('height',box.h)
      }
    }
    const pct=Math.round(camera.k*100)
    if(lastZoom!==pct){lastZoom=pct;onZoom(pct)}
  }

  function fit(focus = false) {
    if(!model)return
    projection=plateProjection(model.nodes,width,height)
    const subset=focus&&selectedId?model.nodes.filter(n=>n.id===selectedId||model.neighbors.get(selectedId)?.has(n.id)).map(n=>projection.get(n.id)):null
    camera=subset?.length?fitAtlas(subset,width,height):{x:0,y:0,k:1}
    if(camera.k<1)camera={x:0,y:0,k:1}
    render()
  }

  function applyView(view) {
    activeView = view; selectedId = null; hoveredId = null
    if (!cache.has(view)) cache.set(view, layoutAtlas(graphForView(graph, view)))
    model = cache.get(view)
    edgesLayer.replaceChildren(); nodesLayer.replaceChildren(); textLayer.replaceChildren()
    const offsets=linkOffsets(model.edges)
    edgeElements = model.edges.map(edge => {
      const off=offsets.get(edge)||0
      const element=make(off||edge.source===edge.target?'path':'line', {fill:'none', 'data-source':edge.source,'data-target':edge.target,'data-relation':edge.relation||'关联'})
      edgesLayer.append(element)
      return {edge,element,off}
    })
    nodeElements = model.nodes.map(node => {
      const group = make('g', { class:'atlas-node', role:'button', 'data-node-id':node.id,
        'aria-label':`查看${endpointName(node)}的关系，当前视图${node.degree}个相邻节点`, tabindex:'-1' })
      const title=make('title');title.textContent=`${endpointName(node)} · ${nodeType(node)} · ${node.degree} 个相邻节点`
      const hit=make('circle',{fill:'transparent'})
      const halo=make('circle',{fill:'var(--atlas-sheet,#fff)',stroke:node.color,'stroke-width':'1.6',opacity:'0'})
      const circle=make('circle',{fill:node.color})
      const labelBack=make('rect',{fill:'var(--atlas-sheet,#fff)',rx:'2'})
      const text=make('text',{'data-node-id':node.id,'pointer-events':'auto','font-family':'Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif'})
      text.textContent=node.label
      group.append(title,hit,halo,circle);nodesLayer.append(group);textLayer.append(labelBack,text)
      return {node,group,hit,halo,circle,text,labelBack}
    })
    onCount({ nodes: model.nodes.length, edges: model.edges.length }); fit()
  }

  function selectNode(node) {
    if (!model.byId.has(node.id)) applyView('full')
    if (!model.byId.has(node.id)) return
    selectedId = node.id; hoveredId = null
    render(); onSelect(node, activeView)
  }
  function clear() { selectedId = null; hoveredId = null; render(); onSelect(null, activeView) }
  function zoom(factor, x = width / 2, y = height / 2) {
    const k = Math.max(.45, Math.min(7, camera.k * factor))
    camera = { x: x - (x - camera.x) * k / camera.k, y: y - (y - camera.y) * k / camera.k, k }; render()
  }
  const localPoint = e => { const rect = svg.getBoundingClientRect(); return { x: e.clientX - rect.left, y: e.clientY - rect.top } }
  const nodeAt = target => model.byId.get(target?.closest?.('[data-node-id]')?.getAttribute('data-node-id'))
  const handlers = {
    pointerdown: e => {
      if (e.button && e.button !== 0) return
      pointers.set(e.pointerId, localPoint(e)); moved = false; hoveredId = null
      gesture = { points: [...pointers.values()], camera: { ...camera } }; svg.setPointerCapture?.(e.pointerId)
    },
    pointermove: e => {
      if (!pointers.has(e.pointerId)) {
        const next = nodeAt(e.target)?.id || null
        if (next !== hoveredId) { hoveredId = next; render() }
        return
      }
      pointers.set(e.pointerId, localPoint(e))
      const points = [...pointers.values()]
      if (points.length === 2 && gesture.points.length === 2) {
        const [a, b] = points, [c, d] = gesture.points
        const factor = Math.hypot(a.x - b.x, a.y - b.y) / Math.max(1, Math.hypot(c.x - d.x, c.y - d.y))
        camera = { ...gesture.camera }; zoom(factor, (c.x + d.x) / 2, (c.y + d.y) / 2)
        camera.x += (a.x + b.x - c.x - d.x) / 2; camera.y += (a.y + b.y - c.y - d.y) / 2; moved = true
      } else if (points.length === 1) {
        const dx = points[0].x - gesture.points[0].x, dy = points[0].y - gesture.points[0].y
        if (Math.hypot(dx, dy) > 4) moved = true
        camera.x = gesture.camera.x + dx; camera.y = gesture.camera.y + dy
      }
      svg.classList.toggle('is-dragging', moved); render()
    },
    pointerup: e => {
      const wasSingle = pointers.size === 1
      pointers.delete(e.pointerId); svg.releasePointerCapture?.(e.pointerId)
      if (!moved && wasSingle) {
        const node = nodeAt(document.elementFromPoint?.(e.clientX, e.clientY) || e.target)
        if (node) selectNode(node); else clear()
      }
      if (pointers.size) { gesture = { points: [...pointers.values()], camera: { ...camera } }; moved = true }
      else { gesture = null; svg.classList.remove('is-dragging') }
    },
    pointercancel: () => { pointers.clear(); gesture = null; moved = true; svg.classList.remove('is-dragging') },
    pointerleave: () => { if (!pointers.size) { hoveredId = null; render() } },
    wheel: e => { e.preventDefault(); const p = localPoint(e); zoom(Math.exp(-Math.max(-100, Math.min(100, e.deltaY)) * .006), p.x, p.y) },
    keydown: e => {
      const node = nodeAt(e.target)
      if (node && ['Enter', ' '].includes(e.key)) { e.preventDefault(); selectNode(node); return }
      const moves = { ArrowLeft: [35, 0], ArrowRight: [-35, 0], ArrowUp: [0, 35], ArrowDown: [0, -35] }
      if (moves[e.key]) { e.preventDefault(); camera.x += moves[e.key][0]; camera.y += moves[e.key][1]; render() }
      else if (['+', '=', '-'].includes(e.key)) { e.preventDefault(); zoom(e.key === '-' ? 1 / 1.25 : 1.25) }
      else if (e.key === '0') { e.preventDefault(); fit() }
      else if (e.key === 'Escape') clear()
    },
  }
  Object.entries(handlers).forEach(([type, fn]) => svg.addEventListener(type, fn, type === 'wheel' ? { passive: false } : undefined))
  const resize = () => {
    width = Math.max(120, mount.clientWidth); height = Math.max(180, mount.clientHeight)
    svg.setAttribute('viewBox', `0 0 ${width} ${height}`); svg.setAttribute('width', width); svg.setAttribute('height', height)
    if (model) fit()
  }
  const observer = new ResizeObserver(resize)
  observer.observe(mount); resize(); applyView(initialView)
  if(initialNodeId && model.byId.has(initialNodeId)){selectedId=initialNodeId;render()}
  return {
    applyView, selectNode, zoom,
    fitAll: () => { hoveredId=null; fit() },
    reset: () => { selectedId = null; hoveredId = null; fit() },
    focusSelection: () => fit(true),
    setLabelDensity: value => { dense = value; render() },
    dispose: () => {
      destroyed = true; observer.disconnect(); pointers.clear(); cache.clear()
      Object.entries(handlers).forEach(([type, fn]) => svg.removeEventListener(type, fn)); mount.replaceChildren()
    },
  }
}

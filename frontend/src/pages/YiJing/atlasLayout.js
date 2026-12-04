import { ATLAS_MODULES, CATEGORY_MODULE } from './knowledgeAtlas.js'

export const FOUNDATION_CATEGORIES = new Set(['root', 'yinyang', 'sixiang', 'bagua', 'wuxing'])
export const CATEGORY_LABELS = {
  root: '本体', yinyang: '阴阳', sixiang: '四象', bagua: '八卦', wuxing: '五行',
  tiangan: '天干', dizhi: '地支', hexagram64: '六十四卦', source: '典籍', module: '功能',
  shishen: '十神', gejv: '格局', changsheng: '十二长生', shensha: '神煞', nayin: '纳音',
  ziwei_star: '紫微主星', ziwei_gong: '十二宫', ziwei_aux: '紫微辅曜',
  qimen_star: '奇门九星', qimen_door: '奇门八门', qimen_shen: '奇门八神',
  liuyao_qin: '六亲', liuyao_shen: '六神', jieqi: '节气', jianchu: '建除', huangdao: '黄道',
  feixing: '飞星', sanyuan: '三元九运', siling: '四灵', xingxiu: '星宿', shengxiao: '生肖',
}

// Editorial subject groups, not statistically inferred communities.
export const ATLAS_CLUSTERS = [
  { id: 'yijing', label: '经传卦象', color: '#C35D76', x: -230, y: -100 },
  { id: 'bazi', label: '五行干支', color: '#467FB0', x: 130, y: -155 },
  { id: 'ziwei', label: '紫微星曜', color: '#4D9676', x: 250, y: 90 },
  { id: 'qimen', label: '奇门九宫', color: '#38979A', x: 70, y: 240 },
  { id: 'liuyao', label: '六爻占筮', color: '#788B55', x: -205, y: 160 },
  { id: 'calendar', label: '历法择日', color: '#856BAB', x: 370, y: -100 },
  { id: 'fengshui', label: '方位堪舆', color: '#667CAB', x: -80, y: 290 },
  { id: 'sources', label: '典籍与应用', color: '#788995', x: -80, y: -300 },
]

export function clusterId(node) {
  if (node.category === 'source') return 'sources'
  if (['wuxing', 'tiangan', 'dizhi', 'shengxiao'].includes(node.category)) return 'bazi'
  if (['root', 'yinyang', 'sixiang', 'bagua', 'hexagram64', 'siling', 'xingxiu'].includes(node.category)) return 'yijing'
  const module = node.category === 'module' ? node.id.replace(/^module_/, '') : CATEGORY_MODULE[node.category]
  if (['dayun', 'guardian'].includes(module)) return 'calendar'
  return ATLAS_CLUSTERS.some(c => c.id === module) ? module : 'sources'
}

export function graphForView(graph, view) {
  const module = ATLAS_MODULES.find(m => m.id === view)
  const categories = new Set(module?.categories || [])
  const nodes = graph.nodes.filter(n => view === 'full' ||
    (view === 'foundation' && FOUNDATION_CATEGORIES.has(n.category)) ||
    (module && (n.id === `module_${view}` || categories.has(n.category) || n.category === 'wuxing')))
  const ids = new Set(nodes.map(n => n.id))
  return { nodes, edges: graph.edges.filter(e => ids.has(e.source) && ids.has(e.target)) }
}

function hash(value) {
  let h = 2166136261
  for (const c of value) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619) }
  return (h >>> 0) / 4294967296
}

// Deterministic force relaxation. Real edges attract and subjects gently cluster;
// neither entities nor links are fabricated, and API data remains untouched.
export function layoutAtlas(graph, iterations = 160) {
  const byId = new Map()
  const neighbors = new Map(graph.nodes.map(n => [n.id, new Set()]))
  const edges = graph.edges.filter(e => neighbors.has(e.source) && neighbors.has(e.target))
  edges.forEach(e => { if (e.source !== e.target) { neighbors.get(e.source).add(e.target); neighbors.get(e.target).add(e.source) } })
  const nodes = graph.nodes.map(node => {
    const cluster = ATLAS_CLUSTERS.find(c => c.id === clusterId(node))
    const degree = neighbors.get(node.id).size
    const angle = hash(node.id) * Math.PI * 2, spread = 28 + hash(node.id + ':radius') * 125
    const item = { ...node, cluster: cluster.id, color: cluster.color, degree,
      radius: 3.4 + Math.min(24, Math.sqrt(degree) * 3.2),
      x: cluster.x + Math.cos(angle) * spread, y: cluster.y + Math.sin(angle) * spread,
      anchorX: cluster.x, anchorY: cluster.y, vx: 0, vy: 0 }
    byId.set(node.id, item)
    return item
  })
  const links = edges.map(e => ({ ...e, a: byId.get(e.source), b: byId.get(e.target) }))
  for (let tick = 0; tick < iterations; tick++) {
    const cooling = 1 - tick / (iterations + 30)
    nodes.forEach(n => { n.vx += (n.anchorX - n.x) * .012 * cooling; n.vy += (n.anchorY - n.y) * .012 * cooling })
    for (let i = 0; i < nodes.length; i++) {
      const a = nodes[i]
      for (let j = i + 1; j < nodes.length; j++) {
        const b = nodes[j], dx = b.x - a.x || .01, dy = b.y - a.y || .01
        const d2 = dx * dx + dy * dy, d = Math.sqrt(d2), gap = a.radius + b.radius + 8
        const force = Math.min(5, 490 / Math.max(d2, 36) + Math.max(0, gap - d) * .13) * cooling
        const fx = dx / d * force, fy = dy / d * force
        a.vx -= fx; a.vy -= fy; b.vx += fx; b.vy += fy
      }
    }
    links.forEach(({ a, b }) => {
      const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1, same = a.cluster === b.cluster
      const force = (d - a.radius - b.radius - (same ? 34 : 120)) * (same ? .026 : .006) * cooling
      const fx = dx / d * force, fy = dy / d * force
      a.vx += fx; a.vy += fy; b.vx -= fx; b.vy -= fy
    })
    nodes.forEach(n => { n.vx *= .68; n.vy *= .68; n.x += n.vx; n.y += n.vy })
  }
  return { nodes, edges: links, neighbors, byId }
}

export function fitAtlas(nodes, width, height) {
  if (!nodes.length) return { x: width / 2, y: height / 2, k: 1 }
  const minX = Math.min(...nodes.map(n => n.x - n.radius - 22)), maxX = Math.max(...nodes.map(n => n.x + n.radius + 22))
  const minY = Math.min(...nodes.map(n => n.y - n.radius - 18)), maxY = Math.max(...nodes.map(n => n.y + n.radius + 18))
  const k = Math.min((width - 64) / Math.max(1, maxX - minX), (height - 48) / Math.max(1, maxY - minY), 3)
  return { x: width / 2 - (minX + maxX) / 2 * k, y: height / 2 - (minY + maxY) / 2 * k, k: Math.max(.05, k) }
}

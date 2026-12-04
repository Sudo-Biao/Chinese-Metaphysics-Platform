import { CATEGORY_LABELS } from './atlasLayout.js'

const sortParts = new Map([['上卦',0],['下卦',1]])

// The edition and graph can change: prefer the first *actual* complete
// hexagram in source order. Never insert nodes or structural links for display.
export function openingNode(graph) {
  const has = new Map(), byId = new Map(graph.nodes.map(n=>[n.id,n]))
  for (const e of graph.edges) {
    if (!sortParts.has(e.relation) || byId.get(e.source)?.category!=='bagua' || byId.get(e.target)?.category!=='hexagram64') continue
    const parts=has.get(e.target) || [new Set(),new Set()]
    parts[sortParts.get(e.relation)].add(e.source);has.set(e.target,parts)
  }
  return graph.nodes.find(n=>has.get(n.id)?.every(ids=>ids.size===1)) || graph.nodes.find(n=>n.category==='bagua') || graph.nodes[0] || null
}

export function nodeType(n) { return CATEGORY_LABELS[n?.category] || '知识节点' }
export function endpointName(n) {
  return n.category==='bagua' ? n.label+'（八卦）' : n.category==='hexagram64' ? n.label+'（重卦）' : n.label
}

export function adjacentRelations(graph, node) {
  if (!node) return []
  const byId=new Map(graph.nodes.map(n=>[n.id,n]))
  const result=[]
  for (const e of graph.edges) {
    if(e.source!==node.id && e.target!==node.id)continue
    const out=e.source===node.id, other=byId.get(out?e.target:e.source)
    if(!other)continue
    const part=node.category==='hexagram64' && other.category==='bagua' && !out && sortParts.has(e.relation)
    result.push({key:JSON.stringify([e.source,e.target,e.relation]),edge:e,relation:e.relation||'关联',outgoing:out,node:other,part})
  }
  return result.sort((a,b)=>(a.part?sortParts.get(a.relation):2)-(b.part?sortParts.get(b.relation):2))
}

export function readAtlasNode(node, related) {
  if(!node)return null
  const sides=['上卦','下卦'].map(role=>related.filter(row=>row.part&&row.relation===role))
  const ambiguous=sides.some(rows=>new Set(rows.map(r=>r.node.id)).size>1)
  const [upper,lower]=sides.map(rows=>ambiguous?undefined:rows[0])
  const count=related.length, neighborCount=new Set(related.map(r=>r.node.id)).size
  const composition=upper && lower
  const subtitle=composition?`${lower.node.label}下${upper.node.label}上`:node.category==='module'?node.desc:
    [node.symbol, node.nature || node.desc].filter(Boolean).join('　')
  let boundary= '连线是项目整理的知识关系。涉及具体判断时，须另核规则、前提与例外。'
  let plain=count?`当前记录有 ${count} 条直接关系，连到 ${neighborCount} 个不同节点。选择一行可从关系的另一端继续阅读。`:'当前数据没有直接关系，不能从缺项推断它与其他概念无关。'
  if(composition) {
    boundary='这两条线标记卦的组成，不是两条古籍引文。'
    plain=`「${node.label}」的内卦（下卦）是${lower.node.label}，外卦（上卦）是${upper.node.label}。`+
      (upper.node.id===lower.node.id?'内外用同一个八卦，因此图上只有一个相邻的八卦节点，但须保留上、下两条不同的关系。':'内卦与外卦来自两个不同的八卦节点；交换上下位置，就不是这里所显示的卦体。')
  } else if(ambiguous){
    boundary='同一卦位出现不同节点，现有关系不能唯一确定上下卦。'
    plain='下面保留了所有已登记的关系。须先据底本核对上下卦的异同，再作卦体解释。'
  } else if(node.category==='source')boundary='这里是文献的目录关系；逐字原文、版本和页码须回到典籍中核验。'
  else if(node.category==='module')boundary='本图列出功能依赖的知识构件，不表示每个节点均参与每次计算。'
  return {title:node.label,eyebrow:nodeType(node),subtitle,boundary,plain,count,neighborCount,upper,lower,
    notes:[['节点所载卦辞',node.judgment],['节点所载象义',node.image],['取象',node.nature],['五行',node.wuxing],['阴阳',node.yinyang],['生肖',node.shengxiao]].filter(([,v])=>v)}
}

// These are topics for the server's own corpus lookup, never verified
// quotations, chart calculations or evidence that a given rule has held.
export function atlasConsultation(graph, scope, viewLabel, node, related) {
  const overview={scope:viewLabel,nodes:scope.nodes.length,relations:scope.edges.length,
    atlas_nodes:graph.nodes.length,atlas_relations:graph.edges.length}
  const links=related.slice(0,8).map(r=>({relation:r.relation,direction:r.outgoing?'指向':'来自',endpoint:endpointName(r.node),
    prerequisites:Array.isArray(r.edge.premises)?r.edge.premises:[]}))
  const data={scope:overview,node:node?{name:endpointName(node),category:nodeType(node),relation_count:related.length,linked_examples:links}:null}
  const evidence='图谱是项目编排的概念导航，不是已核对的古籍引文或个人排盘；请另检索经传并区分原文、卦体与现代解释。'
  const scopeNote=`${viewLabel}：${overview.nodes} 个节点、${overview.relations} 条关系。`
  const nodeNote=node?`当前阅读：${endpointName(node)}（${nodeType(node)}）。`+(links.length?
    `直接关联${related.length>links.length?'（节选）':''}：${links.map(r=>r.direction+' · '+r.relation+' · '+r.endpoint).join('；')}。`:'此节点暂无直接关系。'):'尚未选择单个节点。'
  return {data,nodeContext:nodeNote+evidence,overallContext:scopeNote+nodeNote+evidence}
}

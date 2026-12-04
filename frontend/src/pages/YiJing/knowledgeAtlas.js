export const ATLAS_MODULES = [
  { id:'sanqing', label:'三清', glyph:'敬', route:'/sanqing', color:'#b58b45', desc:'三清尊号、三清境与每日礼敬记录', categories:['root','source'] },
  { id:'guardian', label:'日课', glyph:'守', route:'/guardian', color:'#e95d45', desc:'每日历注、节气、建除与黄道条件', categories:['jieqi','jianchu','huangdao'] },
  { id:'agent', label:'问答', glyph:'问', route:'/agent', color:'#d48ba2', desc:'跨术数证据检索与条件化解读', categories:['root','source'] },
  { id:'yijing', label:'易学', glyph:'易', route:'/yijing', color:'#d8a83d', desc:'太极、阴阳、四象、八卦与六十四卦', categories:['root','yinyang','sixiang','bagua','hexagram64'] },
  { id:'bazi', label:'八字', glyph:'柱', route:'/bazi', color:'#d3a638', desc:'干支、十神、格局、长生、神煞与纳音', categories:['tiangan','dizhi','shishen','gejv','changsheng','shensha','nayin'] },
  { id:'ziwei', label:'紫微', glyph:'星', route:'/ziwei', color:'#a56bd2', desc:'十四主星、十二宫、辅曜与四化关系', categories:['ziwei_star','ziwei_gong','ziwei_aux'] },
  { id:'dayun', label:'择日', glyph:'择', route:'/dayun', color:'#d78d39', desc:'节气、建除、黄道与用事条件筛选', categories:['jieqi','jianchu','huangdao'] },
  { id:'qimen', label:'奇门', glyph:'门', route:'/qimen', color:'#32a58b', desc:'九星、八门、八神与九宫时空模型', categories:['qimen_star','qimen_door','qimen_shen'] },
  { id:'liuyao', label:'六爻', glyph:'卦', route:'/liuyao', color:'#db7373', desc:'六十四卦、纳甲、六亲、六神与应期', categories:['hexagram64','liuyao_qin','liuyao_shen'] },
  { id:'fengshui', label:'风水', glyph:'宅', route:'/fengshui', color:'#7187d7', desc:'八卦方位、九星飞布、三元九运与阳宅', categories:['bagua','feixing','sanyuan'] },
  { id:'knowledge', label:'典籍', glyph:'典', route:'/knowledge', color:'#a7865c', desc:'原文、版本、规则、适用条件与专题检索', categories:['source'] },
]

export const ATLAS_SOURCES = [
  { id:'src_zhouyi', label:'周易', desc:'经、传与卦爻辞基础文献' },
  { id:'src_xici', label:'系辞传', desc:'太极、两仪、四象与易理阐释' },
  { id:'src_shuogua', label:'说卦传', desc:'八卦取象、方位与属性系统' },
  { id:'src_ditiansui', label:'滴天髓', desc:'子平命理的重要传统文献' },
  { id:'src_ziping', label:'子平真诠', desc:'格局与用神体系的重要传统文献' },
  { id:'src_ziwei', label:'紫微斗数全书', desc:'紫微斗数传统文献系统之一' },
  { id:'src_zengshan', label:'增删卜易', desc:'六爻取用、旺衰与动变的重要传统文献' },
  { id:'src_xieji', label:'协纪辨方书', desc:'历注与择日传统文献系统' },
  { id:'src_yanbo', label:'烟波钓叟歌', desc:'奇门遁甲歌诀传统之一' },
  { id:'src_shenshi', label:'沈氏玄空学', desc:'近世玄空飞星体系的重要文献' },
]

const BAGUA = [
  ['乾','☰','金','天'],['兑','☱','金','泽'],['离','☲','火','火'],['震','☳','木','雷'],
  ['巽','☴','木','风'],['坎','☵','水','水'],['艮','☶','土','山'],['坤','☷','土','地'],
]
const WUXING = [
  ['木','东·春'],['火','南·夏'],['土','中·长夏'],['金','西·秋'],['水','北·冬'],
]
const GANS = [['甲','木','阳'],['乙','木','阴'],['丙','火','阳'],['丁','火','阴'],['戊','土','阳'],['己','土','阴'],['庚','金','阳'],['辛','金','阴'],['壬','水','阳'],['癸','水','阴']]
const ZHIS = [['子','水','鼠'],['丑','土','牛'],['寅','木','虎'],['卯','木','兔'],['辰','土','龙'],['巳','火','蛇'],['午','火','马'],['未','土','羊'],['申','金','猴'],['酉','金','鸡'],['戌','土','狗'],['亥','水','猪']]
const LOCAL_DOMAIN_NODES = [
  ['神_比肩','比肩','shishen','同类关系'],['神_食神','食神','shishen','我生关系'],['神_正财','正财','shishen','我克关系'],['神_正官','正官','shishen','克我关系'],['神_正印','正印','shishen','生我关系'],
  ['格_正官格','正官格','gejv','格局候选'],['生_长生','长生','changsheng','十二长生起点'],['音_海中金','海中金','nayin','纳音类别'],['煞_天乙贵人','天乙贵人','shensha','神煞索引'],
  ['星_紫微','紫微','ziwei_star','十四主星'],['星_天机','天机','ziwei_star','十四主星'],['星_太阳','太阳','ziwei_star','十四主星'],['星_武曲','武曲','ziwei_star','十四主星'],['宫_命宫','命宫','ziwei_gong','十二宫之一'],
  ['奇星_天蓬','天蓬','qimen_star','奇门九星'],['奇星_天心','天心','qimen_star','奇门九星'],['门_开门','开门','qimen_door','奇门八门'],['门_生门','生门','qimen_door','奇门八门'],['神将_值符','值符','qimen_shen','奇门八神'],
  ['亲_父母','父母','liuyao_qin','六爻六亲'],['亲_子孙','子孙','liuyao_qin','六爻六亲'],['亲_妻财','妻财','liuyao_qin','六爻六亲'],['亲_官鬼','官鬼','liuyao_qin','六爻六亲'],['兽_青龙','青龙','liuyao_shen','六神之一'],['兽_朱雀','朱雀','liuyao_shen','六神之一'],
  ['节_立春','立春','jieqi','二十四节气'],['直_建','建','jianchu','建除十二神'],['直_成','成','jianchu','建除十二神'],['直_破','破','jianchu','建除十二神'],['道_青龙','青龙','huangdao','黄道十二神'],['道_白虎','白虎','huangdao','黄道十二神'],
  ['飞_9','九紫右弼','feixing','玄空九星'],['运_九运','九运','sanyuan','三元九运'],
]

const MODULE_ANCHORS = {
  guardian:['节_立春','直_建','道_青龙'], agent:['太极','src_zhouyi'], yijing:['太极','卦_乾','卦_坤'],
  bazi:['干_甲','支_子','行_土','神_正官'], ziwei:['星_紫微','行_土'],
  dayun:['节_立春','直_建','道_青龙'], qimen:['奇星_天蓬','门_开门','行_水'],
  liuyao:['卦_乾','亲_父母','兽_青龙'], fengshui:['卦_坎','飞_9','运_九运'],
  knowledge:['src_zhouyi','src_ditiansui','src_zengshan'],
}

export function buildLocalAtlas(){
  const nodes=[
    {id:'太极',label:'太极',layer:0,category:'root',desc:'易学空间结构的中心原点'},
    {id:'阳',label:'阳',layer:1,category:'yinyang',symbol:'⚊',nature:'刚健·运动'},
    {id:'阴',label:'阴',layer:1,category:'yinyang',symbol:'⚋',nature:'柔顺·静止'},
    ...['太阳','少阴','少阳','太阴'].map((label,i)=>({id:label,label,layer:2,category:'sixiang',desc:`四象第${i+1}位`})),
  ]
  const edges=[
    {source:'太极',target:'阳',relation:'生'},{source:'太极',target:'阴',relation:'生'},
    {source:'阳',target:'太阳',relation:'分'},{source:'阳',target:'少阴',relation:'分'},
    {source:'阴',target:'少阳',relation:'分'},{source:'阴',target:'太阴',relation:'分'},
  ]
  BAGUA.forEach(([label,symbol,wuxing,nature],i)=>{
    nodes.push({id:`卦_${label}`,label,layer:3,category:'bagua',symbol,wuxing,nature})
    edges.push({source:['太阳','少阴','少阳','太阴'][Math.floor(i/2)],target:`卦_${label}`,relation:'演'})
  })
  WUXING.forEach(([label,desc])=>nodes.push({id:`行_${label}`,label,layer:4,category:'wuxing',desc}))
  WUXING.forEach(([label],i)=>{
    edges.push({source:`行_${label}`,target:`行_${WUXING[(i+1)%5][0]}`,relation:'生'})
    edges.push({source:`行_${label}`,target:`行_${WUXING[(i+2)%5][0]}`,relation:'克'})
  })
  BAGUA.forEach(([label,,wuxing])=>edges.push({source:`卦_${label}`,target:`行_${wuxing}`,relation:'属'}))
  GANS.forEach(([label,wuxing,yinyang])=>{
    nodes.push({id:`干_${label}`,label,layer:5,category:'tiangan',wuxing,yinyang})
    edges.push({source:`行_${wuxing}`,target:`干_${label}`,relation:'化'})
  })
  ZHIS.forEach(([label,wuxing,shengxiao])=>{
    nodes.push({id:`支_${label}`,label,layer:5,category:'dizhi',wuxing,shengxiao})
    edges.push({source:`行_${wuxing}`,target:`支_${label}`,relation:'化'})
  })
  LOCAL_DOMAIN_NODES.forEach(([id,label,category,desc])=>{
    nodes.push({id,label,layer:8,category,desc})
    const moduleId=CATEGORY_MODULE[category]
    if(moduleId)edges.push({source:`module_${moduleId}`,target:id,relation:'应用'})
  })
  ATLAS_MODULES.forEach(module=>nodes.push({...module,id:`module_${module.id}`,layer:10,category:'module'}))
  ATLAS_SOURCES.forEach(source=>nodes.push({...source,layer:11,category:'source'}))
  ATLAS_SOURCES.forEach(source=>edges.push({source:'module_knowledge',target:source.id,relation:'收录'}))
  return addModuleEdges({nodes,edges})
}

function addModuleEdges(graph){
  const ids=new Set(graph.nodes.map(n=>n.id))
  const edges=[...graph.edges]
  const seen=new Set(edges.map(e=>`${e.source}|${e.target}|${e.relation}`))
  ATLAS_MODULES.forEach(module=>{
    ;(MODULE_ANCHORS[module.id]||[]).forEach(target=>{
      const key=`module_${module.id}|${target}|应用`
      if(ids.has(target)&&!seen.has(key)){edges.push({source:`module_${module.id}`,target,relation:'应用'});seen.add(key)}
    })
  })
  return {...graph,edges}
}

export function mergeAtlas(remote){
  const local=buildLocalAtlas()
  if(!remote?.nodes?.length) return local
  const nodeMap=new Map(local.nodes.map(n=>[n.id,n]))
  remote.nodes.forEach(n=>nodeMap.set(n.id,{...nodeMap.get(n.id),...n}))
  const edgeMap=new Map()
  ;[...local.edges,...remote.edges].forEach(e=>edgeMap.set(`${e.source}|${e.target}|${e.relation}`,e))
  return addModuleEdges({nodes:[...nodeMap.values()],edges:[...edgeMap.values()], rules:remote.rules||{}, evidence_contract:remote.evidence_contract})
}

export const CORE_CATEGORIES=new Set(['root','yinyang','sixiang','bagua','wuxing','tiangan','dizhi','hexagram64'])
export const CATEGORY_MODULE={
  shishen:'bazi',gejv:'bazi',changsheng:'bazi',jieqi:'dayun',nayin:'bazi',shensha:'bazi',
  ziwei_star:'ziwei',ziwei_gong:'ziwei',ziwei_aux:'ziwei',qimen_star:'qimen',qimen_door:'qimen',qimen_shen:'qimen',
  liuyao_qin:'liuyao',liuyao_shen:'liuyao',feixing:'fengshui',sanyuan:'fengshui',jianchu:'dayun',huangdao:'guardian',
  siling:'yijing',xingxiu:'yijing',shengxiao:'bazi',source:'knowledge',
}

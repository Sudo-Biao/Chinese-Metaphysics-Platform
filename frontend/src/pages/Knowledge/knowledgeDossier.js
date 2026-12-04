const FRAMEWORKS = {
  基础理论:{
    position:'作为各术数共享的概念层，负责定义分类、对应、运动与转化关系。',
    steps:['辨明概念所属层次','列出成对关系与中介条件','区分静态对应与动态变化','检查是否发生层次混用','再进入具体术数模型'],
    checks:['概念定义是否一致','对应关系是否有适用语境','变化是否具备触发条件'],
    errors:['把类比关系当作因果关系','脱离时间、方位或对象谈五行生克','用单一符号覆盖完整系统'],
    applications:['四柱条件分析','卦爻取象','奇门九宫','风水理气'],
  },
  天干地支:{
    position:'承担历法编码、时空定位、五行阴阳与组合关系的基础数据层。',
    steps:['校核历法与节气边界','确定干支的阴阳五行','检查藏干与月令权重','逐项审合冲刑害','最后进入具体命局或卦局'],
    checks:['年月日时口径是否统一','节气换月是否正确','组合关系是否同时具备'],
    errors:['只见某一合冲便直接下结论','忽略月令、透干与位置','混用农历月份和节气月份'],
    applications:['八字排盘','六爻纳甲','择日历注','奇门起局'],
  },
  八卦易学:{
    position:'连接卦画结构、自然取象、义理解释与占筮应用，是易学体系的枢纽层。',
    steps:['确认经卦或重卦结构','区分上下卦与动爻','核对卦辞、爻辞和象传层级','合参卦象与占问语境','保留互卦、变卦等未决关系'],
    checks:['引文属于经还是传','卦象是否与动变对应','取象是否超出文本支持'],
    errors:['把卦名直接等同具体事件','忽略动爻和占问条件','把后世术语伪装成经文原句'],
    applications:['六爻占断','梅花易数','风水八卦','易理研究'],
  },
  星宿天文:{
    position:'呈现传统天文分区、星官、历法与术数象征之间的历史关系。',
    steps:['区分实际天区与术数象征','确认采用的时代星官体系','核对宿度与历法口径','再讨论分野或择日应用','标记历史解释与现代天文学边界'],
    checks:['星名与星官是否同层','资料所属时代是否明确','分野表是否注明传承来源'],
    errors:['把古代星官直接等同现代星座','把历史占候当成自然因果','忽略宿度体系的时代变化'],
    applications:['二十八宿择日','七政传统占星','紫微星官背景','传统历法'],
  },
  十神神煞:{
    position:'把日主与其他干支的生克、阴阳关系转译为角色与事项语义。',
    steps:['先确定日主与月令','计算十神关系','检查透藏、位置和旺衰','合参格局与组合','神煞仅作辅助复核'],
    checks:['十神是否以正确日主为基准','旺衰与位置是否合参','神煞是否存在多版本取法'],
    errors:['用一个十神定义人格全貌','神煞凌驾于格局和旺衰','把传统象义当成现实事实'],
    applications:['八字格局','六亲分析','事业财运专题','大运流年'],
  },
  四柱命理:{
    position:'综合历法、月令、日主、十神、格局、调候与运岁关系的条件推演系统。',
    steps:['历法与四柱校核','月令和日主状态','格局及用神候选','全局组合与反例检查','大运流年触发条件'],
    checks:['出生时间与历法口径','用神是否区分格局、调候等层次','结论是否同时列出反向因素'],
    errors:['只凭日主强弱给出全部结论','将调候、格局和扶抑用神混为一谈','用评分代替组合推理'],
    applications:['命局分析','职业与关系专题','健康象义边界','运岁条件分析'],
  },
  六爻占卜:{
    position:'以占题、用神、世应、月日、动变和六亲关系构成条件占断链。',
    steps:['明确占题与起卦口径','确定用神及世应','审月建日辰旺衰','检查动变、空破、冲合','最后讨论应期候选'],
    checks:['一事一占是否成立','用神选择是否有主题依据','应期是否具备病药条件'],
    errors:['脱离占题套用固定断语','只看动爻不看月日','把应期候选写成必然日期'],
    applications:['求财求官','婚姻家宅','疾病传统象义','行人失物与应期'],
  },
  奇门遁甲:{
    position:'以时间起局、九宫、三奇六仪、九星八门八神构成时空决策模型。',
    steps:['确认阴阳遁与局数','确定值符值使','定位用事主体与用神宫','合参星门神仪及旺衰','比较方位、时段与反吟伏吟'],
    checks:['起局时间和历法是否一致','用神宫是否与占题匹配','单一吉门是否被其他条件抵消'],
    errors:['见吉门便断事情必成','忽略宫位空亡、击刑入墓','把歌诀摘要冒充逐字原文'],
    applications:['时空选择','事项研判','方位比较','择时辅助'],
  },
  风水地理:{
    position:'结合现场形势、坐向、建宅时间、元运和空间使用方式分析住宅条件。',
    steps:['现场形势与测量口径','确认坐向及兼向','确定建宅或入伙时间','排理气模型并审旺衰','结合门房灶与实际使用复核'],
    checks:['坐向测量是否可靠','元运依据是否明确','理气判断是否接受现场形势校正'],
    errors:['只凭一个方位给出灾病断语','忽略建宅时间和兼向','用固定摆件替代空间诊断'],
    applications:['玄空飞星','八宅方位','阳宅三要','择日与空间规划'],
  },
  高级系统:{
    position:'汇集跨层次或独立传承的术数模型，强调口径、流派与计算链完整性。',
    steps:['识别术数流派和底本','列出输入与排盘规则','完成结构化排盘','逐层解释规则触发','与其他模型保持边界'],
    checks:['流派名称是否明确','算法与解释是否同一体系','跨体系结论是否说明转换依据'],
    errors:['拼接多个流派却不说明口径','用现代简化表替代原始规则','忽略模型自身的反例机制'],
    applications:['紫微斗数','梅花易数','大六壬','形势风水'],
  },
  实战断法:{
    position:'把基础规则组织为可复核的事项分析流程，重点呈现条件、证据和不确定性。',
    steps:['定义问题与时间范围','选择适用模型','列支持与反向条件','形成分层结论','给出验证点与复盘方法'],
    checks:['问题是否足够具体','证据是否能追溯到规则','结论是否说明未决条件'],
    errors:['以单一口诀代替完整分析','将传统象义写成现实保证','不给出验证路径和反例'],
    applications:['财富专题','感情专题','择日择时','案例复盘'],
  },
  深度专题:{
    position:'针对单一术数难点进行纵向展开，要求比概览模块更严格的来源和推演链。',
    steps:['界定专题术语','梳理历代或流派差异','建立完整规则矩阵','用正例与反例验证','标出仍待校勘的问题'],
    checks:['是否超出概览重复内容','是否补充条件矩阵','是否明确原文、转述和现代解释'],
    errors:['只是把概览内容换一种说法','罗列口诀但不解释条件','没有反例和争议说明'],
    applications:['专业研究','规则库建设','案例审计','跨流派比较'],
  },
}

function measureData(data){
  const stats={objects:0,arrays:0,items:0,fields:0,maxDepth:0,textChars:0}
  const walk=(value,depth)=>{
    stats.maxDepth=Math.max(stats.maxDepth,depth)
    if(Array.isArray(value)){stats.arrays++;stats.items+=value.length;value.forEach(v=>walk(v,depth+1));return}
    if(value&&typeof value==='object'){stats.objects++;const entries=Object.entries(value);stats.fields+=entries.length;entries.forEach(([,v])=>walk(v,depth+1));return}
    if(typeof value==='string')stats.textChars+=value.length
  }
  if(data)walk(data,0)
  return stats
}

function sharedTags(a,b){return a.tags.filter(tag=>b.tags.includes(tag)).length}

export function buildKnowledgeDossier(card,data,catalog){
  const framework=FRAMEWORKS[card.category]||FRAMEWORKS.高级系统
  const related=catalog.filter(other=>other.id!==card.id).map(other=>({other,score:(other.category===card.category?3:0)+sharedTags(card,other)+(Math.abs(other.levelNum-card.levelNum)<=1?1:0)})).filter(x=>x.score>1).sort((a,b)=>b.score-a.score).slice(0,6).map(x=>x.other)
  const prerequisites=related.filter(item=>item.levelNum<=card.levelNum).slice(0,3)
  const stats=measureData(data)
  const clauses=card.desc.split(/[：；。]/).map(s=>s.trim()).filter(Boolean)
  return {
    summary:{object:card.desc,position:framework.position,scope:`本专题围绕“${card.tags.join('、')}”组织资料；${clauses.slice(1).join('；')||'重点呈现定义、关系与应用条件'}。`},
    questions:card.tags.map(tag=>`“${tag}”在${card.title}中如何定义、何时成立、需要与哪些条件合参？`).slice(0,4),
    steps:framework.steps,
    checks:framework.checks,
    errors:framework.errors,
    applications:framework.applications,
    prerequisites,
    related,
    evidence:{catalogSource:card.source,status:'目录级来源线索',note:'专题卡片中的书名用于提示传统文献方向；逐字原文、卷次、版本和异文须在典籍精读中另行校勘。'},
    boundaries:[`本专题属于“${card.category}”知识层，不应脱离该体系的输入与前提单独使用。`,'传统象义、口诀和分类不等同于现代科学因果或现实结果保证。','遇到流派差异时，应保留版本、算法口径和反例，不以单一评分替代推理。'],
    stats,
  }
}

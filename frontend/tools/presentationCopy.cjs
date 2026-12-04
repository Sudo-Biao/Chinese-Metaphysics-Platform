// One inventory for the build and the catalogue. Only literal presentation slots:
// never handler arguments, input values, requests, user data, chart output or quotes.
const babel = require('@babel/core')
const han = /[\u3400-\u9fff]/
const ignoreTags = new Set(['svg','canvas','script','style','pre','code','blockquote','q','cite'])
const attrs = new Set(['aria-label','placeholder','title','alt'])
const compact = s => s.split('\n').map((l,i,a)=>(i?l.trimStart():l).replace(i===a.length-1?/$^/:/\s+$/,'')).filter(Boolean).join(' ')
const publicLabel = s => typeof s==='string' && han.test(s) && s.trim().length>1 && s.length<=450 &&
  !/^(?:《[^》]+》|[“「『].+[”」』])$/.test(s.trim()) && !/sk-[\w-]{12}|https?:\/\/|\$\{|[<>]/.test(s)
function scan(code,file,register,compile=false){
  const ast=babel.parseSync(code,{filename:file,configFile:false,babelrc:false,parserOpts:{plugins:['jsx']}})
  const edits=[], skip=p=>p.findParent(a=>{
    if(!a.isJSXElement())return false
    const el=a.node.openingElement
    return ignoreTags.has(el.name.name)||el.attributes.some(attr=>
      (attr.name?.name==='translate'&&attr.value?.value==='no')||(attr.name?.name==='lang'&&/^zh/.test(attr.value?.value||''))||
      (attr.name?.name==='className'&&/(?:^|\s)(?:home-hero|reader-original|classical-original)(?:$|\s)/.test(attr.value?.value||'')))
  })
  function add(value,node,type){
    if(!publicLabel(value))return
    const key=value.trim()
    if(register(key)===false)return
    const call='__baguaCopy('+JSON.stringify(value)+')'
    edits.push([node.start,node.end,type==='expr'?call:'{'+call+'}'])
  }
  function branch(node){
    if(!node)return
    if(node.type==='StringLiteral')add(node.value,node,'expr')
    if(node.type==='ConditionalExpression'){branch(node.consequent);branch(node.alternate)}
    if(node.type==='LogicalExpression')branch(node.right)
  }
  babel.traverse(ast,{
    JSXText(p){if(skip(p))return
      const el=p.parent?.openingElement
      if(!el||el.name.name==='option'&&!el.attributes.some(a=>a.name?.name==='value'))return
      add(compact(p.node.value),p.node,'jsx')
    },
    JSXAttribute(p){if(!skip(p)&&attrs.has(p.node.name?.name)&&p.node.value?.type==='StringLiteral')add(p.node.value.value,p.node.value,'jsx')},
    JSXExpressionContainer(p){
      if(!p.parentPath.isJSXElement()||skip(p))return
      const el=p.parent.openingElement,tag=el.name.name,n=p.node.expression
      if(!tag||!/^([a-z]+|h[1-6])$/.test(tag)||tag==='option'&&!el.attributes.some(a=>a.name?.name==='value'))return
      branch(n)
      if(!compile||!['MemberExpression','OptionalMemberExpression','Identifier'].includes(n.type))return
      const expr=code.slice(n.start,n.end)
      // Known UI labels on controls are not the button's callback/option value.
      if(['label','desc','status_label'].includes(n.property?.name)&&['button','option','label','span','small','strong','b','h2','h3'].includes(tag))
        edits.push([n.start,n.end,'__baguaCopy('+expr+')'])
      else if(/[\\/]pages[\\/](?:Bazi|ZiWei|QiMen|LiuYao|DateSelection|FengShui|DailyGuardian)[\\/]/.test(file)&&
        ['p','li','td','dd','div','span','small','strong','h2','h3','h4','h5','em','b'].includes(tag))
        edits.push([n.start,n.end,'<__BaguaResultValue value={'+expr+'}/>'])
    },
    ObjectProperty(p){const k=p.node.key.name, v=p.node.value
      const name=p.parentPath.parentPath?.node?.id?.name
      if(['EvidenceAnswer.jsx','EvidenceTracePanel.jsx','AgentProgress.jsx'].some(f=>file.endsWith(f))&&
        ['TITLES','SECTIONS','FACT_KINDS','STATUS','STEP','IMPLEMENTATION','COMPARISON','LABELS','STATES'].includes(name)&&v.type==='StringLiteral'&&publicLabel(v.value))
          register(v.value.trim())
      if(k==='tags'&&v.type==='ArrayExpression'&&/[\\/]Knowledge[\\/]KnowledgePage\.jsx$/.test(file))
        for(const tag of v.elements)if(tag?.type==='StringLiteral'&&publicLabel(tag.value))register(tag.value.trim())
      if(['label','desc','title','placeholder','caption','hint','subtitle'].includes(k)&&v.type==='StringLiteral'&&publicLabel(v.value))
        register(v.value.trim())
    },
    CallExpression(p){
      const n=p.node
      if(n.callee?.type==='Identifier'&&n.callee.name==='ui'){
        const words=v=>{if(!v)return
          if(v.type==='StringLiteral'&&publicLabel(v.value))register(v.value.trim())
          else if(v.type==='ConditionalExpression'){words(v.consequent);words(v.alternate)}
          else if(v.type==='LogicalExpression')words(v.right)}
        words(n.arguments[0])
      }
      if(n.callee?.type==='MemberExpression'&&n.callee.object?.name==='React'&&n.callee.property?.name==='createElement'&&
         n.arguments[0]?.type==='StringLiteral'&&!ignoreTags.has(n.arguments[0].value)&&n.arguments[0].value!=='option')
        for(const v of n.arguments.slice(2))branch(v)
    },
  })
  return edits
}
module.exports={scan,publicLabel}

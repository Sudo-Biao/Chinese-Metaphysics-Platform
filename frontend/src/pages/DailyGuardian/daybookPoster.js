import { INK, VERMILION, SEALS } from '../../utils/shareCanvasKit.js'
import { BRANCHES, dialLabels, dialMarks } from './daybookDial.js'

const W=1080, PAD=54, RIGHT=W-PAD, BODY=RIGHT-PAD
const C={paper:'#fffefb',ink:INK,body:'#35483f',muted:'#53685d',jade:'#245841',plum:'#775067',
  mist:'#eaf2ec',blush:'#f6eff2',line:'#cdd9d1',plate:'#214e3e',pale:'#e1eee4',white:'#fffef7'}
const serif='"Noto Serif SC","STZhongsong","Songti SC","SimSun",serif'
const sans='"Microsoft YaHei","PingFang SC",sans-serif'
const style=(weight,px,leading,color=C.body,face=serif)=>({font:weight+' '+px+'px '+face,px,leading,color})
const s={
  mast:style(650,24,34,C.ink),brand:style(600,16,25,C.jade),mark:style(600,23,32,C.white),
  lunar:style(600,38,54,C.ink),stem:style(600,19,30,C.ink),note:style(400,14,23,C.muted,sans),
  seal:style(600,17,24,VERMILION),motif:style(600,17,26,C.white),credit:style(400,13,21,C.pale,sans),
  title:style(600,19,30,C.jade),key:style(500,14,24,C.muted,sans),val:style(600,16,26,C.ink),
  body:style(400,16,27),activity:style(400,14.5,24),small:style(400,14,24,C.muted),count:style(400,12,19,C.muted,sans),
  yi:style(600,21,30,C.jade),ji:style(600,21,30,C.plum),
  hour:style(600,19,27,C.ink),range:style(400,13,21,C.muted,sans),god:style(500,14,23,C.body),
}
const entries=v=>Array.isArray(v)?v.filter(x=>x!=null&&String(x).trim()).map(String):[]
const join=(values,separator=' · ')=>values.filter(v=>typeof v==='string'&&v.trim()).join(separator)
const named=(name,suffix)=>name?name+suffix:''
const graphemes=typeof Intl.Segmenter==='function'?new Intl.Segmenter('zh',{granularity:'grapheme'}):null
const chars=v=>graphemes?Array.from(graphemes.segment(v),x=>x.segment):Array.from(v)

// Measure ink as well as advance: a serif's overhang must also fit its assigned column.
function extent(ctx,text) {
  const m=ctx.measureText(text), left=Math.min(0,-(m.actualBoundingBoxLeft||0))
  return {m,left,width:Math.max(m.width,m.actualBoundingBoxRight||0)-left}
}
function wrap(ctx,value,width) {
  const out=[]
  const fits=t=>extent(ctx,t).width<=width
  // Daily activity names (e.g. 安葬) stay together unless a single item exceeds the column.
  const paragraph=v=>{
    let line=''
    for(const c of chars(v)){
      if(line&&!fits(line+c)){
        const a=chars(line)
        if(a.length>1&&(/[，。；！？：、）》」』】]/u.test(c)||/[《「『（【]/u.test(a.at(-1)))){
          const carry=a.pop()
          if(fits(carry+c)){out.push(a.join(''));line=carry+c;continue}
        }
        out.push(line.trimEnd());line=''
      }
      line+=c
    }
    return line.trimEnd()
  }
  if(Array.isArray(value)){
    let line=''
    for(const item of value){
      if(line&&fits(line+'　'+item)){line+='　'+item;continue}
      if(line)out.push(line)
      line=fits(item)?item:paragraph(item)
    }
    if(line)out.push(line)
  }else{
    for(const v of String(value).replace(/\r\n?/g,'\n').split('\n'))out.push(paragraph(v))
  }
  return out
}

// Compose once, then paint these same coordinates. No second height estimate,
// clipped paragraphs or separate portrait/text versions of the whole report.
export function layoutDaybookPoster(ctx,d,hasPortrait=false,{ui=v=>v,locale='zh-CN',derivatives={},notice=''}={}){
  const ops=[]
  ctx.textAlign='left';ctx.textBaseline='alphabetic'
  function box(x,y,w,h,fill,stroke){const r={kind:'box',x,y,w,h,fill,stroke};ops.push(r);return r}
  function rule(x,y,w){ops.push({kind:'rule',x,y,w})}
  function text(role,value,x,y,w,t=s.body,align='left'){
    if(value==null||value===''||(Array.isArray(value)&&!value.length))return y
    if(['mast','brand','motif-credit','spirit-title','activity-label','hours-missing','hours-scope','source'].includes(role))value=ui(value)
    ctx.font=t.font
    for(const line of wrap(ctx,value,w)){
      if(!line){y+=t.leading;continue}
      const {m,left,width}=extent(ctx,line)
      const asc=m.actualBoundingBoxAscent??t.px, desc=m.actualBoundingBoxDescent??t.px*.25
      const h=Math.max(t.leading,Math.ceil(asc+desc)+4)
      const offset=align==='center'?(w-width)/2:align==='right'?w-width:0
      ops.push({kind:'text',role,value:line,font:t.font,color:t.color,x:x+offset-left,baseline:y+(h-asc-desc)/2+asc})
      y+=h
    }
    return y
  }
  function title(role,value,y){
    value=ui(value)
    const bottom=text(role,value,PAD,y,BODY,s.title)
    ctx.font=s.title.font
    const x=PAD+extent(ctx,value).width+16
    if(x<RIGHT)rule(x,(bottom+y)/2,RIGHT-x)
    return bottom+10
  }
  const date=new Date(d.date+'T12:00:00Z')
  const meta=locale==='zh-CN'||!Number.isFinite(date.getTime())?join([d.date,d.weekday],'　'):
    new Intl.DateTimeFormat(locale,{dateStyle:'full',timeZone:'UTC'}).format(date)
  const stamp=SEALS.zhusha
  box(PAD,25,42,42,stamp.bg);box(PAD+4,29,34,34,null,'#e8b4a9')
  text('mast-mark','守',PAD,30,42,s.mark,'center')
  const head=text('mast','每日守护',PAD+56,28,BODY-270,s.mast)
  const brand=text('brand','八卦推演',RIGHT-186,33,186,s.brand,'right')
  let y=Math.max(67,head,brand)+20

  const hasPlate=hasPortrait||BRANCHES.includes(d.day_zhi)||!!d.ruishou
  const plateW=238,px=RIGHT-plateW,leadX=PAD+22,leadW=(hasPlate?px:RIGHT)-leadX-24
  const hero=box(PAD,y,BODY,0,C.mist),plate=hasPlate?box(px,y,plateW,0,C.plate):null
  let l=text('solar',meta,leadX,y+17,leadW,s.note)
  l=text('lunar',d.lunar||'农历未载',leadX,l+2,leadW,s.lunar)
  l=text('stems',join([named(d.year_gz,'年'),named(d.month_gz,'月'),named(d.day_gz,'日')],'　'),leadX,l+2,leadW,s.stem)
  l=text('nayin',join([d.nayin?.year,d.nayin?.month,d.nayin?.day]),leadX,l+1,leadW,s.small)
  const assessment=d.assessment||{}
  if(assessment.label||assessment.statement){
    l+=12
    const label=String(assessment.label||'')
    const sealW=64, hasLabel=!!label
    if(hasLabel){
      const seal=box(leadX,l,sealW,0,C.paper,VERMILION)
      const a=chars(label)
      // A four-character seal is two centred lines, with real internal margins.
      const words=a.length===4?a.slice(0,2).join('')+'\n'+a.slice(2).join(''):label
      const last=text('judgment-seal',words,leadX+7,l+7,sealW-14,s.seal,'center')
      seal.h=Math.max(sealW,last+7-l)
      const answer=text('assessment',derivatives[assessment.statement]||assessment.statement,leadX+sealW+14,l+4,leadW-sealW-14,s.note)
      l=Math.max(l+seal.h,answer)
    }else l=text('assessment',derivatives[assessment.statement]||assessment.statement,leadX,l,leadW,s.note)
  }
  let r=y
  if(hasPlate){
    const a=116,top=y+15
    if(hasPortrait||BRANCHES.includes(d.day_zhi)){
      ops.push({kind:hasPortrait?'portrait':'dial',x:px+(plateW-a)/2,y:top,size:a,branch:d.day_zhi})
      r=top+a+6
    }else r=top
    r=text('motif',d.ruishou,px+12,r,plateW-24,s.motif,'center')
    if(d.ruishou)r=text('motif-credit','项目编辑意象',px+12,r,plateW-24,s.credit,'center')
  }
  const end=Math.max(l+18,r+14)
  hero.h=end-y;if(plate)plate.h=hero.h
  y=end+12
  const caption=d.caption?.text||d.poem
  if(caption)y=text('caption','「'+caption+'」　'+(d.caption?.source||'项目题签'),PAD,y,BODY,s.small)
  y=title('facts-title','今日纪要',y+15)
  const col=Math.floor((BODY-32)*.54),rx=PAD+col+32,rw=RIGHT-rx
  const term=d.jieqi||{}
  const from=term.prev?join([term.prev.name,term.prev.date],' '):''
  const to=term.next?join([term.next.name,term.next.date],' '):''
  const termText=join([term.current&&('当日交节：'+term.current),join([from,to],'　/　')],'　')
  const facts=[
    ['节气',termText],['建除倾向',join([named(d.officer?.name,'日'),d.officer?.nature])],
    ['天神',join([d.tianshen?.name,d.tianshen?.type,d.tianshen?.luck])],
    ['星宿',join([named(d.xingxiu?.name,'宿'),d.xingxiu?.luck])],
    ['冲与空亡',join([d.chong&&'冲'+d.chong,d.xunkong&&'空亡：'+d.xunkong],'　')],
  ]
  ctx.font=s.key.font
  const keyW=Math.min(col*.43,Math.ceil(Math.max(...facts.map(([k])=>extent(ctx,ui(k)).width))))
  let fl=y,fr=y
  for(const [k,v] of facts){
    const stop=text('fact-key',ui(k),PAD,fl,keyW+2,s.key)
    fl=Math.max(stop,text('fact-value',v||'未载',PAD+keyW+17,fl,col-keyW-17,s.val))+5
  }
  for(const [k,v] of [['吉神',d.jishen],['凶煞',d.xiongsha]]){
    fr=text('spirit-title',k,rx,fr,rw,s.val)
    fr=text('spirits',entries(v).length?entries(v):'未载',rx,fr+2,rw)+10
  }
  y=Math.max(fl,fr)+5
  const dirs=Object.entries(d.positions||{}).filter(([,v])=>v).map(([k,v])=>k+'：'+v)
  if(dirs.length)y=text('directions',dirs,PAD,y,BODY,s.small)
  if(d.pengzu)y=text('pengzu','彭祖：'+d.pengzu,PAD,y+3,BODY,s.small)

  y=title('activities-title','宜忌提要',y+18)
  const half=(BODY-16)/2
  const cards=[['宜',d.yi,C.mist,s.yi],['忌',d.ji,C.blush,s.ji]].map(([lab,v,fill,t],i)=>{
    const x=PAD+i*(half+16),panel=box(x,y,half,0,fill)
    const a=entries(v)
    let bottom=text('activity-label',lab,x+14,y+10,half-108,t)
    if(Array.isArray(v))bottom=Math.max(bottom,text('activity-count',a.length+' '+ui('项'),x+half-88,y+15,74,s.count,'right'))
    bottom=text('activities',a.length?a.map(v=>ui(v)):ui('未载'),x+14,bottom+5,half-28,s.activity)
    return {panel,bottom:bottom+12}
  })
  const endCards=Math.max(...cards.map(c=>c.bottom));for(const c of cards)c.panel.h=endCards-y
  y=title('hours-title','十二时辰',endCards+17)
  const hours=Array.isArray(d.hours)?d.hours:[], gap=10,cw=(BODY-5*gap)/6
  for(let start=0;start<hours.length;start+=6){
    const rowTop=y
    const ends=hours.slice(start,start+6).map((h,i)=>{
      const x=PAD+i*(cw+gap),type={...s.god,color:h.luck==='吉'?C.jade:h.luck==='凶'?C.plum:C.muted}
      rule(x,rowTop,cw)
      let b=text('hour-branch',h.shichen||'未载',x+3,rowTop+7,cw-6,s.hour,'center')
      b=text('hour-range',h.hours||'未载',x+3,b,cw-6,s.range,'center')
      b=text('hour-stems',h.ganzhi||'未载',x+3,b,cw-6,s.small,'center')
      return text('hour-spirit',join([h.tianshen,h.luck])||'未决',x+3,b+1,cw-6,type,'center')
    })
    // Tallest last line plus a gutter. The next rule never shares its baseline.
    y=Math.max(...ends)+13
  }
  if(!hours.length)y=text('hours-missing','本日未载时辰记录。',PAD,y,BODY,s.note)
  y=text('hours-scope','时神的吉凶与时宜、时忌分列，不替代具体用事。',PAD,y,BODY,s.small)
  for(const [label,value] of [[locale==='zh-CN'?named(d.officer?.name,'日 · 建除条文白话'):join([d.officer?.name,ui('现代白话')]),derivatives[d.officer?.detail]||d.officer?.detail],[locale==='zh-CN'?named(d.xingxiu?.name,'宿 · 歌诀'):join([d.xingxiu?.name,ui('宿歌诀')]),d.xingxiu?.song]]){
    if(!value)continue
    y=title('reading-title',label||'日课附记',y+16)
    y=text('reading',value,PAD,y,BODY)
  }
  rule(PAD,y+17,BODY);y+=28
  if(d.provenance?.network_used===false)y=text('source','项目内历法与规则 · 运行时未调用网络数据',PAD,y,BODY,s.note,'center')
  if(notice)y=text('translation-notice',ui(notice),PAD,y+3,BODY,s.note,'center')
  y=text('footer',join([d.date,ui('日课节选'),ui('完整条件请查看日课原页')]),PAD,y+2,BODY,s.small,'center')
  return {width:W,height:Math.ceil(y+24),ops}
}

function paintDial(x,o){
  x.save();x.translate(o.x,o.y);x.scale(o.size/160,o.size/160)
  const circle=(a,b,r,fill)=>{x.beginPath();x.arc(a,b,r,0,Math.PI*2);if(fill){x.fillStyle=fill;x.fill()}else x.stroke()}
  x.strokeStyle='#a7cbbb';x.lineWidth=.8
  for(const r of [76,66,40])circle(80,80,r)
  for(const {start,end} of dialMarks){x.beginPath();x.moveTo(...start);x.lineTo(...end);x.stroke()}
  x.textAlign='center';x.textBaseline='middle';x.font='500 10px '+serif
  for(const {branch,at,pointer} of dialLabels){
    const selected=branch===o.branch
    if(selected){circle(...at,9,C.pale);circle(...pointer,2,'#f0bb93')}
    x.fillStyle=selected?C.plate:C.pale;x.fillText(branch,...at)
  }
  x.fillStyle=C.white;x.font='500 36px '+serif;x.fillText(o.branch,80,73)
  x.fillStyle=C.pale;x.font='500 8px '+sans;x.fillText('日支',80,98)
  x.restore()
}
export function renderDaybookPoster(d,portrait=null,options) {
  const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d')
  if(!ctx)throw Error('日课分享画布不可用')
  if(options?.locale==='ar-SA')ctx.direction='rtl'
  const plan=layoutDaybookPoster(ctx,d,!!portrait,options),ratio=2
  canvas.width=plan.width*ratio;canvas.height=plan.height*ratio
  ctx.scale(ratio,ratio);ctx.fillStyle=C.paper;ctx.fillRect(0,0,plan.width,plan.height)
  if(options?.locale==='ar-SA')ctx.direction='rtl'
  ctx.textAlign='left';ctx.textBaseline='alphabetic'
  for(const o of plan.ops){
    if(o.kind==='text'){ctx.fillStyle=o.color;ctx.font=o.font;ctx.fillText(o.value,o.x,o.baseline)}
    else if(o.kind==='rule'){ctx.fillStyle=C.line;ctx.fillRect(o.x,o.y,o.w,1)}
    else if(o.kind==='box'){
      if(o.fill){ctx.fillStyle=o.fill;ctx.fillRect(o.x,o.y,o.w,o.h)}
      if(o.stroke){ctx.strokeStyle=o.stroke;ctx.lineWidth=1;ctx.strokeRect(o.x+.5,o.y+.5,o.w-1,o.h-1)}
    }else if(o.kind==='dial')paintDial(ctx,o)
    else if(o.kind==='portrait'){
      const k=Math.min(o.size/portrait.naturalWidth,o.size/portrait.naturalHeight)
      const w=k*portrait.naturalWidth,h=k*portrait.naturalHeight
      ctx.drawImage(portrait,o.x+(o.size-w)/2,o.y+(o.size-h)/2,w,h)
    }
  }
  return canvas
}

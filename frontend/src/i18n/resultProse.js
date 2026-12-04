// Display permission is based on the engine field, not on guessing from the DOM.
// The original result object is never changed; excluded subtrees are never sent.
const original=/(^|_)(?:sources?|citations?|quotes?|original|wenyan|passages?|poem|song|classics?|classical|verse|evidence|witnesses|verification|audit|facts?|inputs?|params|parameters|user|profile|birth|request|question|saved|history|notes|memo|raw|replay|context_payload)(?:_|$)/i
const prose=/^(?:brief|paragraphs?|summary|summaries|note|notes|description|desc|explanation|plain|plain_text|modern|meaning|interpretation|analysis|assessment|statement|guidance|advice|reason|reasons|coverage|detail|conditions?|limitations?|judgment|conclusion|reading|next_step|implication|rationale|scope_note|method_note|boundary_note|recommendation|takeaway|application|resolution)$/i
export function resultProse(data){
  const allowed=new Set(), visited=new WeakSet()
  const verbatim=new Set()
  function visit(v,key='',path='',direct=false){
    if(typeof v==='string'){
      if((direct||prose.test(key)||key==='text'&&/(reading_sections|explanations|interpretations)/.test(path))&&
         v.length>=4&&v.length<=3600&&/[\u3400-\u9fff]/.test(v)&&!/^\s*(?:>|(?:《[^》]*》|「[^」]*」|“[^”]*”|『[^』]*』)[。！]?\s*$)/.test(v)&&
         !/(?:https?:\/\/|[\w.+-]+@[\w.-]+\.[a-z]{2,}|⟦LOCK_)/i.test(v)) allowed.add(v)
      return
    }
    if(!v||typeof v!=='object'||visited.has(v))return
    visited.add(v)
    if(Array.isArray(v)){v.forEach(x=>visit(x,key,path,direct));return}
    for(const [k,child] of Object.entries(v)){
      // The hexagram-data schema calls the original 卦辞 "judgment". Its 白话
      // is the neighbouring "interpretation". Do not translate even if repeated.
      if(['judgment','image','guaci','yaoci','tuan','xiang'].includes(k)&&typeof child==='string'){verbatim.add(child);continue}
      if(original.test(k)||/(?:^|_)(?:id|ids|token|name|username|contact|address|password|key|phone)(?:_|$)/i.test(k))continue
      visit(child,k,path+'.'+k,k==='title'&&path.includes('.natal_report.sections'))
    }
  }
  visit(data);for(const q of verbatim)allowed.delete(q);return allowed
}

// One bounded queue per result/locale. Only mounted, requested commentary is
// sent; successful translations stay in memory and die with this result view.
export function resultQueue(allowed,locale,request){
  const states=new Map(),listeners=new Set(),queue=new Set(),controllers=new Set()
  let live=true,timer,failed=false,partial=false
  const single=new Set()
  const emit=()=>{for(const fn of listeners)fn()}
  const schedule=()=>{if(live&&!timer)timer=setTimeout(flush,30)}
  async function flush(){
    timer=null
    if(!live||controllers.size>=2||!queue.size||failed)return
    const batch=[];let chars=0
    for(const t of queue){if((batch.length&&single.has(t))||batch.length>=24||chars+t.length>4000)break
      batch.push(t);queue.delete(t);chars+=t.length;if(single.has(t))break}
    if(!batch.length)return
    const ctl=new AbortController();controllers.add(ctl)
    if(queue.size)schedule()
    try{
      const rows=await request(batch,locale,ctl.signal)
      if(!Array.isArray(rows)||rows.length!==batch.length||rows.some(x=>typeof x!=='string'||!x.trim()))throw Error('invalid result translation')
      if(live&&!ctl.signal.aborted)batch.forEach((t,i)=>states.set(t,{state:'ready',text:rows[i]}))
    }catch(error){
      if(live&&!ctl.signal.aborted){
        if(error.integrity && batch.length>1){for(const t of batch){single.add(t);queue.add(t)}}
        else if(error.integrity){partial=true;states.set(batch[0],{state:'error'})}
        else{failed=true;for(const t of [...batch,...queue])states.set(t,{state:'error'});queue.clear()}
      }
    }finally{controllers.delete(ctl);if(live){emit();if(queue.size&&!failed)schedule()}}
  }
  return {allowed,locale,read:t=>states.get(t),failed:()=>failed||partial,
    subscribe(fn){listeners.add(fn);return ()=>listeners.delete(fn)},
    watch(t){if(!live||!allowed.has(t)||states.has(t))return
      states.set(t,{state:failed?'error':'pending'});if(!failed){queue.add(t);schedule()}emit()},
    retry(){failed=false;partial=false;for(const [t,v] of states)if(v.state==='error'){states.set(t,{state:'pending'});queue.add(t)}emit();schedule()},
    start(){live=true},
    dispose(){live=false;clearTimeout(timer);timer=null;queue.clear();for(const c of controllers)c.abort()
      for(const [t,v] of states)if(v.state==='pending')states.delete(t)},
  }
}

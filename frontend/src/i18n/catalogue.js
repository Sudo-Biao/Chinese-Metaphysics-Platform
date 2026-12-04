// One bundled dictionary at a time. UI copy never needs an external service.
const packs=new Map(), inflight=new Map(), listeners=new Set(), failures=new Set()
const supported=new Set(['zh-TW','en-US','ja-JP','ko-KR','es-ES','fr-FR','de-DE','pt-BR','ru-RU','ar-SA','hi-IN'])
export const catalogueReady=code=>!supported.has(code)||packs.has(code)
export const catalogueFailed=code=>failures.has(code)
export const subscribeCatalogue=fn=>{listeners.add(fn);return ()=>listeners.delete(fn)}
export function prepareCatalogue(code){
  if(catalogueReady(code))return Promise.resolve()
  if(!inflight.has(code))inflight.set(code,import(`./catalogues/${code}.json`).then(pkg=>{
    packs.set(code,pkg.default);failures.delete(code);for(const notify of listeners)notify()
  }).catch(error=>{failures.add(code);for(const notify of listeners)notify();throw error}).finally(()=>inflight.delete(code)))
  return inflight.get(code)
}
export function catalogueText(code,text){
  if(typeof text!=='string'||!supported.has(code))return undefined
  const key=text.trim(),pack=packs.get(code)
  return pack && Object.hasOwn(pack,key) ? text.replace(key,()=>pack[key]) : undefined
}

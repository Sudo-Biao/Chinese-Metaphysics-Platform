import { useEffect,useSyncExternalStore } from 'react'
import { catalogueReady,prepareCatalogue,subscribeCatalogue } from './catalogue.js'
export function useCatalogue(code){
  const ready=useSyncExternalStore(subscribeCatalogue,()=>catalogueReady(code),()=>catalogueReady(code))
  useEffect(()=>{if(!ready)prepareCatalogue(code).catch(()=>{})},[code,ready])
  return ready
}

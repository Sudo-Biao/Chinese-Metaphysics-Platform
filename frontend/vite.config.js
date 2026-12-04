import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { createRequire } from 'node:module'
import path from 'node:path'
const presentation=createRequire(import.meta.url)(path.join(import.meta.dirname,'tools','presentationCopy.cjs'))

function presentationLabels(){
  return {name:'bagua-presentation-labels',enforce:'pre',transform(code,id){
    if(!/\/src\/(?:App\.jsx|(?:components|pages)\/.+\.jsx)$/.test(id.replaceAll('\\','/')))return
    const edits=presentation.scan(code,id,()=>true,true)
    if(!edits.length)return
    let out=code
    for(const [a,b,value] of edits.sort((x,y)=>y[0]-x[0]))out=out.slice(0,a)+value+out.slice(b)
    const prefix=(edits.some(e=>e[2].includes('__baguaCopy('))?"import {displayCopy as __baguaCopy} from '/src/i18n/displayCopy.js';\n":"")+
      (edits.some(e=>e[2].includes('__BaguaResultValue'))?"import {ResultValue as __BaguaResultValue} from '/src/i18n/ResultLanguage.jsx';\n":"")
    return {code:prefix+out,map:null}
  }}
}

export default defineConfig({
  plugins: [presentationLabels(),react()],
  server: {
    port: 5173,
    // Dev proxy — forwards API calls to the FastAPI backend
    proxy: {
      '/api': { target: 'http://localhost:8888', changeOrigin: true },
      '/health': { target: 'http://localhost:8888', changeOrigin: true },
    },
  },
  build: {
    outDir: 'dist',
    cssMinify: false,
    // Three.js is isolated behind the lazy-loaded 易经可视化 route (131 kB gzip).
    chunkSizeWarningLimit: 550,
    rollupOptions: {
      output: {
        manualChunks: (id) => {
          if (id.includes('node_modules/react') || id.includes('node_modules/react-dom')) return 'vendor'
          if (id.includes('zustand')) return 'state'
          if (id.includes('node_modules/three')) return 'three'
        },
      },
    },
  },
})

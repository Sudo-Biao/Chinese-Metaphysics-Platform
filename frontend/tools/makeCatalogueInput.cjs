const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm')
const {scan}=require('./presentationCopy.cjs')
const root=path.resolve(__dirname,'../src'), read=name=>fs.readFileSync(path.join(root,'i18n',name+'.js'),'utf8')
const {zh,en,english,native,order,copy,sanqingHant}=vm.runInNewContext(
  ['sanqing','workbenchCopy','daily','index'].map(k=>read(k).replace(/^import [^\n]*$/gm,'').replace(/^export \{[^\n]*$/gm,'').replace(/^export /gm,'')).join('\n')
  +'\n;({zh,en,english,native,order,copy,sanqingHant})',Object.create(null))
const rows=new Map()
function add(word,translation,overrides={}){
  if(typeof word!=='string'||!word.trim())return
  const row=rows.get(word)||{source:word,known:{}}
  if(translation) row.known['en-US']=translation
  for(const [k,v] of Object.entries(overrides))if(v)row.known[k]=v
  rows.set(word,row)
}
for(const [k,v] of Object.entries(zh))add(v,en[k],{'zh-TW':sanqingHant[k]})
for(const [v,en] of Object.entries(english))add(v,en)
for(const [v,vals] of Object.entries(native))add(v,null,Object.fromEntries(order.map((l,i)=>[l,vals[i]])))
for(const [v,[tw,en]] of Object.entries(copy))add(v,en,{'zh-TW':tw})
const extra=fs.readFileSync(path.join(__dirname,'extraPresentationCopy.txt'),'utf8').trim().split(/\r?\n/)
for(const item of extra){const [v,en]=item.split('|');add(v,en)}
for(const term of fs.readFileSync(path.join(__dirname,'almanacTerms.txt'),'utf8').trim().split(/\s+/))add(term)
function walk(dir){for(const e of fs.readdirSync(dir,{withFileTypes:true})){
  const file=path.join(dir,e.name)
  if(e.isDirectory()){walk(file);continue}
  if(!file.endsWith('.jsx'))continue
  scan(fs.readFileSync(file,'utf8'),file,k=>{add(k);return false})
}}
walk(path.join(root,'pages'));walk(path.join(root,'components'));scan(fs.readFileSync(path.join(root,'App.jsx'),'utf8'),'App.jsx',k=>{add(k);return false})
process.stdout.write(JSON.stringify([...rows.values()]))

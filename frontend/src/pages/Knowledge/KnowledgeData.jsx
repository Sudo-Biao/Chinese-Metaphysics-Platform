import React, { useState } from 'react'
import StructuredValue from '../../components/UI/StructuredValue'
import './KnowledgeData.css'

export function KnowledgeItem({ item, title, path = '$' }) {
  return <article className="knowledge-reading-item">{title && <h3>{title}</h3>}<StructuredValue value={item} path={path} verbatim /></article>
}

/** All supplied fields survive. Pagination is explicit and never a truncation. */
export default function KnowledgeData({ data, card = {}, pageSize = 16 }) {
  const [visible, setVisible] = useState(pageSize)
  if (data == null) return null
  const items = Array.isArray(data) ? data : Array.isArray(data.gua_list) ? data.gua_list : null
  const itemKey = Array.isArray(data) ? '$' : '$.gua_list'
  if (items) return <>
    {!Array.isArray(data) && <StructuredValue value={Object.fromEntries(Object.entries(data).filter(([key])=>key!=='gua_list'))} verbatim />}
    <div className="knowledge-reading-list">{items.slice(0,visible).map((item,index) => <KnowledgeItem key={index} item={item} path={`${itemKey}[${index}]`} />)}</div>
    {visible < items.length && <button className="btn" onClick={()=>setVisible(n=>n+pageSize)}>继续展开 · 已显示 {visible} / {items.length}</button>}
  </>
  if (data.xiangyi && card.id === 'bagua_xiangyi') return <>
    <div className="knowledge-reading-list">{Object.entries(data.xiangyi).map(([gua,info]) => <KnowledgeItem key={gua} title={`${info.符号 || ''} ${gua}卦`} item={info} path={`$.xiangyi.${gua}`} />)}</div>
    <StructuredValue value={Object.fromEntries(Object.entries(data).filter(([key])=>key!=='xiangyi'))} verbatim />
  </>
  return <StructuredValue value={data} verbatim />
}

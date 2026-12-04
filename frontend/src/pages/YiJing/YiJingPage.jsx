import { useUiCopy } from '../../i18n/useUiCopy'
import React, { useEffect, useMemo, useRef, useState } from 'react'
import { knowledgeApi } from '../../api/client'
import AiInterpretPanel from '../../components/UI/AiInterpretPanel'
import SectionInterpretation from '../../components/UI/SectionInterpretation'
import { ATLAS_MODULES, buildLocalAtlas, mergeAtlas } from './knowledgeAtlas'
import { createAtlasScene } from './atlasScene'
import { ATLAS_CLUSTERS, clusterId, graphForView } from './atlasLayout'
import { adjacentRelations, atlasConsultation, endpointName, nodeType, openingNode, readAtlasNode } from './atlasReading'
import AtlasRuleEvidence from './AtlasRuleEvidence'
import './YiJingPage.css'

const colorFor=n=>ATLAS_CLUSTERS.find(c=>c.id===clusterId(n))?.color

function ScopeButtons({view,changeView}) {
  return <div className="atlas-module-filters" role="group" aria-label="按功能模块筛选">
    {ATLAS_MODULES.map(m=><button type="button" key={m.id} aria-pressed={view===m.id} onClick={()=>changeView(m.id)}>
      <i aria-hidden="true" style={{background:colorFor({id:'module_'+m.id,category:'module'})}}/>{m.label}</button>)}
  </div>
}

function RelationRows({rows,chooseNode}) {
  return <ul className="atlas-relations">{rows.map(r=><li key={r.key}>
    <button type="button" data-related-id={r.node.id} data-relation={r.relation}
      aria-label={r.relation+'：'+endpointName(r.node)+'，查看此节点'} onClick={()=>chooseNode(r.node)}>
      <span>{r.part?r.relation:r.outgoing?'指向 · '+r.relation:'来自 · '+r.relation}</span><strong>{endpointName(r.node)}</strong>
    </button></li>)}</ul>
}

function Detail({node,reading,related,rules,consultation,chooseNode,clearSelection,detailRef}) {
  const [readingOpen,setReadingOpen]=useState(false)
  const parts=related.filter(r=>r.part)
  const visible=parts.length?parts:related.slice(0,3)
  const rest=parts.length?related.filter(r=>!r.part):related.slice(3)
  const conditioned=related.filter(r=>r.edge.premises?.length)
  return <aside className="atlas-detail-card" id="atlas-selected-detail" tabIndex={-1} ref={detailRef} aria-label="节点详情" data-node-id={node.id}>
    <div className="atlas-detail-heading"><span>所选节点 · {reading.eyebrow}</span><button type="button" className="atlas-dismiss" onClick={clearSelection} aria-label="关闭节点详情">×</button></div>
    <h2>{reading.title}</h2>
    {reading.subtitle&&<p className="atlas-node-subtitle">{reading.subtitle}</p>}
    <div className="atlas-relation-group">
      {visible.length?<RelationRows rows={visible} chooseNode={chooseNode}/>:<p className="atlas-no-relations">当前数据中暂无直接关系。</p>}
      {rest.length>0&&<details className="atlas-more-relations"><summary>其余 {rest.length} 条直接关系</summary><RelationRows rows={rest} chooseNode={chooseNode}/></details>}
    </div>
    <AtlasRuleEvidence node={node} rules={rules} note={reading.boundary}/>
    <button className="atlas-reading-toggle" type="button" aria-controls="atlas-node-reading" aria-expanded={readingOpen}
      onClick={()=>setReadingOpen(v=>!v)}>{readingOpen?'收起节点解读':'解读这个节点'}</button>
    {readingOpen&&<section id="atlas-node-reading" className="atlas-reading-result" aria-label="节点解读">
      <h3>怎样读这组关系？</h3><p>{reading.plain}</p>
      {reading.notes.length>0&&<details open><summary>节点资料</summary><dl>{reading.notes.map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
        <p>以上为项目节点资料，不是已经逐字校勘的底本引文。</p></details>}
      {conditioned.length>0&&<details><summary>关系成立的前提</summary>{conditioned.map(r=><div key={r.key}><strong>{r.relation} · {endpointName(r.node)}</strong><p>{r.edge.premises.join('；')}。</p></div>)}</details>}
      <SectionInterpretation module="yijing" data={consultation.data} title={endpointName(node)+'的义理与相关概念'} extraContext={consultation.nodeContext}/>
    </section>}
    {node.route&&<a className="atlas-enter" href={node.route}>进入{node.label}模块</a>}
  </aside>
}

export default function YiJingPage() {
  const ui=useUiCopy()

  const mountRef=useRef(null), sceneRef=useRef(null), densityRef=useRef(false), viewRef=useRef('full')
  // undefined = initial reading from the connected dataset, null = user explicitly cleared.
  const intent=useRef(undefined), detailRef=useRef(null)
  const [graph,setGraph]=useState(buildLocalAtlas),[view,setView]=useState('full'),[chosenId,setChosenId]=useState(undefined)
  const [query,setQuery]=useState(''),[denseLabels,setDenseLabels]=useState(false),[zoom,setZoom]=useState(100)
  const [sceneError,setSceneError]=useState(''),[displayMode,setDisplayMode]=useState('graph')
  const [reload,setReload]=useState(0),[syncState,setSyncState]=useState('loading')
  const [searchIndex,setSearchIndex]=useState(0),[listLimit,setListLimit]=useState(60)
  const listMode=displayMode==='list'||!!sceneError
  const defaultNode=useMemo(()=>openingNode(graph),[graph])
  const selected=useMemo(()=>chosenId===undefined?defaultNode:graph.nodes.find(n=>n.id===chosenId)||null,[graph,chosenId,defaultNode])
  const scopedGraph=useMemo(()=>graphForView(graph,view),[graph,view])
  const related=useMemo(()=>adjacentRelations(graph,selected),[graph,selected])
  const reading=useMemo(()=>readAtlasNode(selected,related),[selected,related])
  const viewLabel=view==='foundation'?'基础关系':view==='full'?'全部知识':ATLAS_MODULES.find(m=>m.id===view)?.label
  const consultation=useMemo(()=>atlasConsultation(graph,scopedGraph,viewLabel,selected,related),[graph,scopedGraph,viewLabel,selected,related])
  function remember(id){intent.current=id;setChosenId(id)}
  const retrySync=()=>{setSyncState('loading');setReload(v=>v+1)}

  useEffect(()=>{
    let live=true
    knowledgeApi.graph().then(remote=>{
      if(!live)return
      if(!Array.isArray(remote?.nodes)||!remote.nodes.length||!Array.isArray(remote?.edges)){setSyncState('offline');return}
      setGraph(mergeAtlas(remote));setSyncState('ready')
    }).catch(()=>{if(live)setSyncState('offline')})
    return()=>{live=false}
  },[reload])

  useEffect(()=>{
    if(displayMode==='list')return
    let scene
    try{
      scene=createAtlasScene({
        mount:mountRef.current,graph,initialView:viewRef.current,initialNodeId:intent.current===undefined?defaultNode?.id:intent.current,
        onSelect:(node,scope)=>{remember(node?.id||null);setView(scope);viewRef.current=scope},onZoom:setZoom,
      })
      sceneRef.current=scene;scene.setLabelDensity(densityRef.current)
    }catch{
      // Functionality remains available in the text list, including evidence and search.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setSceneError('图形暂不可用，已切换为关系清单。仍可搜索、阅读节点与直接关联。')
    }
    return()=>{scene?.dispose();sceneRef.current=null}
  },[graph,defaultNode,displayMode,reload])

  const results=useMemo(()=>{
    const q=query.trim().toLowerCase()
    if(!q)return []
    // Exact display names come first. Qualifiers distinguish a trigram from a
    // hexagram without pretending equally named nodes are the same entity.
    const matches=graph.nodes.filter(n=>[n.label,endpointName(n),n.desc,n.nature,n.symbol].filter(Boolean).join(' ').toLowerCase().includes(q))
    return matches.sort((a,b)=>Number(b.label===q || endpointName(b)===q)-Number(a.label===q || endpointName(a)===q)).slice(0,12)
  },[graph,query])
  function chooseNode(node){
    setQuery('')
    if(sceneRef.current&&!listMode)sceneRef.current.selectNode(node)
    else{
      if(!scopedGraph.nodes.some(n=>n.id===node.id)){viewRef.current='full';setView('full')}
      remember(node.id)
    }
  }
  function changeView(id){viewRef.current=id;setView(id);remember(null);setListLimit(60);setQuery('');sceneRef.current?.applyView(id)}
  function clearSelection(){remember(null);sceneRef.current?.reset()}
  function toggleMode(){
    setSceneError('');setDisplayMode(listMode?'graph':'list')
    if(sceneError)retrySync()
  }
  return <article className="knowledge-atlas-page" aria-labelledby="atlas-title"><div className="atlas-folio">
    <header className="atlas-toolbar">
      <div className="atlas-heading"><h1 id="atlas-title">{ui("易学知识图谱")}</h1><p role="status">{graph.nodes.length} 个节点　／　{graph.edges.length} 条关系
        {syncState!=='ready'&&<small>　{syncState==='loading'?'正在同步':'本地核心图谱'}{syncState==='offline'&&<button className="atlas-retry" type="button" onClick={retrySync}>重试同步</button>}</small>}</p></div>
      <div className="atlas-search">
        <input aria-label={ui("搜索知识节点")} role="combobox" aria-autocomplete="list" aria-controls={query.trim()?'atlas-search-options':undefined} aria-expanded={!!query.trim()}
          aria-activedescendant={query.trim()&&results[searchIndex]?'atlas-result-'+searchIndex:undefined}
          placeholder={ui("搜索知识节点…")} value={query} onChange={e=>{setQuery(e.target.value);setSearchIndex(0)}}
          onKeyDown={e=>{
            if(e.nativeEvent.isComposing)return
            if(e.key==='Escape')setQuery('')
            if((e.key==='ArrowDown'||e.key==='ArrowUp')&&results.length){e.preventDefault();setSearchIndex(i=>(i+(e.key==='ArrowDown'?1:-1)+results.length)%results.length)}
            if(e.key==='Enter'&&results[searchIndex]){e.preventDefault();chooseNode(results[searchIndex])}
          }}/>
        {query&&<button type="button" className="atlas-clear" aria-label={ui("清空搜索")} onClick={()=>setQuery('')}>×</button>}
        {query.trim()&&<div className="atlas-search-results" id="atlas-search-options" role="listbox" aria-label="匹配节点">
          {results.length?results.map((node,i)=><button type="button" role="option" id={'atlas-result-'+i} key={node.id} aria-selected={i===searchIndex} tabIndex={-1} onClick={()=>chooseNode(node)}>
            <b>{endpointName(node)}</b><small>{nodeType(node)}</small></button>):<p role="status">没有找到匹配的节点</p>}</div>}
      </div>
      <button type="button" className="atlas-mode-toggle" aria-pressed={listMode} onClick={toggleMode}>{listMode?ui('图谱视图'):ui('关系清单')}</button>
    </header>
    <nav className="atlas-filters" aria-label="知识范围"><div>
      <button type="button" aria-pressed={view==='full'} onClick={()=>changeView('full')}>{ui("全部知识")}</button>
      <button type="button" aria-pressed={view==='foundation'} onClick={()=>changeView('foundation')}>{ui("基础关系")}</button>
      {!['full','foundation'].includes(view)&&<span className="atlas-active-filter">{ui(viewLabel)}</span>}</div>
      <span className="atlas-encoding" title="直接关联数以相邻节点去重；同一对节点之间可以有多种关系。不是文献共现频次。">{ui("按主题着色，节点大小表示直接关联数。")}</span>
    </nav>
    <div className={'atlas-workspace'+(selected?' has-detail':'')}>
      <div className="atlas-chart-column">
        <div className="atlas-stage" hidden={listMode}><div ref={mountRef} className="atlas-canvas"/></div>
        {listMode&&<section className="atlas-list" aria-label="知识节点清单">
          {sceneError&&<p role="status" className="atlas-list-notice">{sceneError}</p>}
          <header><h2>{ui(viewLabel)}</h2><span>{scopedGraph.nodes.length} 个节点 · {scopedGraph.edges.length} 条关系</span></header>
          <p>清单和图面来自同一份数据。选择节点，可继续阅读它的关系与出处。</p>
          <div className="atlas-list-grid">{scopedGraph.nodes.slice(0,listLimit).map(n=><button type="button" key={n.id} aria-pressed={selected?.id===n.id} onClick={()=>chooseNode(n)}>
            <i aria-hidden="true" style={{background:colorFor(n)}}/><span><strong>{endpointName(n)}</strong><small>{nodeType(n)}</small></span></button>)}</div>
          {listLimit<scopedGraph.nodes.length&&<button type="button" className="atlas-list-more" onClick={()=>setListLimit(v=>v+60)}>继续展开 · 已显示 {listLimit} / {scopedGraph.nodes.length}</button>}
          {!scopedGraph.nodes.length&&<p>此范围暂无节点，请切换知识范围。</p>}
        </section>}
        <ul className="atlas-legend" aria-label="知识主题图例">{ATLAS_CLUSTERS.map(c=><li key={c.id}><i aria-hidden="true" style={{background:c.color}}/>{c.label}</li>)}</ul>
        {selected&&<button type="button" className="atlas-jump" onClick={()=>{detailRef.current?.focus({preventScroll:true});detailRef.current?.scrollIntoView({block:'start'})}}>阅读所选节点 · {selected.label}</button>}
        <details className="atlas-tools"><summary>{ui("图谱工具与范围")}</summary><p>{ui(viewLabel)}：{scopedGraph.nodes.length} 个节点，{scopedGraph.edges.length} 条关系。直接关联数按相邻节点去重，不是文献共现频次。</p>
          <ScopeButtons view={view} changeView={changeView}/>
          {!listMode&&<><div className="atlas-zoom" role="group" aria-label="图谱缩放">
            <button type="button" aria-label="缩小图谱" onClick={()=>sceneRef.current?.zoom(1/1.25)}>−</button><output aria-label="缩放比例">{zoom}%</output>
            <button type="button" aria-label="放大图谱" onClick={()=>sceneRef.current?.zoom(1.25)}>＋</button>
            <button type="button" aria-pressed={denseLabels} onClick={()=>{densityRef.current=!denseLabels;setDenseLabels(!denseLabels);sceneRef.current?.setLabelDensity(!denseLabels)}}>更多标签</button>
            <button type="button" onClick={()=>sceneRef.current?.fitAll()}>复位视图</button>
            {selected&&<button type="button" className="atlas-focus-button" onClick={()=>sceneRef.current?.focusSelection()}>聚焦所选邻域</button>}
          </div><p>拖拽或方向键平移，滚轮或双指缩放；选中节点按回车查看关系。</p></>}
        </details>
      </div>
      {selected?<Detail key={selected.id} node={selected} reading={reading} related={related} rules={graph.rules} consultation={consultation} chooseNode={chooseNode} clearSelection={clearSelection} detailRef={detailRef}/>:
        <aside className="atlas-detail-card atlas-detail-idle"><div className="atlas-detail-heading">{ui("阅读图谱")}</div><h2>{ui("沿关系阅读")}</h2><p>选择图中的节点，或搜索一个卦象、干支、星曜或典籍。这里会列出它的直接关联、相关规则与适用条件。</p></aside>}
    </div>
    <div className="atlas-supplement"><AiInterpretPanel module="yijing" data={consultation.data} extraContext={consultation.overallContext}/></div>
  </div></article>
}

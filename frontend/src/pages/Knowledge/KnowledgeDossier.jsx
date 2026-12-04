import React from 'react'
import { buildKnowledgeDossier } from './knowledgeDossier'

function Section({ index, title, subtitle, children, tone='' }){
  return <section className={`kd-section ${tone}`}>
    <header><span>{String(index).padStart(2,'0')}</span><div><h3>{title}</h3>{subtitle&&<p>{subtitle}</p>}</div></header>
    <div className="kd-section-body">{children}</div>
  </section>
}

function LinkCards({ cards, onOpen }){
  if(!cards.length)return <p className="kd-empty">暂无同层专题</p>
  return <div className="kd-link-grid">{cards.map(card=><button key={card.id} onClick={()=>onOpen?.(card)}><span>{card.icon}</span><div><b>{card.title}</b><small>{card.category} · {card.level}</small></div><i>→</i></button>)}</div>
}

export default function KnowledgeDossier({ card, data, catalog, loading, error, onOpenRelated }){
  const doc=buildKnowledgeDossier(card,data,catalog)
  const hasData=!!data
  return <div className="knowledge-dossier">
    <div className="kd-status-row">
      <span className={`kd-data-state ${hasData?'connected':loading?'loading':'local'}`}><i/>{hasData?'专题资料已连接':loading?'正在连接专题资料':'本地专业框架'}</span>
      <span>专题编号 {catalog.findIndex(item=>item.id===card.id)+1}/{catalog.length}</span>
      <span>{card.tags.length} 个核心概念</span>
    </div>
    {error&&<div className="kd-offline-note">资料服务暂未连接，当前仍可阅读完整的方法框架、关系导航和证据边界。</div>}

    <div className="kd-overview-grid">
      <article><small>研究对象</small><p>{doc.summary.object}</p></article>
      <article><small>体系位置</small><p>{doc.summary.position}</p></article>
      <article><small>内容范围</small><p>{doc.summary.scope}</p></article>
    </div>

    <Section index={1} title="核心问题" subtitle="先明确专题要回答什么，再进入规则细节">
      <div className="kd-question-grid">{doc.questions.map((question,i)=><div key={question}><span>Q{i+1}</span><p>{question}</p></div>)}</div>
    </Section>

    <Section index={2} title="专业推演链" subtitle="每一步都以上一步的事实和口径为前提" tone="method">
      <ol className="kd-process">{doc.steps.map((step,i)=><li key={step}><span>{i+1}</span><p>{step}</p>{i<doc.steps.length-1&&<i>→</i>}</li>)}</ol>
      <div className="kd-checks"><b>完成检查</b>{doc.checks.map(check=><span key={check}>✓ {check}</span>)}</div>
    </Section>

    <div className="kd-two-cols">
      <Section index={3} title="常见误用" subtitle="用于识别过度简化和越界推论" tone="warning">
        <ul className="kd-rule-list">{doc.errors.map(item=><li key={item}>{item}</li>)}</ul>
      </Section>
      <Section index={4} title="应用连接" subtitle="本专题在系统中的下游用途">
        <div className="kd-application-list">{doc.applications.map(item=><span key={item}>{item}</span>)}</div>
      </Section>
    </div>

    <Section index={5} title="前置与关联专题" subtitle="从孤立条目改为可继续探索的知识网络">
      <div className="kd-relation-block"><b>建议先读</b><LinkCards cards={doc.prerequisites} onOpen={onOpenRelated}/></div>
      <div className="kd-relation-block"><b>继续深入</b><LinkCards cards={doc.related} onOpen={onOpenRelated}/></div>
    </Section>

    <Section index={6} title="证据与版本状态" subtitle="区分书目线索、规则摘要和逐字原文" tone="evidence">
      <div className="kd-evidence-ledger">
        <div><small>目录来源</small><strong>{doc.evidence.catalogSource}</strong></div>
        <div><small>当前状态</small><strong>{doc.evidence.status}</strong></div>
        <p>{doc.evidence.note}</p>
      </div>
    </Section>

    <Section index={7} title="解释边界" subtitle="保留条件、反例与未决项">
      <ul className="kd-boundaries">{doc.boundaries.map(item=><li key={item}>{item}</li>)}</ul>
    </Section>

    {hasData&&<div className="kd-data-inventory">
      <div><b>{doc.stats.items}</b><span>条目</span></div><div><b>{doc.stats.fields}</b><span>字段</span></div><div><b>{doc.stats.maxDepth}</b><span>结构深度</span></div><div><b>{doc.stats.textChars}</b><span>文本字符</span></div>
      <p>以下“专题原始资料”保留接口返回的全部字段，不做摘要截断。</p>
    </div>}
  </div>
}

import React, { useState } from 'react'
import StructuredValue from '../../components/UI/StructuredValue'
import { ReadingSections } from '../../components/UI/ReadingSection'
import ReadableText from '../../components/UI/ReadableText'
import { resultFieldLabel } from '../../utils/resultLabels'
import './ArchiveReading.css'

const SECTIONS = { overview:'总览与分项说明', analysis:'分析说明', summary:'保存的摘要', master_synthesis:'综合解读', mingju_synthesis:'命局条件综合', yongshen_strength:'用神条件综合', yongshen_judgment:'用神逐项判断', synthesis:'条件合参', perspectives:'多视角解读', structured_answer:'条件解答', answer:'保存的解答', ai_interpretation:'保存的 AI 解读', narration:'保存的解读', evidence:'出处与证据记录', consistency_audit:'一致性核查', current_fortune:'保存时的行运', _overlay:'当时叠盘与流年' }

function SnapshotSection({ field, value, initialOpen=false }) {
  const [open,setOpen]=useState(initialOpen)
  const label=SECTIONS[field] || resultFieldLabel(field)
  return <details className="archive-reading-section" open={open} onToggle={event=>setOpen(event.currentTarget.open)} data-archive-section={field}>
    <summary>{label}{label==='补充资料' && <small> · 字段 {field}</small>}</summary>
    {open && <div className="archive-reading-body">
      {field==='overview' && Array.isArray(value?.paragraphs) ? <>
        {value.headline && <ReadableText text={value.headline}/>}
        <ReadingSections sections={value.paragraphs}/>
        <details><summary>总览字段与方法记录（保留原始口径）</summary>
          <StructuredValue value={value} path={`$.${field}`} />
        </details>
      </> : field==='perspectives' && Array.isArray(value?.lenses) ? <>
        <ReadingSections sections={value.lenses.map(lens=>({title:lens.title,text:lens.text}))}/>
        <details className="archive-reading-metadata"><summary>视角来源与完整存档字段</summary>
          <StructuredValue value={value} field={field} path={`$.${field}`} />
        </details>
      </> : field==='consistency_audit' && Array.isArray(value?.findings) ? <>
        {value.verdict && <ReadableText text={value.verdict}/>}
        <ReadingSections sections={value.findings.map(finding=>({title:finding.title,items:[
          ...(finding.detail?[{title:'核查记录',text:finding.detail}]:[]),
          ...(finding.suggestion?[{title:'补核步骤',text:finding.suggestion}]:[]),
        ]}))}/>
        <details className="archive-reading-metadata"><summary>核查来源与完整存档字段</summary>
          <StructuredValue value={value} field={field} path={`$.${field}`} />
        </details>
      </> : <StructuredValue value={value} field={field} path={`$.${field}`} />}
    </div>}
  </details>
}

/** Read saved fields only. No requests, current-time defaults or recalculation. */
export default function ArchiveReading({ data }) {
  if (!data || typeof data!=='object') return null
  const present=Object.keys(SECTIONS).filter(key=>Object.hasOwn(data,key))
  const remaining=Object.keys(data).filter(key=>!present.includes(key))
  return <section className="archive-reading" aria-label="存档分析阅读">
    <h3>保存时的分析与依据</h3>
    <p className="account-note">以下只整理存档原有内容，不补算、不调用 AI，也不替旧结论重新背书。各层条件和原文保留在对应栏目中。</p>
    {!present.length && <p>此存档未包含独立分析字段；可展开下方其他保存内容，不自动补写解读。</p>}
    {present.map((field,index)=><SnapshotSection key={field} field={field} value={data[field]} initialOpen={index===0}/>)}
    {!!remaining.length && <details className="archive-reading-extra"><summary>其他保存内容 · {remaining.length} 项</summary>
      {remaining.map(field=><SnapshotSection key={field} field={field} value={data[field]}/>)}
    </details>}
  </section>
}

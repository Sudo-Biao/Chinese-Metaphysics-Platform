import React from 'react'
import ReadableText from './ReadableText'
import { resultFieldLabel, resultFieldValue } from '../../utils/resultLabels'
import './StructuredValue.css'

const LABELS = { target_pattern:'目标格局',month_command:'月令条件',target:'判断对象',evaluation_order:'考察顺序',success_conditions:'成立条件',fortune_condition:'行运条件',break_conditions:'破格条件',default:'通常情形',exception_if:'例外前提',exception_result:'例外结果',eligible_locations:'可察位置',condition:'必要条件',other_rule_name:'另一规则',conflict_type:'分歧类型',resolution_policy:'处理原则',supporting_conditions:'支持条件',opposing_conditions:'制约条件',unresolved_conditions:'仍待核实',factor:'条件',module:'所属模块',text:'说明',paragraphs:'分项说明',chain_text:'综合记录',plain:'白话解释',wenyan:'文言简述（今拟）',fact_ids:'结果记录编号',source_ids:'来源编号',rule_ids:'规则编号',dimension_verdicts:'分项解读',master_advice:'综合提示',headline:'综合概述',analysis:'分析说明',summary:'结果摘要',verdict:'条件判断',present_state:'现伏状态',dimensions:'逐项条件',dim:'条件类别',yongshen_strength:'用神条件综合',yongshen_judgment:'用神多维判断',overview:'总论',perspectives:'多视角解读',consistency_audit:'一致性核查',master_synthesis:'综合解读',mingju_synthesis:'命局条件综合',current_fortune:'本次行运记录',items:'逐项记录',lenses:'分项视角',value:'记录值',premises:'适用前提' }
const sourceField = key => /(?:原文|说卦传|口诀|歌诀|text_original|full_chapter|full_text|^quote$|transcription)/iu.test(key || '')
const own = (object,key) => Object.hasOwn(object,key) ? object[key] : undefined
const unsafeKey = key => ['constructor','__proto__','prototype','toString'].includes(key)

/** A lossless reading tree, not an interpreter. Unknown fields remain inspectable. */
export default function StructuredValue({ value, field = '', path = '$', labels = {}, verbatim = false }) {
  const original = verbatim || sourceField(field)
  if (value === null || value === undefined) return <span className="structured-empty" data-reading-path={path}>未记录</span>
  if (Array.isArray(value)) return value.length ? <ol className="structured-list" data-reading-container={path}>
    {value.map((item,index) => <li key={index}><StructuredValue value={item} field={field} path={`${path}[${index}]`} labels={labels} verbatim={original} /></li>)}
  </ol> : <span className="structured-empty" data-reading-path={path}>未列条目</span>
  if (typeof value === 'object') return <dl className="structured-fields" data-reading-container={path}>
    {Object.entries(value).map(([key,item]) => {
      const label = own(labels,key) || own(LABELS,key) || resultFieldLabel(key)
      return <div key={key}><dt>{label}{label === '补充资料' && !unsafeKey(key) && <details className="structured-field-key"><summary>字段说明</summary><code>{key}</code></details>}</dt>
        <dd><StructuredValue value={item} field={key} path={`${path}.${key}`} labels={labels} verbatim={original} /></dd></div>
    })}
  </dl>
  if (value === '') return <span className="structured-empty" data-reading-path={path}>未填写</span>
  if (original) return <div className="structured-original" data-reading-path={path} lang="zh" translate="no">{String(value)}</div>
  if (typeof value === 'boolean') return <span data-reading-path={path}>{value ? '是' : '否'}</span>
  return <div data-reading-path={path}><ReadableText text={String(resultFieldValue(field,value))} /></div>
}

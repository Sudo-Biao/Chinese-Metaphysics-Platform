import React from 'react'

const SECTION_NAMES = {
  relations: '刑冲合害', special_patterns: '特殊格局', combos: '组合分析',
  current_fortune: '当前运程', 'life_aspects.career': '事业分析',
  'life_aspects.wealth': '财运分析', 'life_aspects.health': '健康相关传统分析',
  'life_aspects.marriage': '婚姻分析', overview: '总论', mingju_synthesis: '命局合参',
  perspectives: '多视角解读', consistency_audit: '一致性审核',
  classical_statements: '传统断语', master_synthesis: '综合论断',
}

export default function CompletenessNotice({ data }) {
  const state = data?.completeness
  if (!state || state.status === 'complete') return null
  const missing = state.missing_sections || []
  return (
    <div role="status" className="card" style={{
       background:'var(--orange-bg)', marginBottom:'1rem'
    }}>
      <div className="card-title" style={{ color:'var(--orange)', marginBottom:'.35rem' }}>
        本次结果未完整生成
      </div>
      <p style={{ margin:0, color:'var(--text-secondary)', fontSize:'var(--text-sm)', lineHeight:1.7 }}>
        未生成部分：{missing.length ? missing.map(key => SECTION_NAMES[key] || key).join('、') : '未标明'}。其余内容仍可查看，但不得把当前结果视为完整专业结论。
      </p>
      {(state.failures || []).some(failure => failure.code === 'dependency_unavailable') && <p style={{ margin:0, fontSize:'var(--text-sm)' }}>部分合参因依赖缺失而暂停，未生成不表示已经检查且没有问题。</p>}
    </div>
  )
}

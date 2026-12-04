import React from 'react'

/** 展示后端选定的用神和条件分支；页面不重新选爻、计分或编造古书断语。 */
export default function LiuyaoYongShenStatus({ data }) {
  const analysis = data?.zonghe_duan
  if (!analysis?.available) return null
  const roles = analysis.roles || {}
  const decision = data.yongshen_judgment?.decision_model || analysis.decision_model || {}
  const candidates = analysis.yong_candidates || []
  return (
    <section className="card card-glow" style={{ padding: '0.95rem 1.1rem' }} aria-label="用神条件分析">
      <div className="card-title">用神 · {analysis.yong_shen}</div>
      <p style={{ color: 'var(--accent)', fontWeight: 700 }}>
        {decision.status_label || analysis.conclusion}
      </p>
      <p style={{ lineHeight: 1.8 }}>{decision.verdict || analysis.verdict}</p>
      {(decision.use_root_condition || decision.bridge_paths?.length > 0) && <section aria-label="通关与根气" style={{ marginBlock: '1rem', padding: '1rem', background: 'var(--bg-subtle)', borderRadius: '8px' }}>
        <h3 style={{ margin: '0 0 0.7rem' }}>通关路径与用神根气</h3>
        <p>分别核对“生克如何传递”和“用神自身是否有扶助依据”，不把一项成立当成全部成立。</p>
        {decision.bridge_paths?.map((path, index) => <div key={index} style={{ marginBlock: '0.85rem', lineHeight: 1.8, overflowWrap: 'anywhere' }}>
          <strong>{path.status_label}</strong>
          <p aria-label="相生路径">第{path.source_position}爻{path.source_branch} 生 第{path.via_position}爻{path.via_branch} → 生{path.target_hidden ? '伏于第' : '第'}{path.target_position}爻{path.target_branch}</p>
          {path.resolved ? <p>本层不再把这一路径中的忌神重复计为直接克用；其他来源的克制仍分别保留。</p> : <ul>{path.conditions?.map((condition, i) => <li key={i}>{condition}</li>)}</ul>}
        </div>)}
        {decision.use_root_condition && <div>
          <strong>用神根气 · {decision.use_root_condition.status_label}</strong>
          <ul>{decision.use_root_condition.basis?.map((basis, i) => <li key={i}>{basis}</li>)}</ul>
          <p>{decision.use_root_condition.scope}</p>
        </div>}
      </section>}
      {!!decision.current_conditions?.length && <details style={{ marginBottom: '1rem' }}>
        <summary>当前已见的扶救与转接（{decision.current_conditions.length} 项）</summary>
        <ul>{decision.current_conditions.map((condition, i) => <li key={i}>{condition}</li>)}</ul>
      </details>}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 220px), 1fr))', gap: '0.8rem' }}>
        {Object.entries(roles).map(([role, state]) => (
          <div key={role} style={{ background: 'var(--bg-raised)', padding: '0.8rem' }}>
            <strong>{role}</strong>
            <p>{state.present ? `${state.hidden ? '伏于第' : '第'}${state.position}爻 · ${state.liu_qin}${state.branch} · ${state.wangshuai || '旺衰待核'}` : '本卦未现，仍核飞伏与日月'}</p>
            <p>{(state.ws_notes || []).join('、')}</p>
            <p>{[state.hidden ? '伏神，须核飞神与出伏条件' : state.is_dong ? '发动' : state.present ? '静爻' : '', state.void_status, state.day_clash_status, state.hua].filter(Boolean).join(' · ')}</p>
            {(decision.effects?.[role] || []).map((effect, i) => (
              <details key={i} style={{ marginTop: '0.6rem' }}>
                <summary>{effect.hidden ? '伏于第' : '第'}{effect.position}爻：{effect.status_label}</summary>
                <ul>{effect.reasons?.map((reason, j) => <li key={j}>{reason}</li>)}</ul>
              </details>
            ))}
          </div>
        ))}
      </div>
      {!!data.line_interactions?.length && <details style={{ marginTop: '1rem' }}>
        <summary>逐爻生克 · 来源与制约</summary>
        <p>区分已排出的生克关系与实际能否传递；变爻只回头作用本位，不作为其他爻的生克来源。</p>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 280px), 1fr))', gap: '0.8rem' }}>
          {data.line_interactions.map(target => <div key={`${target.target_position}-${target.target_hidden}`} style={{ background: 'var(--bg-raised)', padding: '0.8rem', minWidth: 0 }}>
            <strong>{target.target_hidden ? '伏于第' : '第'}{target.target_position}爻 · {target.target_branch}</strong>
            {!target.relations?.length && <p>本层未见其他作用爻直接生克；仍结合日月与本爻动化。</p>}
            {target.relations?.map(row => <details key={`${row.source_position}-${row.relation}`} style={{ marginTop: '0.6rem' }}>
              <summary>第{row.source_position}爻{row.source_branch} → {target.target_branch} · {row.relation} · {row.status_label}</summary>
              <p>{row.source_mode} · 本卦爻</p>
              {!!row.conditions?.length && <ul>{row.conditions.map((condition, i) => <li key={i}>{condition}</li>)}</ul>}
            </details>)}
            {target.own_change && <div style={{ marginTop: '0.6rem' }}>
              <p>本位动化：{target.target_branch} → {target.own_change.branch}；{target.own_change.calendar_notes?.join('、')}</p>
              {!!target.own_change.pending?.length && <ul>{target.own_change.pending.map((item, i) => <li key={i}>{item}</li>)}</ul>}
            </div>}
            {target.progression && <div>
              <p>{target.progression.status_label}</p>
              <ul>{target.progression.waiting?.map((item, i) => <li key={i}>{item}</li>)}</ul>
            </div>}
          </div>)}
        </div>
        <p>以上是传统方法的条件核对，解除一项限制不等于事情已经成功。</p>
      </details>}
      {candidates.length > 1 && <details>
        <summary>全部用神候选（{candidates.length} 爻）</summary>
        <p>{analysis.selection_policy}</p>
        {candidates.map((c, i) => <p key={i}>第{c.position}爻 · {c.branch} · {c.wangshuai} · {c.effect?.status_label}</p>)}
      </details>}
      {(decision.waiting_conditions?.length > 0 || decision.unresolved_conditions?.length > 0) && <details open>
        <summary>待满足与待核条件</summary>
        <ul>{[...(decision.waiting_conditions || []), ...(decision.unresolved_conditions || [])].map((t, i) => <li key={i}>{t}</li>)}</ul>
      </details>}
    </section>
  )
}

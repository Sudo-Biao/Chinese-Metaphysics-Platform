export default function BaziMethodBasis({ strengthInfo, commander }) {
  const basis = strengthInfo?.monthly_basis
  if (!basis && !commander?.method_id) return null
  return <details className="bazi-calculation-details">
    <summary>旺衰与司事依据 <span>四时、分日、全局分开核对</span></summary>
    {basis && <section>
      <h4>{basis.label}</h4>
      <p>{basis.season}季背景：{basis.status}。{strengthInfo.assessment_note}</p>
      <p>{basis.limitations?.join(' ')}</p>
      <a href={basis.source_url} target="_blank" rel="noopener noreferrer">阅读所据原章 ↗</a>
    </section>}
    {commander?.method_id && <section>
      <h4>{commander.method_label}</h4>
      {commander.jie_time && <p>{commander.jie}交节：{commander.jie_time.replace('T', ' ')}；已过 {commander.elapsed_days} 日（非公历几号）。</p>}
      <p>{commander.phase || commander.note}</p>
      {commander.table?.length > 0 && <p className="source-original" translate="no">本月表序：{commander.table.map(row => `${row.original_label} ${row.days}日`).join(' → ')}</p>}
      <p>{commander.limitations?.join(' ')}</p>
      <a href={commander.reader_href}>阅读完整《论人元司事》及异说 →</a>
    </section>}
  </details>
}

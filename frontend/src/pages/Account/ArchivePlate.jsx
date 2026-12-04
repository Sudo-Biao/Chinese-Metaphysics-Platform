import React from 'react'
import BaziSizhuPlate from '../Bazi/BaziSizhuPlate'
import LiuyaoLadderPlate from '../LiuYao/LiuyaoLadderPlate'
import YangzhaiChainPlate from '../FengShui/YangzhaiChainPlate'

const literal = value => value == null || value === '' ? '未记录' : typeof value === 'object' ? JSON.stringify(value) : String(value)
const list = value => Array.isArray(value) ? value : []
const joined = value => Array.isArray(value) ? value.join('、') : value
const stars = values => !Array.isArray(values) ? '未记录' : values.map(value =>
  !value ? '未记录' : typeof value === 'string' ? value :
    `${value.name || '未记录'}${value.brightness ? `（${value.brightness}）` : ''}${value.mutagen ? `·化${value.mutagen}` : ''}`).join('、') || '无'

function SnapshotTable({ title, columns, rows }) {
  if (!Array.isArray(rows) || !rows.length) return null
  return <section className="archive-plate" aria-label={title}>
    <h3>{title}</h3>
    <div className="archive-table-scroll" role="region" tabIndex={0} aria-label={`${title}数据表，可横向滚动`}>
      <table><thead><tr>{columns.map(([label]) => <th scope="col" key={label}>{label}</th>)}</tr></thead>
        <tbody>{rows.map((row, i) => <tr key={i}>{columns.map(([label, field], j) => {
          const value = literal(typeof field === 'function' ? field(row || {}) : row?.[field])
          return j ? <td key={label}>{value}</td> : <th scope="row" key={label}>{value}</th>
        })}</tr>)}</tbody></table>
    </div>
  </section>
}

/** Read-only projections of saved fields. No current-date defaults, AI or recalculation. */
export default function ArchivePlate({ module, data }) {
  if (!data || typeof data !== 'object') return null
  if (module === 'bazi' && data.day_pillar) return <BaziSizhuPlate chart={data} />
  if (module === 'liuyao' && data.yaos?.length === 6) return <LiuyaoLadderPlate data={data} />
  if (module === 'ziwei') return <>
    {data._overlay && <p className="account-note">此处列出保存的本命十二宫；当时的叠盘层、岁数与流年结果另保存在下方完整数据的 _overlay 字段中，未重算或混作本命盘。</p>}
    <SnapshotTable title="十二宫星曜存档" rows={data.palaces} columns={[
      ['宫位', 'name'], ['宫干支', p => `${p.heavenly_stem || ''}${p.earthly_branch || ''}`],
      ['主星 · 庙旺 · 四化', p => stars(p.major_stars)], ['辅星', p => stars(p.minor_stars)],
      ['杂曜', p => stars(p.adj_stars)], ['大限岁数', p => Array.isArray(p.decadal_range) ? p.decadal_range.join('–') : p.decadal_range],
    ]} />
  </>
  if (module === 'qimen') return <SnapshotTable title="奇门宫位存档" rows={data.palaces || data.hour_plate?.palaces} columns={[
    ['宫位', 'palace_name'], ['九星', 'star'], ['八门', 'door'], ['八神', 'deity'], ['天盘干', 'tian_pan'], ['地盘干', 'di_pan'],
  ]} />
  if (module === 'xuankong' && data.combined) return <SnapshotTable title="九宫三盘存档" rows={Object.entries(data.combined).map(([position, cell]) => ({ ...cell, position }))} columns={[
    ['宫数', 'position'], ['方位', 'direction'], ['山星', 'mountain'], ['向星', 'facing'], ['运星', 'yun'],
  ]} />
  if (module === 'yangzhai' && data.men && data.zhu && data.zao) return <YangzhaiChainPlate result={data} />
  if (module === 'fengshui') {
    const rows = list(data.all_sectors).length ? data.all_sectors : [...list(data.auspicious_sectors), ...list(data.inauspicious_sectors), ...list(data.neutral_sectors)]
    return <>
      {rows.length !== 8 && <p className="account-note" role="status">旧存档只包含 {rows.length} 方的数据，未保存的方位不在此补算。可在风水模块重新计算并另存新记录。</p>}
      <SnapshotTable title="八宅方位存档" rows={rows} columns={[
    ['方位', 'direction'], ['游年星', 'star'], ['原结果评价', 'quality'], ['原结果说明', 'meaning'],
      ]} />
    </>
  }
  if (module === 'date') return <SnapshotTable title="逐日历注存档" rows={data.all_days} columns={[
    ['日期', 'date'], ['干支', 'ganzhi'], ['建除', 'officer'], ['星宿', 'star'], ['原结果列宜', p => joined(p.yi)], ['原结果列忌', p => joined(p.ji)],
  ]} />
  return null
}

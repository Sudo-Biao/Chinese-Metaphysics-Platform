/*
 * HouseReportPanel — 统一宅报告（理气 × 三要 合断）
 * 玄空飞星(理气)定旺衰 × 阳宅三要(形法)定门主灶，交叉合断同一栋房。
 */
import React, { useState } from 'react'
import { fengshuiApi } from '../../api/client'
import CompletenessNotice from '../../components/UI/CompletenessNotice'
import BirthBoundaryFields, { BirthBoundaryResult } from './BirthBoundaryFields'
import SiteObservationFields from './SiteObservationFields'

const GUA8 = ['坎', '坤', '震', '巽', '乾', '兑', '艮', '离']
const SHAN24 = ['壬', '子', '癸', '丑', '艮', '寅', '甲', '卯', '乙', '辰', '巽', '巳',
  '丙', '午', '丁', '未', '坤', '申', '庚', '酉', '辛', '戌', '乾', '亥']
const QC = { 吉: '#27ae60', 中: '#e67e22', 凶: '#c0392b' }

export default function HouseReportPanel() {
  const [sitting, setSitting] = useState('子')
  const [buildYear, setBuildYear] = useState(new Date().getFullYear())
  const [analysisYear, setAnalysisYear] = useState(new Date().getFullYear())
  const [siteObservations, setSiteObservations] = useState([])
  const [men, setMen] = useState('坎')
  const [zhu, setZhu] = useState('巽')
  const [zao, setZao] = useState('震')
  const [birthYear, setBirthYear] = useState('1990')
  const [gender, setGender] = useState('male')
  const [birthDetails, setBirthDetails] = useState({})
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const run = async () => {
    setLoading(true)
    setError('')
    try {
      const body = { sitting_mountain: sitting, year: buildYear, analysis_year: analysisYear, site_observations: siteObservations, men, zhu, zao }
      if (birthYear) { body.birth_year = Number(birthYear); body.gender = gender }
      Object.assign(body, birthDetails)
      const data = await fengshuiApi.houseReport(body)
      setData(data)
    } catch (err) { setData(null); setError(err.message || '计算失败，请核对输入') } finally { setLoading(false) }
  }

  const sel = (val, set, opts) => (
    <select value={val} onChange={e => set(e.target.value)} style={{ padding: '5px 8px', fontSize: '0.78rem',
      borderRadius: 'var(--r-sm)', border: '1px solid var(--border)', background: 'var(--bg-subtle)' }}>
      {opts.map(o => <option key={o} value={o}>{{male:'男',female:'女'}[o] || o}</option>)}
    </select>
  )

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
      <div className="card">
        <div className="card-title">理气 × 三要 — 统一宅报告</div>
        <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-faint)', marginBottom: '0.7rem' }}>
          建宅年定宅盘，分析年另判时运；飞星与门主灶分别合参，三要不等于实地峦头勘测。
        </div>
        <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap', alignItems: 'flex-end' }}>
          <label style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>坐山<br />{sel(sitting, setSitting, SHAN24)}</label>
          <label>建宅／入伙年<br /><input type="number" min="1864" max="2100" value={buildYear} onChange={e => setBuildYear(Number(e.target.value))} /></label>
          <label>分析年<br /><input type="number" min="1900" max="2100" value={analysisYear} onChange={e => setAnalysisYear(Number(e.target.value))} /></label>
          <label style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>门<br />{sel(men, setMen, GUA8)}</label>
          <label style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>主<br />{sel(zhu, setZhu, GUA8)}</label>
          <label style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>灶<br />{sel(zao, setZao, GUA8)}</label>
          <label style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>主人生年<br />
            <input type="number" value={birthYear} onChange={e => setBirthYear(e.target.value)}
              style={{ width: '78px', padding: '5px 8px', fontSize: '0.78rem', borderRadius: 'var(--r-sm)',
                border: '1px solid var(--border)', background: 'var(--bg-subtle)' }} /></label>
          <label style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>性别<br />{sel(gender, setGender, ['male', 'female'])}</label>
          <button className="btn-primary" onClick={run} disabled={loading}
            style={{ padding: '6px 16px' }}>{loading ? '合断中…' : '合断'}</button>
        </div>
      </div>

      <BirthBoundaryFields value={birthDetails} onChange={setBirthDetails} />
      <SiteObservationFields value={siteObservations} onChange={setSiteObservations} />
      {error && <p role="alert" className="error-message">{error}</p>}
      {data && <CompletenessNotice data={data} />}
      <BirthBoundaryResult data={data} />

      {data && data.available && (
        <>
          <div className="card card-glow" style={{  }}>
            <div className="card-title">飞星与三要 · 合断</div>
            <div style={{ fontFamily: 'var(--font-serif)', fontSize: 'var(--text-md)', fontWeight: 600, marginBottom: '0.5rem' }}>
              {data.house_type} · 理气[<span style={{ color: 'var(--accent)' }}>{data.liqi_verdict}</span>]
              × 三要[<span style={{ color: 'var(--accent)' }}>{data.xingfa_grade}</span>]
              {data.mingua_match && <> · 命卦[<span style={{ color: QC[data.unified_quality] }}>{data.mingua_match.match_level}</span>]</>}
            </div>
            <div style={{ fontFamily: 'var(--font-serif)', fontSize: 'var(--text-base)', lineHeight: 1.8,
              color: 'var(--text-secondary)', padding: '0.6rem 0.8rem', background: `${QC[data.unified_quality] || '#7f8c8d'}12` }}>
              {data.unified_verdict}
            </div>
            <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-faint)', marginTop: '0.5rem' }}>
              宅盘第{data.yun?.yun}运 · {data.analysis_year}年第{data.analysis_period?.yun}运 · 盘内生旺方：{(data.wang_directions || []).join('、')}　|　退失令方：{(data.shuai_directions || []).join('、')}
            </div>
          </div>

          <div className="card">
            <div className="card-title">门主灶 · 飞星×三要交叉</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
              {(data.cross_items || []).map((it, i) => (
                <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '0.7rem', flexWrap: 'wrap',
                  padding: '0.5rem 0.7rem', background: 'var(--bg-subtle)', borderRadius: 'var(--r-sm)' }}>
                  <span style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: 'var(--text-md)' }}>
                    {it.role}<span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-faint)', marginLeft: 3 }}>{it.direction}</span>
                  </span>
                  <span style={{ fontSize: 'var(--text-sm)', color: 'var(--text-muted)' }}>
                    理气<b style={{ color: it.liqi === '旺' ? '#27ae60' : it.liqi === '衰' ? '#c0392b' : '#888' }}>{it.liqi}</b>
                    × 三要<b style={{ color: QC[it.xingfa] || '#888' }}>{it.xingfa}</b>（{it.xingfa_label}）
                  </span>
                  <span style={{ fontFamily: 'var(--font-serif)', fontWeight: 600, color: QC[it.combine_q] }}>→ {it.combine}</span>
                  <span style={{ flexBasis: '100%', fontSize: 'var(--text-xs)', color: 'var(--text-faint)',
                    fontFamily: 'var(--font-serif)' }}>{it.note}</span>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  )
}

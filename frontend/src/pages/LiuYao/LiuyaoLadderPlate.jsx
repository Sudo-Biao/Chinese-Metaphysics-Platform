import React from 'react'
import '../../styles/plates.css'

const POS_LABEL = ['初','二','三','四','五','上']

// 单行渲染（本卦一侧）
function YaoRow({ y, i, isYongShen, fuByPos }) {
  const fu = fuByPos[i + 1]
  return (
    <div className={`gv-yao-row${y.is_changing ? ' dong' : ''}${isYongShen ? ' yong' : ''}`}>
      <div className="gv-ys">{y.liu_shen || ''}</div>
      <div className="gv-yq-wrap">
        <div className="gv-yq">
          <span className="qin">{y.liu_qin || '—'}</span>
          <span className="gz">{y.stem}{y.branch}</span>
          {y.kong_wang && <span className="kong">空</span>}
          {y.strength?.label && <span className="gv-ws">{y.strength.label}</span>}
        </div>
        {fu && (
          <div className="gv-fu">伏 {fu.fu_liuqin}{fu.fu_branch}</div>
        )}
      </div>
      <div className={`gv-yline ${y.line === '阳' ? 'yang' : 'yin'}`}>
        {y.line === '阳' ? <span /> : <><span /><span /></>}
      </div>
      <div className={`gv-mark${y.is_world ? ' shi' : ''}${y.is_application ? ' ying' : ''}${y.is_changing ? ' dong' : ''}`}>
        {y.is_world ? '世' : y.is_application ? '应' : y.is_changing ? '○' : ''}
      </div>
    </div>
  )
}

// 变卦一侧：动爻显示化出六亲干支，静爻显示原六亲干支（灰化）
function ChangedRow({ y }) {
  if (y.is_changing) {
    return (
      <div className="gv-yao-row dong">
        <div className="gv-ys"></div>
        <div className="gv-yq-wrap">
          <div className="gv-changed-tag">
            <span className="qin">{y.changed_liu_qin || ''}</span> {y.changed_stem}{y.changed_branch}
          </div>
        </div>
        <div className={`gv-yline ${(() => {
          // 变爻阴阳与本爻相反
          return y.line === '阳' ? 'yin' : 'yang'
        })()}`}>
          {y.line === '阳' ? <><span /><span /></> : <span />}
        </div>
        <div className="gv-mark dong">变</div>
      </div>
    )
  }
  return (
    <div className="gv-yao-row" style={{ opacity: 0.55 }}>
      <div className="gv-ys"></div>
      <div className="gv-yq-wrap">
        <div className="gv-yq"><span className="qin">{y.liu_qin || '—'}</span><span className="gz">{y.stem}{y.branch}</span></div>
      </div>
      <div className={`gv-yline ${y.line === '阳' ? 'yang' : 'yin'}`}>
        {y.line === '阳' ? <span /> : <><span /><span /></>}
      </div>
      <div className="gv-mark"></div>
    </div>
  )
}

function DetailedLadder({ data }) {
  if (!data) return null
  const orig    = data.original
  const changed = data.changed
  const yaos    = data.yaos || []
  const ta      = data.topic_analysis || {}
  const fuList  = Array.isArray(data.fu_shen) ? data.fu_shen : (data.fu_shen ? [data.fu_shen] : [])
  const fuByPos = {}
  fuList.forEach(f => { if (f.position) fuByPos[f.position] = f })

  const dongCount = yaos.filter(y => y.is_changing).length
  const yongShenName = ta.yong_shen_name

  if (!orig || !yaos.length) return null

  // 从上爻到初爻显示
  const order = [...yaos.map((y, i) => ({ y, i }))].reverse()

  return (
    <div className="gv-plate">
      <div className="gv-sec-bar">
        <span className="gv-seal" style={{ background:'#e8b0c0', color:'#5a1e30' }}>卦</span>
        <span className="t">装卦竖梯</span>
        <span className="cap">
          {data.palace_trigram ? `${data.palace_trigram}宫 · ` : ''}
          {dongCount > 0 ? `${dongCount}爻动` : '静卦'}
        </span>
      </div>

      <div className="gv-ladder-wrap">
        {/* 本卦 */}
        <div>
          <div className="gv-gua-cap">
            {orig.name}
            <span className="gong">第{orig.number}卦{data.palace_trigram ? ` · ${data.palace_trigram}宫` : ''}</span>
          </div>
          {order.map(({ y, i }) => {
            const isYongShen = yongShenName && yongShenName !== '世爻' && yongShenName !== '应爻' && y.liu_qin === yongShenName
            return <YaoRow key={i} y={y} i={i} isYongShen={isYongShen} fuByPos={fuByPos} />
          })}
        </div>

        {/* 中轴 */}
        {changed && (
          <div className="gv-ladder-axis">
            <div>{dongCount}爻动</div>
            <div className="arrow">→</div>
            <div>之卦</div>
          </div>
        )}

        {/* 变卦 */}
        {changed && (
          <div>
            <div className="gv-gua-cap">
              {changed.name}
              <span className="gong">第{changed.number}卦</span>
            </div>
            {order.map(({ y, i }) => <ChangedRow key={i} y={y} i={i} />)}
          </div>
        )}
      </div>

      {yongShenName && (
        <div className="gv-verdict" style={{ gridTemplateColumns:'1fr' }}>
          <div className="gv-vb">
            <div className="gv-vb-h"><span className="em">用神 · {yongShenName}</span></div>
            {data.world_summary && <p>{data.world_summary}</p>}
          </div>
        </div>
      )}
    </div>
  )
}

// Read from the returned six lines, never invent changed branches or derive an oracle from the score.
const placeName = pos => ['初爻','二爻','三爻','四爻','五爻','上爻'][pos - 1] || '爻位待核'
function guaName(gua) {
  if (!gua) return '待核'
  const upper = gua.upper?.nature, lower = gua.lower?.nature, name = gua.name || ''
  if (!upper || !lower || name.length > 2) return name || '卦名待核'
  return upper === lower && name === gua.upper?.name ? name + '为' + upper : upper + lower + name
}

export default function LiuyaoLadderPlate({ data }) {
  if (!data?.original || !data.yaos?.length) return null
  const rows = data.yaos.map((y,i) => ({ ...y, pos: y.position || i+1 })).sort((a,b) => b.pos-a.pos)
  const moving = rows.filter(y => y.is_changing)
  const isStill = rows.length === 6 && rows.every(y => y.is_changing === false)
  const roles = rows.filter(y => y.is_world || y.is_application).map(y => placeName(y.pos)+(y.is_world ? '持世' : '为应')).join('，')
  const renderSide = changed => <section className={'cp-hex'+(changed?' is-changed':'')}>
    <span className="cp-kicker">{changed ? '变卦' : '本卦'}</span>
    <h2>{changed && !moving.length ? (isStill ? '静卦' : '动静待核') : guaName(changed ? data.changed : data.original)}</h2>
    {changed && !moving.length ? <p className="cp-still">{isStill ? '六爻皆静，不另列变卦。请结合世应、用神与日月读本卦。' : '本次结果未提供完整的六爻动静，暂不另列变卦。'}</p> :
      <><div className="cp-hex-row cp-hex-label" aria-hidden="true"><span>爻位</span><span>卦线</span><span>{changed?'变化':'六亲 · 干支'}</span><span>{changed?'变爻干支':'动爻'}</span></div>
      {rows.map(y => {
        const polarity = y.line === '阳' || y.line === '阴' ? (changed && y.is_changing ? (y.line === '阳' ? '阴':'阳') : y.line) : null
        const altered = changed && y.is_changing
        const gz = altered ? y.changed_ganzhi || [y.changed_stem,y.changed_branch].filter(Boolean).join('') : y.ganzhi || [y.stem,y.branch].filter(Boolean).join('')
        const role = !changed && [y.is_world && '世',y.is_application && '应'].filter(Boolean).join('、')
        return <div className="cp-hex-row" key={y.pos}>
          <span>{placeName(y.pos)}{role && <small> {role}</small>}</span>
          <span className={'cp-yao'+(polarity === '阴' ? ' is-yin' : '')+(altered ? ' is-blue' : '')} aria-label={polarity ? polarity+'爻' : '爻象待核'}>{polarity ? <><i/>{polarity === '阴' && <i/>}</> : '—'}</span>
          <span className={altered?'cp-moving':''}>{changed ? (altered ? (polarity==='阳'?'阴转阳':polarity==='阴'?'阳转阴':'待核') : '不变') : (y.liu_qin || '—')+'　'+(gz || '—')}</span>
          <span className={y.is_changing && !changed?'cp-moving':''}>{y.is_changing ? (changed ? (gz || '待核') : '动爻') : '—'}</span>
        </div>
      })}</>}
  </section>
  return <div className="cp-liu-plate" data-result-plate>
    <div className="cp-hex-pair">{renderSide(false)}{renderSide(true)}</div>
    <section className="cp-hex-note"><div><span className="cp-kicker">白话解读</span><h3>{moving.length ? '先辨动爻，再读卦辞。' : isStill ? '六爻皆静，先读本卦。' : '先核对六爻动静。'}</h3></div>
      <div><p>{moving.length ? placeNameList(moving)+'发动'+(data.changed?.name ? '，由'+data.original.name+'变为'+data.changed.name : '')+'；蓝线标出变化后的阴阳。' : isStill ? '本次没有动爻。' : '动静资料不足，不按静卦判断。'}{roles && roles+'。'}</p>
      <p>{data.question ? '本次所问：'+data.question : '这次未填写具体占问，只解释卦与爻的变化。'}</p></div></section>
    <details className="cp-disclosure"><summary>六亲六神、旺衰与伏神细盘</summary><DetailedLadder data={data}/></details>
  </div>
}
const placeNameList = rows => [...rows].reverse().map(y => placeName(y.pos)).join('、')

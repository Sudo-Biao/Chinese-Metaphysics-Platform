import React from 'react'
import { dateDecisionLabel } from './datePresentation'

export default function DateConditionSummary({ day, fourDeSource, pardonSource, officerSources }) {
  const decision = day?.selection_decision
  if (!decision) return <p className="gv-almanac-note">此日缺少条件明细，请重新查询；不按分数补定。</p>
  const rule = decision.month_break_condition
  const activity = day?.shensha_purpose?.source
  const de = day?.four_de
  const calendar = day?.calendar_conditions
  return <section className="gv-almanac-note" aria-label="用事条件核验">
    <strong>{dateDecisionLabel(decision.eligibility)}</strong>
    <p>{decision.reason}</p>
    {day.officer_condition && <details>
      <summary>建除与本事 · {day.officer}日</summary>
      <p>{day.officer_condition.note}</p>
      <p>{day.officer_detail}</p>
      {officerSources?.[day.officer]?.sections?.map((section, index) => <details key={index}>
        <summary>连续原文与按语 · {section.heading}</summary>
        <blockquote lang="zh-Hant" translate="no" style={{whiteSpace:'pre-wrap'}}>{section.original}</blockquote>
      </details>)}
      <p>本地完整卷十、卷十一的对应条文；电子全文尚非全书影印校勘。最终取舍见本页同临条件，不按“成、破、危”等字义直接判断。</p>
    </details>}
    {day.grade_conditions?.available && <details>
      <summary>同临情力 · 六等表逐项合参</summary>
      <p>{day.grade_conditions.calculation}</p>
      {day.grade_conditions.conditions?.map((item,i) => <details key={i}>
        <summary>{item.name} · 本列{item.grade_label} · {item.mode_label}</summary>
        <p>{item.explanation}</p>
        {item.requires_de_to_follow_yi === false
          ? <p>本月分支不以先遇德神为必要前提；不能因德神未临便否定这一分支。其他同临仍各按专条。</p>
          : <p>本条可取德神：{item.allowed_deities?.join('、')}；实际命中：{item.matched_deities?.join('、') || '未见'}。</p>}
        {item.unverified_deities?.length > 0 && <p>历表另列{item.unverified_deities.join('、')}，本次尚未独立复算，不冒充已生效的救应。</p>}
        <blockquote lang="zh-Hant" translate="no" style={{whiteSpace:'pre-wrap'}}>{item.original}</blockquote>
      </details>)}
      {!day.grade_conditions.conditions?.length && <p>本日未命中六等表这些列位，仍须核建破及专忌。</p>}
      {day.grade_conditions.special_month_days?.conditions?.length > 0 && <details>
        <summary>特定月日 · 不并入通用德合解忌</summary>
        {day.grade_conditions.special_month_days.conditions.map((item,i) => <p key={i}><strong>{item.name}</strong>：{item.explanation}</p>)}
        <blockquote lang="zh-Hant" translate="no" style={{whiteSpace:'pre-wrap'}}>{day.grade_conditions.special_month_days.original}</blockquote>
      </details>}
      <p>{day.grade_conditions.scope}</p>
      {day.grade_conditions.source?.scan_href?.startsWith('/api/') && <a href={day.grade_conditions.source.scan_href} target="_blank" rel="noreferrer">核对原刻等第表</a>}
    </details>}
    {day.pardon_wish?.available && <details>
      <summary>天赦、天愿 · 起例与版本取舍</summary>
      {day.pardon_wish.items?.map(item => <p key={item.name}>{item.name}：本月取{item.target}日，本日{item.matched ? '相符' : '不符'}。</p>)}
      {day.pardon_wish.wish_variant?.different && <p>天愿采用卷五按语校正起例{day.pardon_wish.wish_variant.adopted}；前引旧表{day.pardon_wish.wish_variant.rejected_quotation}保留作版本对读，不混用。</p>}
      <p>{day.pardon_wish.scope}</p>
      {pardonSource?.sections?.map(item => <details key={item.name}><summary>连续原文与按语 · {item.name}</summary>
        <blockquote lang="zh-Hant" translate="no" style={{whiteSpace:'pre-wrap'}}>{item.original}</blockquote></details>)}
    </details>}
    {day.month_sample_time && <p>月支采样时刻：{day.month_sample_time.replace('T', ' ')}。交节当天须按实际用时另核。</p>}
    {day.year_zhi && <p>该采样点的节令年支：{day.year_zhi}。年支冲太岁与年三煞采用立春年界，不以公历元旦代替。</p>}
    {calendar?.available && <details>
      <summary>历日专条 · 月相、节气与本事日忌</summary>
      <p>按北京时间（UTC+8）核对：农历{calendar.lunar_day}日{calendar.is_lunar_month_end ? '，本月晦日' : ''}。
        {calendar.four_separation ? '次日交分至，本日为四离。' : ''}{calendar.four_endings ? '次日交四立，本日为四绝。' : ''}</p>
      {calendar.moon_phases?.map(phase => <p key={phase.instant}>{phase.phase}：{phase.instant.replace('T', ' ')}。天文计算时刻，不用固定农历日期代替。</p>)}
      {calendar.solar_term && <p>{calendar.solar_term[0]}：{calendar.solar_term[1]?.replace('T', ' ')}。</p>}
      {calendar.rules?.length ? calendar.rules.map((item, index) => <article key={index}>
        <strong>{item.name}</strong>
        <blockquote lang="zh-Hant" translate="no">{item.original}</blockquote>
        <p>{item.explanation}</p>
      </article>) : <p>此日未命中已核的历日专条；不代表全部宜忌已经消除。</p>}
      <p>{calendar.source?.chapter} · {calendar.source?.status}</p>
      {calendar.source?.url?.startsWith('https://zh.wikisource.org/') && <a href={calendar.source.url} target="_blank" rel="noreferrer">阅读连续原文</a>}
    </details>}
    {de?.available && <details>
      <summary>天月德与德合 · 按节气月建复算</summary>
      <p>{de.month_branch}月 · {de.day_ganzhi}日：{de.day_matches?.length ? de.day_matches.join('、') + '日干相符' : '未命中四德日干'}。这不是黄道神“天德”，也不单独决定本事可用。</p>
      <dl>{de.items?.map(item => <div key={item.name}>
        <dt><strong>{item.name}</strong> · {item.kind === '日干' ? `${item.target}干` : item.kind === '方卦' ? `${item.target}方` : '无日干起例'}</dt>
        <dd>{item.explanation}</dd>
      </div>)}</dl>
      {(de.calendar_comparison?.only_in_calendar?.length > 0 || de.calendar_comparison?.only_in_recalculation?.length > 0) && <p>
        与原历表有差异：历表另列{de.calendar_comparison.only_in_calendar.join('、') || '无'}；本法另得{de.calendar_comparison.only_in_recalculation.join('、') || '无'}。
        当前筛选使用本法复算结果，原历表另行保留，不混用月令。
      </p>}
      <p>{de.scope}</p>
      {fourDeSource?.sections?.map(section => <details key={section.name}>
        <summary>原文与按语 · {section.name}</summary>
        <blockquote lang="zh-Hant" translate="no" style={{ whiteSpace: 'pre-wrap' }}>{section.original}</blockquote>
      </details>)}
      {fourDeSource?.reading_notes?.map(note => <p key={note}>{note}</p>)}
    </details>}
    {activity && <details>
      <summary>查看用事完整条文 · {activity.chapter}</summary>
      <blockquote lang="zh-Hant" translate="no" style={{ whiteSpace: 'pre-wrap' }}>{activity.original}</blockquote>
      <p>本地完整卷十一中的连续条目；电子转录尚非影印校勘，不能凭单项宜忌代替同临制化。</p>
      {activity.url?.startsWith('https://zh.wikisource.org/') && <a href={activity.url} target="_blank" rel="noreferrer">阅读完整卷文</a>}
    </details>}
    {rule && rule.status !== 'not_applicable' && <details>
      <summary>月破专条核验</summary>
      <p>{rule.note}</p>
      {rule.conditions?.length > 0 && <ul>{rule.conditions.map((item, i) => <li key={i}>{item}</li>)}</ul>}
      <p>依据：{rule.source?.work} · {rule.source?.chapter}。本条未否决，不等于整日已可用。</p>
      {rule.source?.url?.startsWith('https://zh.wikisource.org/') && <a href={rule.source.url} target="_blank" rel="noreferrer">查看连续原文</a>}
    </details>}
  </section>
}

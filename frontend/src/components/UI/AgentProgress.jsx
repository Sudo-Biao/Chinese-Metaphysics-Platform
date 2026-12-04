import React from 'react'
import { useUiCopy } from '../../i18n/useUiCopy'
import { useSettingsStore } from '../../store/settingsStore'
import './PairedText.css'

const LABELS = { intake: '问题梳理', compose: '综合解答', review: '逐题复核', revise: '答文修订' }
const STATES = { pending: '等待', running: '进行中', done: '完成', limited: '受限', failed: '未通过', skipped: '未执行', needs_revision: '待修订' }

export default function AgentProgress({ workflow, status }) {
  const ui=useUiCopy()
  const chinese=useSettingsStore(s=>(s.locale||'zh-CN').startsWith('zh'))
  if (!workflow?.agents?.length) return null
  const halted = ['stopped', 'interrupted'].includes(status)
  const running = workflow.agents.find(agent => agent.status === 'running')
  const phaseSuffix=chinese?'中，':' · '+ui('进行中')+' · '
  const issues = workflow.review?.issues || []
  return <div className="agent-progress" aria-label="解答 Agent 流程">
    {workflow.module_name && <p className="agent-progress-scope">{ui(workflow.module_name)} · 专属解答流程</p>}
    <ol>{workflow.agents.map(agent => <li key={agent.id} data-state={agent.status}>
      <span aria-hidden="true" className="agent-progress-dot" />
      <strong>{ui(LABELS[agent.id] || agent.name)}</strong><small>{ui(halted && agent.status === 'running' ? '未完成' : STATES[agent.status] || '等待')}</small>
    </li>)}</ol>
    <p role="status">{halted ? '本次解答已停止，未完成的检查不能视为通过。' : running ? <>{ui(LABELS[running.id] || running.name)}{phaseSuffix}{ui('完成复核后显示答文。')}</>
      : workflow.status === 'completed' ? '已完成 AI 辅助复核，仍不等于专家审定。'
      : workflow.status === 'not_published' ? '本次未发布模型解答；已核资料仍可查看。' : '正在准备本次问题与资料。'}</p>
    {!!issues.length && <details><summary>查看未通过原因</summary><ul>{issues.flatMap((row, index) =>
      (row.issues || []).map((issue, i) => <li key={`${index}-${i}`}>{issue}</li>))}</ul></details>}
  </div>
}

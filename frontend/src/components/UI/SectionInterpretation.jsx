import React, { useContext } from 'react'
import { ResultReadingContext } from './resultReadingContext'
import AiInterpretPanel from './AiInterpretPanel'

function textOf(value) {
  if (typeof value === 'string' || typeof value === 'number') return String(value)
  if (Array.isArray(value)) return value.map(textOf).join('')
  return React.isValidElement(value) ? textOf(value.props.children) : ''
}

export default function SectionInterpretation({ title, module, data, extraContext }) {
  const context = useContext(ResultReadingContext)
  const fullData = data || context?.data
  const target = module || context?.module
  const label = textOf(title).trim()
  if (!target || !fullData || !label) return null
  return <AiInterpretPanel module={target} data={fullData} sectionTitle={label.slice(0, 160)}
    dataKey={context?.data === fullData ? context?.dataKey : undefined}
    extraContext={extraContext ?? context?.extraContext ?? ''} disabled={context?.disabled || false} />
}

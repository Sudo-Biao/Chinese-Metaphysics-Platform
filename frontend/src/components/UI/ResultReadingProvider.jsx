import React, { useMemo } from 'react'
import { ResultReadingContext } from './resultReadingContext'
import { ResultLanguageProvider } from '../../i18n/ResultLanguage'

// Only the output region receives this context; input cards have no AI actions.
export default function ResultReadingProvider({ module, data, extraContext = '', disabled = false, children }) {
  // Large result pages can contain dozens of reading controls. Serialize their
  // shared snapshot once rather than once per card on each result change.
  const dataKey = useMemo(() => JSON.stringify(data), [data])
  const value = useMemo(() => ({ module, data, dataKey, extraContext, disabled }), [module, data, dataKey, extraContext, disabled])
  return <ResultReadingContext.Provider value={value}><ResultLanguageProvider data={data}>{children}</ResultLanguageProvider></ResultReadingContext.Provider>
}

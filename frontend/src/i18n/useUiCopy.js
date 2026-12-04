import { useMemo } from 'react'
import { useSettingsStore } from '../store/settingsStore'
import { workbenchText } from './workbenchCopy'
import { useCatalogue } from './useCatalogue'

export function useUiCopy() {
  const locale = useSettingsStore(state => state.locale)
  const ready=useCatalogue(locale)
  return useMemo(() => value => workbenchText(locale, value), [locale,ready])
}

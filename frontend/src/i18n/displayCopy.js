import { useSettingsStore } from '../store/settingsStore'
import { workbenchText } from './workbenchCopy.js'
export const displayCopy=text=>workbenchText(useSettingsStore.getState().locale,text)

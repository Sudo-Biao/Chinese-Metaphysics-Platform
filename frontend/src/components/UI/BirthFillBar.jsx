import { useUiCopy } from '../../i18n/useUiCopy'
import React, { useState } from 'react'
import { useBirthStore } from '../../store/birthStore'
import './BirthForm.css'

export default function BirthFillBar({ currentValues, onFill }) {
  const ui=useUiCopy()

  const { birth, saveBirth } = useBirthStore()
  const [message, setMessage] = useState('')
  const [saving, setSaving] = useState(false)
  const handleSave = async () => {
    if (!currentValues?.year || saving) return
    setSaving(true)
    try {
      const synced = await saveBirth(currentValues)
      setMessage(synced ? '已保存至账号' : (useBirthStore.getState().error || '未能保存，请重试；原有资料未改变'))
    } catch { setMessage('保存失败，请重试') }
    finally { setSaving(false) }
  }
  return <div className="birth-fill-bar">
    <button type="button" disabled={!birth?.year} onClick={() => { onFill({ ...birth }); setMessage('已填入保存的资料，请核对历法与日期') }}>{ui("使用已存资料")}</button>
    <button type="button" disabled={saving} onClick={handleSave}>{saving ? ui('保存中…') : ui('保存资料')}</button>
    {message && <span className="birth-fill-status" role="status">{message}</span>}
  </div>
}

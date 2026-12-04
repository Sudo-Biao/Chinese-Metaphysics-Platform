import { useEffect, useRef } from 'react'

const dialogs = []
const FOCUSABLE = 'button:not(:disabled), a[href], input:not(:disabled), select:not(:disabled), textarea:not(:disabled), summary, [tabindex]:not([tabindex="-1"])'

// Shared by reading, sign-in and share dialogs. Nested dialogs restore the
// previous reader's focus and only the topmost dialog handles Escape / Tab.
export default function useDialogFocus(ref, onClose, enabled = true) {
  const closeRef = useRef(onClose)
  useEffect(() => { closeRef.current = onClose }, [onClose])
  useEffect(() => {
    const dialog = ref.current
    if (!enabled || !dialog) return
    const previous = document.activeElement
    const overflow = document.body.style.overflow
    const entry = { dialog }
    dialogs.push(entry)
    document.body.style.overflow = 'hidden'
    const controls = () => [...dialog.querySelectorAll(FOCUSABLE)]
      .filter(element => element.tabIndex >= 0 && element.getClientRects().length && !element.closest('[hidden], [inert]'))
    const focusFirst = () => (controls()[0] || dialog).focus({ preventScroll: true })
    if (!dialog.contains(document.activeElement)) focusFirst()
    const isTop = () => dialogs.at(-1) === entry
    const onKey = event => {
      if (!isTop()) return
      if (event.key === 'Escape') {
        event.preventDefault()
        event.stopPropagation()
        closeRef.current?.()
      } else if (event.key === 'Tab') {
        const items = controls(), first = items[0], last = items.at(-1)
        if (!items.length) { event.preventDefault(); dialog.focus() }
        else if (event.shiftKey && (document.activeElement === first || document.activeElement === dialog)) {
          event.preventDefault(); last.focus()
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault(); first.focus()
        }
      }
    }
    const onFocus = event => { if (isTop() && !dialog.contains(event.target)) focusFirst() }
    document.addEventListener('keydown', onKey, true)
    document.addEventListener('focusin', onFocus)
    return () => {
      document.removeEventListener('keydown', onKey, true)
      document.removeEventListener('focusin', onFocus)
      const index = dialogs.indexOf(entry)
      const wasTop = isTop()
      dialogs.splice(index, 1)
      // Removing a parent before its child must not leave scrolling locked.
      if (index < dialogs.length) dialogs[index].restoreOverflow = entry.restoreOverflow ?? overflow
      if (!dialogs.length) document.body.style.overflow = entry.restoreOverflow ?? overflow
      if (wasTop && previous?.isConnected) previous.focus({ preventScroll: true })
    }
  }, [ref, enabled])
}

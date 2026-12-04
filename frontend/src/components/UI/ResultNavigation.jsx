import React, { useEffect, useState } from 'react'
import './ResultNavigation.css'

const PARTS = [
  { key: 'plate', label: '排盘结果', selector: '[data-result-plate], .gv-sizhu, [data-ziwei-chart-export], .gv-ladder-wrap, .gv-jg-grid, .gv-xk-grid, .gv-yz-chain' },
  { key: 'reading', label: '条件解读', selector: '.engine-reading' },
  { key: 'analysis', label: '分项分析', selector: '[data-result-analysis], .tab-bar, [data-ziwei-insights-bar]' },
  { key: 'classics', label: '典籍解读', selector: '.interpret-panel' },
]

function targetFor(root, part) {
  return [...(root?.querySelectorAll(part.selector) || [])].find(node =>
    !node.closest('[hidden]') && node.closest('.result-workspace') === root.closest('.result-workspace'))
}

/** An index of present content, not a tab that hides evidence or recalculates data. */
export default function ResultNavigation({ rootRef, revision }) {
  const [available, setAvailable] = useState([])
  useEffect(() => {
    const root = rootRef.current
    if (!root) return
    function collect() {
      const keys = PARTS.filter(part => targetFor(root, part)).map(part => part.key)
      setAvailable(previous => previous.join() === keys.join() ? previous : keys)
    }
    collect()
    const observer = new window.MutationObserver(collect)
    observer.observe(root, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden'] })
    return () => observer.disconnect()
  }, [rootRef, revision])

  function jump(part) {
    const target = targetFor(rootRef.current, part)
    if (!target) return
    let parent = target.parentElement
    while (parent && parent !== rootRef.current) {
      if (parent.tagName === 'DETAILS') parent.open = true
      parent = parent.parentElement
    }
    target.setAttribute('tabindex', '-1')
    target.scrollIntoView({ block: 'start', behavior: 'instant' })
    target.focus({ preventScroll: true })
  }
  if (available.length < 2) return null
  return <nav className="result-reading-nav" aria-label="本次结果阅读导航">
    <span>本次结果</span>{PARTS.filter(part => available.includes(part.key)).map(part =>
      <button type="button" key={part.key} onClick={() => jump(part)}>{part.label}<span aria-hidden="true">↓</span></button>)}
  </nav>
}

import React, { useEffect, useId, useRef, useState } from 'react'

// Only the small smoke drawing is updated per frame, never the painting or React tree.
// Phase is time based. A pause/resume does not reseed the plume or catch up a hidden tab.
export function useSceneMotion(stage, enabled) {
  const [eligible, setEligible] = useState(false)
  useEffect(() => {
    const el = stage.current
    if (!el || !window.matchMedia) return
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)')
    let visible = false, mounted = true
    const sync = () => { if (mounted) setEligible(visible && !document.hidden && !reduced.matches) }
    const observer = typeof IntersectionObserver === 'function' ? new IntersectionObserver(entries => {
      visible = entries[0]?.isIntersecting === true; sync()
    }) : null
    if (observer) observer.observe(el)
    else { visible = true; queueMicrotask(sync) }
    document.addEventListener('visibilitychange', sync)
    reduced.addEventListener?.('change', sync)
    return () => { mounted=false; observer?.disconnect(); document.removeEventListener('visibilitychange', sync); reduced.removeEventListener?.('change', sync) }
  }, [stage])
  return enabled && eligible
}

// Retarded phase transports each bend up the plume. The base never moves and
// the top widens and dissolves. Bézier tangents remain continuous between knots.
export function plumePath(time, strand) {
  const points = []
  for (let i = 0; i <= 12; i++) {
    const u = i / 12
    const phase = time * .66 - u * 6.6
    const x = 48 + u ** 1.46 * (12 * Math.sin(phase) + 5.6 * Math.sin(phase * 1.47 + .65)
      + strand * (2.6 + 3.1 * Math.sin(phase * .83 + u * 1.9)))
    points.push([x, 156 - 154 * u])
  }
  const xy = p => p.map(n => n.toFixed(2)).join(' ')
  let d = 'M' + xy(points[0])
  for (let i = 1; i < points.length; i++) {
    const a = points[i-1], b = points[i], prev = points[Math.max(0,i-2)], next = points[Math.min(points.length-1,i+1)]
    d += 'C' + xy(a.map((v,k)=>v+(b[k]-prev[k])/6)) + ' ' + xy(b.map((v,k)=>v-(next[k]-a[k])/6)) + ' ' + xy(b)
  }
  return d
}
const strands = [-.76, 0, .84]
const staticPaths = strands.map(s=>plumePath(.8,s))
export function IncenseSmoke({ running }) {
  const svg = useRef(null), elapsed = useRef(.8)
  const gid = useId()
  useEffect(() => {
    if (!running || !window.requestAnimationFrame || !svg.current) return
    const paths = svg.current.querySelectorAll('path')
    let id, last
    const draw = now => {
      if (last != null) elapsed.current += Math.min(64, now-last) / 1000
      last = now
      strands.forEach((s,i)=>paths[i].setAttribute('d',plumePath(elapsed.current,s)))
      id = window.requestAnimationFrame(draw)
    }
    id = window.requestAnimationFrame(draw)
    return () => window.cancelAnimationFrame(id)
  }, [running])
  return <svg ref={svg} className="sanqing-smoke" viewBox="0 0 96 156" aria-hidden="true" fill="none" preserveAspectRatio="none">
    <defs><linearGradient id={gid} gradientUnits="userSpaceOnUse" x1="0" y1="156" x2="0" y2="2">
      <stop stopColor="#ddd9cb" stopOpacity=".38"/><stop offset=".22" stopColor="#f0eee5" stopOpacity=".66"/>
      <stop offset=".55" stopColor="#e1ddd3" stopOpacity=".42"/><stop offset=".8" stopColor="#e1e1dc" stopOpacity=".19"/><stop offset="1" stopColor="#e4e2db" stopOpacity="0"/>
    </linearGradient></defs>
    {strands.map((s,i)=><path key={s} d={staticPaths[i]} stroke={'url(#'+gid+')'} strokeWidth={[3.2,1.45,2.2][i]} opacity={[.32,.92,.37][i]} strokeLinecap="round"/>)}
  </svg>
}

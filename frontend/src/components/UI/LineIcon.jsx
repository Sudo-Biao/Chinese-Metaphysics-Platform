import React from 'react'

const paths = {
  globe: <><circle cx="12" cy="12" r="8.5"/><ellipse cx="12" cy="12" rx="3.6" ry="8.5"/><path d="M3.5 12h17"/></>,
  settings: <><circle cx="12" cy="12" r="3"/><path strokeLinejoin="round" d="M10 3h4v2.2l1.4.6L17 4.2 19.8 7l-1.6 1.6.6 1.4H21v4h-2.2l-.6 1.4 1.6 1.6-2.8 2.8-1.6-1.6-1.4.6V21h-4v-2.2l-1.4-.6L7 19.8 4.2 17l1.6-1.6-.6-1.4H3v-4h2.2l.6-1.4L4.2 7 7 4.2l1.6 1.6 1.4-.6Z"/></>,
  compass: <><circle cx="12" cy="12" r="8.5"/><path d="m15.5 8.5-2.1 4.9-4.9 2.1 2.1-4.9 4.9-2.1Z"/></>,
  search: <><circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 4 4"/></>,
  catalog: <><path d="M5 5.5h14M5 12h14M5 18.5h14"/><path d="M3 5.5h.01M3 12h.01M3 18.5h.01"/></>,
  book: <><path d="M4 5.5c2.8-.8 5.5-.25 8 1.3v12c-2.5-1.55-5.2-2.1-8-1.3v-12Z"/><path d="M20 5.5c-2.8-.8-5.5-.25-8 1.3v12c2.5-1.55 5.2-2.1 8-1.3v-12Z"/></>,
}

export default function LineIcon({ name, size = 18 }) {
  return (
    <svg className="line-icon" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.55" strokeLinecap="square" strokeLinejoin="miter" aria-hidden="true">
      {paths[name] || paths.compass}
    </svg>
  )
}

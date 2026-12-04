import React from 'react'
import { readingBlocks } from '../../utils/readingText'
import './ReadableText.css'

const inline = text => text.split(/(\*\*[^*\n]+\*\*)/g).map((part, index) =>
  part.startsWith('**') && part.endsWith('**') ? <strong key={index}>{part.slice(2, -2)}</strong> : part)

/** For generated explanations only. Original source blocks must stay verbatim. */
export default function ReadableText({ text, className = '', reflow = true, renderInline = inline }) {
  const blocks = readingBlocks(text, { reflow })
  if (!blocks.length) return null
  const renderBlocks = entries => entries.map((block, index) => {
      if (block.type === 'heading') return <h4 key={index}>{renderInline(block.text)}</h4>
      if (block.type === 'verbatim') return <div key={index} className="readable-verbatim">{block.text}</div>
      if (block.items) {
        const List = block.type === 'ordered' ? 'ol' : 'ul'
        return <List key={index} className={block.type === 'ordered' ? 'reading-explicit-list' : undefined} start={block.start || undefined}>{block.items.map((item, i) => <li key={i}>
          {block.markers?.[i] && <span className="reading-list-marker" aria-hidden="true">{block.markers[i]}</span>}
          <div className="reading-list-content">{renderInline(item)}{block.children?.[i] && renderBlocks(block.children[i])}</div>
        </li>)}</List>
      }
      return <p key={index}>{renderInline(block.text)}</p>
    })
  return <div className={`readable-text ${className}`}>{renderBlocks(blocks)}</div>
}

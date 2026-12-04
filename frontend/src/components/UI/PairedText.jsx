import React from 'react'
import ReadableText from './ReadableText'
import { useUiCopy } from '../../i18n/useUiCopy'
import { normalizeGeneratedParagraphBreaks } from '../../utils/readingText'
import './PairedText.css'

export default function PairedText({ wenyan, plain, quote, concise = false, translation, locale }) {
  const ui=useUiCopy()
  return <div className={`paired-text${concise ? ' paired-text-concise' : ''}`}>
    {quote ? <div className="paired-text-original"><small>{ui('典籍引文 · 按所读版本保留原字')}</small><blockquote lang="zh" dir="ltr" translate="no">{quote}</blockquote></div>
      : wenyan && <div className="paired-text-literary"><small>{ui(concise ? '文言简述 · 今拟，非古籍原文' : '文言解说 · 今拟')}</small><p lang="zh" dir="ltr" translate="no">{wenyan}</p></div>}
    {translation && <div className="paired-text-plain" data-claim-translation lang={locale} dir="auto"><small>{ui('译文')}</small><ReadableText text={normalizeGeneratedParagraphBreaks(translation)} /></div>}
    {plain && (translation ? <details><summary>{ui('显示中文原文')}</summary><div lang="zh-CN" dir="ltr" translate="no"><ReadableText text={normalizeGeneratedParagraphBreaks(plain)} /></div></details>
      : <div className="paired-text-plain"><small>{ui(quote ? '白话释义 · 现代解释' : concise ? '现代白话解答' : '对应白话')}</small><ReadableText text={normalizeGeneratedParagraphBreaks(plain)} /></div>)}
  </div>
}

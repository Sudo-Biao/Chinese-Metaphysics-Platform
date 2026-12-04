import React from 'react'

/** Text acquisition and edition collation are separate backend states. */
export default function BookCoverageStatus({ coverage }) {
  const missing = coverage.missing_text_work_titles ?? coverage.missing_full_work_titles ?? []
  const pending = coverage.electronic_witness_pending_titles ?? []
  return <div className="book-coverage-status">
    <p>{coverage.book_requirement_met ? '指定书目目录齐备，仍须逐页校勘'
      : coverage.registered_text_requirement_met ? '登记电子全文已齐，古刊版本待核'
        : '部分专书全文待补；已有文本可分别阅读'}</p>
    {!!pending.length && <p>电子全文已存、古刊待核：{pending.join('、')}。不将待校勘等同于没有全文，也不冒称校勘定本。</p>}
    {!!missing.length && <p>全文待补：{missing.join('、')}。已提取的研究文本与未校转录另列，不能代替已核定本。</p>}
  </div>
}

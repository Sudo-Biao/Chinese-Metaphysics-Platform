import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import test from 'node:test'
import './tools/readingLinks.test.cjs'
const read = path => readFileSync(new URL(path, import.meta.url), 'utf8')
test('homepage credits the public developer exactly once', () => {
  assert.equal(read('./src/App.jsx').split('https://github.com/Sudo-Biao').length, 2)
})
test('text shelf is backed by the authenticated knowledge client', () => {
  const shelf = read('./src/pages/Knowledge/PortableTextShelf.jsx')
  assert.match(shelf, /knowledgeApi\.detailEndpoint/)
  assert.match(shelf, /apiFetch\(path/)
  assert.match(shelf, /translate="no"/)
})

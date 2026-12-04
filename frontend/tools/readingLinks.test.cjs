const test = require('node:test')
const assert = require('node:assert/strict')
test('highlight the two original glyphs, not UTF-16 offsets or inferred punctuation', async () => {
  const { reviewedLines, electronicRange, splitSelection } = await import('../src/pages/Knowledge/reviewedRange.js')
  const original = '甲𠀋巳\n土丙'
  const base = { context_original:original, reviewed_section_id:'printed', text_sha256:'revision1' }
  assert.deepEqual(reviewedLines(base,'?reviewed=printed&revision=revision1&start=1&end=5'),
    [['甲','𠀋巳',''],['','土','丙']])
  const page = { edition_id:'electronic', unit_key:'02', text_sha256:'revision2', total_characters:93, offset:87, text_original:original }
  const params = new URLSearchParams({edition:'electronic',unit:'02',revision:'revision2',start:'88',end:'92'})
  assert.deepEqual(electronicRange(page,params),[88,92])
  assert.deepEqual(splitSelection(original,87,electronicRange(page,params)),['甲','𠀋巳\n土','丙'])
  assert.deepEqual(splitSelection('𠀋巳',88,[88,92]),['','𠀋巳',''])
  for (const [key,value] of [['edition','wrong'],['revision','revision1'],['unit','03'],['end','98'],['start','-1'],['end','88']]) {
    const bad=new URLSearchParams(params); bad.set(key,value); assert.equal(electronicRange(page,bad),null)
  }
  assert(reviewedLines(base,'?reviewed=printed&revision=stale&start=1&end=5').every(row=>!row[1]))
})

// Permanent cover/ink pairs: the original jade/ink-blue family, with cool
// alternatives for adjacent subjects. Filtering must never recolour a volume.
// Colour never encodes a classical judgement or a verification state.
const TONES = {
  jade:   { ink: '#285e4e', wash: '#e0eee6', line: '#609b7d' },
  blue:   { ink: '#2b5979', wash: '#e2edf5', line: '#6997bb' },
  violet: { ink: '#655081', wash: '#eee7f4', line: '#a18ab9' },
  amber:  { ink: '#7a571c', wash: '#f5ebd4', line: '#c4a05a' },
  rose:   { ink: '#884f61', wash: '#f5e5ea', line: '#c28a9b' },
  teal:   { ink: '#28666a', wash: '#dfeeed', line: '#6caaa8' },
  clay:   { ink: '#8b503d', wash: '#f4e6dd', line: '#c28e72' },
  olive:  { ink: '#5a6536', wash: '#eaf0db', line: '#9daa68' },
  indigo: { ink: '#495b89', wash: '#e6eaf6', line: '#899bc3' },
  plum:   { ink: '#784c72', wash: '#f1e5ef', line: '#b88eaf' },
  copper: { ink: '#85572f', wash: '#f2e8d9', line: '#b5976f' },
  slate:  { ink: '#49646a', wash: '#e4edef', line: '#8aa6ac' },
}

const CATEGORY_TONES = {
  基础理论: ['jade', 'blue', 'violet', 'amber'],
  天干地支: ['amber', 'teal', 'rose', 'indigo'],
  八卦易学: ['blue', 'jade', 'indigo', 'olive'],
  星宿天文: ['violet', 'indigo', 'blue', 'plum'],
  十神神煞: ['rose', 'clay', 'plum', 'copper'],
  四柱命理: ['clay', 'amber', 'jade', 'rose'],
  六爻占卜: ['rose', 'teal', 'blue', 'clay'],
  奇门遁甲: ['teal', 'olive', 'indigo', 'amber'],
  风水地理: ['violet', 'jade', 'copper', 'blue'],
  高级系统: ['slate', 'indigo', 'olive', 'plum'],
  实战断法: ['copper', 'clay', 'blue', 'jade'],
  深度专题: ['plum', 'teal', 'rose', 'violet'],
}

const COVERS = [
  ['#2e5849','#a9c9b6'], ['#36644e','#b2d0b9'], ['#304e70','#adc8dc'], ['#6c485a','#d8bbca'],
  ['#345f69','#b8d2d1'], ['#405b7a','#c1d1e1'], ['#446950','#bbd0b8'], ['#594d6b','#d0c2de'],
]
export const catalogCover = position => COVERS[position % COVERS.length]

export function catalogTheme(category, position = 0) {
  const tones = CATEGORY_TONES[category] || ['jade']
  const name = tones[position % tones.length]
  return { name, ...TONES[name] }
}

export function initialKnowledgeView(search = '') {
  const params = new URLSearchParams(search)
  const explicit = params.get('view')
  if (['catalog', 'books', 'compendium'].includes(explicit)) return explicit
  // Original-text links from any module must still open the reader directly.
  return ['edition', 'unit', 'reviewed', 'research', 'domain'].some(key => params.has(key)) ? 'books' : 'catalog'
}

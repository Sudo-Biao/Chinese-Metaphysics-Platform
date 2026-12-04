/**
 * api/client.js
 * Centralised fetch wrapper for all backend calls.
 * Base URL is read from the settings store.
 */
import { useSettingsStore } from '../store/settingsStore';

export function authHeaders() {
  try {
    const auth = JSON.parse(sessionStorage.getItem('bagua_auth') || 'null');
    return auth?.token ? { 'X-User-Token': auth.token } : {};
  } catch {
    return {};
  }
}

export async function readJsonResponse(response) {
  const text = await response.text();
  if (!text) return {};
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(`服务返回了无效响应（HTTP ${response.status}）`);
  }
}

export function apiErrorMessage(payload, status, fallback = '请求失败') {
  const candidate = payload?.detail ?? payload?.message ?? payload?.error ?? payload?.errors;
  if (typeof candidate === 'string' && candidate.trim()) return candidate.trim();
  if (Array.isArray(candidate)) {
    const messages = candidate.map(item => {
      if (typeof item === 'string') return item;
      const location = Array.isArray(item?.loc) ? item.loc.filter(part => part !== 'body').join('.') : '';
      const message = item?.msg || item?.message || '';
      return [location, message].filter(Boolean).join('：');
    }).filter(Boolean);
    if (messages.length) return messages.join('；');
  }
  return status ? `${fallback}（HTTP ${status}）` : fallback;
}

let sessionExpiryDispatched = false;

function signalExpiredSession() {
  try { sessionStorage.removeItem('bagua_auth'); } catch { /* storage unavailable */ }
  if (sessionExpiryDispatched) return;
  sessionExpiryDispatched = true;
  window.dispatchEvent(new CustomEvent('bagua:session-expired'));
  window.setTimeout(() => { sessionExpiryDispatched = false; }, 1000);
}

function localeHeaders(settings) {
  return {
    'X-Locale': settings.locale || 'zh-CN',
    'X-Translation-Enabled': settings.translationEnabled === false ? '0' : '1',
    'X-Show-Original-Classics': settings.showOriginalClassics === false ? '0' : '1',
  };
}

export function llmHeaders(settings) {
  if (!settings.llmProvider || settings.llmProvider === 'server') return { 'X-LLM-Provider': 'server' };
  return {
    'X-LLM-Key': (settings.llmKey || '').trim(),
    'X-LLM-Provider': settings.llmProvider || 'anthropic',
    'X-LLM-Base-Url': (settings.llmBaseUrl || '').trim(),
    'X-LLM-Model': settings.llmModel || '',
    'X-LLM-Style': settings.llmStyle || '',
  };
}

/**
 * Authenticated raw fetch for JSON and streaming endpoints.
 * Every direct business request uses this boundary so session expiry, locale
 * headers and base-URL handling cannot drift between pages.
 */
export async function apiFetch(path, options = {}, config = {}) {
  const settings = useSettingsStore.getState();
  const url = /^https?:\/\//i.test(path) ? path : `${settings.apiBaseUrl}${path}`;
  const includeAuth = config.auth !== false;
  const includeLocale = config.locale !== false;
  const headers = {
    ...(includeAuth ? authHeaders() : {}),
    ...(includeLocale ? localeHeaders(settings) : {}),
    ...(options.headers || {}),
  };
  const response = await fetch(url, { ...options, headers });
  // A late response for an older account must not log out the current one.
  if (response.status === 401 && includeAuth && headers['X-User-Token'] &&
      headers['X-User-Token'] === authHeaders()['X-User-Token']) signalExpiredSession();
  return response;
}

const SEMANTIC_FIELDS = ['question', 'keyword', 'query', 'focus', 'extra_context', 'purpose', 'topic'];

async function normalizeRequestPayload(path, body, settings) {
  if (!body || typeof body !== 'object' || Array.isArray(body)) return body;
  if ((settings.locale || 'zh-CN') === 'zh-CN' || settings.translationEnabled === false) return body;
  if (path.startsWith('/api/v1/i18n/')) return body;
  if (!SEMANTIC_FIELDS.some(field => typeof body[field] === 'string' && body[field].trim())) return body;

  const response = await apiFetch('/api/v1/i18n/normalize-payload', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders(), ...localeHeaders(settings), ...llmHeaders(settings) },
    body: JSON.stringify({ payload: body, source_locale: settings.locale, domain: path }),
  });
  const result = await readJsonResponse(response);
  if (!response.ok || result.success === false) {
    throw new Error(apiErrorMessage(result, response.status, '输入语义标准化失败'));
  }
  const normalizations = result.data?.normalizations || [];
  if (normalizations.some(item => item.translation_required)) {
    throw new Error('当前语言的自由文本输入需要先在设置中配置翻译模型 API Key。');
  }
  return result.data?.payload || body;
}

async function request(method, path, body = null) {
  const settings = useSettingsStore.getState();
  const opts = {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders(),
      ...localeHeaders(settings),
      ...(['/api/v1/i18n/normalize', '/api/v1/i18n/normalize-payload', '/api/v1/i18n/translate'].includes(path)
        ? llmHeaders(settings) : {}),
    },
  };
  if (body) opts.body = JSON.stringify(await normalizeRequestPayload(path, body, settings));

  const res = await apiFetch(path, opts);
  const data = await readJsonResponse(res);

  if (!res.ok || data.success === false) {
    const error = new Error(apiErrorMessage(data, res.status));
    error.status = res.status;
    error.payload = data;
    throw error;
  }
  return data.data;
}

const get  = (path)        => request('GET',  path);
const post = (path, body)  => request('POST', path, body);

// ── BaZi ──────────────────────────────────────────────────
export const baziApi = {
  chart:         (birth)  => post('/api/v1/bazi/chart', birth),
  fortune:       (req)    => post('/api/v1/bazi/fortune', req),
  career:        (birth)  => post('/api/v1/bazi/career', birth),
  marriage:      (birth)  => post('/api/v1/bazi/marriage', birth),
  health:        (birth)  => post('/api/v1/bazi/health', birth),
  wealth:        (birth)  => post('/api/v1/bazi/wealth', birth),
  compatibility: (req)    => post('/api/v1/bazi/compatibility', req),
  chenggu:       (birth)  => post('/api/v1/bazi/chenggu', birth),
  reverse:       (req)    => post('/api/v1/bazi/reverse', req),
};

// ── LiuYao ────────────────────────────────────────────────
export const liuyaoApi = {
  divine:     (req)    => post('/api/v1/liuyao/divine', req),
  hexagrams:  ()       => get('/api/v1/liuyao/hexagrams'),
  hexagram:   (num)    => get(`/api/v1/liuyao/hexagram/${num}`),
  guaStatic:  (num, gender='male') => get(`/api/v1/liuyao/gua_static/${num}?gender=${encodeURIComponent(gender)}`),
  guaCatalog: ()       => get('/api/v1/liuyao/gua_catalog'),
};

// ── QiMen ─────────────────────────────────────────────────
export const qimenApi = {
  layout:     (req) => post('/api/v1/qimen/layout', req),
  now:        ()    => get('/api/v1/qimen/now'),
  hourNow:    ()    => get('/api/v1/qimen/hour-now'),
  hourLayout: (req) => post('/api/v1/qimen/hour-layout', req),
  zeji:       (req) => post('/api/v1/qimen/zeji', req),
};

// ── FengShui ──────────────────────────────────────────────
export const fengshuiApi = {
  analysis: (req) => post('/api/v1/fengshui/analysis', req),
  xuankong: (req) => post('/api/v1/fengshui/xuankong', req),
  yangzhaiSanyao: (req) => post('/api/v1/fengshui/yangzhai_sanyao', req),
  houseReport: (req) => post('/api/v1/fengshui/house_report', req),
  yangzhaiLayout: (men) => get('/api/v1/fengshui/yangzhai_layout?men=' + encodeURIComponent(men)),
  yangzhaiLiushi: (req) => post('/api/v1/fengshui/yangzhai_liushi', req),
  yangzhaiLiushiGuide: (men) => get('/api/v1/fengshui/yangzhai_liushi_guide?men=' + encodeURIComponent(men)),
};

// ── ZiWei ────────────────────────────────────────────
export const ziweiApi = {
  chart:   (req) => post('/api/v1/ziwei/chart', req),
  hours:   ()    => get('/api/v1/ziwei/hours'),
  decade:  (req) => post('/api/v1/ziwei/decade', req),
  triple:  (req) => post('/api/v1/ziwei/triple', req),
};

// ── DateSelection ─────────────────────────────────────────
export const dateApi = {
  select: (req) => post('/api/v1/date-selection/select', req),
};

// ── Knowledge ─────────────────────────────────────────────
export const knowledgeApi = {
  ruleEvidence: id => get('/api/v1/knowledge/corpus/rules/' + encodeURIComponent(id)),
  search:     async (keyword, category) => {
    const settings = useSettingsStore.getState();
    let canonicalKeyword = keyword;
    if ((settings.locale || 'zh-CN') !== 'zh-CN' && settings.translationEnabled !== false && keyword?.trim()) {
      const normalized = await localizationApi.normalize(keyword, settings.locale, 'knowledge-search');
      if (normalized.translation_required) throw new Error('当前语言的知识检索需要先配置翻译模型 API Key。');
      canonicalKeyword = normalized.zh_query;
    }
    return get(`/api/v1/knowledge/search?keyword=${encodeURIComponent(canonicalKeyword)}${category ? `&category=${encodeURIComponent(category)}` : ''}`);
  },
  categories: () => get('/api/v1/knowledge/categories'),
  smartSearch: (keyword) => post('/api/v1/knowledge/smart-search', { keyword }),
  graph:    ()     => get("/api/v1/knowledge/yijing-graph"),
  dailyGuardian: (date) => get(`/api/v1/knowledge/daily-guardian${date ? "?date="+date : ""}`),
  compendiumList: () => get('/api/v1/knowledge/compendium/list'),
  compendiumDetail: (id) => get(`/api/v1/knowledge/compendium/${encodeURIComponent(id)}`),
  books: () => get('/api/v1/knowledge/corpus/books'),
  bookCoverage: () => get('/api/v1/knowledge/corpus/book-coverage'),
  bookSupport: (moduleId) => get(`/api/v1/knowledge/corpus/module-support/${encodeURIComponent(moduleId)}`),
  bookScans: () => get('/api/v1/knowledge/corpus/scans'),
  reviewedSections: () => get('/api/v1/knowledge/corpus/reviewed-sections'),
  reviewedSection: (id) => get(`/api/v1/knowledge/corpus/reviewed-sections/${encodeURIComponent(id)}`),
  bookUnit: (edition, unit, offset = 0) => get(`/api/v1/knowledge/corpus/books/${encodeURIComponent(edition)}/units/${encodeURIComponent(unit)}?offset=${offset}`),
  bookSearch: (keyword, domain = '') => get(`/api/v1/knowledge/corpus/book-search?keyword=${encodeURIComponent(keyword)}&domain=${encodeURIComponent(domain)}`),
  detailEndpoint: (path) => {
    if (!path.startsWith('/api/v1/knowledge/')) throw new Error('非法知识库接口路径');
    return get(path);
  },
};

// ── Localization boundary ─────────────────────────────────
export const localizationApi = {
  locales: () => get('/api/v1/i18n/locales'),
  detect: (browserLocale='', timezone='') =>
    get(`/api/v1/i18n/detect?browser_locale=${encodeURIComponent(browserLocale)}&timezone=${encodeURIComponent(timezone)}`),
  normalize: (text, sourceLocale, domain='general') =>
    post('/api/v1/i18n/normalize', { text, source_locale:sourceLocale, domain }),
  translate: (text, targetLocale, contentKind='analysis') =>
    post('/api/v1/i18n/translate', { text, target_locale:targetLocale, content_kind:contentKind }),
};

// ── Health ────────────────────────────────────────────────
export const systemApi = {
  // Health returns { success, data: { status, version, modules, port } }
  // Use raw fetch so we don't go through the ApiResponse unwrapper
  health: async () => {
    try {
      const res = await apiFetch('/health', {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' },
      }, { auth: false, locale: false });
      if (!res.ok) return { status: 'offline' };
      const json = await res.json();
      // Handle both old format { status:'ok' } and new { success:true, data:{ status:'ok' } }
      if (json.data?.status === 'ok') return json.data;
      if (json.status === 'ok') return json;
      return { status: 'offline' };
    } catch {
      return { status: 'offline' };
    }
  },
};

// ── Classical Knowledge ────────────────────────────────────
export const classicalApi = {
  shishen:      ()     => get('/api/v1/knowledge/classical/shishen'),
  shishenDetail:(name) => get(`/api/v1/knowledge/classical/shishen/${name}`),
  pillars:      ()     => get('/api/v1/knowledge/classical/pillars'),
  dizhi:        ()     => get('/api/v1/knowledge/classical/dizhi'),
  liuyaoTopics: ()     => get('/api/v1/knowledge/classical/liuyao-topics'),
  liuyaoRules:  ()     => get('/api/v1/knowledge/classical/liuyao-rules'),
  qimenMatrix:  ()     => get('/api/v1/knowledge/classical/qimen-matrix'),
  formulas:     ()     => get('/api/v1/knowledge/classical/formulas'),
  mountains:    ()     => get('/api/v1/knowledge/classical/24mountains'),
};

// ── 行文层（AI 叙事，下游护栏强制）──────────────────────────
export const narrationApi = {
  styles:     ()                       => get('/api/v1/narration/styles'),
  synthesize: (master_synthesis, style, use_ai = true) =>
                post('/api/v1/narration/synthesize', { master_synthesis, style, use_ai }),
  synthesizeFull: (chart_data, module, style, use_ai = true) =>
                post('/api/v1/narration/synthesize_full', { chart_data, module, style, use_ai }),
  synthesizeMulti: (charts, style, use_ai = true) =>
                post('/api/v1/narration/synthesize_multi', { charts, style, use_ai }),
  exportDoc:  (payload) => post('/api/v1/narration/export', payload),
  verify:     (master_synthesis, prose) =>
                post('/api/v1/narration/verify', { master_synthesis, prose }),
};

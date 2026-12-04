import { useMemo } from 'react'
import { useSettingsStore } from '../store/settingsStore'
import { sanqingZh, sanqingHant, sanqingEn } from './sanqing'
import { workbenchText } from './workbenchCopy'
import { catalogueText } from './catalogue.js'
import { useCatalogue } from './useCatalogue'

export const CANONICAL_LOCALE = 'zh-CN'

export const SUPPORTED_LOCALES = [
  { code:'zh-CN', nativeName:'简体中文', englishName:'Simplified Chinese', dir:'ltr' },
  { code:'zh-TW', nativeName:'繁體中文', englishName:'Traditional Chinese', dir:'ltr' },
  { code:'en-US', nativeName:'English', englishName:'English', dir:'ltr' },
  { code:'ja-JP', nativeName:'日本語', englishName:'Japanese', dir:'ltr' },
  { code:'ko-KR', nativeName:'한국어', englishName:'Korean', dir:'ltr' },
  { code:'es-ES', nativeName:'Español', englishName:'Spanish', dir:'ltr' },
  { code:'fr-FR', nativeName:'Français', englishName:'French', dir:'ltr' },
  { code:'de-DE', nativeName:'Deutsch', englishName:'German', dir:'ltr' },
  { code:'pt-BR', nativeName:'Português', englishName:'Portuguese', dir:'ltr' },
  { code:'ru-RU', nativeName:'Русский', englishName:'Russian', dir:'ltr' },
  { code:'ar-SA', nativeName:'العربية', englishName:'Arabic', dir:'rtl' },
  { code:'hi-IN', nativeName:'हिन्दी', englishName:'Hindi', dir:'ltr' },
]

const zh = {
  ...sanqingZh,
  'app.title':'八卦推演', 'app.subtitle':'古籍证据与条件推演',
  'app.platform':'中国传统术数平台', 'common.loading':'加载中…',
  'common.settings':'系统设置', 'common.language':'语言', 'common.save':'保存',
  'service.online':'服务可用', 'service.offline':'服务未连接', 'service.checking':'检查中',
  'service.onlineTitle':'计算服务可用', 'service.offlineTitle':'计算服务未连接', 'service.checkingTitle':'正在检查计算服务',
  'nav.label':'功能模块', 'nav.sanqing.name':'三清', 'nav.sanqing.desc':'每日上香礼敬',
  'nav.guardian.name':'日课', 'nav.guardian.desc':'每日历注',
  'nav.agent.name':'问答', 'nav.agent.desc':'证据辅助解读', 'nav.yijing.name':'易学', 'nav.yijing.desc':'卦爻知识图谱',
  'nav.bazi.name':'八字', 'nav.bazi.desc':'四柱条件合参', 'nav.ziwei.name':'紫微', 'nav.ziwei.desc':'十二宫与四化',
  'nav.dayun.name':'择日', 'nav.dayun.desc':'用事条件筛选', 'nav.qimen.name':'奇门', 'nav.qimen.desc':'九宫时空模型',
  'nav.liuyao.name':'六爻', 'nav.liuyao.desc':'纳甲条件占断', 'nav.fengshui.name':'风水', 'nav.fengshui.desc':'玄空与阳宅',
  'nav.knowledge.name':'典籍', 'nav.knowledge.desc':'原文与规则检索',
  'auth.accountActions':'账户操作', 'auth.login':'登录', 'auth.register':'创建账户', 'auth.username':'用户名',
  'auth.source':'原文', 'auth.sourceDesc':'保留版本与出处', 'auth.rules':'规则', 'auth.rulesDesc':'展示前提与例外', 'auth.conclusion':'结论', 'auth.conclusionDesc':'区分事实与推导',
  'auth.lengthRule':'≥6位', 'auth.upperRule':'大写', 'auth.lowerRule':'小写', 'auth.numberRule':'数字',
  'auth.password':'密码', 'auth.displayName':'显示名称', 'auth.optional':'可选', 'auth.usernamePlaceholder':'请输入用户名',
  'auth.passwordPlaceholder':'请输入密码', 'auth.confirmPassword':'确认密码', 'auth.confirmPasswordPlaceholder':'请再次输入相同密码',
  'auth.showPassword':'显示密码', 'auth.hidePassword':'隐藏密码', 'auth.show':'显示', 'auth.hide':'隐藏',
  'auth.matchRule':'两次一致', 'auth.passwordMismatch':'两次输入的密码不一致',
  'auth.passwordWhitespace':'密码开头和结尾不能包含空格', 'auth.displayNamePlaceholder':'用于应用内展示',
  'auth.passwordInvalid':'密码需至少6位，含大写+小写+数字', 'auth.failed':'操作失败',
  'auth.verifying':'正在验证…', 'auth.enter':'进入系统', 'auth.create':'创建并进入',
  'auth.sessionNote':'登录状态仅保留在当前浏览器会话中，关闭会话后需要重新登录。',
  'auth.close':'关闭登录窗口', 'auth.eyebrow':'古典知识 · 条件推演', 'auth.lead':'古籍证据、专业规则与条件推演工作台',
  'auth.identity':'身份验证', 'auth.restoring':'正在恢复会话', 'auth.start':'登录后开始使用',
  'auth.restoringDesc':'正在向服务端确认当前登录状态，请稍候。', 'auth.startDesc':'排盘、知识库、推演工具及个人记录仅对已登录用户开放。',
  'auth.verifySession':'核验安全会话…', 'auth.loginPanel':'账户登录', 'auth.logout':'退出登录',
  'settings.languageTitle':'语言与翻译', 'settings.languageDesc':'中文是唯一推演底层；其他语言在输入和输出边界进行受约束翻译。',
  'settings.interfaceLanguage':'界面与回答语言', 'settings.canonicalCore':'底层运行语言', 'settings.canonicalValue':'简体中文（固定）',
  'settings.translationAgent':'动态翻译 Agent', 'settings.translationAgentDesc':'非中文提问先标准化为中文，答案校验完成后再翻译。',
  'settings.classicalOriginal':'始终显示古籍中文原文', 'settings.classicalOriginalDesc':'译文只作为附属解释，不替换原文与出处。',
  'settings.modelRequired':'动态翻译使用“AI 模型”页配置的模型和 API Key。',
  'settings.autoLocale':'根据地区自动选择', 'settings.autoLocaleDesc':'优先使用边缘代理提供的 IP 国家码；不可用时参考浏览器语言和时区。',
  'settings.detectedLocale':'当前识别结果', 'settings.detectingLocale':'等待地区识别',
  'settings.sourceIp':'IP 地区', 'settings.sourceBrowser':'浏览器语言', 'settings.sourceHeader':'请求语言', 'settings.sourceTimezone':'时区', 'settings.sourceDefault':'默认值', 'settings.sourceManual':'手动选择',
}

const en = {
  ...sanqingEn,
  'app.title':'Bagua Reasoning', 'app.subtitle':'Classical evidence and conditional reasoning',
  'app.platform':'Chinese Metaphysics Platform', 'common.loading':'Loading…',
  'common.settings':'Settings', 'common.language':'Language', 'common.save':'Save',
  'service.online':'Service online', 'service.offline':'Service offline', 'service.checking':'Checking',
  'service.onlineTitle':'Calculation service is available', 'service.offlineTitle':'Calculation service is unavailable', 'service.checkingTitle':'Checking calculation service',
  'nav.label':'Modules', 'nav.sanqing.name':'Three Pure Ones', 'nav.sanqing.desc':'Daily incense reverence',
  'nav.guardian.name':'Almanac', 'nav.guardian.desc':'Daily calendar notes',
  'nav.agent.name':'Advisor', 'nav.agent.desc':'Evidence-assisted reading', 'nav.yijing.name':'Yi Studies', 'nav.yijing.desc':'Hexagram knowledge graph',
  'nav.bazi.name':'BaZi', 'nav.bazi.desc':'Four Pillars analysis', 'nav.ziwei.name':'Zi Wei', 'nav.ziwei.desc':'Twelve palaces and transformations',
  'nav.dayun.name':'Date Selection', 'nav.dayun.desc':'Purpose-based date screening', 'nav.qimen.name':'Qi Men', 'nav.qimen.desc':'Nine-palace time-space model',
  'nav.liuyao.name':'Liu Yao', 'nav.liuyao.desc':'Six-line divination', 'nav.fengshui.name':'Feng Shui', 'nav.fengshui.desc':'Flying Stars and residences',
  'nav.knowledge.name':'Classics', 'nav.knowledge.desc':'Original sources and rules',
  'auth.accountActions':'Account actions', 'auth.login':'Sign in', 'auth.register':'Create account', 'auth.username':'Username',
  'auth.source':'Source', 'auth.sourceDesc':'Preserve editions and provenance', 'auth.rules':'Rules', 'auth.rulesDesc':'Show conditions and exceptions', 'auth.conclusion':'Conclusion', 'auth.conclusionDesc':'Separate facts from inference',
  'auth.lengthRule':'6+ chars', 'auth.upperRule':'Uppercase', 'auth.lowerRule':'Lowercase', 'auth.numberRule':'Number',
  'auth.password':'Password', 'auth.displayName':'Display name', 'auth.optional':'optional', 'auth.usernamePlaceholder':'Enter username',
  'auth.passwordPlaceholder':'Enter password', 'auth.confirmPassword':'Confirm password', 'auth.confirmPasswordPlaceholder':'Enter the same password again',
  'auth.showPassword':'Show password', 'auth.hidePassword':'Hide password', 'auth.show':'Show', 'auth.hide':'Hide',
  'auth.matchRule':'Passwords match', 'auth.passwordMismatch':'The two passwords do not match',
  'auth.passwordWhitespace':'A password cannot start or end with spaces', 'auth.displayNamePlaceholder':'Shown inside the application',
  'auth.passwordInvalid':'Use 6+ characters with uppercase, lowercase and a number', 'auth.failed':'Operation failed',
  'auth.verifying':'Verifying…', 'auth.enter':'Enter', 'auth.create':'Create and enter',
  'auth.sessionNote':'Your sign-in is kept only for this browser session.', 'auth.close':'Close sign-in dialog',
  'auth.eyebrow':'Classical knowledge · conditional reasoning', 'auth.lead':'A workbench for classical evidence, professional rules and conditional analysis',
  'auth.identity':'Identity verification', 'auth.restoring':'Restoring session', 'auth.start':'Sign in to begin',
  'auth.restoringDesc':'Confirming your session with the server.', 'auth.startDesc':'Charts, the knowledge base, reasoning tools and personal records require sign-in.',
  'auth.verifySession':'Verifying secure session…', 'auth.loginPanel':'Account sign in', 'auth.logout':'Sign out',
  'settings.languageTitle':'Language and translation', 'settings.languageDesc':'Chinese remains the canonical reasoning layer. Other languages are translated at controlled input and output boundaries.',
  'settings.interfaceLanguage':'Interface and answer language', 'settings.canonicalCore':'Canonical engine language', 'settings.canonicalValue':'Simplified Chinese (fixed)',
  'settings.translationAgent':'Dynamic translation agent', 'settings.translationAgentDesc':'Non-Chinese questions are normalized to Chinese; verified answers are translated before display.',
  'settings.classicalOriginal':'Always show original Chinese classics', 'settings.classicalOriginalDesc':'Translations are annotations and never replace source text or citations.',
  'settings.modelRequired':'Dynamic translation uses the model and API key configured under AI Model.',
  'settings.autoLocale':'Choose by region automatically', 'settings.autoLocaleDesc':'Uses the IP country supplied by the edge proxy first, then browser language and timezone.',
  'settings.detectedLocale':'Current detection', 'settings.detectingLocale':'Waiting for region detection',
  'settings.sourceIp':'IP region', 'settings.sourceBrowser':'Browser language', 'settings.sourceHeader':'Request language', 'settings.sourceTimezone':'Timezone', 'settings.sourceDefault':'Default', 'settings.sourceManual':'Manual selection',
}

const localeOverrides = {
  'zh-CN': zh,
  'zh-TW': { ...zh, ...sanqingHant, 'common.language':'語言', 'auth.login':'登入', 'auth.register':'建立帳戶', 'auth.username':'使用者名稱', 'auth.password':'密碼', 'auth.enter':'進入系統', 'auth.logout':'登出', 'settings.languageTitle':'語言與翻譯', 'settings.interfaceLanguage':'介面與回答語言', 'settings.canonicalValue':'簡體中文（固定）' },
  'en-US': en,
  'ja-JP': { ...en, 'common.language':'言語', 'auth.login':'ログイン', 'auth.register':'アカウント作成', 'auth.username':'ユーザー名', 'auth.password':'パスワード', 'auth.enter':'システムへ', 'auth.logout':'ログアウト', 'settings.languageTitle':'言語と翻訳', 'settings.interfaceLanguage':'表示・回答言語' },
  'ko-KR': { ...en, 'common.language':'언어', 'auth.login':'로그인', 'auth.register':'계정 만들기', 'auth.username':'사용자 이름', 'auth.password':'비밀번호', 'auth.enter':'시스템 입장', 'auth.logout':'로그아웃', 'settings.languageTitle':'언어 및 번역', 'settings.interfaceLanguage':'인터페이스 및 답변 언어' },
  'es-ES': { ...en, 'common.language':'Idioma', 'auth.login':'Iniciar sesión', 'auth.register':'Crear cuenta', 'auth.username':'Usuario', 'auth.password':'Contraseña', 'auth.enter':'Entrar', 'auth.logout':'Cerrar sesión', 'settings.languageTitle':'Idioma y traducción', 'settings.interfaceLanguage':'Idioma de interfaz y respuestas' },
  'fr-FR': { ...en, 'common.language':'Langue', 'auth.login':'Se connecter', 'auth.register':'Créer un compte', 'auth.username':'Identifiant', 'auth.password':'Mot de passe', 'auth.enter':'Entrer', 'auth.logout':'Se déconnecter', 'settings.languageTitle':'Langue et traduction', 'settings.interfaceLanguage':'Langue de l’interface et des réponses' },
  'de-DE': { ...en, 'common.language':'Sprache', 'auth.login':'Anmelden', 'auth.register':'Konto erstellen', 'auth.username':'Benutzername', 'auth.password':'Passwort', 'auth.enter':'Öffnen', 'auth.logout':'Abmelden', 'settings.languageTitle':'Sprache und Übersetzung', 'settings.interfaceLanguage':'Oberflächen- und Antwortsprache' },
  'pt-BR': { ...en, 'common.language':'Idioma', 'auth.login':'Entrar', 'auth.register':'Criar conta', 'auth.username':'Usuário', 'auth.password':'Senha', 'auth.logout':'Sair', 'settings.languageTitle':'Idioma e tradução', 'settings.interfaceLanguage':'Idioma da interface e das respostas' },
  'ru-RU': { ...en, 'common.language':'Язык', 'auth.login':'Войти', 'auth.register':'Создать аккаунт', 'auth.username':'Имя пользователя', 'auth.password':'Пароль', 'auth.enter':'Войти', 'auth.logout':'Выйти', 'settings.languageTitle':'Язык и перевод', 'settings.interfaceLanguage':'Язык интерфейса и ответов' },
  'ar-SA': { ...en, 'common.language':'اللغة', 'auth.login':'تسجيل الدخول', 'auth.register':'إنشاء حساب', 'auth.username':'اسم المستخدم', 'auth.password':'كلمة المرور', 'auth.enter':'دخول', 'auth.logout':'تسجيل الخروج', 'settings.languageTitle':'اللغة والترجمة', 'settings.interfaceLanguage':'لغة الواجهة والإجابات' },
  'hi-IN': { ...en, 'common.language':'भाषा', 'auth.login':'साइन इन', 'auth.register':'खाता बनाएँ', 'auth.username':'उपयोगकर्ता नाम', 'auth.password':'पासवर्ड', 'auth.enter':'प्रवेश करें', 'auth.logout':'साइन आउट', 'settings.languageTitle':'भाषा और अनुवाद', 'settings.interfaceLanguage':'इंटरफ़ेस और उत्तर की भाषा' },
}

export function normalizeLocale(value) {
  const found = SUPPORTED_LOCALES.find(item => item.code.toLowerCase() === String(value || '').toLowerCase())
  return found?.code || CANONICAL_LOCALE
}

export function translate(locale, key, vars = {}) {
  const normalized = normalizeLocale(locale)
  const operation = { 'auth.temporarilyUnavailable':'服务暂不可用', 'auth.retrySessionDesc':'账户凭据已保留，验证成功前不会显示个人资料。请稍后重试。',
    'auth.retrySession':'重试验证', 'reader.source':'原文出处', 'reader.return':'返回原页面' }[key]
  if(operation)return workbenchText(normalized,operation)
  const dictionary = localeOverrides[normalized] || en
  const curated=normalized==='zh-CN'||normalized==='en-US'||dictionary[key]!==((normalized==='zh-TW'?zh:en)[key])
  let value = (curated?dictionary[key]:undefined) ?? catalogueText(normalized,zh[key]) ?? dictionary[key] ?? en[key] ?? zh[key] ?? key
  Object.entries(vars).forEach(([name, replacement]) => { value = value.replaceAll(`{${name}}`, String(replacement)) })
  return value
}

export function useI18n() {
  const locale = useSettingsStore(state => state.locale)
  const ready=useCatalogue(locale)
  return useMemo(() => {
    const normalized = normalizeLocale(locale)
    const meta = SUPPORTED_LOCALES.find(item => item.code === normalized) || SUPPORTED_LOCALES[0]
    return { locale:normalized, ready, direction:meta.dir, localeMeta:meta, t:(key, vars) => translate(normalized, key, vars) }
  }, [locale,ready])
}

export { useUiCopy } from './useUiCopy'

export function localizeModules(modules, t) {
  return modules.map(module => ({
    ...module,
    name: t(`nav.${module.id}.name`),
    desc: t(`nav.${module.id}.desc`),
  }))
}

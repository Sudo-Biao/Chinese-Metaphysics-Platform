import React,{useSyncExternalStore} from 'react'
import {useSettingsStore} from '../store/settingsStore'
import {catalogueFailed,subscribeCatalogue} from './catalogue.js'

// Bundled with the shell: an unavailable language file cannot translate its own error.
const copy={
  'zh-TW':['未能載入所選語言，部分內容將顯示原文。','重新載入'],
  'en-US':['The language pack could not be loaded. Some text is shown in its original language.','Reload page'],
  'ja-JP':['言語ファイルを読み込めませんでした。一部は原文で表示されます。','再読み込み'],
  'ko-KR':['언어 파일을 불러오지 못했습니다. 일부 내용은 원문으로 표시됩니다.','새로고침'],
  'es-ES':['No se pudo cargar el idioma. Parte del contenido se muestra en su idioma original.','Recargar página'],
  'fr-FR':["Impossible de charger la langue choisie. Une partie du contenu reste dans sa langue d’origine.",'Recharger la page'],
  'de-DE':['Das Sprachpaket konnte nicht geladen werden. Einige Texte erscheinen in der Originalsprache.','Seite neu laden'],
  'pt-BR':['Não foi possível carregar o idioma. Parte do conteúdo aparece no idioma original.','Recarregar página'],
  'ru-RU':['Не удалось загрузить языковой пакет. Часть текста показана на языке оригинала.','Обновить страницу'],
  'ar-SA':['تعذّر تحميل حزمة اللغة. يظهر بعض المحتوى بلغته الأصلية.','إعادة تحميل الصفحة'],
  'hi-IN':['भाषा पैक लोड नहीं हो सका। कुछ सामग्री मूल भाषा में दिखाई दे रही है।','पेज फिर लोड करें'],
}
export default function CatalogueNotice(){
  const locale=useSettingsStore(s=>s.locale)
  const failed=useSyncExternalStore(subscribeCatalogue,()=>catalogueFailed(locale),()=>false)
  if(!failed||!copy[locale])return null
  const [message,action]=copy[locale]
  return <aside className="catalogue-notice" role="alert" lang={locale} dir="auto">{message}{' '}
    <button type="button" onClick={()=>window.location.reload()}>{action}</button></aside>
}

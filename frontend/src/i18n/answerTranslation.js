// Translation is a presentation attachment, never an edit to evidence or its receipt.
export function questionInputError(message,ui){
  return /^(问题翻译暂不可用|当前语言需要配置翻译模型|未配置翻译模型|译文未完整保留|译文出现新增数值)/.test(message||'')?
    ui('输入无法翻译，请检查模型设置并重试。'):message
}
export function answerTranslation(meta) {
  if (!meta || !('translated' in meta || meta.translation_error || meta.translation_notice)) return null
  return { locale:meta.target_locale, translated:meta.translated===true,
    items:Array.isArray(meta.claim_translations)?meta.claim_translations:[],
    notice:meta.translation_error?'翻译暂不可用，已保留中文':meta.translation_notice?'没有可翻译的解说，保留原始记录。':null }
}

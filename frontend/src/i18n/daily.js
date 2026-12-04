import { useI18n } from './index'
import { catalogueText } from './catalogue.js'

// Canonical data, quotations and editorial notes remain Chinese. These are UI labels.
const copy = {
  '翻阅日课':['翻閱日課','Browse dates'], '前一日':['前一日','Previous day'], '后一日':['後一日','Next day'], '日支':['日支','Day branch'],
  '前日':['前日','Prev'], '次日':['次日','Next'],
  '日课分享图':['日課分享圖','Daily almanac poster'], '下载分享图':['下載分享圖','Download PNG'], '放大阅读':['放大閱讀','Reading size'], '分享图预览':['分享圖預覽','Poster preview'],
  '读今日历注，循次读经。':['讀今日曆注，循次讀經。','Read the day’s almanac and the next passage in sequence.'],
  '项目历法与规则':['專案曆法與規則','In-app calendar and rules'], '下一节气':['下一節氣','Next term'],
  '星宿':['星宿','Lunar mansion'], '纳音':['納音','Nayin'], '未载':['未載','Not recorded'],
  '农历未载':['農曆未載','Lunar date not recorded'], '项目题签':['專案題簽','Editorial caption'],
  '项目编辑意象，不作宜忌依据。':['專案編輯意象，不作宜忌依據。','An editorial motif, not a rule for this day.'],
  '宿歌诀':['宿歌訣',' · mansion verse'],
  '日课':['日課','Daily almanac'], '日课日期':['日課日期','Almanac date'], '今日':['今日','Today'],
  '生成分享图':['產生分享圖','Create share image'], '生成中…':['產生中…','Preparing…'],
  '农历':['農曆','Lunar date'], '年月日干支':['年月日干支','Year · month · day stems and branches'],
  '节气时段':['節氣時段','Solar term'], '建除':['建除','Day officer'], '值日天神':['值日天神','Day spirit'],
  '宜':['宜','Listed in favour'], '忌':['忌','Listed against'], '项':['項','items'],
  '十二时辰':['十二時辰','Twelve double hours'], '选择时辰，查看该时历注':['選擇時辰，查看該時曆注','Select an hour to read its entries'],
  '时宜':['時宜','Hour: in favour'], '时忌':['時忌','Hour: against'], '更多历注':['更多曆注','More almanac entries'],
  '星宿、神煞、方位与交节':['星宿、神煞、方位與交節','Mansion, spirits, directions and solar terms'],
  '用事对读':['用事對讀','Comparing entries'], '对照原条与当日条件':['對照原條與當日條件','Read the source alongside this date'],
  '循序读经':['循序讀經','Reading in sequence'], '轮读':['輪讀','Reading'], '白话':['白話','Reading guide'],
  '读本篇经传':['讀本篇經傳','Read this chapter'], '原条与当日条件':['原條與當日條件','Source and date-specific conditions'],
  '返回日课':['返回日課','Back to almanac'], '现代白话':['現代白話','Plain-language commentary'],
  '先分清两种记录':['先分清兩種記錄','Two kinds of entries'], '本日历注':['本日曆注','Daily entry'],
  '本例条件':['本例條件','Conditions on this date'], '能解释到哪一步？':['能解釋到哪一步？','What can the evidence explain?'],
  '回看当日完整宜忌':['回看當日完整宜忌','Return to the full daily entries'], '关闭':['關閉','Close'],
  '前往全本书库阅读':['前往全本書庫閱讀','Open the whole edition'], '打开书库原文':['開啟書庫原文','Open source in library'],
  '读经与历注解读':['讀經與曆注解讀','Commentary on the reading and almanac'],
}
export function useDailyCopy() {
  const {locale} = useI18n()
  return {locale, ui:value=>locale==='zh-CN'?value:(catalogueText(locale,value) ?? (locale==='zh-TW'?copy[value]?.[0]:locale==='en-US'?copy[value]?.[1]:null) ?? value)}
}

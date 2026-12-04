// Static interface strings only. Never translate an engine enum, citation, or
// a user's input in place. The Chinese key remains the canonical API value.
import { catalogueText } from './catalogue.js'
const english=Object.fromEntries(`
问答|Questions
问清缘由，读懂出处。|Ask a question and trace its sources.
今天想了解什么？|What would you like to understand?
读章、辨义、讨论方法，都可以直接提问。只有需要结合命盘时，才补充生辰。|Ask about a text, a term or a method. Add birth details only for a personal chart.
新对话|New conversation
读懂古籍|Read a classic
理解规则|Understand a rule
比较方法|Compare methods
结合命盘|Use my chart
《周易》中的卦辞与爻辞有什么区别？|How do hexagram and line statements differ in the Zhouyi?
五行的相生、相克与制化，应怎样区分？|How do generation, restraint and regulation differ in the Five Phases?
八字、紫微与六爻分别适合讨论哪些问题？|Which questions do BaZi, Zi Wei and Six Lines traditionally address?
请结合我的生辰，解释命盘中的日主与十神。|Using my birth details, explain the day master and Ten Gods in my chart.
生辰资料|Birth details
编辑生辰|Edit birth details
选填|Optional
输入问题|Your question
写下你的问题…|Write your question…
继续提问…|Ask a follow-up…
继续提问|Ask a follow-up
阅读最新解答|Read the latest answer
发送|Send
停止生成|Stop
本次提问|Your question
本次解答|Answer
核对本题出处 ↓|Check this answer’s sources
重新编辑这个问题|Edit this question
讨论范围|Topic
按问题识别|Choose from the question
各模块独立解答 · 依据复核始终开启|Each module answers separately. Evidence checks stay on.
确认并使用生辰|Confirm birth details
移除生辰资料|Remove birth details
收起生辰资料|Close birth details
仅在需要个人排盘时使用。填写并核对历法与日期，确认后才会附入问题。|Only for personal charts. Check the calendar and date before attaching these details.
按所选历法换算，保留时、分。暂按当地钟表时间排盘，不作真太阳时校正。|The chart uses the selected calendar and local clock time, including minutes; no apparent solar time correction is applied here.
结合问题与已有结果，先作简短文言说明，再给现代白话解答；完成复核后呈现。|Answers begin with a short literary summary, followed by a plain-language explanation and its evidence.
前往设置|Open settings
出生资料|Birth details
出生信息|Birth details
出生日期|Date of birth
出生时间|Time of birth
出生时刻|Birth hour
出生分钟|Birth minute
农历年|Lunar year
农历月|Lunar month
农历日|Lunar day
公历年|Gregorian year
公历月|Gregorian month
公历日|Gregorian day
日期|Date
年份|Year
年|Year
月|Month
日|Day
分钟|Minute
时辰|Birth hour
性别|Sex
男|Male
女|Female
男命|Male
女命|Female
历法|Calendar
公历|Gregorian
农历|Lunar
闰月|Leap month
请先填写年月|Enter a year and month first
该年没有这个闰月|No such leap month in this year
本月可选普通月或闰月|Choose the regular or the leap month
该年没有这个闰月，请核对历法。|This leap month does not exist in that year. Check the calendar.
请选择|Select
选择时间|Select a time
出生地|Birthplace
出生地与其他设置|Birthplace and other settings
省份 / 地区|Province or region
省份 / 地区 · 选填|Province or region (optional)
选择地区|Choose a region
出生城市 · 选填|City of birth (optional)
城市|City
使用已存资料|Use saved details
保存资料|Save details
保存结果|Save result
已存档|Saved
保存中…|Saving…
查看档案 →|View saved charts
我的资料与命盘|My details and saved charts
原文出处|Source text
返回原页面|Return to previous page
完整篇卷|Complete text
全书依据|Book sources
前往全本书库|Open the full-text library
进入书库|Open library
原典依据|Cited sources
原典出处|Original sources
阅读线索|Further reading
本次没有返回可定位的原典，不将这段答文当作古籍引文。|No located primary passage accompanies this answer. Do not treat it as a quotation.
服务暂不可用|Service temporarily unavailable
账户凭据已保留，验证成功前不会显示个人资料。请稍后重试。|Your session has been kept. Personal data stays locked until verification succeeds. Try again shortly.
重试验证|Retry verification
八字|BaZi
四柱命理与条件合参|Read the Four Pillars and the conditions that qualify them.
命盘|Chart
四柱命盘|Four Pillars chart
日主|Day master
运势|Cycles
事业|Career
婚姻|Marriage
健康|Health
财运|Wealth
合婚|Compatibility
称骨|Bone-weight method
日主分析|Day master analysis
大运流年|Decades and years
事业分析|Career reading
婚姻分析|Marriage reading
健康分析|Health reading
财运分析|Wealth reading
先排出四柱，再读日主、月令与十神。|Cast the four pillars, then examine the day master, month command and Ten Gods.
排盘前核对|Check before casting
示例资料|Example details
资料齐全|Ready
待填写|Incomplete
已填写|Entered
账号资料|Account details
本次分析|Analysis
未指定|Not specified
先看盘面事实，再读成格条件、反例与未决项。神煞与诊断分不单独决定结论。|Read the placements first, then the conditions, exceptions and unresolved points. Indicators and scores alone do not decide the interpretation.
开始推算|Calculate chart
开始合参|Compare charts
推算中…|Calculating…
当前为示例资料，可直接试排，或改为自己的生辰。|These are example details. Try the chart or enter your own.
出生资料已就绪，请核对后推算。|Check the birth details, then calculate.
双方资料齐全，可开始合参。|Both records are ready to compare.
复制命盘|Copy chart
分享图|Share image
紫微|Zi Wei
紫微斗数|Zi Wei Dou Shu
十二宫命盘|Twelve-palace chart
起紫微斗数盘 ▶|Cast Zi Wei chart
起紫微斗数盘|Cast Zi Wei chart
起盘中…|Casting chart…
排盘设置|Chart settings
农历（阴历）|Lunar calendar
公历（阳历）|Gregorian calendar
择日|Date selection
按用事比选一月中的日子。|Compare dates in a month for a particular activity.
占问事项|Activity
查询月份|Month to examine
个人生辰（可选）|Birth details (optional)
择日理论精要|How dates are compared
婚嫁|Wedding
开业|Business opening
动土|Groundbreaking
搬家|Moving house
出行|Travel
求医|Medical visit
祭祀|Ritual observance
签约|Signing an agreement
安床|Setting a bed
剃胎发|First haircut
推算吉日 ▶|Compare dates
推算吉日|Compare dates
择日结果|Date selection results
修改条件|Edit criteria
候选列表|Candidate dates
日历|Calendar
所选日期|Selected date
所选候选日|Selected candidate
本日的用事条件|Conditions for this date
查看用事条件与依据 ↗|View conditions and sources
为什么列入候选|Why it is a candidate
再核对什么|What to verify next
奇门|Qi Men
奇门遁甲|Qi Men Dun Jia
先定时间与盘型，再起局。|Choose the time and chart type before casting.
以什么时间起局？|Which time should the chart use?
即时起局取当前时刻，也可以指定过去或将来。|Use the current time or select another date and hour.
即时起局|Use current time
指定时间|Choose a time
起局时间|Chart time
日期与时刻|Date and time
小时（0–23）|Hour (0–23)
求测人生年（选填）|Birth year (optional)
仅定年命宫时填写|Only for locating the birth-year palace
怎样读这张盘？|How should this chart be read?
选择盘型和占问类型，两项并列，不先给断语。|Select the chart type and topic before interpreting.
盘型|Chart type
日盘|Daily chart
时盘（时家奇门）|Hourly chart
时家九宫飞布|Hourly nine-palace chart
日时双盘（实验）|Dual chart (experimental)
这是项目的日时双盘对照模型，不等同于《协纪》置闰主盘。|This experimental comparison of day and hour layers is not the Xieji intercalated chart.
本实验盘用于日时两层对照。查看具体用事的用神落宫与条件，请在修改参数中选择时家九宫飞布。|This experimental chart compares day and hour layers. To read the relevant palace for a particular question, select the hourly nine-palace chart in the settings.
本次主盘没有返回分项用事解读；可在同页核对九宫星门与用神定位。|No topic-specific reading was returned. Check the stars, gates and selected palace on this chart.
岁运查询日期（公历）|Forecast date (Gregorian)
请选择 1900 至 2100 年内的有效查询日期。|Choose a valid date between 1900 and 2100.
占问类型|Topic
综合|General
工作|Work
感情|Relationships
占问事项（选填）|Question (optional)
写下想讨论的具体问题…|Write the question you want to explore…
时间与盘型可以在起局后重新修改。|You can change the time and chart type after casting.
请填写 1900 至 2100 年间的有效日期。|Enter a valid date between 1900 and 2100.
起局排盘|Cast chart
起局中…|Casting…
六爻|Six Lines
六爻占卜|Six Lines divination
起卦|Cast
卦定式|Line patterns
卦象库|Hexagrams
用卦指南|Reading guide
铜钱法|Three coins
三枚铜钱摇六次|Cast three coins six times
蓍草法|Yarrow method
按爻值概率模拟，不是逐变揲蓍|Simulates line probabilities, not individual stalk divisions
时间法|By time
年月日時起例取数；后续另作纳甲解读|Derive numbers from the date and hour before reading the lines
数字输入|Enter numbers
三数生成六爻（项目约定，非已校古法）|Generate six lines from three numbers (a project convention)
手动输入|Manual lines
开始起卦 ▶|Cast hexagram
开始起卦|Cast hexagram
修改起卦条件|Edit casting details
风水|Feng Shui
进入玄空宅盘 ↗|Flying Star chart
进入阳宅三要 ↗|Three Essentials
玄空宅盘|Flying Star house chart
阳宅三要|Three Essentials
朝南|Facing south
朝北|Facing north
朝东|Facing east
朝西|Facing west
朝东北|Facing northeast
朝东南|Facing southeast
朝西南|Facing southwest
朝西北|Facing northwest
易学|Yi studies
易学知识图谱|Yi knowledge atlas
关系清单|Relation list
图谱视图|Graph view
全部知识|All topics
基础关系|Core relations
搜索知识节点|Search nodes
搜索知识节点…|Search nodes…
清空搜索|Clear search
图谱工具与范围|Tools and scope
阅读图谱|Read the graph
沿关系阅读|Follow a relation
按主题着色，节点大小表示直接关联数。|Colour indicates topic; size indicates the number of directly connected nodes.
典籍|Classics
知识目录|Knowledge catalogue
全本书库|Full-text library
专题导读|Reading guides
目录专题与原典正文分开阅读|Browse topics or read the original volumes.
全部|All
基础理论|Foundations
天干地支|Stems and branches
八卦易学|Trigrams and Yi studies
星宿天文|Stars and astronomy
十神神煞|Ten Gods and indicators
四柱命理|Four Pillars
六爻占卜类|Six Lines
风水地理|Feng Shui
高级系统|Advanced systems
实战断法|Applied methods
深度专题|Special topics
查看详情 →|View details
原典为本 · 逐卷可查|Primary sources, volume by volume
全本典籍书库|Full-text classics library
查原文|Search original texts
在整书中查找原文…|Search the full text…
篇卷目录|Contents
专注阅读|Focus on text
显示书目与工具|Show catalogue and tools
上一页|Previous page
下一页|Next page
← 上一篇卷|Previous volume
下一篇卷 →|Next volume
生成分享图|Create share image
解读这一项|Explain this section
解读全部结果|Explain all results
重新解读|Read again
展开阅读|Open reading
查看解答|View answer
正在解答与复核|Preparing and checking the answer
暂未完成|Not completed
已有阅读线索|Reading references available
已停止|Stopped
解读中…|Interpreting…
解释这一部分的术语、结果和前提|Explain the terms, findings and assumptions in this section
统看本次全部结果，说明关联、分歧与需要注意的地方|Read the findings together, including connections, differences and caveats
你想进一步了解什么？|What would you like to explore?
继续解读|Continue reading
开始解读|Start reading
查阅依据|Read sources
设置 AI 服务 →|Configure AI
阅读设置|Reading settings
修改问题|Edit question
收起问题|Hide question
本次关注|Focus
AI 解读|AI reading
AI 综合解读|Overall AI reading
当日用事条件|Conditions for the selected day
这个月只有{n}天，请核对日期。|This month has {n} days. Check the date.
年 / 月 / 日|YYYY / MM / DD
请核对出生时刻与分钟。|Check the birth hour and minute.
农历出生日期|Lunar birth date
闰|Leap 
出生地用于核对经度及真太阳时。是否校正，以结果中的历法口径为准。|The birthplace is used to check longitude and apparent solar time. The chart states whether a correction was applied.
如：成都|For example: Chengdu
省份或地区|Province or region
正月|Month 1
二月|Month 2
三月|Month 3
四月|Month 4
五月|Month 5
六月|Month 6
七月|Month 7
八月|Month 8
九月|Month 9
十月|Month 10
冬月|Month 11
十一月|Month 11
腊月|Month 12
十二月|Month 12
知识库视图|Library views
筛选知识分类|Filter topics
个专题|topics
继续展开|Show more
阅读|Read
查看详情|View details
入门|Introductory
中级|Intermediate
高级|Advanced
书名为出处线索，版本与核验状态见全本书库。|Titles indicate sources. See the full-text library for editions and verification status.
等待资料|Awaiting details
本命四柱详解|Your Four Pillars reading
排盘后同时请 DeepSeek 解读|Include a DeepSeek reading after calculation
可选，仅发送命盘依据。未勾选也会生成完整的本命详解。|Optional. Only chart evidence is shared. Your full local reading is available either way.
先读整盘，再分读四柱。简断是据盘写的今文，原典另列出处。|Start with the whole chart, then read each pillar. The short readings are new commentary; classical sources are linked separately.
复制详解全文|Copy full reading
已复制全文|Full reading copied
未获得剪贴板权限，可选中正文复制。|Clipboard access is unavailable. Select the reading to copy it.
详解目录|Reading contents
总论|Overview
四柱分读|The four pillars
格局与调候|Structure and seasonal balance
生活主题|Everyday themes
岁运|Luck cycles
简断|Brief reading
生活对照|Everyday example
请 DeepSeek 解读本盘|Ask DeepSeek to explain this chart
DeepSeek 正在解读…|DeepSeek is reading the chart…
重试 AI 解读|Retry AI reading
只补读剩余章节|Read only the remaining sections
DeepSeek 白话解读|DeepSeek in plain language
这段解读依据什么？|What supports this reading?
已补入五段 AI 白话解读，可逐段查看依据。|Five AI notes have been added. Each includes its supporting evidence.
仅将四柱及解读依据发送至 DeepSeek，不发送姓名、原始出生日期或地点。|Only the pillars and their reading evidence go to DeepSeek, not your name, original birth date or location.
本次只展示已核算的分项。|Only the parts calculated for this chart are shown.
重排后可使用 AI 解读。|Recalculate this chart to request an AI reading.
这份结果未附本命详解，请重新排盘。|This saved chart has no full reading. Recalculate it to see one.
尚未填全|Incomplete
未指定|Not specified
出生日期|Birth date
出生时刻|Birth time
本次分析|Current analysis
{y}年{leap}{m}月{d}日|{y}-{leap}{m}-{d}
先核对历法换算，再读逐项重量及对应歌诀。|Check the calendar conversion before reading the weights and corresponding verse.
先看盘面事实，再读成立条件、反例与未决项。神煞与诊断分不单独决定结论。|Read the chart first, then the conditions, exceptions and open questions. Indicators and diagnostic scores do not decide a result on their own.
本次全部结果|All results
用白话说明结果|Explain the result in plain language
解释主要依据|Explain the main evidence
有哪些例外|What are the exceptions?
可写下具体问题，也可留空解读这一项。|Ask a question, or leave this blank for a section reading.
可写下具体问题，也可留空阅读整体解说。|Ask a question, or leave this blank for an overall reading.
文言撮要 → 白话解释 → 依据与限制|Classical summary → Plain language → Evidence and limits
未连接 AI，可先查阅本地依据|AI is not connected. Local sources are still available.
出生日期无效，请核对历法、闰月及当月天数。|Check the calendar, leap month and number of days in the birth month.
`.trim().split('\n').map(row=>row.split('|')))

// Shared operator vocabulary in the same language order as the application settings.
const order=['zh-TW','en-US','ja-JP','ko-KR','es-ES','fr-FR','de-DE','pt-BR','ru-RU','ar-SA','hi-IN']
const native=Object.fromEntries(`
十二月分日首表|十二月分日首表|First table of day allotments for the twelve months|十二か月の用事日数・第一表|열두 달의 용사 일수 첫 표|Primera tabla de días de regencia por mes|Première table des durées de régence par mois|Erste Tafel der Tageszuordnung für die zwölf Monate|Primeira tabela dos dias de regência por mês|Первая таблица распределения дней по двенадцати месяцам|الجدول الأول لتوزيع الأيام على الأشهر الاثني عشر|बारह महीनों में दिनों के बँटवारे की पहली सारणी
用事次序与日数|用事次序與日數|Sequence and duration|用事の順序と日数|순서와 일수|Orden y duración|Ordre et durée|Reihenfolge und Dauer|Ordem e duração|Порядок и длительность|الترتيب والمدة|क्रम और अवधि
核对原文|核對原文|Check the source text|原文を確かめる|원문 대조|Cotejar con el texto|Vérifier le texte source|Originaltext prüfen|Conferir o texto original|Сверить с текстом|مقابلة النص الأصلي|मूल पाठ से मिलान करें
按明万历本本篇首段重排；表中天数为各项历时，不是累计日序。|按明萬曆本本篇首段重排；表中天數為各項歷時，不是累計日序。|Adapted from the opening paragraph of the Ming Wanli edition. Each number is a duration, not a cumulative day number.|明・万暦本の本篇冒頭を表にしたもの。各日数は期間で、通算の日数ではありません。|명 만력본의 해당 편 첫 단락을 표로 옮겼습니다. 숫자는 각 항목의 기간이며 누적 일수가 아닙니다.|Adaptada del primer párrafo de la edición Wanli de la dinastía Ming. Las cifras son duraciones, no días acumulados.|D’après le premier paragraphe de l’édition Wanli des Ming. Les chiffres indiquent des durées, non des rangs cumulés.|Nach dem ersten Absatz der Wanli-Ausgabe der Ming-Zeit. Die Zahlen geben die Dauer an, nicht den fortlaufenden Tag.|Adaptada do primeiro parágrafo da edição Wanli da dinastia Ming. Os números indicam durações, não dias acumulados.|По первому абзацу издания эпохи Ваньли династии Мин. Числа обозначают длительность, а не порядковый номер дня.|أُعيد ترتيب الفقرة الأولى من طبعة وانلي من عهد مينغ. الأعداد مدد لكل بند وليست أرقام الأيام التراكمية.|मिंग राजवंश के वानली संस्करण के आरंभिक अनुच्छेद पर आधारित। संख्याएँ हर चरण की अवधि हैं, दिनों का संचयी क्रम नहीं।
原页核对|原頁核對|Checked against the scan|原画像との照合|원본 이미지 대조|Cotejo con el original|Vérification sur le fac-similé|Abgleich mit dem Scan|Conferência com a imagem|Сверка со сканом|مقابلة بالصورة الأصلية|मूल पृष्ठ से मिलान
开发者|開發者|Developer|開発者|개발자|Desarrollador|Développeur|Entwickler|Desenvolvedor|Разработчик|المطوّر|डेवलपर
校录仅限所列篇章，不代表全书已经校勘。|校錄僅限所列篇章，不代表全書已經校勘。|Only the listed passages have been checked, not the entire book.|照合したのは記載の章のみで、全書の校訂ではありません。|표시된 장만 대조했으며 책 전체를 교감한 것은 아닙니다.|Solo se han cotejado los pasajes indicados, no el libro entero.|Seuls les passages indiqués ont été collationnés, pas le livre entier.|Nur die aufgeführten Abschnitte wurden abgeglichen, nicht das gesamte Buch.|Apenas os trechos indicados foram cotejados, não o livro inteiro.|Сверены только указанные разделы, а не вся книга.|رُوجعت المقاطع المذكورة فقط، لا الكتاب بأكمله.|केवल सूचीबद्ध अंशों का मिलान हुआ है, पूरी पुस्तक का नहीं।
读取失败|讀取失敗|Could not read the text|読み込めませんでした|읽지 못했습니다|No se pudo leer el texto|Lecture impossible|Lesen fehlgeschlagen|Não foi possível ler o texto|Не удалось прочитать текст|تعذرت قراءة النص|पाठ नहीं पढ़ा जा सका
查看正文|查看正文|Read text|本文を読む|본문 읽기|Leer el texto|Lire le texte|Text lesen|Ler o texto|Читать текст|قراءة النص|पाठ पढ़ें
扫描页|掃描頁|Scanned page|スキャン頁|스캔 쪽|Página escaneada|Page numérisée|Scanseite|Página digitalizada|Страница скана|الصفحة الممسوحة|स्कैन पृष्ठ
阅读段|閱讀段|Reading segment|閲覧区間|읽기 구간|Tramo de lectura|Segment de lecture|Leseabschnitt|Trecho de leitura|Фрагмент текста|مقطع القراءة|पाठ खंड
整册文字|整冊文字|Full texts|全冊のテキスト|책 전체 텍스트|Textos íntegros|Textes intégraux|Volltexte|Textos integrais|Полные тексты|النصوص الكاملة|संपूर्ण पाठ
本页未识别出文字|本頁未識別出文字|No text was recognized on this page|この頁に認識された文字はありません|이 쪽에서 인식된 글자가 없습니다|No se reconoció texto en esta página|Aucun texte reconnu sur cette page|Auf dieser Seite wurde kein Text erkannt|Nenhum texto reconhecido nesta página|На странице не распознан текст|لم يُتعرّف على نص في هذه الصفحة|इस पृष्ठ पर कोई पाठ नहीं पहचाना गया
待校|待校|Uncollated|未校訂|미교감|Sin cotejar|Non collationné|Unkollationiert|Sem cotejo|Без сверки|بانتظار المقابلة|मिलान बाकी
机器转录与补证文本，供阅读，不作校定引文。阅读段不是原书页码。|機器轉錄與補證文本，供閱讀，不作校定引文。閱讀段不是原書頁碼。|Machine transcriptions and research texts are reading copies, not verified quotations. Reading segments are not original page numbers.|機械翻刻と研究用資料は閲覧用で、校訂済みの引用ではありません。閲覧区間は原本の頁番号ではありません。|기계 전사와 연구 자료는 열람용이며 교감된 인용문이 아닙니다. 읽기 구간은 원본 쪽수가 아닙니다.|Las transcripciones automáticas y los textos de estudio se ofrecen para lectura, no como citas cotejadas. Los tramos no son páginas del original.|Les transcriptions automatiques et les textes de recherche sont destinés à la lecture, non aux citations vérifiées. Les segments ne correspondent pas aux pages de l’original.|Automatische Transkriptionen und Forschungstexte dienen der Lektüre, nicht als geprüfte Zitate. Leseabschnitte sind keine Seiten des Originals.|Transcrições automáticas e textos de pesquisa destinam-se à leitura, não a citações verificadas. Os trechos não correspondem às páginas do original.|Машинные транскрипции и исследовательские тексты предназначены для чтения, а не для проверенных цитат. Фрагменты не соответствуют страницам оригинала.|النسخ الآلي والنصوص البحثية للقراءة وليست اقتباسات محققة. مقاطع القراءة لا تمثل صفحات الأصل.|मशीनी लिप्यंतरण और शोध-पाठ पढ़ने के लिए हैं, सत्यापित उद्धरण के लिए नहीं। पाठ खंड मूल पुस्तक की पृष्ठ संख्याएँ नहीं हैं।
数|數|Numbers|数|수|Números|Nombres|Zahlen|Números|Числа|الأعداد|संख्याएँ
精通|精通|Expert|上級者向け|전문가|Experto|Expert|Expertenstufe|Especialista|Экспертный|مستوى الخبير|विशेषज्ञ
新对话|新對話|New conversation|新しい会話|새 대화|Nueva conversación|Nouvelle discussion|Neues Gespräch|Nova conversa|Новый диалог|محادثة جديدة|नई बातचीत
发送|傳送|Send|送信|보내기|Enviar|Envoyer|Senden|Enviar|Отправить|إرسال|भेजें
生辰资料|出生資料|Birth details|出生情報|출생 정보|Datos de nacimiento|Données de naissance|Geburtsdaten|Dados de nascimento|Данные рождения|بيانات الميلاد|जन्म विवरण
公历|公曆|Gregorian|太陽暦|양력|Gregoriano|Grégorien|Gregorianisch|Gregoriano|Григорианский|ميلادي|ग्रेगोरियन
农历|農曆|Lunar|旧暦|음력|Lunar|Lunaire|Mondkalender|Lunar|Лунный|قمري|चंद्र
开始推算|開始推算|Calculate chart|命盤を計算|명반 계산|Calcular carta|Calculer la carte|Horoskop berechnen|Calcular mapa|Рассчитать карту|حساب الخريطة|कुंडली की गणना
起局排盘|起局排盤|Cast chart|盤を作成|배치 계산|Trazar carta|Dresser la carte|Karte erstellen|Gerar mapa|Построить карту|إنشاء الخريطة|चार्ट बनाएँ
起紫微斗数盘|排紫微斗數盤|Cast Zi Wei chart|紫微斗数盤を作成|자미두수 명반 작성|Calcular carta Zi Wei|Calculer la carte Zi Wei|Zi-Wei-Karte erstellen|Gerar mapa Zi Wei|Построить карту Цзы Вэй|إنشاء خريطة زي وي|ज़ी वेई चार्ट बनाएँ
开始起卦|開始起卦|Cast hexagram|卦を立てる|괘 뽑기|Formar hexagrama|Former l’hexagramme|Hexagramm erstellen|Gerar hexagrama|Построить гексаграмму|إنشاء الشكل السداسي|षट्रेखी बनाएँ
推算吉日|比較日期|Compare dates|日を比較|날짜 비교|Comparar fechas|Comparer les dates|Tage vergleichen|Comparar datas|Сравнить даты|مقارنة التواريخ|तिथियों की तुलना
保存结果|儲存結果|Save result|結果を保存|결과 저장|Guardar resultado|Enregistrer le résultat|Ergebnis speichern|Salvar resultado|Сохранить результат|حفظ النتيجة|परिणाम सहेजें
已存档|已儲存|Saved|保存済み|저장됨|Guardado|Enregistré|Gespeichert|Salvo|Сохранено|تم الحفظ|सहेजा गया
解读这一项|解讀這一項|Explain this section|この項目を解説|이 항목 해석|Explicar esta sección|Expliquer cette section|Abschnitt erklären|Explicar esta seção|Объяснить раздел|شرح هذا القسم|इस भाग की व्याख्या
解读全部结果|解讀全部結果|Explain all results|結果全体を解説|전체 결과 해석|Explicar los resultados|Expliquer tous les résultats|Alle Ergebnisse erklären|Explicar os resultados|Объяснить все результаты|شرح كل النتائج|सभी परिणामों की व्याख्या
全书依据|全書依據|Book sources|典拠文献|근거 문헌|Fuentes|Sources|Buchquellen|Fontes|Источники|المصادر|ग्रंथ स्रोत
全本书库|全本書庫|Full-text library|全文書庫|원문 서고|Biblioteca de textos completos|Bibliothèque intégrale|Volltextbibliothek|Biblioteca integral|Полнотекстовая библиотека|مكتبة النصوص الكاملة|पूर्ण पाठ पुस्तकालय
重试验证|重試驗證|Retry verification|再確認|다시 확인|Reintentar|Réessayer|Erneut prüfen|Tentar novamente|Повторить проверку|إعادة التحقق|पुनः जाँचें
返回原页面|返回原頁面|Return to previous page|元のページに戻る|이전 페이지로|Volver|Retour à la page|Zurück|Voltar|Вернуться|العودة|वापस जाएँ
`.trim().split('\n').map(row=>{const [key,...values]=row.split('|');return [key,values]}))
export function workbenchText(locale,value) {
  if(typeof value!=='string'||!value||!locale||locale==='zh-CN')return value
  const key=value.trim(),plain=key.replace(/\s+▶$/,'')
  const localized=native[plain]?.[order.indexOf(locale)] || catalogueText(locale,key) || catalogueText(locale,plain) || (locale==='en-US'?english[key]||english[plain]:null)
  return localized ? value.replace(key,()=>localized) : value
}

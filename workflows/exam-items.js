export const meta = {
  name: 'exam-items',
  description: '出考題：每講一條線（出題 → 申覆 → 修訂），最後全部的題一起做語言通讀。每一題的題幹與每一個選項都用程式對講義的文字層（examkit/check_items.py）。只寫題目檔，不排卷、不放雲端。',
  whenToUse: '工作資料夾的 exam_config.json 寫好、examkit/build_sources.py 把每一講的講義文字層傾印好以後；教師說開才跑。排卷與對照檔（build_exam.py）、在投影片上打機器星星（star_pptx.py）由主 session 做。',
  phases: [
    { title: '出題', detail: '每講一位：先列考點表（星星優先），再寫題與逐個選項的引文，自己跑程式核對到全過', model: 'opus' },
    { title: '申覆', detail: '每講一位（換一雙眼睛）：扮演要申覆的學生，只拿講義逐題找毛病，不改題', model: 'opus' },
    { title: '修訂', detail: '每講一位：照申覆的意見改或換題，重跑程式核對', model: 'opus' },
    { title: '通讀', detail: '全部的題一起念一遍，把句子改順；改的字用程式套回並當場核對', model: 'opus' },
  ],
}

// args: {kit, work, lectures, materials?, python?, voice_samples?, effort?, models?, done?}
//   work：這一次出題的工作資料夾（repo 與雲端同步資料夾以外；題目考前保密）。裡面要有 exam_config.json（範本 <kit>/examkit/exam_config.template.json）
//         與 build_sources.py 產的 sources/<講>.md、.json。題目寫在 work/items/，程式核對與紀錄寫在 work/out/。
//   lectures：[{key, name, aud, n_main, n_b?, n_backup?, memo?, old?, extra?}]（和 exam_config.json 的同一講對得上）
//     aud：考卷的代號（B2＝中乙後中、C＝牙醫、A＝醫學；和 exam_config.json 的 aud 相同）；n_b：要 B 卷的講另出的題數；
//     memo：上課畫記備忘（有的講才有）；old：{items, check} 舊題的題目檔與用新規矩核對的結果；extra：這一講另外要交代的話。
//   voice_samples：句子的範本檔（教師說文法很好的那一份講義的批檔或素材池），出題與通讀的人讀幾段學句子的形狀，不拿內容當出處。
//   effort：鍵 write、appeal、revise、voice；models：鍵同上（沒給一律 opus；主 session 用高一級的模型時 voice 可以換高一級）。
//   代理數：3 × 講數 ＋ 1（2026-12-04 十一講 34 個；每個代理只讀一份 50–120 KB 的講義文字層，出題約 US$6–10、申覆 3–6、修訂 3–5、通讀 15–20）。
//   出題的分工這次沒有改：考題全部在我們這一邊出（docs/雙引擎協作工作流.md 只管投影片）。
const A0 = args || {}
const MISSING = ['kit', 'work', 'lectures'].filter(k => !A0[k])
if (MISSING.length) {
  log('exam-items: missing args ' + MISSING.join(', '))
  return { error: 'missing args: ' + MISSING.join(', ') }
}
const fix = (p) => String(p || '').replace(/\\/g, '/')
const KIT = fix(A0.kit), WS = fix(A0.work)
const LECS = A0.lectures
const PY = A0.python || 'python'
const CFG = `${WS}/exam_config.json`
const EK = `cd "${KIT}/examkit" && PYTHONIOENCODING=utf-8 ${PY}`
const CHK = (k) => `${EK} check_items.py --config "${CFG}" ${k}`
const EF = Object.assign({ write: 'xhigh', appeal: 'xhigh', revise: 'xhigh', voice: 'xhigh' }, A0.effort || {})
const MD = Object.assign({ write: 'opus', appeal: 'opus', revise: 'opus', voice: 'opus' }, A0.models || {})
const DONE = Object.assign({}, A0.done || {})
const SPEC = `${KIT}/examkit/出題規格.md`
const VSPEC = `${KIT}/docs/講法與寫法規格.md`
const SAMPLES = (A0.voice_samples || []).map(fix)
const sampleLine = SAMPLES.length
  ? `句子的範本：${SAMPLES.join('、')}（各讀前 120–150 行，學句子的形狀；不要拿它的內容當出處，出處只有 sources/<講>.md）。`
  : `句子的範本：${VSPEC} 第 4 節的「壞句 → 好句」。`
const AUDTXT = {
  B2: '中乙後中要簡單，上過課、讀過一次講義就答得出來；有沒有中醫的內容（這種考卷不出中醫題）。',
  C: '牙醫系以易為主（外系不可以輾）。',
  A: '醫學的整合考只考標題、比較表、常考那一級；醫四可以挑戰，但不考邊緣的細節。',
}

const RET = {
  type: 'object',
  properties: { path: { type: 'string' }, count: { type: 'integer' }, notes: { type: 'string' } },
  required: ['path', 'count', 'notes'],
}

const COMMON = `
【每一位都要守】
- 先把 ${SPEC} 從頭讀到尾，照它做。
- 題目考前保密：只寫任務裡指定的檔（都在 ${WS}/items/ 與 ${WS}/out/）。不動 ${WS}/sources/、${WS}/exam_config.json 與 kit 的程式；不讀別的老師給的題（要照抄的題由主 session 處理）；不動 git；不寫任何雲端同步資料夾；不上網、不把題目交給任何別的工具或服務。
- 出處只有 ${WS}/sources/<講>.md 裡標「可出」的段。教科書、事實帳、課程的來源檔、你自己知道的醫學知識都不可以拿來寫題；講義沒寫的事，對的也不寫。
- 跑程式用：${CHK('<講>')}
- 中文用台灣的說法；檔裡不寫任何模型或工具廠商的名稱、不寫學生資料、不寫任何人的姓名。
- 回傳：path＝你寫的主要檔案、count＝任務裡指定要數的東西、notes＝三句以內的重點、沒把握的題與你沒有改的 ⚠。`

let aborted = false
async function AG(prompt, opts) {
  const lab = opts.label
  if (DONE[lab]) { log('reuse: ' + lab); return { path: DONE[lab], count: 0, notes: 'reused' } }
  if (aborted) return null
  const r = await agent(prompt + COMMON, { schema: RET, ...opts })
  if (!r) { aborted = true; log('ABORT at ' + lab); return null }
  DONE[lab] = r.path
  return r
}

const quota = (x) => x.n_b ? `A 卷 ${x.n_main} 題、B 卷 ${x.n_b} 題（共 ${x.n_main + x.n_b} 題；兩卷各自是完整的一份，規格第 3 節）` : `正式題 ${x.n_main} 題${x.n_backup ? `、備選題 ${x.n_backup} 題` : ''}`
const memo = (x) => x.memo ? `\n- 上課畫記備忘 ${fix(x.memo)}：讀星星那一節（每一顆他在課堂上怎麼說、出題要注意什麼）與「他口頭說的輕重」那一節（他說重要、要會的優先出；他說不著重的不出）。備忘裡他手寫的字、板書與上課說的話都不是出處，只用來決定考哪裡。` : ''
const old = (x) => x.old ? `\n- 舊題 ${fix(x.old.items)} 與它用這次的規矩查的結果 ${fix(x.old.check)}：「過」的題留下當這一講的題（考點與問法照舊），但是要照新的格式補上逐個選項的引文、about、why，補的時候照新的規矩再看一次（誘答是不是講義上明寫的別的東西）；「沒過」的題保留考點、把講義沒有的字與誘答換掉；怎麼換都不行才換一個考點。舊題裡不在新格式的欄位不要搬過來。` : ''
const audOf = (x) => AUDTXT[x.aud] || '照規格第 4 節的難度與題型上限。'

// ---------- 一講一條線：出題 → 申覆 → 修訂 ----------
const perLec = await pipeline(
  LECS,
  (x) => AG(
    `你是「${x.name}」（${x.key}；考卷 ${x.aud}）的出題人。出 ${quota(x)}，寫成 ${WS}/items/${x.key}.json。
讀（都要讀完）：
- ${WS}/sources/${x.key}.md：這一講講義的文字層，整份。最上面是星星、不出的頁、不可以出現的詞。${memo(x)}${old(x)}
- ${sampleLine}
${x.extra ? '這一講另外要注意：' + x.extra + '\n' : ''}做法：
1. 先寫考點表 ${WS}/out/plan_${x.key}.md：一列一題${x.n_b ? '，A 卷、B 卷各一張表' : ''}（先排星星，每一個星星考點${x.n_b ? '在兩卷各' : ''}至少一題；再排標題級的事、比較表、每個病的一句話定義），每列寫：考點、哪一頁哪一段的原句、打算怎麼問、三個誘答各用講義哪一頁的哪一句（同一張表的另一列、同一頁的另一條最好）、難度與題型。題目要分散在整講各節，不要擠在前半。找不到三個「講義明寫是別的東西」的誘答的考點，換一種問法或換考點。
2. 照考點表寫題目檔（格式照規格第 6 節）。每個選項的引文一段一段照抄；about 寫給學生看的那一句。
3. 跑 ${CHK(x.key)}，把 ✗ 修到一條都沒有；⚠ 逐條看。程式的輸出在 ${WS}/out/check_${x.key}.md。
4. 程式過了以後，自己對著講義把每一題再讀一遍：只拿講義，四個選項是不是只有一個對；每個誘答是不是指得出「講義第幾頁說它是另一件事」；題幹有沒有第二種讀法；有沒有哪個選項要靠教科書才知道對錯。有問題就改，改完再跑程式。
count＝正式題數${x.n_b ? '（A、B 兩卷合計）' : ''}。`,
    { label: `write:${x.key}`, phase: '出題', model: MD.write, effort: EF.write }),
  (prev, x) => AG(
    `你是要申覆的學生，手上只有「${x.name}」的講義；你的同學手上有教科書。逐題找這份考題站不住的地方。你只列意見，不改題目檔。
讀：${WS}/sources/${x.key}.md（整份）、${WS}/items/${x.key}.json、${WS}/out/check_${x.key}.md（程式查過的；程式查的是「字在不在」，你查的是「意思對不對」）。${x.memo ? `星星與他說的輕重在 ${fix(x.memo)}。` : ''}
每一題、每一個選項都看：
(1) 引文對不對得上：選項的意思是不是就是那句原句的意思？有沒有字都在、但是接起來變成講義沒說的話（主詞換了、兩個病併成一句、程度詞被拿掉、因果倒過來）？
(2) 只拿講義能不能判斷：每個誘答，講義上有沒有明寫它是別的東西？還是講義只是沒提（學生可以說「講義沒說它不對」）？
(3) 兩個答案都說得通：誘答在講義別的地方其實也成立嗎？照教科書其實也對嗎（同學會拿教科書來吵；這種誘答要換掉，就算講義上看起來是別的東西）？
(4) 題幹有沒有第二種讀法、有沒有沒講清楚的條件；情境題的線索是不是都在講義上。
(5) 同一份考卷的題互相洩題；和講義上的國考題是不是同題幹同答案（國考題的頁在 sources 裡標「不出」，可以去 ${WS}/sources/${x.key}.json 看那幾頁的字）。
(6) 太難、太偏：考數字切點、染色或檢驗判讀的細節、教師說不著重的地方；${audOf(x)}
(7) 星星：標了星星的題是不是真的考到那顆星講的事；有沒有星星只是掛名。${x.n_b ? 'A、B 兩卷：同一顆星在兩卷是不是真的換了方向問（不是改幾個字）；兩卷的難度是不是差不多；B 卷單獨拿出來是不是一份站得住的考卷。' : ''}
(8) 句子：照規格第 5 節，有沒有念不順、削字、文言單字、自己造的詞；正確答案是不是明顯最長或句型和別的選項不一樣。
寫 ${WS}/out/appeal_${x.key}.md：一題一段，標「要改」「建議」「沒問題」；要改與建議的寫：哪個選項、哪裡站不住（指出講義第幾頁的哪一句）、學生會怎麼申覆、建議的最小改法（換哪個誘答、用講義哪一頁的哪一句）。最後一節列整講的問題（考點重複、分布、難度）。沒有問題的題寫一行就好，不要為了有意見而寫意見。
count＝標「要改」的題數。`,
    { label: `appeal:${x.key}`, phase: '申覆', model: MD.appeal, effort: EF.appeal }),
  (prev, x) => AG(
    `你是「${x.name}」的修訂。照 ${WS}/out/appeal_${x.key}.md 改 ${WS}/items/${x.key}.json。
讀：申覆的意見、題目檔、${WS}/sources/${x.key}.md（整份；改題要回講義找原句）、${WS}/out/plan_${x.key}.md。
- 「要改」的每一條：照建議改，或用你自己找到的更好的改法（換誘答、改題幹、整題換一個考點）；你不同意的寫理由、不改。「建議」的能改就改。
- 改了以後 ${quota(x)} 不變；星星考點一個都不能少；引文、about、why 跟著改。
- 改完跑 ${CHK(x.key)} 到沒有 ✗；再自己對著講義把改過的題讀一遍（只拿講義，能不能指著某一頁說這個選項講的是另一件事）。
寫 ${WS}/out/revise_${x.key}.md：申覆的每一條怎麼處理（改成什麼／不改的理由）；換掉的題寫舊考點與新考點；最後列你覺得教師該知道的事（平實的短句，給教師看的：例「第 N 題的誘答是同一張表的另一列」「這一講沒有星星，考點是我們選的」），不要寫內部的編號。
count＝改或換的題數。`,
    { label: `revise:${x.key}`, phase: '修訂', model: MD.revise, effort: EF.revise }),
)
if (aborted || perLec.some(r => !r)) return { error: '出題、申覆或修訂沒有跑完', done: DONE }

// ---------- 通讀 ----------
phase('通讀')
const voice = await AG(
  `你是語言通讀。教師說：「中乙腎臟二的成品文法很棒 我希望以後的考題語言都能這麼順」。把這次全部的題（${LECS.length} 講）念一遍，把不順的句子改順。你只改句子，不改考點、不換選項。
先做：${EK} voice_view.py --config "${CFG}" export，然後讀 ${WS}/out/voice_view.md（全部的題幹與選項，沒有答案、沒有引文）。
再讀：規格第 5 節；${VSPEC} 第 4 節（句子怎麼寫）；${sampleLine}
一題一題念（題幹、每個選項、英文）：
- 念出來是不是一句完整、順的話；有沒有削字、文言的單字動詞（致、伴、皆、僅、逾）、斜線與分號硬塞、自己造的詞、翻譯腔；疑問句是不是台灣考卷平常的問法；四個選項的句型是不是一致。
- 英文是不是完整通順、和中文同一個意思。
- **名詞、數字、英文詞、程度詞一個都不可以動**（它們要和講義一樣，動了對照就失效）；只調語序、補主詞與連接詞、換掉虛詞。已經通順的不要動，不要為了統一口氣重寫。
- 外系（中乙後中、牙醫）的題要短、要白。
把要改的寫成 ${WS}/out/voice_edits_1.json：[{"id": 題號, "field": "stem_zh｜stem_en｜A.zh｜A.en｜…", "new": 新的字, "why": 一句}]，然後跑 ${EK} voice_view.py --config "${CFG}" apply ${WS}/out/voice_edits_1.json。程式會一題一題套用並當場核對；核對多出 ✗ 的題會整題退回、列出原因（多半是動到了講義的字）。退回的題改別的寫法，寫成 voice_edits_2.json 再送，最多三輪；三輪還過不了的就不改，記下來。
最後跑 ${CHK('all')} --quiet，確認每一講都沒有 ✗。
寫 ${WS}/out/voice_log.md：每一處（題號、舊句、新句、為什麼）；退回後放棄的；你覺得考點或選項本身有問題、但不是你該改的（列給主 session）。
count＝套用成功的處數。`,
  { label: 'voice:all', phase: '通讀', model: MD.voice, effort: EF.voice })

return {
  lectures: LECS.map((x, i) => ({ key: x.key, main: x.n_main + (x.n_b || 0), changed: perLec[i] ? perLec[i].count : null })),
  voice_changes: voice ? voice.count : null,
  done: DONE,
}

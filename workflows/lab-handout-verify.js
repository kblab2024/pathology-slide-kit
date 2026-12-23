export const meta = {
  name: 'lab-handout-verify',
  description: '雙引擎做一份實驗講義的後半（另一個引擎交回各例的 cases_raw 以後）：每片 對截圖與事實單核對（只改錯的字，寫成 cases/）→ 整份通讀 → 複查 → 教師版清單與往來紀錄。',
  whenToUse: '另一個引擎把 _archive/written/cases_raw/<ID>.json、母圖與回條放好以後；教師說開才跑。跑完由主 session 帶入註記、產檔（lab_pair.py）、算圖（代理分節逐頁看，主 session 看被標出來的與抽樣）、交草稿。',
  phases: [
    { title: '代寫', detail: '只有 args.self_write 點名的例才有：來不及等另一個引擎時由我們照寫作單寫（預設沒有）', model: 'opus' },
    { title: '對截圖', detail: '每片：逐句對截圖與看圖事實單；事實錯的只改錯的字，寫成 cases/；句子的毛病列退回；跑 check_cases_lab 到 RED 0', model: 'opus' },
    { title: '通讀', detail: '照頁序把整份講一遍：一路看下去不回頭、對照頁有引言、各例之間的線接得上；可以搬頁，不改寫它的句子', model: 'opus' },
    { title: '複查', detail: '通讀動過的地方意思有沒有變（args.recheck 為 false 時不跑）', model: 'opus' },
    { title: '清單與往來紀錄', detail: '教師版清單、退件單、往來紀錄；留一段請它檢討視覺設計', model: 'opus' },
  ],
}

// args: {kit, materials, course, deck, shards, config?, trip?, round?, recheck?, self_write?, handoff_dir?, out?, python?, effort?, models?, done?}
//   shards：同 lab-handout-outline.js（一定要給）。recheck：預設 true；2026-12-03 那一份講義的看圖事實單夠扎實，對截圖三位只改了 16 處、
//     通讀後複查 0 處，同類的講義可以設 false 省一個代理（報價時寫明）。
//   self_write：{cases: [例…], reason: "…"}；effort／models 的鍵：write、check、voice、recheck、report。
//   代理數：代寫 k（預設 0）＋ 每片對截圖 S ＋ 通讀 1 ＋ 複查 1（recheck false 時 0）＋ 清單 1 ＝ S＋3＋k（三片 6 個）。
const A0 = args || {}
const MISSING = ['kit', 'materials', 'course', 'deck', 'shards'].filter(k => !A0[k])
if (MISSING.length) {
  log('lab-handout-verify: missing args ' + MISSING.join(', '))
  return { error: 'missing args: ' + MISSING.join(', ') }
}
const fix = (p) => String(p || '').replace(/\\/g, '/')
const KIT = fix(A0.kit), MAT = fix(A0.materials), C = A0.course, DECK = A0.deck
const CD = `${MAT}/courses/${C}`
const AR = `${CD}/_archive`
const CFG = fix(A0.config) || `${AR}/build/deck_${DECK}.json`
const HD = fix(A0.handoff_dir) || `${AR}/gemini_handoff/${DECK}`
const OUT = fix(A0.out) || `${AR}/verify_${DECK}`
const W = `${AR}/written`
const PY = A0.python || 'python'
const RUN = `cd "${KIT}/scripts" && SLIDEKIT_MATERIALS="${MAT}" PYTHONIOENCODING=utf-8 ${PY}`
const CHECK = `${RUN} check_cases_lab.py --course ${C} --deck ${DECK}${A0.config ? ' --config ' + CFG : ''}`
const TRIP = A0.trip || 1
const ROUND = A0.round || 1
const WANT_RECHECK = A0.recheck !== false
const SHARDS = A0.shards.map(s => s.slice())
const tag = (ids) => ids.join('+')
const SW = A0.self_write && Array.isArray(A0.self_write.cases) ? A0.self_write : null
const SWSET = new Set(SW ? SW.cases : [])
const EF = Object.assign({ write: 'xhigh', check: 'xhigh', voice: 'xhigh', recheck: 'xhigh', report: 'high' }, A0.effort || {})
const MD = Object.assign({ write: 'opus', check: 'opus', voice: 'opus', recheck: 'opus', report: 'opus' }, A0.models || {})
const DONE = Object.assign({}, A0.done || {})
const SPEC = `${KIT}/docs/講法與寫法規格.md`
const OUTLINE_JSON = `${HD}/outline_${DECK}.json`
const OUTLINE_MD = `${HD}/講述大綱_${DECK}.md`
const REPLY = `${HD}/回條_${DECK}_第${TRIP}趟.md`
const LOG_MD = `${HD}/往來紀錄_${DECK}.md`

const RET = {
  type: 'object',
  properties: { path: { type: 'string' }, count: { type: 'integer' }, notes: { type: 'string' } },
  required: ['path', 'count', 'notes'],
}

const COMMON = `
【每一位都要守】
- 這是雙引擎做實驗講義的驗收（${KIT}/AGENTS.md 硬規則 17、25；${KIT}/docs/雙引擎協作工作流.md 第 4.4 節）：各頁的句子是另一個引擎照我們的寫作單寫的。**看圖或事實錯的只改錯的那幾個字；不改寫它的句子；**半句、生造語、翻譯腔、內部編號列出來退回。
- 先讀 ${SPEC} 第 2.7、4、6、7 節。視野、註記、事實由我們定：不重選視野、不改 ${AR}/shots/ 的 crops.json 與 annot.json、不質疑原診斷、不標沒有出處的構造。照抄的例（骨架 ${CFG} 的 locked）不動。
- 另一個引擎交回的 ${W}/cases_raw/ 不改；我們的版本寫在 ${W}/cases/。
- 只寫任務裡指定的檔；不產檔（lab_pair.py pptx／html、export_pdf.py 由主 session 跑）、不動 成品/、git、雲端同步資料夾、kit。中文用台灣的說法；不寫模型或工具廠商的名稱、學生資料、病理號、同事的真名。
- 課程資料夾：${CD}（deck 是 ${DECK}）；交接資料夾：${HD}；第 ${TRIP} 趟的第 ${ROUND} 次驗收${ROUND > 1 ? '（退件後再交回：只看退件單點名的頁與它這次改過的頁）' : ''}。
- 回傳：path＝你寫的主要檔案、count＝任務裡指定要數的東西、notes＝三句以內的重點與沒把握的地方。`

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

const raws = (ids) => ids.map(i => `${W}/cases_raw/${i}.json`).join('、')
const outs = (ids) => ids.map(i => `${W}/cases/${i}.json`).join('、')
const facts = (ids) => ids.map(i => `${HD}/看圖事實單_${i}.md`).join('、')

const perShard = await pipeline(
  SHARDS,
  (ids) => {
    const mine = ids.filter(i => SWSET.has(i))
    if (!mine.length) return Promise.resolve({ path: raws(ids), count: 0, notes: 'written by the other engine' })
    return AG(
      `你是 ${mine.join('、')} 的代寫（來不及等另一個引擎的時候才有這一步；理由：${SW.reason || '主 session 沒有寫'}）。照 ${HD}/寫作單_${DECK}_${tag(ids)}.md 寫這幾例的 ${raws(mine)}，和另一個引擎拿到的寫作單一模一樣地照做（已經存在的檔不要寫）。
讀：寫作單、${SPEC} 第 2.7、4、6 節、${OUTLINE_JSON}、${facts(mine)}、各視野的截圖預覽。每一個例檔加一個欄位 "written_by": "我們代寫：${SW.reason || ''}"（交件說明要註明）。寫完跑 ${CHECK} --dir cases_raw --cases ${mine.join(' ')} 到 RED 0。
count＝寫的頁數。`,
      { label: `write:${DECK}:${tag(ids)}`, phase: '代寫', model: MD.write, effort: EF.write })
  },
  (prev, ids) => AG(
    `你是 ${ids.join('、')} 的看圖複核。另一個引擎照寫作單寫了 ${raws(ids)}。
先做：把這幾個檔複製成 ${outs(ids)}（之後只改 cases/ 的版本）。
讀：cases_raw 與 cases 的這幾例、${HD}/寫作單_${DECK}_${tag(ids)}.md、${OUTLINE_JSON}（頁序、teach、bridge）、${facts(ids)}、${REPLY}；每一頁的截圖預覽一張一張打開看（${AR}/shots/<ID>/<視野>.jpg，有註記的那一張）。
一頁一頁、一句一句：
(1) 位置（左右上下、箭頭、圈）對不對；程度詞有沒有寫重或寫輕；有沒有寫到看圖事實單說不可以寫的；有沒有把低倍的印象寫成細胞層次的事；事實有沒有在事實單與事實摘要裡；照抄的行有沒有被改。**錯的只改錯的那幾個字**，句子的寫法照它的。
(2) 句子的毛病（只列、不改）：半句、生造語、翻譯腔、內部的視野編號、一句指好幾個地方、對照頁沒有引言或引言超過兩行、標題兩行。
(3) 只可以改 title、text、lead、table 的字；id、kind、img、pair、sources 與頁數不動（頁序由通讀決定）。
改完跑 ${CHECK} --dir cases --cases ${ids.join(' ')}（含 gen_lab_pptx.py --fit 與 lab_pair 的引言量法），修到 RED 0；放不下就把那一頁照寫作單允許的方式處理（例：簡介可以拆成 <ID>-IN2），句子照搬、不削短，並寫進紀錄。
寫 ${OUT}/check_${tag(ids)}.md：「我們改過字的頁」（頁、原句、改成什麼、依據：哪個視野看得到／事實單哪一條）、「退回」（頁、原句、哪裡不對、要改成怎樣）、「拆頁」、check_cases_lab 的結果（RED、WARN 條數；WARN 一條一行）。
count＝改過字的處數。`,
    { label: `check:${DECK}:${tag(ids)}`, phase: '對截圖', model: MD.check, effort: EF.check }),
)
if (aborted || perShard.some(r => !r)) return { error: '代寫或對截圖沒有跑完', done: DONE }

const allOuts = outs(SHARDS.flat())

phase('通讀')
const voice = await AG(
  `你是整份講義的通讀。照頁序把整份講一遍（硬規則 25），把自己當成教師看片：先下定義再看片、一路看下去不回頭、對照頁先講觀念再看實際長相、各例之間有一條線接起來。
先做：把 ${allOuts} 複製到 ${OUT}/before_voice/。
讀：${SPEC} 第 2.7、6 節、${OUTLINE_MD}、${OUTLINE_JSON}（line、各例的 line、bridge）、${allOuts}（照骨架 ${CFG} 的次序）、${OUT}/check_*.md 的「退回」、${REPLY}。
一頁一頁：從上一頁接得上嗎；一例裡有沒有回頭；每一例的簡介或第一張對照頁有沒有接上一例；對照頁有沒有引言；有沒有把兩個病寫成有先後。句子的毛病不由你改寫，加進退回清單。
你可以直接改的只有頁序：確定是頁序的問題才搬頁（整頁搬），搬了以後句子裡的「上一頁」「前面」要跟著對（只改那幾個字，記下來）。改完跑 ${CHECK} --dir cases 到 RED 0。
寫：${OUT}/通讀_${DECK}.md（全份依序每頁一列：id、kind、標題、接頁的那句話；最後列搬了哪些頁與為什麼）、${OUT}/退回清單_${DECK}.md（併各片的退回、去掉重複）、${OUT}/講不下去清單.md（改不了的地方與建議）。
count＝搬的頁數。`,
  { label: `voice:${DECK}`, phase: '通讀', model: MD.voice, effort: EF.voice })
if (!voice) return { error: '通讀沒有跑完', done: DONE }

let recheck = null
if (WANT_RECHECK) {
  phase('複查')
  recheck = await AG(
    `你是複查（只做這一輪）。比對 ${OUT}/before_voice/ 與現在的 ${allOuts}，以及 cases_raw 的原檔：用程式逐頁比 id、kind、img、pair、sources 有沒有變、頁有沒有少；通讀與看圖複核改過字的每一處，對著截圖與看圖事實單看意思有沒有變、有沒有超出「只改錯的字」。意思變了的改回或做最小的修正。改完跑 ${CHECK} --dir cases 到 RED 0。
寫 ${OUT}/recheck.md（比對結果、改回的逐條、留給主 session 的事）。count＝改回或修正的處數。`,
    { label: `recheck:${DECK}`, phase: '複查', model: MD.recheck, effort: EF.recheck })
}

phase('清單與往來紀錄')
const report = await AG(
  `你寫給教師看的清單、給另一個引擎的退件單與兩邊的往來紀錄。
讀：${OUT}/check_*.md、${OUT}/通讀_${DECK}.md、${OUT}/退回清單_${DECK}.md、${OUT}/講不下去清單.md${WANT_RECHECK ? '、' + OUT + '/recheck.md' : ''}、${REPLY}、各例檔的 teacher_items、${LOG_MD}（範本 ${KIT}/templates/exchange_log.template.md）${SWSET.size ? '；代寫的例：' + [...SWSET].join('、') : ''}。
寫三個檔：
1. ${OUT}/教師版清單_${DECK}.md（平實的短句；用頁的標題指頁，不寫內部代號與檔名）：這一版的句子是誰寫的${SWSET.size ? '（' + [...SWSET].join('、') + ' 是我們代寫的、還沒有經過另一個引擎）' : ''}；我們改過字的頁（原句、改成什麼、為什麼）；搬了哪些頁；退回幾條；各例的 teacher_items 與回條裡要教師決定的事；講不下去清單裡要教師決定的事。實驗講義不做教師參考手冊，不必問。
2. ${HD}/退件_${DECK}_第${TRIP}趟.md（給另一個引擎；沒有就寫「這一趟沒有要退的句子」）：每一條：哪一例哪一頁、哪一句、哪裡不對、要改成怎樣；最上面寫退件最多再要一次，改好的直接改在 ${W}/cases_raw/<ID>.json、在回條寫改了哪幾頁。
3. ${LOG_MD}：「往來」加一筆（今天、我們、第 ${TRIP} 趟第 ${ROUND} 次驗收：收到什麼、改過字幾處、搬頁幾頁、退回幾條與理由）；「我們改過字的張」逐條補上；「請檢討視覺設計：要看的檔」留一行「（主 session 算圖以後填：這一版的 PDF 或拼板圖放在 ${HD}/算圖/）」。已經有的段落不刪。
count＝退回的條數。`,
  { label: `report:${DECK}`, phase: '清單與往來紀錄', model: MD.report, effort: EF.report })

return { handoff_dir: HD, out: OUT, fixed: perShard.reduce((a, r) => a + ((r && r.count) || 0), 0), moved: voice.count,
         recheck_fixed: recheck ? recheck.count : null, returned: report ? report.count : null, self_written: [...SWSET], done: DONE }

export const meta = {
  name: 'lecture-verify',
  description: '雙引擎做一講大堂課的後半（另一個引擎交回各節的句子以後）：每節 事實查核 → 修訂（只改錯的字；放不下拆張、句子照搬；跑不算圖的產檔檢查）→ 整講通讀 → 複查 → 教師版清單與往來紀錄。',
  whenToUse: '另一個引擎把 sec<N>_written.md 與回條放進交接資料夾以後；教師說開才跑。跑完由主 session 組裝、去背、標籤、產檔、算圖（代理分節逐張看，主 session 看被標出來的與抽樣）、交草稿。',
  phases: [
    { title: '代寫', detail: '只有 args.self_write 點名的節才有：教師臨時加寫、來不及等另一個引擎時，由我們照寫作單寫那幾節（預設沒有）', model: 'opus' },
    { title: '事實查核', detail: '每節：逐句、逐格（含 sec<N>_cells.md 的流程圖與矩陣格子）對事實帳與截圖；列要改的字、要退回的句子、課本前後不一', model: 'opus' },
    { title: '修訂', detail: '每節：只改錯的字；fill_cells.py 把格子的字填進規格；放不下就拆張、句子照搬；跑 check_written、fit_lines、dry_build 修到沒有版面的 RED', model: 'opus' },
    { title: '整講通讀', detail: '從封面講到最後一張：接張的話、圖和講它的話同一張、沒有一包事實的張；可以搬張與拆張，不改寫它的句子', model: 'opus' },
    { title: '複查', detail: '通讀動過的地方意思有沒有變；只做這一輪', model: 'opus' },
    { title: '清單與往來紀錄', detail: '教師版清單（我們改過字的張、退回它的張、移出的主題）、退件單、往來紀錄；留一段請它檢討視覺設計', model: 'opus' },
  ],
}

// args: {kit, materials, course, deck, sections?, n_sections?, trip?, round?, handoff_dir?, out?, max_slides?, self_write?, python?, effort?, models?, done?}
//   sections：[{n, title, segs}]（同 lecture-outline.js）；沒給就照 n_sections（預設 3）。
//   trip：第幾趟（預設 1）；round：1＝第一次驗收，2＝退件後它再交回的那一次（只看退件點名的張與它改過的張）。
//   self_write：{sections: [節號…], reason: "教師的原話或主 session 的理由"}。教師臨時加寫、來不及等另一個引擎的時候，
//     由我們照寫作單寫那幾節（預設不寫：投影片上的句子由另一個引擎寫，硬規則 17）。用了要在交件說明註明哪幾張是我們寫的。
//   handoff_dir：交接資料夾（預設 <課>/_archive/gemini_handoff/<deck>）；out：我們的工作紀錄（預設 <課>/_archive/verify_<deck>）。
//   effort：鍵 write、fact、revise、voice、recheck、report；models：鍵同上（沒給一律 opus；主 session 用高一級的模型時，voice 可以換高一級）。
//   代理數：代寫 k（預設 0）＋ 每節 事實查核與修訂 2N ＋ 通讀 1 ＋ 複查 1 ＋ 清單 1 ＝ 2N＋3＋k（三節的課 9 個）。
//   流程圖與矩陣（2026-12-09 起試行）：格子裡的字另一個引擎寫在 sec<N>_cells.md（一格一行）；事實查核連同格子一起查；
//     修訂先把它複製成 sec<N>_cells_checked.md 改錯字，在產檔檢查以前跑 fill_cells.py（先只檢查、再 --write）把字填進規格的骨架
//     （流程圖 _archive/build/flow_<deck>_sec<N>.json、矩陣 _archive/build/diagrams_<deck>/；骨架由 lecture-outline.js 的打包做）。
//     fill_cells.py 報的缺、多、太長、格式不由我們改，進退件。
const A0 = args || {}
const MISSING = ['kit', 'materials', 'course', 'deck'].filter(k => !A0[k])
if (MISSING.length) {
  log('lecture-verify: missing args ' + MISSING.join(', '))
  return { error: 'missing args: ' + MISSING.join(', ') }
}
const fix = (p) => String(p || '').replace(/\\/g, '/')
const KIT = fix(A0.kit), MAT = fix(A0.materials), C = A0.course, DECK = A0.deck
const CD = `${MAT}/courses/${C}`
const HD = fix(A0.handoff_dir) || `${CD}/_archive/gemini_handoff/${DECK}`
const OUT = fix(A0.out) || `${CD}/_archive/verify_${DECK}`
const PY = A0.python || 'python'
const RUN = `cd "${KIT}/scripts" && SLIDEKIT_MATERIALS="${MAT}" PYTHONIOENCODING=utf-8 ${PY}`
const TRIP = A0.trip || 1
const ROUND = A0.round || 1
const MAXS = A0.max_slides || 110
const SECS = Array.isArray(A0.sections) && A0.sections.length
  ? A0.sections.map((s, i) => ({ n: s.n || i + 1, title: s.title || '', segs: s.segs || '' }))
  : Array.from({ length: A0.n_sections || 3 }, (_, i) => ({ n: i + 1, title: '', segs: '' }))
const SW = A0.self_write && Array.isArray(A0.self_write.sections) ? A0.self_write : null
const SWSET = new Set(SW ? SW.sections.map(Number) : [])
const EF = Object.assign({ write: 'xhigh', fact: 'xhigh', revise: 'xhigh', voice: 'xhigh', recheck: 'max', report: 'high' }, A0.effort || {})
const MD = Object.assign({ write: 'opus', fact: 'opus', revise: 'opus', voice: 'opus', recheck: 'opus', report: 'opus' }, A0.models || {})
const DONE = Object.assign({}, A0.done || {})
const SPEC = `${KIT}/docs/講法與寫法規格.md`
const OUTLINE_MD = `${HD}/講述大綱_${DECK}.md`
const OUTLINE_JSON = `${HD}/outline_${DECK}.json`
const REPLY = `${HD}/回條_${DECK}_第${TRIP}趟.md`
const LOG_MD = `${HD}/往來紀錄_${DECK}.md`
const FS = `${CD}/_archive/outline_${DECK}/facts_slim`
const WRITTEN = (n) => `${HD}/sec${n}_written.md`
const CHECKED = (n) => `${OUT}/sec${n}_checked.md`
const CELLS = (n) => `${HD}/sec${n}_cells.md`
const CELLS_CHECKED = (n) => `${OUT}/sec${n}_cells_checked.md`
const DDIR = `${CD}/_archive/build/diagrams_${DECK}`
const FC = `${RUN} fill_cells.py --course ${C} --deck ${DECK}${A0.handoff_dir ? ' --handoff ' + HD : ''}`

const RET = {
  type: 'object',
  properties: { path: { type: 'string' }, count: { type: 'integer' }, notes: { type: 'string' } },
  required: ['path', 'count', 'notes'],
}

const COMMON = `
【每一位都要守】
- 這是雙引擎的驗收（${KIT}/AGENTS.md 硬規則 17、23、25；${KIT}/docs/雙引擎協作工作流.md 第 4.4 節）：投影片上的句子是另一個引擎照我們的講述大綱與寫作單寫的，教師要的是它的文法（2026-12-09：「我還是想要gemini的文法 所以他先寫 你再核對」）。**事實錯的只改錯的那幾個字；放不下就拆張、句子照搬；不替它壓字或改寫，也不把它的句子改回「教師的句型」。** 壓成半句、文言單字、生造語、翻譯腔、念不出口的句子不由我們改，列出來退回（哪一張、哪一句、哪裡不對、要改成怎樣）。
- 先讀 ${SPEC}（第 4、5、7 節），照它做。
- 事實以我們這一邊的精簡事實帳為準：${FS}/（一段一份；有英文原意，只用來對程度詞、數字與因果的方向，不抄進任何檔）。沒有這個資料夾時先跑 ${RUN} make_facts_slim.py --course ${C} --out ${FS}。查核過的文獻在 ${CD}/facts/facts_X.json 或 ${CD}/_archive/gather/lit/*_verified.json。
- 另一個引擎交回的原檔（${HD}/sec<N>_written.md、sec<N>_cells.md、回條）**不改**：我們改的版本另存在 ${OUT}/。流程圖與矩陣規格的骨架（${CD}/_archive/build/ 裡的 flow_${DECK}_sec<N>.json 與 diagrams_${DECK}/）是我們的檔，由修訂用 fill_cells.py --write 填字。
- 只寫任務裡指定的檔。不跑 gen_pptx.py、assemble.py、export_pdf.py 去產課程的檔（不算圖的產檔檢查用 dry_build.py，它只寫暫存資料夾）；不動 sources/、成品/、course.yaml、git、雲端同步資料夾、kit。
- 中文用台灣的說法；檔裡不寫任何模型或工具廠商的名稱、學生資料、病理號、同事的真名。給教師看的字寫平實的短句，不寫內部代號。
- 指令的固定寫法：${RUN} <script>.py --course ${C} ...（用法看 ${KIT}/scripts/README.md 或 --help）。
- 課程資料夾：${CD}（deck 是 ${DECK}）；交接資料夾：${HD}。這是第 ${TRIP} 趟的第 ${ROUND} 次驗收${ROUND > 1 ? '（退件後它再交回的那一次：只看退件單點名的張與它這次改過的張，其他張照上一次的結果）' : ''}。
- 回傳：path＝你寫的主要檔案、count＝任務裡指定要數的東西、notes＝三句以內的重點與沒把握的地方。`

let aborted = false
async function A(prompt, opts) {
  const lab = opts.label
  if (DONE[lab]) { log('reuse: ' + lab); return { path: DONE[lab], count: 0, notes: 'reused' } }
  if (aborted) return null
  const r = await agent(prompt + COMMON, { schema: RET, ...opts })
  if (!r) { aborted = true; log('ABORT at ' + lab); return null }
  DONE[lab] = r.path
  return r
}

const secName = (s) => `第 ${s.n} 節${s.title ? '「' + s.title + '」' : ''}`
const MEASURE = (file, tag) => `跑三個不算圖的檢查，修到沒有版面的 RED：(a) ${RUN} check_written.py --course ${C} --deck ${DECK} --pool ${file}（素材池格式；中英對照、禁用語、字數與行數）；(b) ${RUN} fit_lines.py --course ${C} --deck ${DECK} --pool ${file}（每一張排成幾行、這個版面最多幾行）；(c) ${RUN} dry_build.py --course ${C} --deck ${DECK} --out ${OUT}/dry_${tag} --batches ${file} --diagrams ${DDIR} --quiet（用 gen_pptx 真的產一次，產物只在暫存資料夾；--diagrams 讀還沒併進 course.yaml 的矩陣規格。流程圖或矩陣的字還沒填只報「提醒」，不是 RED）`

// ---------- 每節：（代寫）→ 事實查核 → 修訂 ----------
const perSec = await pipeline(
  SECS,
  (s) => {
    if (!SWSET.has(s.n)) return Promise.resolve({ path: WRITTEN(s.n), count: 0, notes: 'written by the other engine' })
    return A(
      `你是${secName(s)}的代寫（教師臨時加寫、來不及等另一個引擎的時候才有這一步；理由：${SW.reason || '主 session 沒有寫'}）。照 ${HD}/寫作單_${DECK}_sec${s.n}.md 寫這一節每一張投影片上的句子，和另一個引擎拿到的寫作單一模一樣地照做。
先看：${WRITTEN(s.n)} 已經存在（另一個引擎交了）就不要寫，回傳那個檔、count 0。
讀：寫作單（固定段與每一張）、${SPEC} 第 4、5 節、${OUTLINE_MD}、交接資料夾的事實摘要（${HD}/事實摘要/）、${CD}/glossary.md、${KIT}/docs/教師偏好與決策.md 第 4 節。
寫 ${WRITTEN(s.n)}：素材池格式（「## 投影片 <slug>｜<標題>」、<!-- type: … -->、<!-- aud: ${DECK} -->、IMG／labels／flow／facts 這些註解照講述大綱、條列與表格）；每一張照寫作單的行數上限，放不下就在檔尾的「放不下」一節寫出來，不壓縮。檔的第一行寫「<!-- 這一節由我們代寫：${SW.reason || ''} -->」（交件說明要註明）。寫作單有「流程圖或矩陣的格子」的張，格子的字照寫作單「流程圖與矩陣的格子」那一節的格式寫進 ${CELLS(s.n)}（第一行同樣寫代寫的註記），寫完跑 ${FC} --cells ${CELLS(s.n)} --write。
寫完 ${MEASURE(WRITTEN(s.n), 'write_sec' + s.n)}。
count＝寫的張數。`,
      { label: `write:${DECK}:sec${s.n}`, phase: '代寫', model: MD.write, effort: EF.write })
  },
  (prev, s) => A(
    `你是${secName(s)}的事實查核。另一個引擎照寫作單寫了這一節的句子：${WRITTEN(s.n)}（素材池格式；原檔不改）。
讀：${WRITTEN(s.n)}、${CELLS(s.n)}（流程圖與矩陣格子裡的字，一格一行；這一節沒有流程圖或矩陣就沒有這個檔，有流程圖或矩陣的張卻沒有就寫進退回）、${HD}/寫作單_${DECK}_sec${s.n}.md（每一張講哪一件事、對應的事實、特別交代、行數上限、格子的代號與每一格講哪一件事）、${OUTLINE_JSON}（這一節的張）、${REPLY}（它的回條：放不下建議拆的張、大綱講不通的地方、課本前後不一；沒有回條就寫進 notes）、${FS}/ 裡這一節用到的段${s.segs ? '（主要是 ' + s.segs + '）' : ''}、有圖的張打開那張圖或截圖看（IMG 行的檔）。
先跑 ${RUN} check_written.py --course ${C} --deck ${DECK} --pool ${WRITTEN(s.n)} --md ${OUT}/check_written_sec${s.n}.md（報告寫成可以直接貼進退件的樣子：哪一張、哪一句、哪裡不對）。
逐張、逐句、逐格（標題、條列、表格、流程圖的節點與箭頭上的字、矩陣的格子〔都在 cells 檔，照代號對到寫作單那一張〕、圖的標籤字）查：
(1) 事實：在事實帳找得到嗎（寫編號）；數字、單位、程度詞（常常、多半、少數、最多、被認為、推測）、因果的方向、主詞、誰對誰；有沒有把兩個病的事併成一句而張冠李戴；有沒有把獨立的病寫成有先後；有沒有寫事實摘要以外的事；看圖的句子在圖上對得到嗎。
(2) 照寫作單：這一張講的是不是那一件事；照抄的行有沒有被改；有沒有把頁碼、事實編號、內部代號寫進句子；課本前後不一有沒有照正文寫一句（不並陳、句子裡沒有頁碼；硬規則 1）。
(3) 句子的毛病（只列，不改）：半句、文言的單字動詞、斜線或分號硬塞、生造語、翻譯腔、念不出口的標題（規格第 4 節）。
寫 ${OUT}/fact_sec${s.n}.md，分四節：
- 「要改的字」：一條一行：slug（格子寫 slug＋圖名＋代號）、原句、哪幾個字錯、事實帳怎麼寫（編號＋中文轉述；不貼超過十個字的英文原句）、最小的改法（只動錯的字，句子的寫法照它的）。
- 「退回」：句子的毛病，一條一行：slug、原句、哪裡不對、要改成怎樣（方向，不替它造句）。
- 「課本前後不一與回條裡的事」：哪一張、課本兩處各怎麼寫、各在哪一頁、現在投影片照哪一邊（給教師的清單；教師說可以用以後寫進手冊那一張）；回條提的放不下、講不通的張也抄過來。
- 「查過沒問題」只寫張數。
count＝要改的字的條數。`,
    { label: `fact:${DECK}:sec${s.n}`, phase: '事實查核', model: MD.fact, effort: EF.fact }),
  (prev, s) => A(
    `你是${secName(s)}的修訂。
先做：把 ${WRITTEN(s.n)} 複製成 ${CHECKED(s.n)}；${CELLS(s.n)} 有的話複製成 ${CELLS_CHECKED(s.n)}（之後只改這兩份；另一個引擎的原檔不動）。
讀：${OUT}/fact_sec${s.n}.md、${CHECKED(s.n)}、${CELLS_CHECKED(s.n)}（有的話）、寫作單 ${HD}/寫作單_${DECK}_sec${s.n}.md、${OUTLINE_JSON}、${REPLY}（它建議拆的張）；要回頭查事實時看 ${FS}/。
1. 「要改的字」每一條：照最小的改法改，只動錯的那幾個字（格子的字改在 ${CELLS_CHECKED(s.n)} 那一行）；你不同意的寫理由、不改。「退回」那一節**不改**（留給清單與退件單）。
1b. 流程圖與矩陣的字填進規格（在量版面以前做；這一節有 cells 檔才做）：先跑 ${FC} --cells ${CELLS_CHECKED(s.n)} --md ${OUT}/fill_cells_sec${s.n}.md（只檢查），再加 --write 跑一次（對得上的格子填進 ${CD}/_archive/build/ 裡的規格；多的、不能換行卻換了行的不填，缺的留著〔待填〕）。它報的【缺】【多】【太長】【格式】**不由你改字或削字**，原樣進退件（太長的不要替它縮短；量版面時真的放不下，在紀錄寫「這張圖要拆兩頁或改結構」，由主 session 決定）。這一節有流程圖或矩陣的張、卻沒有 cells 檔時，寫進紀錄，量版面照樣做（還沒填的格子只報提醒）。
2. 放不下（${MEASURE(CHECKED(s.n), 'sec' + s.n)}）：拆成兩張，**句子照搬**到兩張上（照它的句子在哪裡斷最自然就在哪裡拆；新張的 slug 用原 slug 加 -2，標題照原張、必要時加「（續）」以外的一兩個字說這一張講的那件事），IMG／labels 留在講圖的那一張；不可以把句子削短、不可以改成矩陣或數據張、不可以拿掉括號英文。回條建議拆的張也照這樣拆。拆了要寫進紀錄（之後要回頭改講述大綱與張數）。
3. 改完再跑一次三個檢查，結果附在紀錄最後（RED 的條數；剩下的 WARN 一條一行）。
寫 ${OUT}/revise_sec${s.n}.md：
- 「我們改過字的張」：一條一行：slug、原句、改成什麼、為什麼（事實帳編號）；這一節會原樣進教師的清單與往來紀錄。
- 「拆張」：原 slug → 新的兩張、從哪一句拆、為什麼（量到幾行、上限幾行）。
- 「沒有改的」：fact 檔裡你不同意的條目與理由。
- 「流程圖與矩陣的格子」：fill_cells.py 填了幾格、寫了哪些規格檔；它報的缺、多、太長、格式逐條抄過來（會進退件）。
- 三個檢查的結果。
count＝改過字的處數＋拆張的張數。`,
    { label: `revise:${DECK}:sec${s.n}`, phase: '修訂', model: MD.revise, effort: EF.revise }),
)
if (aborted || perSec.some(r => !r)) return { error: '代寫、事實查核或修訂沒有跑完', done: DONE }

const checkedList = SECS.map(s => CHECKED(s.n)).join('、')

// ---------- 整講通讀 ----------
phase('整講通讀')
const voice = await A(
  `你是整講的通讀。把自己當成這位教師，從封面講到最後一張（硬規則 25：交草稿前整講從頭通讀一遍）。教師 2026-12-03 對另一個引擎自己排的那兩份講義說：「我根本講不下去」「春秋筆法的可怕LLM文言文，我可不是左丘明啊」「LLM癖的生造語跟翻譯腔」。這一次張序是我們排的、句子是它寫的、事實我們查過了；你要確定他講得下去。
先做：把 ${checkedList} 複製到 ${OUT}/before_voice/（複查要比對）。
讀：${SPEC}（第 2、3、4、7 節）、${OUTLINE_MD} 與 ${OUTLINE_JSON}（每一張的 point、bridge）、${checkedList}（依節的順序）、${OUT}/sec*_cells_checked.md（流程圖與矩陣格子裡的字，照代號對到那一張；格子的字也要講得下去，有毛病一樣列進退回、不由你改）、${OUT}/revise_sec*.md（拆過的張）、${OUT}/fact_sec*.md 的「退回」、${REPLY}。國考題與辨證張接在哪一張後面看講述大綱的 exam_anchor（它們不在句子檔裡，連同它們一起排成全講的次序來讀）。
一張一張做：
(1) 講得下去嗎：從上一張接過來的那句話說得出來嗎；這一張有沒有一件可以開口講的事、會不會一張要講三件；圖和講它的話在不在同一張；矩陣與表格是不是放在講完以後；國考題是不是緊接在講完那件事的張後面；每一節開頭有沒有把那一節的線說出來。
(2) 句子：還有沒有半句、文言單字、生造語、翻譯腔、內部編號與頁碼。**這些不由你改寫**：加進退回清單（哪一張、哪一句、哪裡不對、要改成怎樣）。
你可以直接改的只有張序：真的講不下去、而且確定是張序的問題，可以搬張（整塊連同註解一起搬）、把拆過的兩張併回、或拆張（句子照搬）。不增刪事實、數字、英文詞；不改 IMG、labels、flow、facts、exam_anchor 這些註解的內容。每一次搬、拆都記下來。改了以後跑一次 ${RUN} fit_lines.py --course ${C} --deck ${DECK} --pool <改過的檔>，不可以多出放不下的張。全講不超過 ${MAXS} 張。
寫：
- ${OUT}/通讀_${DECK}.md：全講依序每張一列（序號、slug、版型、標題、接張的那句話）；最後列搬、拆、併了哪些張與為什麼。
- ${OUT}/退回清單_${DECK}.md：要請另一個引擎改的句子（併入各節 fact 檔的「退回」，去掉重複），每一條：slug、原句、哪裡不對、要改成怎樣。
- ${OUT}/講不下去清單.md：你改不了的地方（缺圖、主題要不要留要教師決定、兩張之間怎麼接都勉強），每一項寫你的建議。
count＝搬、拆、併的張數。`,
  { label: `voice:${DECK}`, phase: '整講通讀', model: MD.voice, effort: EF.voice })
if (!voice) return { error: '整講通讀沒有跑完', done: DONE }

// ---------- 複查 ----------
phase('複查')
const recheck = await A(
  `你是複查（只做這一輪；硬規則 16）。通讀的人可能搬、拆、併了張；修訂的人改了字。確定意思沒有變、東西沒有少。
讀：${OUT}/通讀_${DECK}.md、通讀前的版本 ${OUT}/before_voice/、現在的 ${checkedList}、另一個引擎的原檔 ${SECS.map(s => WRITTEN(s.n)).join('、')}、格子的原檔與改過的版本（${HD}/sec<N>_cells.md 對 ${OUT}/sec<N>_cells_checked.md，有的話）、${OUT}/revise_sec*.md、${FS}/（只開被點到的張用到的段）。
(1) 用程式逐張比對：通讀前後、以及原檔與現在：數字、英文詞、強調標記、各種註解（facts、IMG、labels、flow、exam_anchor）有沒有少或變；slug 有沒有重複；全講張數；國考題的錨點是否都在。
(2) 修訂改過字的每一處、通讀搬拆併的每一張：對事實帳看意思有沒有變（數字、程度詞、因果的方向、主詞、兩個病有沒有被併成一句）；改字有沒有超出「只改錯的字」（把它的句子改寫了）。
意思變了或東西少了的，直接改回或做最小的修正，逐處記下。不重查兩邊都沒有動過的句子。
寫 ${OUT}/recheck.md：程式比對的結果；改回的逐條（slug、之前、之後、你改成什麼）；留給主 session 的事。
count＝改回或修正的處數。`,
  { label: `recheck:${DECK}`, phase: '複查', model: MD.recheck, effort: EF.recheck })

// ---------- 清單與往來紀錄 ----------
phase('清單與往來紀錄')
const report = await A(
  `你寫給教師看的清單，與兩邊的往來紀錄（這是工作流的最後一步；代理的紀錄有檔名與內部用語，不能直接給教師）。
讀：${OUT}/revise_sec*.md、${OUT}/fact_sec*.md、${OUT}/fill_cells_sec*.md（有的話）、${OUT}/通讀_${DECK}.md、${OUT}/退回清單_${DECK}.md、${OUT}/講不下去清單.md、${OUT}/recheck.md、${REPLY}、${OUTLINE_JSON} 的 not_on_slides、${LOG_MD}（範本 ${KIT}/templates/exchange_log.template.md）${SWSET.size ? '、代寫的節：' + [...SWSET].map(n => WRITTEN(n)).join('、') : ''}。
寫三個檔：
1. ${OUT}/教師版清單_${DECK}.md（主 session 併進待教師裁決清單的開頭；平實的短句、用張的標題指張，不寫 slug、檔名、事實帳編號、「主 session」這種內部用語）：
   - 這一版的句子是誰寫的：另一個引擎照我們排的張序寫${SWSET.size ? '；第 ' + [...SWSET].join('、') + ' 節是我們代寫的（理由：' + (SW.reason || '') + '），還沒有經過另一個引擎' : ''}。
   - 我們改過字的張：每一處（哪一張、原句、改成什麼、為什麼）。
   - 拆了哪些張、通讀搬了哪些張。
   - 要退回請另一個引擎改的句子有幾條（細節在退件單）。
   - 不上投影片的主題（移到參考資料）：哪個主題、為什麼；他說要補回再補。
   - 課本前後不一：哪一張、課本兩處各怎麼寫、各在哪一頁、投影片照了哪一處（照正文）；寫明這幾處會在他說這一版可以用以後寫進教師參考手冊那一張（教師 2026-12-09：「我覺得課本前後不一寫在手冊」），不再問要不要並陳。
   - 它在回條提、要教師決定的事；講不下去清單裡要教師決定的事。
   - 最後一行固定寫：這一版還沒有教師參考手冊（硬規則 24：他說這一版可以用以後才寫），請他說這一版可不可以用。
2. ${HD}/退件_${DECK}_第${TRIP}趟.md（給另一個引擎；沒有要退的就寫「這一趟沒有要退的句子」）：每一條寫哪一張（slug 與標題）、哪一句、哪裡不對、要改成怎樣；流程圖與矩陣的格子照 fill_cells 報告的句子寫（哪一張圖、哪一個代號、缺／多／太長／格式、要怎麼改）；最上面寫：這一趟的退件最多再要一次，改好的句子直接改在 ${HD}/sec<N>_written.md、格子的字改在 ${HD}/sec<N>_cells.md（同一個檔，在回條寫改了哪幾張）。
3. ${LOG_MD}：照範本，在「往來」加一筆（今天、我們、第 ${TRIP} 趟第 ${ROUND} 次驗收：收到哪些檔、改過字幾處、拆張幾張、退回幾條與理由）；在「我們改過字的張」逐條補上（張號、原句、改成什麼、為什麼）；「請檢討視覺設計：要看的檔」那一節留一行「（主 session 算圖以後填：這一版的 PDF 或拼板圖放在 ${HD}/算圖/）」。檔裡已經有的段落不刪。
count＝退回的條數。`,
  { label: `report:${DECK}`, phase: '清單與往來紀錄', model: MD.report, effort: EF.report })

return {
  handoff_dir: HD,
  out: OUT,
  checked: SECS.map(s => CHECKED(s.n)),
  fixed: perSec.reduce((a, r) => a + ((r && r.count) || 0), 0),
  moved: voice.count,
  recheck_fixed: recheck ? recheck.count : null,
  returned: report ? report.count : null,
  self_written: [...SWSET],
  done: DONE,
}

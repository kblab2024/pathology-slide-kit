export const meta = {
  name: 'lecture-outline',
  description: '雙引擎做一講大堂課的前半（另一個引擎寫句子以前）：講述大綱 → 大綱複查 → 每節的寫作單與整講的要圖單 → 打包與掃英文原句。張序由我們排，句子不由我們寫。',
  whenToUse: '階段 1（事實帳、文獻、國考選題、中醫研究）做完、主 session 寫好這一講的講法規格以後；教師說開才跑。跑完由教師把一行貼給另一個引擎（第一趟）。它交回以後跑 lecture-verify.js。',
  phases: [
    { title: '講述大綱', detail: '張序、每一張講哪一件事、從上一張怎麼接、版型與配圖、不上投影片的主題；流程圖與矩陣的結構與格子代號；用量字公式補每一張的行數上限', model: 'opus' },
    { title: '大綱複查', detail: '換一雙眼睛把整講講一遍：每兩張之間說得出接張的話嗎、圖和講它的話同一張嗎；只做一輪，直接改大綱', model: 'opus' },
    { title: '寫作單與要圖單', detail: '每節一份寫作單（事實只給中文摘要與英文術語；流程圖與矩陣的張列格子代號）、整講一份要圖單，兩者同時寫', model: 'opus' },
    { title: '打包', detail: '用 fill_cells.py --skeleton 做流程圖與矩陣規格的骨架；跑 make_gemini_handoff.py 備齊交接資料夾、掃教科書英文原句到 0、寫往來紀錄的第一筆', model: 'opus' },
  ],
}

// args: {kit, materials, course, deck, sections?, n_sections?, spec?, transcripts?, refs?, handoff_dir?, out?, max_slides?, python?, effort?, models?, done?}
//   sections：[{n: 1, title: '這一節的主題', segs: '這一節主要用哪幾段事實帳（例 S10、S19、S20）'}]；沒給就照 n_sections（預設 3）由大綱自己分。
//   spec：這一講的講法規格（主 session 讀過上一講的逐字稿與教師改稿的差分以後寫的；課程裡的檔）。通則在 <kit>/docs/講法與寫法規格.md。
//   transcripts：逐頁逐字稿（scripts/per_page_transcript.py 的輸出）。只給我們這一邊的大綱與複查讀；只在教師的電腦上，不抄進任何檔、不交給另一個引擎。
//   refs：[{path, why}] 其他要讀的檔（舊講義對照、圖庫清單、上一講的上課心得、教師改稿的差分、中醫計畫、國考題的位置…）。
//   handoff_dir：交接資料夾（預設 <課>/_archive/gemini_handoff/<deck>）；out：我們自己的工作紀錄（預設 <課>/_archive/outline_<deck>）。
//   max_slides：全講上限（硬規則 19；預設 110，三小時的課給 150；course.yaml decks.<deck>.cap 有寫就照它給）。
//   effort：各角色的強度（鍵 outline、review、order、figs、pack）；models：各角色的模型（鍵同上；沒給一律 opus）。
//     主 session 用比 opus 高一級的模型時，可以把 outline 換成高一級（硬規則 8、25；強度建議 high），報價時逐個列出。
//   代理數：講述大綱 1 ＋ 大綱複查 1 ＋ 每節的寫作單 N ＋ 要圖單 1 ＋ 打包 1 ＝ N＋4（三節的課 7 個）。
//   流程圖與矩陣（2026-12-09 起試行；AGENTS.md 硬規則 17、docs/雙引擎協作工作流.md 第 3 節）：結構是我們的、字是另一個引擎的。
//     講述大綱的代理在大綱的流程圖與矩陣張寫 cells（格子代號、每一格講哪一件事、上限；我們定的字寫 text）、flow_style、flow_opts、diagram_opts；
//     寫作單的代理用 fill_cells.py --codes 把格子那一欄貼進寫作單；規格的骨架（結構與排法齊全、字是〔待填 代號〕）由這一支最後的打包代理
//     用 fill_cells.py --skeleton --write 做（主 session 自己寫大綱、不跑這一支時，由主 session 跑同一行）。它交回 sec<N>_cells.md 以後，
//     lecture-verify.js 的修訂用 fill_cells.py --write 把字填進規格。
const A0 = args || {}
const MISSING = ['kit', 'materials', 'course', 'deck'].filter(k => !A0[k])
if (MISSING.length) {
  log('lecture-outline: missing args ' + MISSING.join(', '))
  return { error: 'missing args: ' + MISSING.join(', ') }
}
const fix = (p) => String(p || '').replace(/\\/g, '/')
const KIT = fix(A0.kit), MAT = fix(A0.materials), C = A0.course, DECK = A0.deck
const CD = `${MAT}/courses/${C}`
const HD = fix(A0.handoff_dir) || `${CD}/_archive/gemini_handoff/${DECK}`
const OUT = fix(A0.out) || `${CD}/_archive/outline_${DECK}`
const PY = A0.python || 'python'
const RUN = `cd "${KIT}/scripts" && SLIDEKIT_MATERIALS="${MAT}" PYTHONIOENCODING=utf-8 ${PY}`
const MAXS = A0.max_slides || 110
const SECS = Array.isArray(A0.sections) && A0.sections.length
  ? A0.sections.map((s, i) => ({ n: s.n || i + 1, title: s.title || '', segs: s.segs || '' }))
  : Array.from({ length: A0.n_sections || 3 }, (_, i) => ({ n: i + 1, title: '', segs: '' }))
const EF = Object.assign({ outline: 'max', review: 'max', order: 'xhigh', figs: 'xhigh', pack: 'high' }, A0.effort || {})
const MD = Object.assign({ outline: 'opus', review: 'opus', order: 'opus', figs: 'opus', pack: 'opus' }, A0.models || {})
const DONE = Object.assign({}, A0.done || {})
const SPEC = `${KIT}/docs/講法與寫法規格.md`
const LSPEC = A0.spec ? fix(A0.spec) : ''
const TRS = (A0.transcripts || []).map(fix)
const REFS = (A0.refs || []).map(r => (typeof r === 'string' ? { path: fix(r), why: '' } : { path: fix(r.path), why: r.why || '' }))
const OUTLINE_MD = `${HD}/講述大綱_${DECK}.md`
const OUTLINE_JSON = `${HD}/outline_${DECK}.json`
const FIG_MD = `${HD}/要圖單_${DECK}.md`
const LOG_MD = `${HD}/往來紀錄_${DECK}.md`
const FS = `${OUT}/facts_slim`
const FSZ = `${HD}/事實摘要`
const FC = `${RUN} fill_cells.py --course ${C} --deck ${DECK}${A0.handoff_dir ? ' --handoff ' + HD : ''}`

const RET = {
  type: 'object',
  properties: { path: { type: 'string' }, count: { type: 'integer' }, notes: { type: 'string' } },
  required: ['path', 'count', 'notes'],
}

const refList = REFS.length ? REFS.map(r => `- ${r.path}${r.why ? '（' + r.why + '）' : ''}`).join('\n') : '- （主 session 沒有另外給）'
const trList = TRS.length ? TRS.map(p => `- ${p}`).join('\n') : ''

const COMMON = `
【每一位都要守】
- 這是雙引擎的做法（${KIT}/AGENTS.md 硬規則 17、23、25；${KIT}/docs/雙引擎協作工作流.md）：張序與「每一張講哪一件事」由我們排，**投影片上的句子由另一個引擎照寫作單寫**。你寫的是方向（這一張講哪一件事、怎麼接、依據哪幾條事實、長度上限），**不替它造投影片上的句子**，也不寫一版草稿句給它改（它會順著我們的句型填字）。
- 先讀 ${SPEC}${LSPEC ? ' 與這一講的講法規格 ' + LSPEC : ''}，照它做；它們和別的檔寫法不同時，以 ${KIT}/AGENTS.md、這一講的講法規格、通則規格的順序為準。
- 交給另一個引擎的檔（交接資料夾 ${HD}/ 裡的每一個檔）**不可以有教科書的英文原句與引句**、頁圖、PDF、上課的逐字稿原話與錄音、學生資料；事實只給中文摘要與英文術語。英文原意只在我們這一邊的精簡事實帳（${FS}/）裡，用來對程度詞、數字與因果的方向。
- 只寫任務裡指定的檔。不跑 gen_pptx.py、assemble.py、export_pdf.py 這些產檔的程式；不動 sources/、成品/、course.yaml、git、雲端同步資料夾、kit。
- 中文用台灣的說法、完整的句子；檔裡不寫任何模型或工具廠商的名稱、學生資料、病理號、同事的真名。
- 指令的固定寫法：${RUN} <script>.py --course ${C} ...（工具的用法看 ${KIT}/scripts/README.md 或 --help）。
- 課程資料夾：${CD}（這一講的 deck 是 ${DECK}）。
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

const secLine = SECS.map(s => `第 ${s.n} 節${s.title ? '「' + s.title + '」' : ''}${s.segs ? '：主要用 ' + s.segs : ''}`).join('；')

// ---------- 講述大綱 ----------
phase('講述大綱')
const outline = await A(
  `你是這一講的總編排：定出張序與每一張講哪一件事，讓教師一張接一張講得下去（教師 2026-12-03 看了另一個引擎自己排的兩份講義：「整體投影片編排是不通順的，我根本講不下去，編排必須根據人類講話的習慣重整」）。句子不由你寫。
先做：如果 ${FS}/ 還沒有，跑 ${RUN} make_facts_slim.py --course ${C} --out ${FS}（我們這一邊的精簡事實帳，一段一份，有英文原意）。
讀（都要讀完）：
- 規格：${SPEC}（第 2、3 節是張序的規則）${LSPEC ? '、' + LSPEC : ''}；${KIT}/templates/lecture_outline.template.md（給人讀的大綱的格式）、${KIT}/templates/lecture_outline.schema.json（機器讀的格式）。
${TRS.length ? '- 上課錄影的逐頁逐字稿（只讀、不抄進任何檔；電話與私事不讀）：\n' + trList + '\n  看他每一頁實際講了什麼、怎麼接到下一頁、在哪裡來回翻頁（教師：「請不要只讀"版書經驗"請讀原始transcript」）。\n' : ''}- 這一講的材料：${FS}/ 的精簡事實帳（這一講用到的段）、${CD}/facts/facts_X.json 或 _archive/gather/lit/*_verified.json（查核過的文獻，有的話）、${CD}/_archive/gather/exam/exam_candidates.json（國考題，有的話）、${CD}/course.yaml 的 decks.${DECK}（張數、節數、cap）、${CD}/glossary.md、${CD}/assets/images/ 底下的圖庫清單（Robbins 抽圖、舊講義抽圖、生成圖、實驗課截圖）。
- 主 session 另外給的：
${refList}
- 各版型放得下多少：${RUN} fit_capacity.py --course ${C}
節：${secLine}。全講（含封面、分隔張、國考題張與辨證的張）不超過 ${MAXS} 張。
寫兩個檔（都在交接資料夾，另一個引擎會讀）：
1. ${OUTLINE_JSON}：照 lecture_outline.schema.json。每一張都要有 slug、segment、type、point（這一張講的那一件事，一句話）、bridge（從上一張怎麼接：上一張留下什麼問題）、brief（point＋bridge 的摘要）、fact_ids（依據的事實編號）；有圖的寫 img（現有的圖）或 fig（要另一個引擎畫的新圖的編號，對到 figures）；有標籤的寫 labels（預計幾個或標哪些構造）與 caption_lines（說明句假設幾行，有標籤的 flash 最多 2）；table3 寫 table_cols；國考題寫在講完那件事的那一張的 exam_anchor；教師或課本的特別交代寫 special；照抄的行寫 keep_lines。流程圖與矩陣的張（格子裡的字交給另一個引擎寫的）另寫 cells（每一格一筆：code、what＝這一格講哪一件事〔方向，不是格子裡的字〕、max_lines、max_chars；我們定的字寫 text，例：拆兩頁時第二頁承上頁的那一格、矩陣的項目名與面向名）與 flow_style（硬規則 22：照形狀挑、相鄰兩張不同種，同一個流程拆兩頁時兩頁同一種並在第二頁的 flow_opts 寫 carry: 1）、flow_opts、diagram_opts；flow 寫 _archive/build/flow_${DECK}_sec<N>.json#<圖名>（一節一檔），矩陣的名稱用 ${DECK}_ 開頭；沿用 sources/ 裡現成、字不給它寫的圖不寫 cells。代號（N1、N2a、N1→N2、cycle 回頭的 N<最後>→N1、sieve 的 S；矩陣 N1、R1、R1N2）與每一種排法的結構、上限怎麼估，見 ${KIT}/scripts/fill_cells.py 檔頭。最上層寫 sections（每一節的 line＝這一節的那條線）、not_on_slides（不上投影片的主題：topic、why、from）、figures（每張新圖：id、slide、draw、must_show、must_not_draw、pair_with、aspect、margin、background、labels、caption_lines、filename；檔名 ${DECK}_nb_<英文短名>_M.png）。
2. ${OUTLINE_MD}：照 lecture_outline.template.md，給人讀的同一份大綱（兩邊都讀，教師也可能看）：這一講的線、每一節的線、張序（每張一列：序號、slug、版型、這一張講哪一件事、怎麼接、圖）、圖、不上投影片的主題與理由、課本前後不一（投影片照正文寫一句、不並陳；每一處列哪一張、兩處各怎麼寫、各在哪一頁，給清單與之後的手冊用；硬規則 1）、各節張數與估時。
規則（規格第 3 節）：
- 每個病照「名字 → 一句話定義 → 為什麼 → 長什麼樣子 → 臨床 → 國考題 → 和前面的病比」；一張一件事；圖和講它的話同一張；比較表與矩陣排在那幾樣都講過以後；數據張最多兩個數字、排在那個病講過以後；流程圖只給真的時間先後或因果推進（一講約 4–6 張）；一張一個大場景，不排多格小圖擠一張的張。
- 版型照這一張要講的事選，不輪流、不為了有圖率湊矩陣；沒有圖可以配的內容用沒有圖的 left，不要連兩張沒有圖。
- 不替每個病寫死張數；放不下先拆張；超過 ${MAXS} 張就把整個次要的主題放進 not_on_slides（先移沒有國考題靠著、教師多半會帶過的；有國考題靠著的不移）。不把兩個獨立的病併成一張。
- 每兩張之間的 bridge 都要寫得出來；寫不出來就是張序錯了，或中間缺一張、多一張。每一節的第一張（或分隔張）要把那一節的線說出來。
寫完：
- 跑 ${RUN} line_budget.py --course ${C} ${OUTLINE_JSON} --write --md ${OUT}/line_budget.md（每一張的長度上限寫回 budget 欄）。
- 自己用幾行程式驗一次：slug 不重複、總張數與各節張數、每張有 point 與 bridge、國考題的錨點都在、img 指到的檔都存在、fig 都對得到 figures。結果寫在 ${OUT}/outline_check.md。
- 有流程圖或矩陣的 cells 時，跑 ${FC} --skeleton（只檢查、不寫檔）：【格式】要是 0（代號和排法的結構對得上、矩陣最多六格）；【提醒】裡相鄰兩張流程圖同一種排法的，換一種。
count＝內容張數（不含封面、分隔張、國考題與辨證的張）。`,
  { label: `outline:${DECK}`, phase: '講述大綱', model: MD.outline, effort: EF.outline })
if (!outline) return { error: '講述大綱沒有跑完', done: DONE }

// ---------- 大綱複查 ----------
phase('大綱複查')
const review = await A(
  `你是大綱複查（只做這一輪）。把自己當成這位教師，照 ${OUTLINE_JSON} 從封面講到最後一張（只講方向，不寫句子）。
先做：把 ${OUTLINE_JSON} 與 ${OUTLINE_MD} 複製到 ${OUT}/before_review/。
讀：${SPEC}（第 2、3 節）${LSPEC ? '、' + LSPEC : ''}、大綱兩個檔、${OUT}/outline_check.md、${OUT}/line_budget.md、${FS}/ 裡大綱用到的段（只開要對的那幾段）${TRS.length ? '、逐頁逐字稿（同上，只讀）' : ''}。
一張一張問：
(1) 從上一張接過來的那句話說得出來嗎（bridge 是不是真的接得上，不是把標題換個說法）；
(2) 這一張是不是只有一件事，會不會一張要講三件；point 是方向還是已經在替另一個引擎造句（造句的改回方向）；
(3) 圖和講它的話在不在同一張；比較表、矩陣是不是排在講過以後；數據張是不是排在那個病講過以後、最多兩個數字；有沒有多格小圖擠一張；流程圖是不是真的有時間先後或因果推進、cells 的每一格只講一件事、what 是方向而不是替它造的句子、相鄰兩張流程圖換了排法；
(4) 每個病的次序對不對；國考題是不是緊接在講完那件事的張後面；每一節開頭有沒有把那一節的線說出來；
(5) 依據：point 講的事在 fact_ids 的事實裡找得到嗎（只看中文與英文原意的方向，不必逐字）；兩個獨立的病有沒有被排成有先後；
(6) 長度：budget 的行數放得下 point 要講的事嗎（放不下就拆成兩張，不要指望另一個引擎壓字）；全講是否在 ${MAXS} 張以內；not_on_slides 的取捨合不合理（有國考題靠著的不可以移）。
直接改 ${OUTLINE_JSON} 與 ${OUTLINE_MD}（兩個檔要一致），最小改動；改了張就重跑 ${RUN} line_budget.py --course ${C} ${OUTLINE_JSON} --write --md ${OUT}/line_budget.md；改了流程圖或矩陣的 cells、flow_style 就重跑 ${FC} --skeleton（只檢查），【格式】要是 0。
寫 ${OUT}/outline_review.md：每一處（張、原來怎麼排、改成怎樣、為什麼）；你覺得要教師決定的事（例：哪個主題移不移；課本前後不一的兩處都不是正文時選了哪一處），寫成給教師看的平實短句。
count＝改的處數。`,
  { label: `review:${DECK}`, phase: '大綱複查', model: MD.review, effort: EF.review })
if (!review) return { error: '大綱複查沒有跑完', done: DONE }

// ---------- 寫作單（每節）與要圖單（整講），同時跑 ----------
phase('寫作單與要圖單')
const orderOf = (s) => () => A(
  `你寫第 ${s.n} 節${s.title ? '「' + s.title + '」' : ''}的寫作單：給另一個引擎照著寫這一節每一張投影片上的句子。
讀：${KIT}/templates/writing_order.template.md（格式與固定段；固定段照抄，不要改意思）、${SPEC} 第 4、5 節、${OUTLINE_JSON} 與 ${OUTLINE_MD}（這一節全部；前一節最後一張與後一節第一張也看，好接上）、${OUT}/line_budget.md。
事實摘要：交接資料夾的 ${FSZ}/ 是給另一個引擎的中文摘要（不含教科書英文原句）。這一節用到的段如果還沒有，跑 ${RUN} make_facts_slim.py --course ${C} --out ${FSZ} --no-en --segments <這一節用到的段>（只產缺的段）。要對英文原意時看我們這一邊的 ${FS}/（不抄進寫作單）。${s.segs ? '這一節主要是 ' + s.segs + '。' : ''}
寫 ${HD}/寫作單_${DECK}_sec${s.n}.md：照範本，固定段在前，然後每一張一節：張號與 slug、這一張講哪一件事（大綱的 point）、從上一張怎麼接（bridge）、版型與行數上限（照抄大綱的 budget.text；表格寫列數與每格每行幾字）、配的圖或截圖（現有的圖寫檔名；新圖寫要圖單的圖號）、對應的事實（編號＋事實摘要裡那一條的中文，一條一行；只列這一張用得到的）、教師或課本的特別交代（special、照抄的行 keep_lines、教師講過的比喻、這件事課本前後不一〔投影片照正文寫一句，不寫「要並陳」；硬規則 1〕、第一次出現要放標題的縮寫；沒有就寫「無」）。封面、分隔張、國考題張、辨證張只寫一行「不必寫（照抄或主 session 放）」。大綱有 cells 的流程圖與矩陣張，多一欄「流程圖或矩陣的格子」：跑 ${FC} --codes --sec ${s.n}，把那一張的那一欄照貼（標題行、排法、每一格的代號、這一格講哪一件事、上限）；格子裡的字不由你寫。沿用、字不給它寫的流程圖寫「無（沿用的圖）」。
規則：
- 你寫的是方向，不是投影片上的句子；「講哪一件事」「怎麼接」各一句話。不貼英文原句；事實的中文照事實摘要抄，不自己加事實。
- 每一條「對應的事實」都要在 ${FSZ}/ 找得到；找不到的寫進 notes，不要自己補。
- 寫完把骨架那一行（「骨架待填」）刪掉；自己掃一遍：這個檔裡沒有連續 10 個以上的英文字、沒有「」裡引英文的句子（括號裡的英文術語可以）。
count＝這一節要另一個引擎寫的張數。`,
  { label: `order:${DECK}:sec${s.n}`, phase: '寫作單與要圖單', model: MD.order, effort: EF.order })

const figs = () => A(
  `你寫整講的要圖單：給另一個引擎畫沒有字的示意圖母圖（它的強項；去背、標籤的座標與合成由我們做）。
讀：${KIT}/templates/figure_request.template.md（格式與固定段；固定段照抄）、${KIT}/docs/雙引擎協作工作流.md 第 4.2、5.1、6.3 節、${OUTLINE_JSON} 的 figures 與用到這些圖的張（看 point、caption_lines、labels）、${OUT}/line_budget.md、並排的截圖或照片（pair_with 指的檔，打開看）。
寫 ${FIG_MD}：固定段在前（一張一個大場景、照真的組織學排列、圖上不要有任何字、不要多格小圖擠一張、細胞畫成邊界清楚的示意圖而不是寫實照片），然後每張圖一節：圖號、放在哪一張（slug 與這一張講哪一件事）、畫什麼（一個大場景）、必畫、不可以畫、和哪一頁或哪張截圖並排、長寬比、主體畫在中央約七成而四周各留 12–15% 的白邊、底色（之後去背用）、預計標幾個標籤與標哪些構造（照大綱的 labels；標籤字級固定 24pt、不跟圖縮小：全寬圖約 4–6 個、和截圖並排或文字在旁邊的圖約 3–4 個、三格並排的一格最多 2 個）、這一頁的說明句假設幾行（caption_lines）、檔名與存哪裡（${CD}/_archive/runway/raw/<名稱>_M_raw.png）。
規則：
- 必畫與不可以畫要照事實摘要與並排的截圖寫，不發明構造；兒童良性病與成人惡性病、兩個獨立的病不畫在同一張的同一條路上（硬規則 23）。
- 只為大綱 figures 裡的圖寫；大綱沒有排、你覺得缺圖的張寫進 notes（由主 session 決定要不要交出去）。
- 寫完自己掃一遍：沒有教科書的英文原句。
count＝圖的張數。`,
  { label: `figs:${DECK}`, phase: '寫作單與要圖單', model: MD.figs, effort: EF.figs })

const mid = await parallel([...SECS.map(orderOf), figs])
if (aborted || mid.some(r => !r)) return { error: '寫作單或要圖單沒有跑完', done: DONE }

// ---------- 打包 ----------
phase('打包')
const pack = await A(
  `你負責第一趟的打包與檢查（不用你寫句子或改大綱）。
0. 流程圖與矩陣規格的骨架：跑 ${FC} --skeleton --write（照講述大綱做：結構與排法齊全、格子裡的字是「〔待填 代號〕」；流程圖寫進大綱 flow 欄的規格檔〔_archive/build/flow_${DECK}_sec<N>.json〕，矩陣寫進 ${CD}/_archive/build/diagrams_${DECK}/diagrams_sec<N>.json）。這樣它還沒交回以前，dry_build.py 與 check_written.py 就能跑（還沒填的格子只報提醒）。【格式】不是 0 時不要自己改大綱，原樣寫進 notes 與 pack_summary 給主 session。大綱沒有 cells 時它什麼都不寫。
1. 跑 ${RUN} make_gemini_handoff.py --course ${C} --deck ${DECK}${A0.handoff_dir ? ' --out ' + HD : ''}（第一趟：缺的骨架、事實摘要、查核過的文獻、「給另一個引擎_第一趟」、gemini_stage23 的參數；最後掃英文原句）。它不會蓋掉已經填好的講述大綱、要圖單、寫作單。
2. 有 RED（像教科書英文原句的行）：打開那個檔把那幾行拿掉或改成中文摘要（事實的中文照 ${FSZ}/ 的寫法；英文術語留在括號裡），重跑到 RED 0。結束碼 2（骨架沒填、欄位不齊）時，照它列的地方補齊（只補欄位，不改大綱的張序與每張講的事）；補不了的寫進 notes。最後跑 ${RUN} make_gemini_handoff.py --course ${C} --deck ${DECK}${A0.handoff_dir ? ' --out ' + HD : ''} --check，要結束碼 0。
3. 交接資料夾裡不可以有：逐字稿（檔名有「逐字稿」或內容是上課的口語紀錄）、PDF、頁圖、學生資料。看到就移到 ${OUT}/not_for_handoff/ 並寫進 notes。
4. ${LOG_MD}（範本 ${KIT}/templates/exchange_log.template.md；沒有就照範本建）的「往來」加一筆：今天、我們、第一趟交出（講述大綱、要圖單、寫作單 ${SECS.length} 份、事實摘要），等教師貼給另一個引擎。
5. 寫 ${OUT}/pack_summary.md（給主 session）：交接資料夾的檔清單、掃描的結果、教師要貼的那一行（照「給另一個引擎_第一趟」最上面那一行抄）、這一講要另一個引擎畫幾張圖、寫幾節；第 0 步做了哪些骨架（規格檔、幾張流程圖、幾個矩陣、幾格給它寫）。
count＝拿掉或改掉的英文原句行數。`,
  { label: `pack:${DECK}`, phase: '打包', model: MD.pack, effort: EF.pack })

return {
  handoff_dir: HD,
  out: OUT,
  content_slides: outline.count,
  review_changes: review.count,
  figures: mid[mid.length - 1] ? mid[mid.length - 1].count : null,
  pack: pack ? pack.path : null,
  done: DONE,
}

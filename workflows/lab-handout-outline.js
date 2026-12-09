export const meta = {
  name: 'lab-handout-outline',
  description: '雙引擎做一份實驗講義的前半（另一個引擎寫句子與畫示意圖以前）：看片的講述大綱（頁序、每一頁講哪一件事、串起各例的線、示意圖放哪）→ 大綱複查 → 每片一份寫作單與整份的要圖單 → 打包與掃英文原句。',
  whenToUse: '截圖已經切好、每一例的看圖事實單已經寫好並複查過以後（我們這一邊）；教師說開才跑。跑完由教師把一行貼給另一個引擎。它交回各例的 cases_raw 以後跑 lab-handout-verify.js。',
  phases: [
    { title: '講述大綱', detail: '每一例的頁序（簡介 → 低倍 → 一路看下去不回頭）、每一頁講哪一件事、從上一頁怎麼接、串起各例的那條線、示意圖對照頁放在它對照的截圖前面', model: 'opus' },
    { title: '大綱複查', detail: '換一雙眼睛照看片的次序講一遍；只做一輪，直接改大綱', model: 'opus' },
    { title: '寫作單與要圖單', detail: '每一片一份寫作單（事實只給中文）、整份一份要圖單，同時寫', model: 'opus' },
    { title: '打包', detail: '交接資料夾掃英文原句到 0、寫給另一個引擎的一頁與往來紀錄的第一筆', model: 'opus' },
  ],
}

// args: {kit, materials, course, deck, config?, shards?, spec?, transcripts?, refs?, handoff_dir?, out?, python?, effort?, models?, done?}
//   config：這一份講義的骨架（預設 <課>/_archive/build/deck_<deck>.json）：封面、分節、每節有哪幾例（sections[].ids）、照抄的例（locked）、
//           style、case_names，可以有 shards 與 facts_files（scripts/check_cases_lab.py 也讀這一份）。
//   shards：[[例的代號…], …] 寫作單怎麼分（一份給另一個引擎一次寫完；例 [["NL","MC01"],["MC02","MC03"],["MC04","MC05","FG"]]）。沒給就照骨架的 shards；
//           骨架也沒有時一例一份——但工作流沒有辦法讀檔，所以 args 或骨架的 shards 至少要給一個（這裡只認 args）。
//   每一例要先有（我們這一邊做好的）：<課>/_archive/shots/<ID>/（crops.json、annot.json、各視野的截圖）、
//           交接資料夾的 看圖事實單_<ID>.md（每個視野看得到什麼、必指與不可以寫的）。
//   spec、transcripts、refs、handoff_dir、out、effort、models、done：同 lecture-outline.js（effort／models 的鍵：outline、review、order、figs、pack）。
//   代理數：講述大綱 1 ＋ 大綱複查 1 ＋ 每片寫作單 S ＋ 要圖單 1 ＋ 打包 1 ＝ S＋4（三片 7 個）。
const A0 = args || {}
const MISSING = ['kit', 'materials', 'course', 'deck', 'shards'].filter(k => !A0[k])
if (MISSING.length) {
  log('lab-handout-outline: missing args ' + MISSING.join(', ') + '（shards 一定要給：[[例…], …]）')
  return { error: 'missing args: ' + MISSING.join(', ') }
}
const fix = (p) => String(p || '').replace(/\\/g, '/')
const KIT = fix(A0.kit), MAT = fix(A0.materials), C = A0.course, DECK = A0.deck
const CD = `${MAT}/courses/${C}`
const A = `${CD}/_archive`
const CFG = fix(A0.config) || `${A}/build/deck_${DECK}.json`
const HD = fix(A0.handoff_dir) || `${A}/gemini_handoff/${DECK}`
const OUT = fix(A0.out) || `${A}/outline_${DECK}`
const PY = A0.python || 'python'
const RUN = `cd "${KIT}/scripts" && SLIDEKIT_MATERIALS="${MAT}" PYTHONIOENCODING=utf-8 ${PY}`
const CHECK = `${RUN} check_cases_lab.py --course ${C} --deck ${DECK}${A0.config ? ' --config ' + CFG : ''}`
const SHARDS = A0.shards.map(s => s.slice())
const tag = (ids) => ids.join('+')
const EF = Object.assign({ outline: 'max', review: 'max', order: 'xhigh', figs: 'xhigh', pack: 'high' }, A0.effort || {})
const MD = Object.assign({ outline: 'opus', review: 'opus', order: 'opus', figs: 'opus', pack: 'opus' }, A0.models || {})
const DONE = Object.assign({}, A0.done || {})
const SPEC = `${KIT}/docs/講法與寫法規格.md`
const LSPEC = A0.spec ? fix(A0.spec) : ''
const TRS = (A0.transcripts || []).map(fix)
const REFS = (A0.refs || []).map(r => (typeof r === 'string' ? { path: fix(r), why: '' } : { path: fix(r.path), why: r.why || '' }))
const OUTLINE_JSON = `${HD}/outline_${DECK}.json`
const OUTLINE_MD = `${HD}/講述大綱_${DECK}.md`
const FIG_MD = `${HD}/要圖單_${DECK}.md`
const LOG_MD = `${HD}/往來紀錄_${DECK}.md`

const RET = {
  type: 'object',
  properties: { path: { type: 'string' }, count: { type: 'integer' }, notes: { type: 'string' } },
  required: ['path', 'count', 'notes'],
}
const refList = REFS.length ? REFS.map(r => `- ${r.path}${r.why ? '（' + r.why + '）' : ''}`).join('\n') : '- （主 session 沒有另外給）'

const COMMON = `
【每一位都要守】
- 這是雙引擎做實驗講義（${KIT}/AGENTS.md 硬規則 17、23、25；${KIT}/docs/雙引擎協作工作流.md 第 2 節最後一點）：看片的次序與「每一頁講哪一件事」由我們排，**每一頁的句子與示意圖由另一個引擎做**；截圖、標註、組裝、產檔在我們這一邊。你寫的是方向（這一頁講哪一件事、怎麼接、看得到什麼的依據、長度上限），不替它造投影片上的句子。實驗課不做教師參考手冊（教師 2026-12-02：「教師手冊不用(只有實驗課不用)」）。
- 先讀 ${SPEC}（第 2.7、6 節是實驗課；第 4 節是句子）${LSPEC ? '與這一講的講法規格 ' + LSPEC : ''}。
- 視野、註記、事實由我們定：不重選視野、不改 ${A}/shots/ 底下的 crops.json 與 annot.json、**不質疑原診斷**（切片的診斷就是檔名寫的那個）、不標沒有出處的構造；有爭議的視野不拍、不放（教師 2026-11-25）。
- 照抄的例（骨架 ${CFG} 的 locked）是教師的定稿，不排、不寫、不動。
- 交給另一個引擎的檔（交接資料夾 ${HD}/）不可以有教科書的英文原句與引句、上課的逐字稿原話與錄音、學生資料、病理號。
- 只寫任務裡指定的檔；不產檔、不動 成品/、git、雲端同步資料夾、kit。中文用台灣的說法；不寫模型或工具廠商的名稱、同事的真名。
- 課程資料夾：${CD}（deck 是 ${DECK}）；骨架：${CFG}。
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

const allIds = SHARDS.flat()
const caseFiles = (ids) => ids.map(i => `${HD}/看圖事實單_${i}.md`).join('、')

// ---------- 講述大綱 ----------
phase('講述大綱')
const outline = await AG(
  `你是這一份實驗講義的總編排：定出每一例的頁序與每一頁講哪一件事，讓教師照看片的次序一頁接一頁講下去。句子與示意圖不由你做。
讀（都要讀完）：
- 規格：${SPEC} 第 2.7、6 節${LSPEC ? '、' + LSPEC : ''}；講述大綱給人讀的格式 ${KIT}/templates/lecture_outline.template.md。
${TRS.length ? '- 上課錄影的逐頁逐字稿（只讀、不抄進任何檔；電話與私事不讀）：' + TRS.join('、') + '\n' : ''}- 骨架 ${CFG}（每節有哪幾例；照抄的例不排）。
- 每一例：${caseFiles(allIds)}（看圖事實單：每個視野看得到什麼、必指與不可以寫的、示意圖候選）、${A}/shots/<ID>/crops.json 與各視野有註記的預覽（打開看）。
- 主 session 另外給的：
${refList}
寫兩個檔：
1. ${OUTLINE_JSON}（格式和 ${KIT}/scripts/check_cases_lab.py 查的張單相同）：
   {"deck": "${DECK}", "line": "串起各例的那條線（一兩句：從正常一路怎麼變）",
    "cases": {"<ID>": {"line": "這一例怎麼從上一例接過來（和上一例一樣的是什麼、不同的是什麼）",
      "slides": [{"id": "…", "kind": "shot|gx|sc|bg", "view": "<視野檔名>", "img": "<簡介圖的路徑>", "schematic": "<示意圖名>", "pair_view": "<並排的視野>",
                  "teach": "這一頁只教的一件事（方向，不是說明句）", "bridge": "從上一頁怎麼接", "budget": "長度上限（見下）"}]}},
    "schematics_needed": [{"name": "<ID>_<英文短名>", "case": "<ID>", "pair_view": "<視野檔名>", "orientation": "landscape|square",
                           "draw": "畫什麼（一個大場景）", "must_show": ["…"], "must_not_draw": ["…"], "labels_zh_en": [["中文", "English"]]}]}
2. ${OUTLINE_MD}：給人讀的同一份大綱：那條線、每一例的頁序（每頁一列：id、kind、這一頁講哪一件事、怎麼接、哪張圖）、示意圖清單、拿掉的視野與理由。
規則（規格第 2.7、6 節）：
- **先下定義再看片**；一例裡：簡介（gx，id <ID>-IN1；定義、成因或誰會得、這張大體或影像看到什麼）→ 低倍看整體（和正常比）→ 給這個長相一個名字 → 高倍看細胞 → 染色；**由外而內或由低倍到高倍一路看下去，不回頭**。截圖檔的編號只是檔名，不是講的次序。
- 示意圖對照頁（sc，id <ID>-SC1…）排在它對照的那張截圖前面（先看觀念、再看實際上長這個樣子），每一頁都要有引言（一到兩句：這一頁要學生帶走的定義或看法）；一張示意圖一個大場景。
- 用正常當對照；兩個獨立的病不排成同一頁（比較只放在平行的比較表）；H&E 與特殊染色是不同切面，不排成「同一個視野」。
- 每個視野最多用一次；看圖事實單說不放或有爭議的視野不排。
- budget：截圖頁「右邊兩點，每點一句、最多兩句，共 8 行以內」；對照頁「標題一行（全形 26 字以內）、引言一到兩行（全形 60 字以內）」；簡介「最多三個短句」；比較表照欄數寫列數。
寫完跑 ${CHECK} --outline-only，修到 RED 0（WARN 看過；看圖事實單或主 session 說不放的視野才可以不排）。結果存進 ${OUT}/outline_check.txt。
count＝總頁數（不含封面、分隔與照抄的例）。`,
  { label: `outline:${DECK}`, phase: '講述大綱', model: MD.outline, effort: EF.outline })
if (!outline) return { error: '講述大綱沒有跑完', done: DONE }

// ---------- 大綱複查 ----------
phase('大綱複查')
const review = await AG(
  `你是大綱複查（只做這一輪）。照 ${OUTLINE_JSON} 的頁序把整份講義看片講一遍（只講方向，不寫句子）。
先做：把 ${OUTLINE_JSON} 與 ${OUTLINE_MD} 複製到 ${OUT}/before_review/。
讀：${SPEC} 第 2.7、6 節、大綱兩個檔、${caseFiles(allIds)}、各例的截圖預覽（只開要對的）。
一頁一頁問：從上一頁接得上嗎；有沒有回頭（例：看完管壁又回到管腔，再跳到另一條支氣管）；每一頁是不是只教一件事；對照頁是不是在它對照的截圖前面、有沒有引言的方向；teach 講的事在看圖事實單上看得到嗎；各例之間那條線接得上嗎；有沒有把兩個病排成有先後。
直接改兩個檔（要一致），最小改動；改完跑 ${CHECK} --outline-only 到 RED 0。
寫 ${OUT}/outline_review.md：每一處（頁、原來怎麼排、改成怎樣、為什麼）；要教師決定的事寫成平實的短句。
count＝改的處數。`,
  { label: `review:${DECK}`, phase: '大綱複查', model: MD.review, effort: EF.review })
if (!review) return { error: '大綱複查沒有跑完', done: DONE }

// ---------- 寫作單（每片）與要圖單 ----------
phase('寫作單與要圖單')
const orderOf = (ids) => () => AG(
  `你寫 ${ids.join('、')} 的寫作單：給另一個引擎照著寫這幾例每一頁的句子（標題、說明句、對照頁的引言、比較表）。
讀：${KIT}/templates/writing_order.template.md（固定段照抄；它是給大堂課寫的，實驗講義另加下面幾條）、${SPEC} 第 2.7、4、6 節、${OUTLINE_JSON} 與 ${OUTLINE_MD}（這幾例全部；前後的例也看，好接上）、${caseFiles(ids)}、${CFG}（case_names、style）、${KIT}/scripts/lab_pair.py 與 check_cases_lab.py 的檔頭（各例檔的格式：截圖頁、簡介頁、對照頁的 lead 與 pair、比較表的 table）；課程裡已經有教師改過的例檔時（${A}/written/cases/ 裡 locked 的例），挑一個當格式與句子長短的範本。
寫 ${HD}/寫作單_${DECK}_${tag(ids)}.md：
- 固定段：範本的固定段，再加實驗講義的：截圖頁右邊兩點、每點一句（最多兩句），一句只指一個地方（箭頭、圈、左上…），寫這個視野憑什麼是這個診斷、和什麼分；只寫看圖事實單寫了看得到的；不寫內部的視野編號（要提別頁寫「前面正常的…」「上一頁的…」）；對照頁的 text 是空的，要說的話寫在 lead（一到兩行），標題只寫病例那一行；簡介最多三個短句、先下定義；教形態學新手的觀念頁用生活的畫面（規格第 2.7 節，教師講過的比喻優先），自己接的比喻寫進回條；拿不準、要教師決定的事寫進那一例的 teacher_items。輸出：每一例一個檔 ${A}/written/cases_raw/<ID>.json（頁的 id、kind、次序照大綱，不增不減；img、pair 的路徑照大綱與 crops.json），寫完自己確認每個檔是合法的 JSON、頁的 id 與次序和大綱相同（可以跑 ${CHECK} --dir cases_raw --cases ${ids.join(' ')} 看格式：JSON、id、路徑、欄位這類格式的 RED 自己修；行數放不下的 RED 不要靠削短句子解決，在回條寫「這一頁放不下，建議拆成兩頁或把哪一句移走」，版面由我們量）。
- 每一頁一節：頁的 id 與 kind、這一頁講哪一件事（teach）、從上一頁怎麼接（bridge）、長度上限（budget）、截圖或圖的路徑、看得到什麼的依據（看圖事實單那一個視野的中文，照抄要點）、事實（這一例的事實摘要裡那幾條的中文；只有中文）、特別交代（必指、不可以寫、教師講過的比喻；沒有就寫「無」）。
規則：你寫的是方向，不替它造句；不貼英文原句。寫完把骨架那一行刪掉，自己掃一遍沒有連續 10 個以上的英文字、沒有「」裡引英文的句子。
count＝這幾例要另一個引擎寫的頁數。`,
  { label: `order:${DECK}:${tag(ids)}`, phase: '寫作單與要圖單', model: MD.order, effort: EF.order })

const figs = () => AG(
  `你寫整份講義的要圖單：給另一個引擎畫示意圖的母圖（每一張之後和真的截圖放在同一頁，學生要能一眼把簡圖的構造對到截圖上）。去背、標籤的座標與合成由我們做。
讀：${KIT}/templates/figure_request.template.md（固定段照抄）、${KIT}/docs/雙引擎協作工作流.md 第 4.2、5.1 節、${OUTLINE_JSON} 的 schematics_needed、每張 pair_view 的截圖（${A}/shots/<ID>/<視野>.jpg，有註記的預覽；照這個視野真的排列畫）、${caseFiles(allIds)} 的「示意圖候選」。
寫 ${FIG_MD}：固定段在前（一張一個大場景；照這個視野真的組織學排列畫，方向、相對位置、層次、相對大小都跟著截圖；圖上不要有任何字；不要多格小圖；細胞畫成邊界清楚的示意圖，不要寫實、也不要照抄照片），每張一節：圖名、放在哪一頁、和哪個視野並排、畫什麼、必畫、不可以畫、長寬比（和截圖相同或正方形）、主體畫在中央約七成而四周各留 12–15% 的白邊、純白底、預計標幾個標籤與標哪些構造（並排的對照頁約 4–6 個；三格並排的一格最多 2 個）、說明句的假設（對照頁標題一行、引言一到兩行）、檔名與存哪裡（母圖存 ${CD}/_archive/runway/raw/<名稱>_M_raw.png；去背以後我們存成 ${CD}/assets/images/生成圖/<名稱>_M.png，那裡已經有合格的圖就沿用、不重畫）。
規則：必畫與不可以畫照看圖事實單與截圖寫，不發明構造、不畫這張片看不到的東西、不畫成另一個病。
count＝圖的張數。`,
  { label: `figs:${DECK}`, phase: '寫作單與要圖單', model: MD.figs, effort: EF.figs })

const mid = await parallel([...SHARDS.map(orderOf), figs])
if (aborted || mid.some(r => !r)) return { error: '寫作單或要圖單沒有跑完', done: DONE }

// ---------- 打包 ----------
phase('打包')
const scan = `${PY} -c "import sys,glob,os; sys.path.insert(0,'${KIT}/scripts'); from make_facts_slim import en_quote_line; bad=[(p,i,l) for p in glob.glob('${HD}/**/*.md',recursive=True) for i,l in enumerate(open(p,encoding='utf-8').read().splitlines(),1) if en_quote_line(l)]; [print(os.path.basename(p),i,l[:90]) for p,i,l in bad]; print('英文原句', len(bad))"`
const pack = await AG(
  `你負責第一趟的打包與檢查（不用你寫句子或改大綱）。
1. 掃交接資料夾有沒有像教科書英文原句的行（規則和 ${KIT}/scripts/rewrite_pack.py 相同：連續 10 個以上英文字、或「」裡引英文）：${scan}
   有的話打開那個檔把那幾行拿掉或改成中文（英文術語留在括號裡），重掃到 0。看圖事實單也要掃。
2. 交接資料夾裡不可以有逐字稿、PDF、頁圖、學生資料、病理號；看到就移到 ${OUT}/not_for_handoff/ 並寫進 notes。
3. 寫 ${HD}/給另一個引擎_第一趟_${DECK}.md：最上面一行是教師要貼給另一個引擎的那一句（請它讀這個檔、照要圖單畫圖、照每一份寫作單寫各例的 cases_raw、寫回條 ${HD}/回條_${DECK}_第1趟.md）；下面列要讀的檔（講述大綱、要圖單、寫作單 ${SHARDS.length} 份、看圖事實單、${SPEC}）、要交回的檔與位置（${A}/written/cases_raw/<ID>.json、母圖、回條）、回條的格式（${KIT}/docs/雙引擎協作工作流.md 第 5.3 節）、不做的事（不改頁序、不重選視野、不改 crops.json 與 annot.json、不質疑原診斷、不操作電腦去產檔）。
4. ${LOG_MD}（範本 ${KIT}/templates/exchange_log.template.md；沒有就照範本建）的「往來」加一筆：今天、我們、第一趟交出，等教師貼。
5. 寫 ${OUT}/pack_summary.md（給主 session）：檔清單、掃描結果、教師要貼的那一行、要畫幾張圖、要寫幾例。
count＝拿掉或改掉的英文原句行數。`,
  { label: `pack:${DECK}`, phase: '打包', model: MD.pack, effort: EF.pack })

return { handoff_dir: HD, out: OUT, pages: outline.count, review_changes: review.count, pack: pack ? pack.path : null, done: DONE }

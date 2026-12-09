export const meta = {
  name: 'lecture-seed',
  description: '[DISABLED since 2026-12-09: slide order is now set by our side in the lecture outline; use lecture-outline.js] Stage 1c dual-engine seed: synthesize pedagogical pacing, pruning choices, histologic/anatomic schematic specs (Must-Show / Must-NOT-Draw), true-flowchart vs non-flowchart routing, and independent-disease non-merge guardrails into design_seed_<deck>.md without pre-writing slide sentences. Opus only.',
  whenToUse: 'Do not use for new lectures (disabled 2026-12-09). Kept for the record of lectures built with the 2026-11-29 seed handoff.',
  phases: [
    { title: 'Draft Seed', detail: 'synthesize pedagogical arc, pruning list, and histologic schematic specs' },
    { title: 'Histology & Guardrail Review', detail: 'fresh-eyes check on histologic accuracy, Rule 23 routing, and anti-anchoring' },
  ],
}

// 2026-12-09 起停用（留著不刪）：這支寫的是先期構想種子 design_seed_<deck>.md，張序交給另一個引擎從種子排。
// 2026-12-03 照那樣做的兩份講義，教師說「整體投影片編排是不通順的，我根本講不下去」。現在張序由我們這一邊排成講述大綱
// （AGENTS.md 硬規則 25；workflows/lecture-outline.js；docs/雙引擎協作工作流.md 第 9 節）。新的講不要再跑這一支。
// args: {kit, materials, course, deck?: 'main', handoff_dir?, effort?: 'xhigh', effort_hard?: 'max', done?: {label: path}}
const A0 = args || {}
const norm = (p) => (p ? String(p).replace(/\\/g, '/').replace(/\/+$/, '') : '')
const MISSING = ['kit', 'materials', 'course'].filter(k => !A0[k])
if (MISSING.length) {
  log('lecture-seed: missing args ' + MISSING.join(', ') + '. Pass {kit, materials, course, deck?, effort, effort_hard}.')
  return { error: 'missing args: ' + MISSING.join(', ') }
}

const KIT = norm(A0.kit)
const MAT = norm(A0.materials)
const C = String(A0.course)
const DECK = String(A0.deck || 'main')
const CD = `${MAT}/courses/${C}`
const HDIR = A0.handoff_dir ? norm(A0.handoff_dir) : `${CD}/_archive/gemini_handoff/${DECK}`
const SEED_DRAFT = `${HDIR}/design_seed_${DECK}_draft.md`
const SEED_FINAL = `${HDIR}/design_seed_${DECK}.md`
const EFFORT = A0.effort || 'xhigh'
const EFFORT_HARD = A0.effort_hard || 'max'
const DONE = Object.assign({}, A0.done || {})

const RET = {
  type: 'object',
  properties: { path: { type: 'string' }, count: { type: 'integer' }, notes: { type: 'string' } },
  required: ['path', 'count', 'notes'],
}

let aborted = false
async function A(prompt, opts) {
  const lab = opts && opts.label
  if (lab && DONE[lab]) {
    log('reuse (not re-run): ' + lab)
    return { path: DONE[lab], count: 0, notes: 'reused from previous run' }
  }
  if (aborted) return null
  const r = await agent(prompt, {
    schema: RET,
    ...opts,
    model: 'opus',
    effort: opts.effort || EFFORT,
  })
  if (!r) {
    aborted = true
    log('ABORT at ' + lab)
    return null
  }
  if (lab && r.path) DONE[lab] = r.path
  return r
}

phase('Draft Seed')
const wRes = await A(
  `你是病理學大堂課的教學總策劃與組織病理學顧問。階段 1 研究已完成，請為後續接手的 Gemini D1–D5 撰寫「先期教學動線與繪圖組織學構想種子」初稿，寫入 \`${SEED_DRAFT}\`。

請讀取：
1. 範本與邊界規則：\`${KIT}/templates/design_seed.template.md\`、\`${KIT}/docs/雙引擎協作工作流.md\`
2. 課程規格：\`${CD}/course.yaml\`、\`${CD}/brief.md\`、\`${CD}/glossary.md\`
3. 本講研究產出：\`${CD}/facts/facts.md\`（或 \`${CD}/facts/seg/*_final.json\`、\`${CD}/facts/facts_X.json\`）、\`${CD}/_archive/gather/exam/exam_candidates.json\`，以及 \`${CD}/assets/images/\` 現有可用圖片清單（例 \`Robbins抽圖/圖片清單.md\`）

嚴格遵守「三寫二不寫」：
- 【必寫 1】各節教學推進邏輯、核心單元張數配速（哪裡該大方展開 10–15 張、哪裡放 30pt「為什麼？」推演張）、哪些 0 考題次要病種建議整段捨棄（嚴守硬規則 19「寧可刪主題、絕不壓縮」）。
- 【必寫 2】6–12 張自繪示意圖候選清單與「組織學／解剖學精確構圖規格」：逐張寫明對應頁碼、版型方向、Must-Show 必畫細胞與組織層次（例：原位病變小管內是否仍有殘存正常生殖／上皮細胞、沉積物確切層次、正常對照欄）、Must-NOT-Draw 絕對禁畫錯誤，以及建議的 6–9 個 \`中文(English)\` 標籤。
- 【必寫 3】視覺關係分流（全講真正具時間／因果序列的流程圖嚴格限 4–6 張並建議排法；其餘平行分類／年齡／染色／鑑別明確指定改用白底細框矩陣 \`diagram\`、\`table3\` 無箭頭平行表或 \`stats\`）＋ 獨立病種嚴禁畫合流箭頭紅線（例：兒童良性型 vs 成人惡性型）＋ 課本前後矛盾並陳取捨。
- 【禁寫 1】嚴禁預寫逐張投影片列點草稿句或濃縮電報詞（避免錨定 Gemini D3 的台灣醫學中文造句）。
- 【禁寫 2】嚴禁貼入教科書英文原句。

寫完 \`${SEED_DRAFT}\` 後回傳 \`{path, count: 建議自繪圖張數, notes}\`。`,
  { label: `seed:draft:${DECK}`, phase: 'Draft Seed', effort: EFFORT }
)
if (!wRes) return { aborted: true, done: DONE }

phase('Histology & Guardrail Review')
const rRes = await A(
  `請換一雙眼睛，以組織病理學嚴謹度與雙引擎防踩雷標準，審閱並定稿 \`${SEED_DRAFT}\`，輸出最終版至 \`${SEED_FINAL}\`（對照 \`${CD}/facts/facts.md\`、\`${CD}/course.yaml\` 與 \`${KIT}/docs/雙引擎協作工作流.md\`）：

逐項把關並直接修正：
1. **組織學與解剖學構圖防錯**：檢查每一張建議自繪示意圖的 Must-Show / Must-NOT-Draw 是否精確對齊 *Robbins* 11e 描述（有無把仍有殘存正常細胞的病變誤寫成空管、有無搞混基底膜內外層次、有無把獨立病種誤連箭頭）。
2. **硬規則 23 假流程圖過濾**：確認「真序列流程圖」候選是否每一張都真的有時間先後或因果推進（不超過 6 張），把混入的分類表或對照圖改派為 \`diagram\` 白底矩陣或 \`table3\` 平行表。
3. **反錨定清查（Anti-Anchoring）**：若初稿不小心寫了逐張投影片列點草稿句、生造電報縮語或教科書英文原句，一律改寫為高層次的「教學問題意識與段落轉折說明」，把造句空間乾淨留給 Gemini D3。

將定稿寫入 \`${SEED_FINAL}\` 後回傳 \`{path: "${SEED_FINAL}", count: 最終自繪圖張數, notes: "修正摘要"}\`。`,
  { label: `seed:finalize:${DECK}`, phase: 'Histology & Guardrail Review', effort: EFFORT_HARD }
)
if (!rRes) return { aborted: true, done: DONE }

return { aborted: false, seed: rRes.path, done: DONE }

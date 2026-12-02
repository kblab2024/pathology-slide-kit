# -*- coding: utf-8 -*-
"""Antigravity / Gemini 階段 2–3（D1–D5＋E）分步工作流（`run_workflow` 專用，零長對話壓縮）。

設計原則（2026-11-28 初版；2026-11-29 納編 `design_seed_<deck>.md` 與 Phase D5 教師參考手冊）：
  - 接在階段 1（Claude 研究＋`design_seed_<deck>.md` 先期教學與組織學繪圖構想種子）與 `scripts/make_gemini_handoff.py` 之後執行。
  - 每個 phase 派發**單一職責、全新乾淨 context** 的獨立代理（`agent(...)`），各節撰寫（D3）、深度擴寫（D4）與講台教師手冊（D5）
    平行分片（只讀該節的 `seg_S??.md`），徹底避免單一對話累積過長歷史而觸發頻繁壓縮（compact）。
  - 醫學架構（D1）、素雅去背生圖（D2）、分節撰寫（D3）、Deep Rephrase（D4）與教師參考手冊內文（D5）一律使用主力高強度模型
    （`model="inherit"` / High）；機械組裝、算圖與檢查（Phase E）使用輕快協調層（`model="flash"` / Orchestrator）。
  - 支援 `args["done"]`（DONE 表續跑），做過的步驟直接沿用磁碟輸出檔。

呼叫範例（於 Antigravity 的 `run_workflow` 工具）：
  run_workflow(
      ScriptPath="<kit>/workflows/gemini_stage23.py",
      Description="Build stage 2-3 deck and teacher manual via sharded Gemini agents (D1-D5 + E)",
      Args={"kit": "<kit>", "materials": "<materials>", "course": "<course>", "deck": "<deck>", "done": {}}
      # 選用："models": {"d2": "<模型名稱>", "e": "<模型名稱>"}：個別步驟換模型（鍵 d1–d5、e；沒給的照預設）
  )
"""
import json
import os

KIT = args["kit"]
MAT = args["materials"]
COURSE = args["course"]
DECK = args["deck"]
CD = f"{MAT}/courses/{COURSE}"
HDIR = args.get("handoff_dir") or f"{CD}/_archive/gemini_handoff/{DECK}"
SEED_PATH = args.get("design_seed") or f"{HDIR}/design_seed_{DECK}.md"
HAS_SEED = os.path.exists(SEED_PATH)
SEED_LINE = f"- Claude 先期教學與組織學繪圖構想種子：`{SEED_PATH}`\n" if HAS_SEED else ""
DONE = dict(args.get("done") or {})
DONE_OUT = f"{CD}/_archive/journals/gemini-stage23-{DECK}-done.json"

# 各步驟用哪個模型可以由 args["models"] 指定（鍵：d1、d2、d3、d4、d5、e；值是 agent() 收的模型名稱）。
# 沒給的步驟照預設：D1–D5 用 "inherit"（主力高強度模型），E 用 "flash"（輕快協調層）。
# 醫學內文與教師手冊（D3、D4、D5）不要指定比主力高強度模型低的等級（AGENTS.md 硬規則 24）。
MODELS = dict(args.get("models") or {})


def model_for(step, default):
    return MODELS.get(step) or default


SCHEMA_STEP = {
    "type": "object",
    "properties": {
        "path": {"type": "string"},
        "count": {"type": "integer"},
        "notes": {"type": "string"},
    },
    "required": ["path", "count", "notes"],
}


def save_done():
    os.makedirs(os.path.dirname(DONE_OUT), exist_ok=True)
    with open(DONE_OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(DONE, fh, ensure_ascii=False, indent=2)


async def run_labeled(label, prompt, role, model="inherit"):
    if label in DONE and os.path.exists(DONE[label]):
        log(f"[reuse] {label} -> {DONE[label]}")
        return {"path": DONE[label], "count": 0, "notes": "reused from done"}
    res = await agent(prompt=prompt, schema=SCHEMA_STEP, role=role, model=model)
    if res and res.get("path"):
        DONE[label] = res["path"]
        save_done()
    return res


# Phase D1: 視覺架構藍圖、白底細框矩陣與真序列流程圖規格（承接 Claude design_seed）
phase("D1: Blueprint & Non-Flowchart Visual Architecture")
bp_res = await run_labeled(
    "d1:blueprint",
    f"""你是病理學大堂課視覺架構師。請讀取：
1. `{HDIR}/handoff_to_gemini.md`
{SEED_LINE}2. `{CD}/brief.md`、`{CD}/course.yaml`、`{CD}/glossary.md`
3. `{HDIR}/` 底下的 `seg_*.md` 與 `lit_verified.md`

任務：
- 吸收先期構想種子（教學取捨、核心展開單元、「為什麼？」推演點、自繪示意圖 Must-Show / Must-NOT-Draw 組織學規格、獨立病種防合流紅線），設計 `{DECK}` 的 Gentle Introduction 完整張單，寫入 `{HDIR}/outline_{DECK}.json`（含 `cover_slide`: {{slug, title, subtitle}}、`sections`: [{{sec_idx, title, divider_slug, seg_files, slides: [{{slug, type, title, visual_kind, img_or_spec, fact_ids}}]}}]，以及 `schematics_needed`: [{{name, slide_slug, orientation, must_show, must_not_draw, labels_zh_en}}]）。
- **嚴守硬規則 23（禁假流程圖）**：全講原生流程圖（`flow`）最多 4–6 張且僅限真正時間／因果序列（排法輪流、零編號）；所有平行分類、解剖回流對比、年齡分佈、染色判讀與鑑別陷阱，必須輪流配置六種非流程圖版型（`flash` 透明去背示意圖、`flash` 解剖地圖＋`left` 推演、`diagram` 白底細框矩陣 `light: "FFFFFF"`、`table3` 無箭頭平行表、`stats` 頂行 ≤6 字無框數字欄、`left` 30pt 問答推演）。嚴禁將兒童良性病與成人惡性處置畫箭頭合流。
- 同步將本講用到的 `diagrams` 寫入 `{CD}/course.yaml`、將 4–6 張真流程圖寫入 `{CD}/sources/{DECK}-flows.json`，並執行 `draw_flow.py` 確認零錯誤。
完成後回傳 `{{"path": "{HDIR}/outline_{DECK}.json", "count": 總張數, "notes": "各節張數與待生圖數"}}`。""",
    role=f"Blueprint Architect ({DECK})",
    model=model_for("d1", "inherit"),
)

outline = json.load(open(bp_res["path"], encoding="utf-8"))
sections = outline.get("sections") or []
schems = outline.get("schematics_needed") or []

# D1 完成後，軌 A（D2 生圖＋透明去背）與軌 B（D3 初稿 → D4 Deep Rephrase → D5 講台教師手冊）完全無檔案寫入交集，雙軌平行執行！
phase("Parallel Tracks: [Track A: D2 Schematics] || [Track B: D3 -> D4 -> D5 Text & Manual]")


async def run_d2_track():
    if not schems:
        return {"path": "", "count": 0, "notes": "no schematics needed"}
    return await run_labeled(
        "d2:schematics",
        f"""你是病理學醫學插畫總監。請讀取：
- `{HDIR}/outline_{DECK}.json` 的 `schematics_needed` 清單（特別注意每張圖的 `must_show` 與 `must_not_draw` 組織學規格）
{SEED_LINE}- 工作區的 Robbins 素雅畫風規範（`.antigravity_memory/nanobanana_robbins_style.md`：低飽和玫瑰灰紫細線與粉彩 H&E 色階、零粗黑框、零內嵌文字與箭頭）

任務：
1. 對清單中每一張新示意圖呼叫 `image-generator` 子代理產出純白底無字母圖，存至 `{CD}/assets/images/生成圖/<name>_M.png`，並逐張目視核對是否完整畫出 `must_show` 細胞／組織層次且未觸犯 `must_not_draw` 錯誤（不合則立刻重繪）。
2. 建立或更新 `{CD}/_archive/runway/labels_nb/<name>_M.json`（`halo: false`、雙語標籤 `>=24pt`、橫幅圖 `slot_w: 12.0` 左右 `margins` 約 `0.68`，直幅解剖圖 `slot_w: 11.0` 左右 `margins` 約 `1.42` 防壓圖）。
3. 執行 `python "{KIT}/scripts/debg_schematic.py" --batch-specs "{CD}/_archive/runway/labels_nb/*.json"` 將全部示意圖母圖外圍轉為 `RGBA` 透明背景（保留內部封閉白色胞質／空暈／管腔）並將 HTML 版 `*_標籤.png` 外框染為 `#F8FAFC`，修到 0 錯誤、0 壓邊警告。
4. 產出 `{CD}/成品/Runway重繪說明_{DECK}.md`。
回傳 `{{"path": "{CD}/成品/Runway重繪說明_{DECK}.md", "count": {len(schems)}, "notes": "去背與標籤驗證結果"}}`。""",
        role=f"D2 Schematic Director ({DECK})",
        model=model_for("d2", "inherit"),
    )


def make_writer(sec):
    sidx = sec["sec_idx"]
    segs = ", ".join(f"`{HDIR}/{fn}`" for fn in sec.get("seg_files", []))
    out_p = f"{HDIR}/sec{sidx}_raw.md"
    return run_labeled(
        f"d3:write:sec{sidx}",
        f"""你是病理學大堂課撰稿者，負責撰寫 `{DECK}` 第 {sidx} 節（含分節張與內容／國考張）。
請**只讀**以下檔案以保持極小 context：
- `{HDIR}/outline_{DECK}.json`（只看 `sec_idx == {sidx}` 那一節的張單；若 `sidx == 1` 一併寫入 `cover_slide` 封面張；自繪示意圖直接引用 `outline` 鎖定的檔名與標籤 JSON 路徑）
{SEED_LINE}- 該節事實摘要：{segs} 與 `{HDIR}/lit_verified.md`（如有國考張另讀 `{CD}/_archive/gather/exam/exam_candidates.json`）
- `{CD}/glossary.md` 與 `{CD}/course.yaml`

寫作規範：
1. 每一句皆須對齊事實摘要（零腦補；課本前後矛盾處並列頁碼；兒童與成人獨立病種平行分欄絕不混流）。
2. 直接從零用嚴謹、平易近人的台灣醫學中文寫完整主詞動詞因果句，禁止電報壓縮詞與生硬翻譯腔；每張專有名詞皆寫 `中文(English)`（括號英文不變淡）。
3. `flash`、`table3`、`diagram` 張的標題與上方引導句各控制在 **1 行內**；`stats` 頂行數字控制在 `<=6` 字元。
將第 {sidx} 節完整素材池區塊寫入 `{out_p}`，回傳 `{{"path": "{out_p}", "count": 張數, "notes": "第 {sidx} 節初稿完成"}}`。""",
        role=f"D3 Sec {sidx} Writer",
        model=model_for("d3", "inherit"),
    )


def make_rephraser(sec):
    sidx = sec["sec_idx"]
    segs = ", ".join(f"`{HDIR}/{fn}`" for fn in sec.get("seg_files", []))
    in_p = f"{HDIR}/sec{sidx}_raw.md"
    out_p = f"{HDIR}/sec{sidx}_polished.md"
    return run_labeled(
        f"d4:rephrase:sec{sidx}",
        f"""請換一雙眼睛審閱並深度潤飾 `{in_p}`，對照事實帳 {segs} 與 `{CD}/glossary.md`：
1. **深度語法擴張（Deep Rephrase）**：把任何殘留的濃縮電報詞、LLM 套語或生硬直譯句，改寫為自然流暢、像病理科老師在講台推演機轉的台灣醫學中文（適度運用「其實」「不過」「反過來」「為什麼…？因為…」與半形括號旁註）。
2. **事實與程度詞守門**：逐句核對數字、頁碼、染色正負號與頻率程度詞（如約 75%、少見、極少）與事實帳完全一致。
3. **版面防爆行**：確認專有名詞 `中文(English)` 無遺漏、`flash`/`table3`/`diagram` 引導句維持單行、單張字數在 `195` 字元內（太擠就拆成 `a/b` 雙張）。
將定稿寫入 `{out_p}`，回傳 `{{"path": "{out_p}", "count": 張數, "notes": "第 {sidx} 節擴寫完成"}}`。""",
        role=f"D4 Sec {sidx} Rephraser",
        model=model_for("d4", "inherit"),
    )


def make_manual_writer(sec):
    sidx = sec["sec_idx"]
    segs = ", ".join(f"`{HDIR}/{fn}`" for fn in sec.get("seg_files", []))
    qfiles = ", ".join(f"`{HDIR}/{fn.replace('seg_', 'quotes_')}`" for fn in sec.get("seg_files", []))
    pol_p = f"{HDIR}/sec{sidx}_polished.md"
    out_p = f"{HDIR}/manual_sec{sidx}.json"
    return run_labeled(
        f"d5:manual:sec{sidx}",
        f"""你是病理學大堂課的講台教師參考手冊主筆（硬規則 24，2026-11-29 升級版）。請讀取：
- `{pol_p}`（確認本節每一張投影片的最終 `slug`、型別與內容）
- 該節事實摘要：{segs}、對應原文引句檔：{qfiles}、`{HDIR}/lit_verified.md`（充分運用「講台手冊深層細節」與「最新指引 vs Robbins 對照」），以及國考候選題 `{CD}/_archive/gather/exam/exam_candidates.json`（若有）

任務：為 `{pol_p}` 中的**每一張投影片（含封面、分節張、西醫內容張、國考題張、中醫融合／辨證張，一個 slug 都不能漏）**撰寫講台參考資料，輸出 JSON 至 `{out_p}`（務必寫入共用工作區路徑），格式為：
`{{ "<slide_slug>": {{ "cat": "西醫病理｜機轉", "quotes": [{{"src": "Robbins 11e p.XXX", "text": "\\"Verbatim quote...\\""}}], "svg": "<svg viewBox=\\"0 0 880 215\\" ...>...</svg>", "svg_caption": "圖解：...", "items": [ {{"tag": "段標", "text": "段落內文…"}}, ... ] }} }}`

嚴格規範（`html_manual.py --strict` 會逐項機械檢查）：
1. **原文比例 30%–40% 與字數深度**：封面與分節張簡述架構（約 150–350 字）；其餘每一張內容張、國考題張、中醫融合張，總字數落在 **580–880 字**，且**原文閱讀當量比例必須達 30%–42%**（西醫張 `"quotes"` 必附 2–3 條 *Robbins 11e*／WHO／指引真實逐字英文原句＋頁碼；中醫與國考張附核實之典籍條文原文＋對應西醫英文原句；`"items"` 拆成 3–4 段並自然使用醫學英文術語，淘汰生硬純中譯）。
2. **重點頁內嵌向量 SVG 簡圖（本節挑 5–8 張複雜機轉／解剖層次／沉積座標／鑑別樹）**：以 `"svg"` 繪製 `<svg viewBox="0 0 880 215" xmlns="http://www.w3.org/2000/svg">`，一律使用 `var(--svg-card)`、`var(--svg-ink)`、`var(--svg-sec)`、`var(--svg-border)`、`var(--svg-blue)`／`--svg-blue-fill`、`var(--svg-orange)`／`--svg-orange-fill`、`var(--svg-red)`、`var(--svg-teal)`、`var(--svg-purple)` 等 CSS 變數以支援講台深淺色模式自動切換，且 `<defs>` marker `id` 必帶節號與張號前綴防衝突；嚴禁內嵌點陣圖。
3. **絕對禁止內部代號與改稿雜訊**：嚴禁出現 `S12-052` 這類事實帳代號、`refine 移下`、`移下投影片`、`revise:`、`fix:deck` 或 HTML 註解 `<!-- -->`。
寫完並自行用 Python 驗證 JSON 合法、SVG XML 解析無誤且原文比例達標後，回傳 `{{"path": "{out_p}", "count": 張數, "notes": "第 {sidx} 節教師手冊完成"}}`。""",
        role=f"D5 Sec {sidx} Manual Author",
        model=model_for("d5", "inherit"),
    )


async def run_d345_track():
    await parallel(sections, make_writer)
    await parallel(sections, make_rephraser)
    await parallel(sections, make_manual_writer)
    merged_manual = {}
    for sec in sections:
        mp = f"{HDIR}/manual_sec{sec['sec_idx']}.json"
        if os.path.exists(mp):
            part = json.load(open(mp, encoding="utf-8"))
            if isinstance(part, dict):
                merged_manual.update(part)
    out_m = f"{CD}/_archive/build/manual_{DECK}.json"
    os.makedirs(os.path.dirname(out_m), exist_ok=True)
    with open(out_m, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(merged_manual, fh, ensure_ascii=False, indent=2)
    return {"path": out_m, "count": len(merged_manual), "notes": "D3-D5 complete"}


await parallel(
    ["d2", "d345"],
    lambda kind: run_d2_track() if kind == "d2" else run_d345_track(),
)
manual_out_path = f"{CD}/_archive/build/manual_{DECK}.json"

# Phase E: 輕量協調層（Orchestrator / flash）組裝、產檔、LibreOffice 實排檢查、html_manual 與清單產出
phase("E: Mechanical Assembly, Render Check, Teacher Manual HTML & Deliverables")
final_res = await run_labeled(
    "e:assemble_and_verify",
    f"""請執行 `{DECK}` 最後組裝與機械驗證（不改動同課程其他講次的素材池行號）：
1. 將 `{HDIR}/sec*_polished.md` 依節次組裝進 `{CD}/sources/` 對應素材池與 `{CD}/sources/decks/{DECK}.md`，並確認 `{manual_out_path}` 涵蓋 `sources/decks/{DECK}.md` 的每一個 slug（若有拆張新增 slug，補齊對應項目）。
2. 在 `{KIT}/scripts` 依序執行：
   - `style_check.py --course {COURSE} --deck {DECK}`（修補缺漏英文或禁用詞至 `RED 0`）
   - `gen_pptx.py --course {COURSE} --deck {DECK}`（確認 `check_deck` `ALL GREEN`）
   - `strip_notes.py --check`（確認備忘稿 0 張）
   - `export_pdf.py`（LibreOffice 產 PDF、PNG 與縮圖拼板）
   - `check_render.py`（修到實排 `RED 0, WARN 0`）
   - `html_deck.py`（產完整 HTML 與 `--max-side 640 --quality 42` `<4 MB` HTML 小圖版）
   - `html_manual.py --course {COURSE} --deck {DECK} --min-orig-pct 28 --min-svgs 15 --strict`（產 `成品/教師參考手冊_{DECK}.html`，確認 0 RED、無缺張、原文比例 30%–40%、含向量 SVG 簡圖、無代號雜訊）
3. 檢視縮圖拼板確認無壓邊或截字，更新 `{CD}/成品/參考資料_{DECK}.md` 與 `{CD}/成品/待教師裁決清單_{DECK}.md`。
回傳 `{{"path": "{CD}/成品/教師參考手冊_{DECK}.html", "count": 1, "notes": "投影片與講台教師手冊全綠通過可交件"}}`。""",
    role=f"Build & Render Verifier ({DECK})",
    model=model_for("e", "flash"),
)

log("Stage 2-3 (D1-D5 + E) sharded workflow complete:", final_res)

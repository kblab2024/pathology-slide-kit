# -*- coding: utf-8 -*-
"""Antigravity / Gemini 階段 2–3 分步工作流（`run_workflow` 專用，零長對話壓縮）。

設計原則（2026-11-28）：
  - 接在階段 1（研究與事實帳）與 `scripts/make_gemini_handoff.py` 之後執行。
  - 每個 phase 派發**單一職責、全新乾淨 context** 的獨立代理（`agent(...)`），各節撰寫與深度擴寫（Deep Rephrase）
    平行分片（只讀該節的 `seg_S??.md`），徹底避免單一對話累積過長歷史而觸發頻繁壓縮（compact）。
  - 機械組裝、算圖與檢查（Phase E）使用輕快層（`model="flash"` / Orchestrator 層級），醫學架構、生圖監督、
    分節撰寫與 Deep Rephrase 使用高強度層（`model="pro"` / `inherit`）。
  - 支援 `args["done"]`（DONE 表續跑），做過的步驟直接沿用磁碟輸出檔。

呼叫範例（於 Antigravity 的 `run_workflow` 工具）：
  run_workflow(
      ScriptPath="<kit>/workflows/gemini_stage23.py",
      Description="Build stage 2-3 deck via sharded Gemini agents",
      Args={"kit": "<kit>", "materials": "<materials>", "course": "<course>", "deck": "<deck>", "done": {}}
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
DONE = dict(args.get("done") or {})
DONE_OUT = f"{CD}/_archive/journals/gemini-stage23-{DECK}-done.json"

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


# Phase D1: 視覺架構藍圖、白底細框矩陣與真序列流程圖規格
phase("D1: Blueprint & Non-Flowchart Visual Architecture")
bp_res = await run_labeled(
    "d1:blueprint",
    f"""你是病理學大堂課視覺架構師。請讀取：
1. `{HDIR}/handoff_to_gemini.md`
2. `{CD}/brief.md`、`{CD}/course.yaml`、`{CD}/glossary.md`
3. `{HDIR}/` 底下的 `seg_*.md` 與 `lit_verified.md`

任務：
- 設計 `{DECK}` 的 Gentle Introduction 完整張單，寫入 `{HDIR}/outline_{DECK}.json`（含 `sections`: [{{sec_idx, title, seg_files, slides: [{{slug, type, title, visual_kind, img_or_spec, fact_ids}}]}}]，以及 `schematics_needed`: [...]）。
- **嚴守硬規則 23（禁假流程圖）**：全講原生流程圖（`flow`）最多 4–6 張且僅限真正時間／因果序列（排法輪流、零編號）；所有平行分類、解剖回流對比、年齡分佈、染色判讀與鑑別陷阱，必須輪流配置六種非流程圖版型（`flash` 透明去背示意圖、`flash` 解剖地圖＋`left` 推演、`diagram` 白底細框矩陣 `light: "FFFFFF"`、`table3` 無箭頭平行表、`stats` 頂行 ≤6 字無框數字欄、`left` 30pt 問答推演）。嚴禁將兒童良性病與成人惡性處置畫箭頭合流。
- 同步將本講用到的 `diagrams` 寫入 `{CD}/course.yaml`、將 4–6 張真流程圖寫入 `{CD}/sources/{DECK}-flows.json`，並執行 `draw_flow.py` 確認零錯誤。
完成後回傳 `{{"path": "{HDIR}/outline_{DECK}.json", "count": 總張數, "notes": "各節張數與待生圖數"}}`。""",
    role=f"Blueprint Architect ({DECK})",
    model="inherit",
)

outline = json.load(open(bp_res["path"], encoding="utf-8"))
sections = outline.get("sections") or []
schems = outline.get("schematics_needed") or []

# Phase D2: 素雅無字母圖生成 ＋ RGBA 外圍透明去背 ＋ 雙語標籤驗證
if schems:
    phase("D2: Robbins Pastel Schematics & RGBA De-Backgrounding")
    await run_labeled(
        "d2:schematics",
        f"""你是病理學醫學插畫總監。請讀取 `{HDIR}/outline_{DECK}.json` 的 `schematics_needed` 清單，以及工作區的 Robbins 素雅畫風規範（無粗黑框、低飽和粉彩、零內嵌文字與箭頭）。
任務：
1. 對清單中每一張新示意圖呼叫 `image-generator` 子代理產出 16:9 純白底無字母圖，存至 `{CD}/assets/images/生成圖/<name>_M.png`。
2. 建立或更新 `{CD}/_archive/runway/labels_nb/<name>_M.json`（`halo: false`、雙語標籤 `>=24pt`、寬圖左右 `margins` 約 `0.66-0.68` 防壓圖）。
3. 執行 `python "{KIT}/scripts/debg_schematic.py" --batch-specs "{CD}/_archive/runway/labels_nb/*.json"` 將全部示意圖母圖外圍轉為 `RGBA` 透明背景（保留內部白色胞質／空暈／管腔）並將 HTML 版 `*_標籤.png` 外框染為 `#F8FAFC`，修到 0 錯誤、0 壓邊警告。
4. 產出 `{CD}/成品/Runway重繪說明_{DECK}.md`。
回傳 `{{"path": "{CD}/成品/Runway重繪說明_{DECK}.md", "count": {len(schems)}, "notes": "去背與標籤驗證結果"}}`。""",
        role=f"Schematic Director ({DECK})",
        model="inherit",
    )

# Phase D3: 按節平行撰寫（每節獨立乾淨 Context，只讀該節 seg_*.md）
phase("D3: Section-Sharded Natural Medical Chinese Authoring")


def make_writer(sec):
    sidx = sec["sec_idx"]
    segs = ", ".join(f"`{HDIR}/{fn}`" for fn in sec.get("seg_files", []))
    out_p = f"{HDIR}/sec{sidx}_raw.md"
    return run_labeled(
        f"d3:write:sec{sidx}",
        f"""你是病理學大堂課撰稿者，負責撰寫 `{DECK}` 第 {sidx} 節（共 {len(sec.get('slides', []))} 張）。
請**只讀**以下檔案以保持極小 context：
- `{HDIR}/outline_{DECK}.json`（只看 `sec_idx == {sidx}` 那一節的張單）
- 該節事實摘要：{segs} 與 `{HDIR}/lit_verified.md`
- `{CD}/glossary.md` 與 `{CD}/course.yaml`

寫作規範：
1. 每一句皆須對齊事實摘要（零腦補；課本前後矛盾處並列頁碼；兒童與成人疾病平行分欄絕不混流）。
2. 直接用嚴謹、平易近人的台灣醫學中文寫完整因果句，禁止電報壓縮詞與生硬翻譯腔；每張專有名詞皆寫 `中文(English)`（括號英文不變淡）。
3. `flash`、`table3`、`diagram` 張的標題與上方引導句各控制在 **1 行內**；`stats` 頂行數字控制在 `<=6` 字元。
將第 {sidx} 節完整素材池區塊寫入 `{out_p}`，回傳 `{{"path": "{out_p}", "count": 張數, "notes": "第 {sidx} 節初稿完成"}}`。""",
        role=f"Section {sidx} Writer",
        model="inherit",
    )


await parallel(sections, make_writer)

# Phase D4: 換一雙眼睛按節平行 Deep Rephrase（語法擴張、口語節奏與版面長度把關）
phase("D4: Section-Sharded Deep Rephrase & Fact Guard")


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
        role=f"Section {sidx} Deep Rephraser",
        model="inherit",
    )


await parallel(sections, make_rephraser)

# Phase E: 輕量協調層（Orchestrator / flash）組裝、產檔、LibreOffice 實排檢查與清單產出
phase("E: Mechanical Assembly, Render Check & Deliverables")
final_res = await run_labeled(
    "e:assemble_and_verify",
    f"""請執行 `{DECK}` 最後組裝與機械驗證（不改動同課程其他講次的素材池行號）：
1. 將 `{HDIR}/sec*_polished.md` 依節次組裝進 `{CD}/sources/` 對應素材池與 `{CD}/sources/decks/{DECK}.md`。
2. 在 `{KIT}/scripts` 依序執行：
   - `style_check.py --course {COURSE} --deck {DECK}`（修補缺漏英文或禁用詞至 `RED 0`）
   - `gen_pptx.py --course {COURSE} --deck {DECK}`（確認 `check_deck` `ALL GREEN`）
   - `strip_notes.py --check`（確認備忘稿 0 張）
   - `export_pdf.py`（LibreOffice 產 PDF、PNG 與縮圖拼板）
   - `check_render.py`（修到實排 `RED 0, WARN 0`）
   - `html_deck.py`（產完整 HTML 與 `--max-side 640 --quality 42` `<4 MB` HTML 小圖版）
3. 檢視縮圖拼板確認無壓邊或截字，更新 `{CD}/成品/參考資料_{DECK}.md` 與 `{CD}/成品/待教師裁決清單_{DECK}.md`。
回傳 `{{"path": "{CD}/成品/待教師裁決清單_{DECK}.md", "count": 1, "notes": "全綠通過可交件"}}`。""",
    role=f"Build & Render Verifier ({DECK})",
    model="flash",
)

log("Stage 2-3 sharded workflow complete:", final_res)

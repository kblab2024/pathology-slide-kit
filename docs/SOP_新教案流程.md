# SOP：新教案從頭到交付

從「老師給一個主題和教科書章節」到「交出 PPTX＋PDF＋待教師裁決清單」，再到「老師改稿後回灌」的完整步驟。每一步寫明指令、用哪個工作流、預期產出，以及要老師決定的檢查點（標 **【老師決定】**）。範例課程是私人 repo 的 `courses/immune/`（病理學C 免疫疾病，184 張）。

## 總表

| 步 | 做什麼 | 工具或工作流 | 代理數（immune 實數，供估費用） | 老師決定 | 階段（`docs/多session做法.md`） |
|---|---|---|---|---|---|
| 0 | 開工問答、建課程資料夾 | `templates/`、`51_撰寫前檢查清單.md` | 0 | 【老師決定】規格 | 0 腳本與工具 |
| 1 | 教科書轉頁圖＋OCR | `render_pdf_pages.py` | 0 | | 0 |
| 2 | 切圖、抽舊投影片的圖 | `robbins_crop.py`、`extract_deck_images.py` | 0 | | 0（也可以在階段 1 邊跑工作流邊做） |
| 3 | 國考題庫（多半已有） | `fetch_moex_dent_exam.py`、`parse_moex_exam.py` | 0 | | 0 |
| 4 | 蒐集事實、選題、文獻 | `lecture-gather.js` → `merge_facts.py` | 97（更新題庫時 98） | 衝突清單（不擋進度） | 1 研究 |
| 5 | 藍圖 | `lecture-blueprint.js` → `validate_blueprint.py`（新課的階段 2 改用課程自寫的撰寫工作流，一支做完第 5、6 步，見表下） | 10 | 【老師決定】大綱（建議） | 2 初稿 |
| 6 | 撰寫與組裝 | `make_batches.py` → `lecture-write.js` → `merge_written.py` → `assemble.py` | 57（11 批 × 5＋連貫性 1＋讀檔 1） | | 2 |
| 7 | 產檔、檢查、看 PNG | `gen_pptx.py`、`style_check.py`、`export_pdf.py`（Mac 也一樣，LibreOffice）、`check_render.py`、`img_todo.py` | 0 | | 2（毛胚）、3 |
| 7b | 照老師對毛胚的評語充實 | 課程自寫的充實工作流（範本見第 7b 步） | uro-a3 空跑最多 34 | 【老師決定】看毛胚給評語 | 3 充實 |
| 8 | 審查 | `lecture-review.js`（每輪） | 19／輪（沒給 pngs 時 20） | | 3 |
| 9 | 交付前檢查、裁決清單 | `52_交付前檢查清單.md` | 0 | | 2（毛胚）、3（草稿） |
| 9b | 另一個引擎畫圖、寫句子，我們核對（每一講；編號沿用舊的，實際從第 5 步就開始） | 我們：`lecture-outline.js`（講述大綱、要圖單、寫作單）→ `make_gemini_handoff.py` →（另一個引擎）→ `lecture-verify.js`、`check_written.py`、`dry_build.py`；教師說可以用以後 `make_gemini_handoff.py --trip 2`、`html_manual.py` | 空跑數（kit 的兩支通用工作流，代理數見 `workflows/README.md`）；另一個引擎那一邊不算在我們的報價 | 【老師決定】看講述大綱（建議）；一講貼兩次（把我們的一行貼給另一個引擎）；說這一版可不可以用 | 2（講述大綱到驗收）、3（照評語修、第二趟） |
| 10 | 交付 | OneDrive、git 或 Dropbox（第 10 步） | 0 | 【老師決定】回覆裁決清單 | 2（毛胚）、3（草稿） |
| 11 | 回灌老師改稿 | `dump_pptx.py`＋`diff_decks.py` | 0 | | 老師改稿後另開 session |

一門三節約 180 張的課，工作流合計約 200 個代理（兩輪審查）；以 API 牌價換算約 $950–1,200，只做一輪審查約 $830–990。各階段的單價與「這些金額和方案用量、usage credits 的關係」見 `docs/cloud_session_教學.md` 第 9 節，公式見 `workflows/README.md`。風格挖掘（`style-mining.js`，約 89 個）與重寫風格指南（`style-guide.js`，約 49 個）已經做完，新教案不必重跑（只有新課程的撰寫 brief 要跑 1 個代理，見第 6 步）。uro-a3（四個階段、多 session 的範例）的實測見 `workflows/README.md`「代理數與費用」。

**四個階段、四個 session**：上表的步驟分成四個階段（0 腳本與工具、1 研究、2 初稿、3 充實；對應見上表最後一欄），一個階段一個 session，靠該課的 `_archive/handoff.md` 交接。每個階段的工作流、每個角色的強度、反駁與複查的上限見 `docs/多session做法.md` 與 `workflows/README.md`；handoff 的格式見 `templates/handoff.template.md`。教師 2026-10-14 指定以後都這樣做。

**雙引擎的課（2026-12-09 起）**：投影片上的句子由另一個引擎（Antigravity／Gemini）照我們的講述大綱與寫作單先寫，我們核對（`AGENTS.md` 硬規則 17、25）。所以第 5、6 步換成第 9b 步的做法：講述大綱（張序由我們排）→ 要圖單與寫作單 → 另一個引擎生圖、寫句子 → 我們驗收、整講通讀 → 第 7 步組裝產檔。第 5、6 步的說明留著，是不走雙引擎時 kit 通用工作流的用法。教師參考手冊（硬規則 24）在他說這一版可以用以後才寫。

**階段 2 用哪一支工作流**：上表第 5、6 步寫的 `lecture-blueprint.js`、`lecture-write.js` 是 2026-09 immune 的結構（藍圖三視角、三評審；撰寫每批 3 位查核，沒有反駁與複查）。新課的階段 2 照 `docs/多session做法.md` 用 ultracode 結構：課程自寫的一支撰寫工作流做完第 5、6 步（大綱 → 大綱批評 → 修訂 → 分批撰寫 → 多面向批評＋2 位反駁 → 修訂 → 複查 → 全套完整性批評），範本是私人 repo `courses/uro-a3/_archive/journals/uro-write.js`；之後的組裝（第 6 步的 `merge_written.py`、`assemble.py` 或課程的組裝程式）與第 7 步照做。第 5、6 步的說明留著，是 kit 通用工作流的用法。

**在他的 deck 上改版（任務 B）時多用到的工具**：
- `compose_from_pdf.py`：從他自己用 PowerPoint 匯出的 PDF，原樣切出每張的圖區（保留箭頭、標籤、SmartArt）。
- `draw_flow.py`：把英文機轉圖改畫成中英對照的流程圖。
- `label_image.py`：Runway 重繪的母圖（沒有字）加上中英對照標籤、引線與圓點。這是示意圖的標準做法（教師 2026-10-14）：模型只畫圖，字由做投影片的代理加。同一份規格在素材池加 `<!-- labels: 規格.json -->`，PPTX 上的標籤就是可以改的文字方塊（`label_shapes.py`；2026-11-12 兩版）。
- Mac 上算圖用 `export_pdf.py`（LibreOffice＋微軟正黑體，見 `setup/mac.md`），要 PowerPoint 本身定稿才用 `ppt_pdf_mac.sh`；交 OneDrive 的大 PDF 用 `shrink_pdf.py` 壓（大檔可能整個傳不上，見 `docs/教師偏好與決策.md` 第 8 節）。

## 指令寫法

先設定三個變數（每開一個新 shell 都要設）：

```bash
KIT="<kit 的絕對路徑>"            # 例：Windows Git Bash 的 /d/work/pathology-slide-kit
MAT="<materials 的絕對路徑>"      # 例：/d/work/pathology-slide-materials
C=<課程資料夾名>                  # 英文小寫，例：immune、lung、ent
CD="$MAT/courses/$C"
```

下文 `[py] xxx.py …` 一律代表（只有讀課程設定的工具才加 `--course`，清單見 `scripts/README.md`；Linux 沒有 `python` 時用 `python3`）：

```bash
cd "$KIT/scripts" && SLIDEKIT_MATERIALS="$MAT" PYTHONIOENCODING=utf-8 python xxx.py …
```

PowerShell 的寫法：`$env:SLIDEKIT_MATERIALS="<materials>"; $env:PYTHONIOENCODING="utf-8"; cd <kit>\scripts; python xxx.py …`。

工作流用 Claude Code 的 Workflow 工具執行，參數一律 `{kit, materials, course, …, done}`，`kit`、`materials` 用絕對路徑。各工作流的完整參數見 `workflows/README.md`。沒有 Workflow 工具時照 `AGENTS.md` 第 4.0 節與 `docs/跨工具做法.md` 做。用 Claude 時每個代理寫死 `model: 'opus'`（其他工具照 `AGENTS.md` 硬規則 8），每個代理明寫 effort；開跑前先空跑數出代理數上限，照上限報價，老師說好才跑（`AGENTS.md` 硬規則 8、10、16）。

---

## 第 0 步：開工問答與課程資料夾

**老師要給的**：主題、課程代碼（A1–A4、B1、B2、C…）、對象、上課日期、節數與每節要講完的時間、教科書章節（通常是 Robbins 11e 某一章的 PDF）、他最近一版的同講題投影片（若有）。

**要問他的事**（`style/guide/50_檢查/51_撰寫前檢查清單.md` A 段；沒回覆就照預設做，並寫進待教師裁決清單）：

1. 張數與節數（預設一講 75–113 張、約一分鐘一張）；
2. 有沒有底稿可沿用；
3. 考哪一種國考、放幾題（A 班醫師國考 0–7 題；B 班不放醫師題；C 班先問）；
4. 國考題版式與正解顏色；
5. 畫幅：2026-11-20 起一律 16:9（教師偏好第 4 節），不必問；接手原來是 4:3 的課要先轉；
6. 字級有沒有明令；
7. 中英對照：2026-10-14 起所有課每一張都寫（`per_slide`），只問有沒有例外；
8. 正典與文獻範圍；
9. 出處放哪裡；
10. 關鍵字色；
11. 古籍與中醫內容要不要；
12. 圖片來源與借同事的圖；
13. 開場的「國考重要性」判斷由誰下；
14. Robbins 表格貼截圖還是改原生表格。

**建資料夾**：

```bash
mkdir -p "$CD"/sources/decks "$CD"/facts/seg "$CD"/assets/images "$CD"/_archive "$CD"/成品
cp "$KIT/templates/course.template.yaml" "$CD/course.yaml"
cp "$KIT/templates/brief.template.md"    "$CD/brief.md"
cp "$KIT/templates/gather.template.json" "$CD/gather.json"
```

填 `course.yaml`（課程代碼、對象、日期、`textbook` 的 ref／page_offset／pages_dir（PDF 放 repo 外，`textbook.pdf` 寫絕對路徑）、`paths`、`decks`（節數、目標張數、每節範圍、國考題庫、國考題版式 `quiz_style`、檔名）、`sizes`、`layout`、`design`、`emphasis`（照範本：2026-11-24 起範本就是新課的預設，重設計版的版面、字大一號；教師對這門課另有字級明令時照明令）、`bilingual: per_slide`（2026-10-14 起所有課；不要刪掉這一行，沒寫時程式會退回 `first_per_deck`）、`emphasis`、`cover`、`bilingual_whitelist`）；填 `brief.md` 的「教師已裁決」表（每列寫日期）；從 `templates/course.CLAUDE.template.md` 複製一份課程專屬的 `CLAUDE.md`（課程、裁決、單一事實來源、重產指令；檔名叫 CLAUDE.md，內容對所有工具都適用），從 `templates/handoff.template.md` 複製交接檔 `_archive/handoff.md`（`docs/多session做法.md`）：

```bash
cp "$KIT/templates/course.CLAUDE.template.md" "$CD/CLAUDE.md"
cp "$KIT/templates/handoff.template.md"       "$CD/_archive/handoff.md"
```

**【老師決定】** 規格表。明令只寫進這門課的 course.yaml、brief.md、glossary.md，不改風格指南的一般規則。

## 第 1 步：教科書轉頁圖＋OCR

教科書 PDF **不要 commit**（Robbins 單章掃描檔常超過 100 MB，GitHub 推不上去，也涉及著作權；私人 repo 的 `.gitignore` 已排除成品以外的所有 PDF）。PDF 放在 repo 以外的資料夾。在有 PDF 的電腦（通常是老師的 Windows）做這一步，把頁圖 commit 進私人 repo。這一步要裝 Tesseract（Robbins 章節是掃描檔，OCR 的 `.txt`／`.tsv` 是切圖與蒐集代理的依據）。

```bash
# page_offset = 印刷頁 − PDF 頁（immune：PDF 第 1 頁 = 印刷頁 167，offset 166）
[py] render_pdf_pages.py "<章節.pdf>" "$MAT/textbook/<書>_<章>/pages" --offset <K>
#   預設 jpg、不出上下半頁（教材庫的格式）；可加 --pages 1-5（試跑）；dpi 保持預設 200（切圖工具以 200 dpi 頁圖找圖說）
# course.yaml 已填 textbook.pdf、pages_dir、page_offset 時可簡寫：
[py] render_pdf_pages.py --course $C
```

- 資料夾名例：`robbins11e_ch06_immune`、`robbins11e_ch15_lung`。
- 產出：`pNN_PPP.jpg`（NN＝PDF 頁、PPP＝印刷頁）、`.txt`（OCR 文字）、`.tsv`（字詞座標）。`--format png`、`--halves`（另出上下半頁）只在特殊需要時用，檔案大約 3 倍，不要存進 repo。
- 在 course.yaml 設 `textbook.pages_dir: ../../textbook/<書>_<章>/pages`（相對於課程資料夾）。

## 第 2 步：切圖、抽舊投影片的圖

```bash
[py] robbins_crop.py --course $C --chapter <章號> --out "$CD/assets/images/Robbins抽圖" --expect <圖數> \
     [--ovr "$CD/assets/images/Robbins抽圖/ovr.json"]
# 或全部寫明：--pdf "<章節.pdf>" --pages-dir "$MAT/textbook/<書>_<章>/pages" --offset <K>
```

- 有 PDF 時以 300 dpi 從 PDF 重切（最清楚）；沒有 PDF（例如雲端只有頁圖）時直接從 200 dpi 頁圖裁切。
- 產出：`figN_M.png`、多面板另拆 `figN_M_1.png`…、`tableN_M.png`、`index.json`、`圖片清單.md`（檔案、圖號、頁碼、圖說開頭；藍圖代理靠它找圖；資料夾裡已有手寫的清單時改寫 `圖片清單_auto.md`）、`contact_*.png`（縮圖拼板）。`--out` 資料夾裡不在 index 內的 fig／table 舊檔會被刪除，不要指到別的用途的資料夾。
- 各圖片資料夾都齊了之後，在 `$CD/assets/images/圖片總表.md` 寫一段總覽（每個子資料夾放什麼、授權、哪些是他人的圖與致謝方式）；藍圖代理先讀它。
- 一定要看 contact 拼板。OCR 抓不到圖說（側邊圖說、反白圖說）或切錯的圖，在 `ovr.json` 手動給 200 dpi 的像素座標後重跑；其他鍵（塗白、面板座標、補圖說、丟碎片）見 `robbins_crop.py` 開頭說明。immune 46 圖＋17 表中，19 張圖與全部表格用了手動座標。

老師或同事的舊投影片：

```bash
[py] extract_deck_images.py "<舊.pptx>" "$CD/assets/images/舊講義抽圖" --code <代號> [--slides 1-47] [--author <作者>]
```

產出圖檔與 `圖片清單.md`。借用同事的圖，封面主標下加一行致謝即可，不必逐張標；舊講義的截圖常是 Robbins 舊版的圖，出處要寫 Robbins。

## 第 3 步：國考題庫

醫師（題號 76–100 病理段）與牙醫師（牙醫學(二)）題庫已在 `question_banks/`。要補新一年的題，見 `question_banks/README.md`。在 course.yaml 的 `decks.<deck>.question_bank` 指定 `醫師` 或 `牙醫師`；不放國考題的班設 `exam: false`。

## 第 4 步：蒐集（事實帳、選題、文獻）

先編輯 `$CD/gather.json`（格式與 immune 的範例值見 `templates/gather.template.json`）：教科書分段（每段約 4–7 頁、寫明起訖標題）、國考題分類設定、文獻題目。三部分都可以關掉不跑。

```text
Workflow({ scriptPath: "<kit>/workflows/lecture-gather.js",
           args: { kit: "<kit>", materials: "<materials>", course: "<course>", done: {} } })
```

可選參數（省額度或補跑一部分時用）：`parts: ["facts","exam","literature"]` 只跑其中幾部分、`segments: ["S01", …]` 只跑某幾段、`topics: ["<id>", …]` 只跑某幾個文獻題目。`refuters` 只用在教科書事實帳，固定 2 位（硬規則 16），不要減。

產出：`facts/seg/<段>_final.json`（每段經兩位反駁者與一位裁決者）、`_archive/gather/exam/exam_candidates.json`、`_archive/gather/lit/<題>_verified.json` 與 `_images.json`（開放授權圖放 `assets/images/文獻圖/`）。然後：

```bash
[py] merge_facts.py --course $C      # → facts/facts_R.json、facts_X.json、facts/facts.md
```

**檢查點**：Robbins 自相矛盾、Robbins 與文獻衝突的項目，先選一個做法（原則上照 Robbins），記進待教師裁決清單 A 組；不必等老師回覆。

雲端注意：文獻查核要連 PubMed／NCBI、找開放授權圖要連 Wikimedia Commons、CDC PHIL、PMC，題庫下載要連考選部，這些網站不在 Trusted 網路的預設名單；需要時把環境改成 Custom 並加網域（清單在 `docs/cloud_session_教學.md` §3.2），或在本機做這一部分。題庫已經有了就維持 gather.json 的 `exam.update_bank: false`（不下載）；`parts` 拿掉 `exam` 則是連選題都不做。

## 第 5 步：藍圖

```text
Workflow({ scriptPath: "<kit>/workflows/lecture-blueprint.js",
           args: { kit: "<kit>", materials: "<materials>", course: "<course>", done: {} } })
```

流程：glossary → 三個視角草稿 → 三位評審 → 綜合 → 批評 → 修訂。張數、節數、每節範圍、分鐘、國考題數、有圖率沒給時，代理從 course.yaml 與 brief.md 讀；也可以用 `total`、`sections`、`per_section`、`minutes`、`quiz`、`img_rate` 直接指定，`judges`（預設 3）、`lenses` 可調。產出 `_archive/blueprint/blueprint.json`（每張：slug、type、img、fact_ids、lit_ids、quiz、brief、build；格式見 `templates/blueprint.schema.json`）、`diagrams.yaml`，以及課程的 `glossary.md`。完整參數見 `workflows/README.md`。

```bash
[py] validate_blueprint.py --course $C "$CD/_archive/blueprint/blueprint.json" --diagrams "$CD/_archive/blueprint/diagrams.yaml"
```

RED 為 0 才往下（欄位、圖檔存在、國考 key 在題庫、框架圖、各節張數與分鐘、有圖率）。把 `diagrams.yaml` 的框架圖併進 course.yaml 的 `diagrams`。

**【老師決定】（建議）** 把藍圖摘要（各節張數、分鐘、有圖率、國考題清單、段落順序；工作流沒產 `blueprint_summary.md` 時，從 blueprint.json 整理一份）給老師看。這是改範圍最便宜的時間點：改藍圖只要重跑修訂（1 個代理），撰寫之後再改就要重寫。做法：他的決定寫進 brief.md，原話存成 `_archive/blueprint/teacher_notes_<日期>.md`，用 `done_from_journal.py --scan blueprint --drop revise` 重建 DONE 表、args 加 `teacher_notes`，再叫一次 lecture-blueprint（細節見 `workflows/README.md`「老師看過藍圖後修訂」）。

## 第 6 步：撰寫與組裝

```bash
mkdir -p "$CD/_archive/written"
[py] make_batches.py "$CD/_archive/blueprint/blueprint.json" "$CD/_archive/written/batches.json" --size 16
```

`batches.json` 的內容是 `{"batches":[{k, slugs, segments, prev, next}, …]}`；同標題連張不拆開，盡量在段落邊界切。放在 `_archive/written/batches.json` 時，工作流會自己讀，不必傳 `batches`。

```text
Workflow({ scriptPath: "<kit>/workflows/lecture-write.js",
           args: { kit: "<kit>", materials: "<materials>", course: "<course>", done: {} } })
```

藍圖不在預設位置時加 `blueprint`；要分次跑，就用 `batches` 只傳其中幾批（陣列，或 `{"batches":[…]}`），或用 `batches_file` 指到另一個檔。撰寫與審查的代理若找得到私人 repo 的 `style_evidence/writer_brief_<課程>.md` 就會讀（課程專用的風格 brief；immune 有一份可以參考），沒有也能跑，以風格指南為準。建議新課程在撰寫前花 1 個代理產一份：沿用 22 個面向的挖掘結果，只跑 `style-mining.js` 的 brief 代理（步驟見 `workflows/README.md`「新課程的撰寫 brief」）。

每批：撰寫 → 事實、老師語氣、中英術語與密度三位查核 → 修訂（`check_written.py` RED 0）；最後一位通讀全套做連貫性。產出 `_archive/written/batch_<k>.json`、`continuity_report.md`。

kit 的 `lecture-write.js` 是 2026-09 的結構（每批撰寫 → 3 位查核 → 修訂，沒有反駁與複查）。要用 ultracode 等級的結構（大綱批評、多面向批評＋2 位反駁、有上限的複查、全套完整性批評），以私人 repo `courses/uro-a3/_archive/journals/uro-write.js` 為範本改寫（`docs/多session做法.md`「四個階段」）。

```bash
[py] merge_written.py --course $C --dir "$CD/_archive/written" --blueprint "$CD/_archive/blueprint/blueprint.json"
[py] assemble.py --course $C "$CD/_archive/blueprint/blueprint.json" "$CD/_archive/written/written.json" --dry-run
[py] assemble.py --course $C "$CD/_archive/blueprint/blueprint.json" "$CD/_archive/written/written.json"
```

產出來源檔：`sources/<主題>-pool.md`、`sources/<主題>-script.md`、`sources/decks/<deck>.md`；glossary 新詞併入 `glossary.md`，撰寫者提出的問題彙整成 `_archive/written/issues.md`。有 RED 時 assemble 不寫檔。

**從這一步起，來源檔是唯一的真相。** 審查會直接改 pool.md，之後不要再用藍圖或撰寫 JSON 重跑 assemble。

## 第 7 步：產檔、檢查、看 PNG

```bash
[py] gen_pptx.py --course $C                  # 可加 --date YYYYMMDD、--section N（檔名自動加 _第N節）、--name 檔名；自動跑 check_deck
[py] style_check.py --course $C               # RED 必須 0
[py] export_pdf.py "$CD/成品/<檔名>.pptx" --pdf "$CD/成品/<PDF 檔名>.pdf" \
     --sheets "$CD/_archive/render/sheets" --pngs "$CD/_archive/render/png"
[py] img_todo.py --course $C                  # → 成品/待補圖清單.md
```

- check_deck 要 ALL GREEN（字級、佔位字、靜態頁碼、國考 key、估算溢出〔照行數〕、備忘稿 0 張）。2026-12-09 起每張字元與有圖率只是 WARN：放不放得下照行數判斷，放不下就拆張或把主題移到參考資料，不要為了字數削字；有圖率只是提醒，框架圖（矩陣）不算有圖，不要為了它把內容做成矩陣（硬規則 23、25）。
- **PPTX 不放備忘稿**（`AGENTS.md` 硬規則 18；教師 2026-11-21）：gen_pptx 預設不寫。實驗講義與課程自己產的檔不經 check_deck，交件前跑 `[py] strip_notes.py --check <檔>`。
- **逐張看 PNG**：代理分節逐張看、結果寫檔，主 session 看被標出來的與抽樣的幾張（硬規則 25）。看什麼：溢出、孤字、行首標點、英文字被斷行、圖太小、圖說壓到出處。檢查器全綠仍常有這些問題。
- Windows 用 PowerPoint 匯出；雲端用 LibreOffice，字型換成 Noto，斷行可能和 PowerPoint 略有不同，交件前最好在 Windows 的 PowerPoint 再看一次。
- 發現問題改來源檔，重跑本步。

## 第 7b 步：照老師對毛胚的評語充實（階段 3）

階段 2 交出毛胚（老師要先看時可以先不審查）後，老師看過會給整體評語（例：uro-a3 2026-10-14 晚「深度跟統整性是略顯不足的」「可以在120以內多充實一些內容 且增加連貫性」「please suppress one-sentence slide」）。做法：

1. 把評語連日期與原話寫進該課 `brief.md`「教師已裁決」表；適用所有課的寫進 kit 的 `docs/教師偏好與決策.md` 第 4 節。
2. 跑充實工作流：規劃 → 規劃批評（深度、連貫）→ 修訂計畫 → 分批改寫 → 事實批評＋2 位反駁、版面與口吻、連貫三個面向 → 修訂 → 複查 → 全套檢查 → 跨批修正 → 用字審查。kit 還沒有通用的充實工作流；以私人 repo `courses/uro-a3/_archive/journals/uro-deepen.js` 為範本改寫（空跑最多 34 個代理）。強度與上限照 `workflows/README.md`「角色與強度」「反駁與複查的上限」。
3. 組裝、重跑第 7 步，再做第 8 步審查（審查要讀算好的 PNG，所以排在算圖之後），然後交草稿。

## 第 8 步：審查（一到兩輪）

```text
Workflow({ scriptPath: "<kit>/workflows/lecture-review.js",
           args: { kit: "<kit>", materials: "<materials>", course: "<course>",
                   pptx: "<成品 PPTX 絕對路徑>", pngs: "<課程資料夾>/_archive/render/png",
                   round: 1, done: {} } })
```

沒給 `pngs` 時，工作流先派一個代理跑 `export_pdf.py` 產 PNG。可選：`lenses: ["layout"]` 只審某幾個面向、`refuters: 1`（預設 2；舊有的省錢選項，只限非事實面向，那 1 位推翻就丟，報價寫明；facts 面向固定 2 位）、`sheets`（縮圖拼板資料夾）。

六個面向（事實、語氣與 LLM 語、中英術語、版面 PNG、國考題、圖）各一位審查＋兩位反駁，只做一輪；最後一位修正者：兩位反駁者都推翻的不套用，都確認的套用，一推一留的回原始資料（教科書頁圖、事實帳、glossary、PNG）查過再決定，直接改來源檔並重產（`AGENTS.md` 硬規則 16）。報告在 `_archive/review/round1/fix_report.md`（確認幾條、套用幾條、未套用的理由、要老師決定的事）。第 2 輪：第 1 輪沒有事實問題就不跑；要跑只跑問題多的面向，另外報價（硬規則 16）。

之後重跑第 7 步。immune 第一輪 206 條確認 192 套用 173，第二輪 129 條確認 126 套用 117；第二輪的邊際效益明顯較低，額度緊時做一輪即可，或第二輪只審問題多的面向（例：`lenses: ["layout","facts"]`）。第二輪是另一次工作流，開跑前另外報價。

## 第 9 步：交付前檢查與待教師裁決清單

照 `style/guide/50_檢查/52_交付前檢查清單.md` 逐項過。再寫 `成品/待教師裁決清單.md`（格式照 `38_課別差異.md` AUD-36，範例 `courses/immune/成品/待教師裁決清單.md`）：

- 開頭：投影片檔名、張數與各節範圍、國考題數；張號以 slug 為準的說明。
- 「怎麼回覆」：每項後面寫「同意」「改成……」或「刪」，也可以直接改 PPTX。
- 「上課前最好先回」：列出會影響上課的少數幾項。
- 分組：A 事實與教科書衝突、B 國考題、C 圖片（授權、待補、暫代）、D 用字與譯名、E 版面與格式偏好、F 他舊投影片的錯誤、G 其他。每項寫張號與 slug、「目前」怎麼做（已做進成品）、回覆欄。

## 第 9b 步：另一個引擎畫圖、寫句子，我們核對（每一講）

編號沿用舊的（2026-11-21 到 12-08 這一步是「請 Gemini 重寫句子」，排在第 9 步後面）；現在這件事從第 5 步就開始。教師 2026-11-21：「請把這個gemini後處理流程列為slidekit的必備流程」（他喜歡 Gemini 寫中文的方式）；2026-12-09：「1. 既然用antigravity就沒有所謂重寫包了 2. 我還是想要gemini的文法 所以他先寫 你再核對」。規則在 `AGENTS.md` 硬規則 17、23、24、25；分工、交接的檔、兩邊怎麼往來與格式在 `docs/雙引擎協作工作流.md`；緣由在 `docs/教師偏好與決策.md` 第 4 節。

我們負責的事：排張序（講述大綱）、給它讀得懂的材料（要圖單、寫作單、事實的中文摘要）、檢查它交回的東西、守住事實與版面、整講通讀、組裝交件。它負責：照要圖單畫沒有字的母圖、照寫作單寫每一張的句子、教師說可以用以後寫教師參考手冊、檢討視覺設計。兩邊之間每一趟由教師貼一行。

### 9b-1 講法規格與講述大綱（我們）

1. **講法規格**（主 session，不開代理）：把教師上一講（同一門課最近幾講）的上課逐字稿照頁切開讀（`[py] per_page_transcript.py`，用法見 `scripts/README.md`），加上他改稿的差分（第 11 步留下的），寫這一講怎麼講。逐字稿只留在教師的電腦上；整理後的結論才寫進課程文件。通則在 `docs/講法與寫法規格.md`。
2. **講述大綱**（`workflows/lecture-outline.js`，或主 session 自己寫；給人讀的 `講述大綱_<deck>.md` 照範本 `templates/lecture_outline.template.md`，機器讀的 `outline_<deck>.json` 照 `templates/lecture_outline.schema.json`，兩份要一致）：每一節的那條線、每一張講哪一件事、從上一張怎麼接、用哪個版型與配哪張圖、國考題接在哪一張後面、哪些主題不上投影片。不寫死配額；不寫逐張的句子。
3. **【老師決定】（建議）** 把講述大綱給他看：這是改範圍最便宜的時間點。他的決定連日期寫進 `brief.md`。

### 9b-2 要圖單、寫作單與第一趟（我們打包，另一個引擎做）

1. **要圖單**（整講一份）與**寫作單**（一節一份）：範本 `templates/figure_request.template.md`、`templates/writing_order.template.md`。每一張的長度上限用量字公式算、用行數給：`[py] line_budget.py --course $C "$CD/_archive/gemini_handoff/<deck>/outline_<deck>.json" --write`。事實帳瘦身成不含教科書英文原句的中文摘要（`[py] make_facts_slim.py --course $C --out <交接資料夾>/事實摘要 --no-en`；下一步的打包也會做）。
2. **打包並掃英文原句**：

   ```bash
   [py] make_gemini_handoff.py --course $C --deck <deck>          # 交接資料夾 $CD/_archive/gemini_handoff/<deck>/；結束碼 0 才可以交
   ```

   還沒有的單子它會放骨架；骨架沒填、欄位不齊、寫作單沒有用行數給上限都會說「還不能交」；掃到像教科書英文原句的行是 RED。
3. **教師貼一行**：`給另一個引擎_第一趟_<deck>.md` 最上面那一行。我們不替他呼叫別家的服務。
4. 另一個引擎交回：母圖、各節的句子檔 `sec<N>_written.md`、流程圖與矩陣格子裡的字 `sec<N>_cells.md`（一格一行；2026-12-09 起試行）、`回條_<deck>_第1趟.md`。它還沒交回的時候，主 session 先做不靠它的事（截圖、流程圖與矩陣規格的骨架〔`fill_cells.py --skeleton --write`：結構與排法齊全，字等它交回再填；`lecture-outline.js` 的打包那一步已經做的就不必再跑〕、國考題、標籤的候選）；圖沒回來不擋草稿，先用示意圖位。

### 9b-3 驗收（我們；`workflows/lecture-verify.js` 或主 session）

```bash
[py] fill_cells.py --course $C --deck <deck> --md <退件用的報告.md>          # 格子的字對不對得上（缺、多、太長、格式）；加 --write 才填進規格
[py] check_written.py --course $C --deck <deck> --pool "$CD/_archive/gemini_handoff/<deck>/"sec*_written.md --md <退件用的報告.md>
[py] dry_build.py --course $C --deck <deck> --out <暫存資料夾> --batches "$CD/_archive/gemini_handoff/<deck>/"sec*_written.md --diagrams "$CD/_archive/build/diagrams_<deck>"   # 不算圖的產檔檢查
```

1. **圖**：必畫的都在、不可以畫的沒有、組織學對不對。
2. **句子，逐張對事實帳與截圖**：數字、頁碼、程度詞（often 寫成「多」、may 寫成「容易」這一類）、時態、誰對誰。課本自己前後不一的事，投影片照正文寫一句、不並陳、不放頁碼；兩處與頁碼列進教師版清單，寫手冊時寫進那一張（硬規則 1；教師 2026-12-09：「我覺得課本前後不一寫在手冊」）。**事實錯的只改錯的那幾個字**，逐條記下來（張號、原句、改成什麼、依據哪一條事實）。念出來是完整的話、事實沒有錯的句子，一個字都不改。
3. **量版面**：放不下的拆張、句子照搬；拆了超過上限，把整個次要的主題移到參考資料、列給教師（硬規則 25）。不替它壓字或改寫。
4. **壓成半句、文言單字、生造語的張**列出來退回；退件寫明哪一張、哪裡不對、要改成怎樣。圖與句子各最多再要一次；還是不行，圖用程式重畫或拿掉，句子由我們改並在清單註明。
5. **整講通讀**：從封面講到最後一張，每兩張之間說得出接張的那句話；講不下去的地方搬張、補張或列進退件。通讀以後原則上不再改句子。
6. **寫往來紀錄與教師版清單**：我們改過字的張、退了什麼、它在回條提的事。
7. 句子組進來源檔以後照第 7 步產檔：`style_check.py` 的中英對照 RED 補上括號裡的英文；「LLM 語」那一類的 RED（它用的連接詞）不自己改，列給教師決定。算圖逐張看；版面只用排版的記號調（`⏎`、表格欄寬、`<!-- left_frac: … -->`、標題手動斷行），為了版面動到核對過的句子要逐處記下來。
8. 把這一版算圖的 PDF 或拼板圖放進交接資料夾的 `算圖/`，給它下一趟檢討視覺設計。

### 9b-4 交草稿與第二趟（教師說這一版可以用以後）

- **交草稿**（第 10 步）：待教師裁決清單開頭寫明這一版的句子是誰寫的、我們改過字的張、照抄了哪幾行、它用了哪些檢查會擋的詞、它在回條提的事、「這一版還沒有教師參考手冊」，並問他這一版可不可以用。
- **第二趟**：他說可以用以後

  ```bash
  [py] make_gemini_handoff.py --course $C --deck <deck> --trip 2 --teacher-ok "<他哪一天、怎麼說>"
  ```

  教師貼 `給另一個引擎_第二趟_<deck>.md` 最上面那一行。它交回各節的 `manual_sec<N>.json`、`視覺設計檢討_<deck>.md`（附 2–3 個新點子，樣張圖在交接資料夾的 `design_ideas/`）與回條。
- **核對手冊**：張號和那一版 1 對 1；每張對事實帳與定稿，錯的只改錯的字；清單裡列過的課本前後不一，那一張都要有一段「課本前後不一」（兩處各怎麼寫、各在哪一頁，硬規則 1、24）。教科書的英文原句由我們填：

  ```bash
  [py] make_gemini_handoff.py --course $C --deck <deck> --fill-quotes "$CD/_archive/gemini_handoff/<deck>/"manual_sec*.json --write
  [py] html_manual.py --course $C --deck <deck> --min-orig-pct 28 --min-svgs 15 --strict
  ```

- **視覺設計的檢討**：每一條決定採用、不採用（寫理由）或轉給教師，記在往來紀錄；單頁的問題在定稿前調，通則的建議改進 kit 的設計系統、從下一講開始用（`docs/設計系統.md` 第 9 節）。新點子整理成清單連同樣張給教師挑；他看中的做成 kit 的版面開關或排法，沒看中的記在往來紀錄（教師 2026-12-09：「我覺得可以每次都叫antigravity畫幾個新視覺設計點子(就是包含描述與產圖範例)」）。
- 教師對某一講的回答只管那一講（2026-11-21「但不當成凡例」）：他說留的詞逐處寫進 `course.yaml` 的 `style_allow`；下一講照樣列出來問。
- 往來紀錄、回條、句子檔、手冊的 JSON 和來源檔一起 commit。

### 9b-5 舊課與我們臨時加寫的張：重寫包（`rewrite_pack.py`）

2026-11-21 到 12-08 每一講都做的步驟；現在只在兩種時候用：舊課（句子是我們寫的）要請它順過；我們自己臨時加寫的張（教師當場要加一節、來不及走寫作單）要請它順過。做法照舊：

#### 出重寫包

```bash
run rewrite_pack.py make --course $C --deck <deck> --out <repo 與雲端同步資料夾以外的資料夾>
```

- 一節一份 `.md`，另有一份「怎麼用」（只包幾張時加 `--only <張號>`）。照第 10 步的規則放進交件資料夾（先在外面做好，再用最終檔名一次複製）。
- 設定寫在 `course.yaml` 的 `rewrite:`（範本在 `templates/course.template.yaml`）：照抄的行（`keep`：引句、教師自己的比喻與個人意見）、句子所在的檔（素材池是從批檔組裝的課才要寫 `src`）。出包時畫面會列出照抄的行，逐行看一遍對不對；該照抄的沒列到就補 `keep` 重出。
- 教師把包貼給另一個引擎、把回覆帶回來（貼進對話或存成檔）。我們不替他呼叫別家的服務；不給 PPTX。
- **交出去以後、回覆套回來以前，不改這一講的來源檔**（改了 `apply` 會說那一張改過，要重出重寫包、請他重跑）。handoff 要寫這一句。

#### 回覆回來以後（後處理）

```bash
run rewrite_pack.py apply --course $C --deck <deck> <回覆檔 …> --tag gemini1          # 只檢查，寫對照表
```

1. 回覆存進 `$CD/_archive/revoice/`。`apply` 把每一張分成 ok／看／不套，寫對照表（原來／改成／依據）。
2. 有「退回給Gemini」那一份（超行、漏數字、漏英文、上色、沒有回的張、幾乎沒有改的張）就交給教師貼回同一個對話，請它自己修；修回來的檔一起餵給 `apply`（同一張以後面的檔為準）。**我們不改寫句子**：一改，那一句又變回我們的話。
3. **逐張對意思**（機械檢查查不到；主 session 做，不開工作流）：拿對照表的「改成」對「依據」，看
   - 程度詞有沒有寫重或寫輕（例：often 寫成「多」、may 寫成「容易」、many 寫成「多數」、少數寫成「極少」）；
   - 時態（過去的做法寫成現在還是這樣）；
   - 誰對誰（省略主詞以後會不會讀成另一個意思）；
   - 並陳句（舊課的投影片原本就有的；新的講不並陳，硬規則 1）兩邊各是哪一頁說的。

   跑掉的地方只把那幾個字換回事實帳的說法，逐條記在課程的修改紀錄（它寫什麼、換成什麼、依據哪一頁）；整句都不對的張退回給它，或整張用回原文並告訴教師。它在備註裡指出的原文問題，對事實帳查過再決定。
4. 套回：`apply … --write --accept soft`（教師不要它動標題就加 `--keep-titles`）。
5. 重產（來源檔是批檔的課先重組素材池）→ `style_check.py`：
   - 中英對照的 RED：補上括號裡的英文；補了會多一行、擠到圖的，回到原文的用字。
   - 「LLM 語」那一類的 RED（它用的連接詞，例：進而、此外、因而）：不自己改，列給教師決定。
6. 算圖逐張看（第 7 步）：版面只用排版的記號調（`⏎`、表格欄寬、`<!-- left_frac: … -->`、標題手動斷行），不動句子。有圖的 left 張字數在上限以內，實排也可能多一行超出版面，只有看算圖才知道。

#### 交下一版

- 新檔名（版次照教師的叫法）。待教師裁決清單開頭加一節：這一版的句子是 Gemini 重寫的、照抄了哪幾行、我們換回了哪些字（附頁碼依據）、它自己的備註、它用了哪些檢查會擋的詞、標題改了幾張（要還原回張號就可以）。
- 教師回答以後：他說留的詞逐處寫進 `course.yaml` 的 `style_allow`（slug、那幾個字、他哪一天說的），`style_check.py` 才會是 RED 0；回答記在該課 `brief.md`。**他的回答只管那一講**（2026-11-21「但不當成凡例」），下一講照樣列出來問。
- `_archive/revoice/` 的 manifest、回覆、對照表、套用紀錄和來源檔一起 commit。
- 之後內容又改的張：`make --only <張號>` 出小包，請它重寫那幾張。
- 改編的講（從教師上過的講選張，例：牙三呼吸 2026-11-27）：只包有新寫句子的張（`--only … --one-pack`），沿用的標題、條列、表格列標照抄（`rewrite.keep`、`keep_title`、`keep_rows`）；只增刪幾個字的張不送，逐條列在待教師裁決清單。
- 套回以後，先前照舊句子寫的編輯清單（例：用字對照表、可重跑的修改清單）對不上，不再跑，也不再附。

**來不及請它順過時**：交件說明寫明哪幾張的句子是我們寫的、還沒有經過另一個引擎。不可以說流程走完了。

## 第 10 步：交付

成品在 `$CD/成品/`：`病理學{碼}_{講題}(PPTX)_{YYYYMMDD}.pptx`、同名 `(PDF)`、同名 `(HTML)`、`待教師裁決清單.md`、`待補圖清單.md`、參考資料（`參考資料_<deck>.md`，只給教師；硬規則 18）、**講台教師參考手冊 HTML**（`教師參考手冊_<deck>.html`，交件檔名 `教師參考手冊(HTML)_<講題>_{YYYYMMDD}_草稿N.html`，由 `[py] html_manual.py --course $C --deck <deck> --min-orig-pct 28 --min-svgs 15 --strict` 產出：不附原投影片截圖、西醫與中醫／國考逐張全寫、原文比例 30%–40%、重點頁內嵌向量 SVG 簡圖、零內部代號與改稿紀錄；硬規則 24：大堂課每一講都要交，在教師說這一版可以用以後才寫、寫好補交，見第 9b-4 步；實驗講義不做）。日期用上課日（course.yaml `lecture_date`）。

- **一律是草稿**：交件資料夾、檔名、一起交的檔照 `docs/教師偏好與決策.md` 第 8 節。
- **清單開頭交代句子是誰寫的**（第 9b-4 步；硬規則 17）：這一版的句子是另一個引擎寫的、我們改過字的張、來不及等它而由我們寫的張。不再附重寫包（舊課照第 9b-5 步）。
- **交出去的 PPTX 不放備忘稿**（硬規則 18）：放進交件資料夾以前跑一次 `[py] strip_notes.py --check <要交的每一份 PPTX>`，要印「有備忘稿的 0 份」。舊檔或教師改過的檔要清：`[py] strip_notes.py <來源.pptx> --out <新檔.pptx>`（在同步資料夾外面做，新檔用新檔名，不覆寫原檔）。
- **本機（他的 Mac）**：放進他的 OneDrive，步驟與禁用檔名照那台 Mac 的工作區 `AGENTS.md`；大檔傳不上時改走下面的 git（教師 2026-10-14：「還不如推到git」）。Dropbox 他也說可以，資料夾還沒定。
- **Windows 本機**：成品留在 repo 的 `成品/`，告訴老師檔案位置；不寫 OneDrive（`docs/教師偏好與決策.md` 第 8 節：讀不到 Mac 工作區 `AGENTS.md` 的環境不寫），要給他別處的檔就用下面的 git 交件。
- **用 git 交件**（雲端 session，或 OneDrive 傳不上大檔時）：在私人 repo 的課程分支（雲端是 session 分支）

  ```bash
  cd "$MAT"
  ls -l "courses/$C/成品/"                               # PPTX 必須 < 100 MB
  git add -f "courses/$C/成品/<檔名>.pptx"                 # .gitignore 排除 PPTX，交件檔要 -f（同名 _layout.json 與 PDF 照常加）
  git add "courses/$C/成品/" "courses/$C/sources/" "courses/$C/_archive/" "courses/$C/glossary.md" "courses/$C/course.yaml"
  git commit -m "<課程> 交付 <日期>：<張數> 張"
  git push
  ```

  回報分支名稱與檔案路徑；老師從 GitHub 網頁下載或 `git pull`（見 `docs/cloud_session_教學.md`）。

  只提交交給老師的版本（毛胚、草稿；每版約 20–60 MB，每提交一次 repo 歷史就多一份），中途重產的不提交；新版本推同一路徑、覆蓋同名檔。要保留多個版本時，把 PPTX 放到 GitHub Release 的附件，不放進 git。

**【老師決定】** 他回覆裁決清單，或直接改 PPTX。

## 第 11 步：回灌老師的改動

### 11a. 他回覆了裁決清單

逐項改來源檔（pool.md、script.md、decks、course.yaml、glossary.md），重跑第 7 步，在清單上標「已處理」。事實類的改動先對 Robbins 頁碼。

### 11b. 他直接改了 PPTX

他改過的檔是最高權威（`01_權威順序.md`），而且**重產會蓋掉他的版本**，所以一定先回灌：

```bash
# 1. 傾印我交的版本與他改後的版本（代號規則：{年}_{課程碼}_{主題}_{MMDD}；我的加 mine_ 前綴）
[py] dump_pptx.py "<我交的.pptx>"  "$MAT/corpus/decks/mine_<主題>_<MMDD>"
[py] dump_pptx.py "<他改後.pptx>"  "$MAT/corpus/decks/<年>_<碼>_<主題>_<MMDD>"
# 2. 逐張比對（只比一部分時加 --range a-b）
[py] diff_decks.py "$MAT/corpus/decks/mine_<主題>_<MMDD>.json" "$MAT/corpus/decks/<年>_<碼>_<主題>_<MMDD>.json" \
     "$MAT/corpus/edits/<主題>_<我的張數>_to_教師<他的張數>.md" --layout "$CD/成品/<我交的檔名>_layout.json"
```

回灌規則（`42_改稿前後對照.md` EDIT-42）：

1. 新舊張配對以 slug 為準：`diff_decks.py` 以全文相似度配對新舊張，加 `--layout` 就會在每個「原#N」標出 slug，並列一張「新#→原#→slug」對照表（layout 檔隨交件一起 commit，新 clone 也有）；舊專案沒有 layout 檔時用備註表頭「投影片 N｜」。相似度低於約 0.6 的配對要人工確認。
2. 他改的標題、條列、表格寫回對應 slug；他新增的張給新 slug 並加進選單；他複製出的同標題連張，每張各自一個 slug、各存各的內容。
3. 他刪的張：從 `sources/decks/<deck>.md` 拿掉；若素材池由多個班別共用，只拿掉該班的 `aud`，不要刪 slug。
4. **不要把 PPTX 的備註寫回 script.md**（他不讀也不改備註，新增張的備註多半是複製殘留）。他回來的檔若還帶著 2026-11-21 以前我們寫的備忘稿，重產的新版不會有（硬規則 18）；配對新舊張靠 `--layout` 的 slug，不靠備註。
5. 清掉他用圖蓋住但還留在檔內的佔位文字。
6. 他改的事實也要對 Robbins；有疑點列清單問他，不靜默採用或還原。
7. 回灌後重產，再 `diff_decks.py` 比一次「他的版本」與「重產版本」，除了刻意的修正外應該一致。

然後把新證據放進語料與風格指南（`style/guide/00_README.md`「版本與更新規則」；語料在私人 repo 的 `corpus/`）：

1. `corpus/corpus_list.tsv` 加一行「代號<TAB>pptx 路徑」；
2. 更新 `corpus/index.md` 的語料表與改稿對照表；
3. 依改動更新 `style/guide/` 對應主題檔的規則、正例、反例與證據強度，改 `last_verified`；被推翻的說法補進 `01_權威順序.md`；
4. 改到機械檢查的規則就同步 `style/rules.yaml`，新 regex 先對他自製的檔跑一次，會誤殺他的句子就降級；
5. `[py] verify_quotes.py` 核對全部引句，FAIL 修到 0；
6. 他沒動到的張不算「接受」（AUTH-03）；某課的明令只更新該課。

風格指南的更新 commit 在 kit（有私人工作版就先改那邊，再照它 `AGENTS.md` 第 8 節同步到公開版；commit 前跑 `[py] check_public.py`，FAIL 0；新證據裡有同事的名字就用代稱，並把對照加進 `$MAT/corpus/pseudonyms.tsv`）；語料與 edits commit 在私人 repo。

---

## 常見錯誤

| 症狀 | 原因與處理 |
|---|---|
| `KeyError 選單引用不存在的 slug` | decks/<deck>.md 與 pool.md 不同步；重跑 assemble（只在第 6 步）或手改選單 |
| 中文亂碼、`UnicodeEncodeError: 'cp950'` | 沒設 `PYTHONIOENCODING=utf-8` |
| `find_materials()` 回 None | 私人 repo 不在 kit 旁邊；設 `SLIDEKIT_MATERIALS` |
| PowerPoint 匯出失敗 | 先關掉開著的同名 PPTX；沒有 PowerPoint 時改用 LibreOffice |
| Workflow 拒絕腳本 | 檔案含 `\r`（CRLF）；見 `docs/lessons_learned.md` |
| 素材池註解被截斷 | `<!-- … -->` 裡寫了 `>`（例如 `=>`），註解裡不要用 |
| 重產後老師的修改不見了 | 沒先做第 11b 步；從 git 歷史或老師的檔找回，回灌後再重產 |

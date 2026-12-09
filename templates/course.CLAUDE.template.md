# <課程>：<系級> 病理學<碼>「<講題>」課程指引

> 複製到 `<materials>/courses/<課程>/CLAUDE.md` 後把角括號換掉。本檔只寫這門課專屬的事：課程資訊、教師裁決摘要、單一事實來源、重產指令、素材位置。進度、下一步、待辦只寫在 `_archive/handoff.md`。
> 通則（硬規則、環境、工作流、交件）在 kit 的 `AGENTS.md`（Claude Code 經 kit 的 `CLAUDE.md` 匯入）；風格在 kit 的 `style/guide/`；工具用法在 kit 的 `scripts/README.md`。本檔檔名叫 CLAUDE.md，內容對所有工具都適用。
> 不寫本機絕對路徑、學生資料、教學評量資料；路徑一律寫 `<kit>`、`<materials>` 或相對於本課程資料夾。

## 開工（每個 session）
- 四個階段（0 腳本與工具、1 研究、2 初稿、3 充實），一個階段一個 session（`<kit>/docs/多session做法.md`）。第一句：「先讀 pathology-slide-materials/courses/<課程>/_archive/handoff.md 與 pathology-slide-materials/courses/<課程>/CLAUDE.md，驗環境，然後做階段 N。」不會自動載入 `AGENTS.md` 的工具，先讀 kit 與 materials 的 `AGENTS.md`（在教師的 Mac 上再加工作區的）。
- 交接狀態只寫在 `_archive/handoff.md`（範本 `<kit>/templates/handoff.template.md`），每個 session 收尾更新並 commit。
- 驗環境：`python -c 'import fitz,yaml,pptx'`；`cd <kit>/scripts && python -c "import common; print(common.ROOT); print(common.find_materials())"`；kit 在哪個分支（寫在這裡）。
- 工作流開跑前：更新 handoff、請教師壓縮對話（Claude Code：`/compact`；其他工具見 `<kit>/docs/跨工具做法.md`）、確認筆電不闔蓋帶走、空跑數出代理數上限、照上限報代理數與約略費用並附目前用量（Claude Code：`/usage`；其他工具同上），他說好才跑。用 Claude 時每個代理寫死 `model: 'opus'`（其他工具照 kit `AGENTS.md` 硬規則 8），每個代理明寫 effort；反駁一輪、複查最多 2 輪（kit `AGENTS.md` 硬規則 8、16）。

## 課程
- <系級>（課程代碼 <碼>），<上課日 YYYY-MM-DD>，<節數> 節。
- 成品：`成品/<course.yaml decks.<deck>.filename 代入日期>.pptx`＋同名 PDF（<畫幅>，<張數> 張：<各節張數>）。
- 交教師：`成品/待教師裁決清單.md`、`成品/待補圖清單.md`。

## 教師的裁決（<裁決日期>）
<一段話摘要；完整表格與日期在 `brief.md`「教師已裁決」。字級、中英對照（course.yaml `bilingual`）、國考題庫只寫這門課的明令，沒有明令的項目寫「照指南」。>

## 單一事實來源（只改這些，別手改成品）
| 檔案 | 內容 |
|---|---|
| `sources/<主題>-pool.md` | 每張投影片：標題、type、圖、出處、條列、表格（格式見 `<kit>/scripts/README.md`） |
| `sources/<主題>-script.md` | 講稿（選填；教科書頁碼＋短提示）。只當來源檔，不放進 PPTX 的備忘稿（kit `AGENTS.md` 硬規則 18） |
| `sources/decks/<deck>.md` | 張序與分節 |
| `course.yaml` | 字級、色票、框架圖、國考標題格式、中英對照範圍與白名單 |
| `glossary.md` | 中英對照唯一用字（style_check 檢查） |

藍圖與撰寫中間檔在 `_archive/`（gather、blueprint、written、review、journals）。assemble 之後來源檔就是唯一的真相，不要再用藍圖或撰寫 JSON 重組（會蓋掉 pool.md）。

## 重產
```bash
KIT="<kit 的絕對路徑>"; MAT="<materials 的絕對路徑>"; C=<課程>; CD="$MAT/courses/$C"
cd "$KIT/scripts"
SLIDEKIT_MATERIALS="$MAT" PYTHONIOENCODING=utf-8 python gen_pptx.py --course $C        # 產 PPTX＋自動 check_deck（先看 成品/ 有沒有老師改過的同名檔）
SLIDEKIT_MATERIALS="$MAT" PYTHONIOENCODING=utf-8 python style_check.py --course $C     # RED 必須 0
SLIDEKIT_MATERIALS="$MAT" PYTHONIOENCODING=utf-8 python export_pdf.py "$CD/成品/<PPTX 檔名>.pptx" --pdf "$CD/成品/<PDF 檔名>.pdf" \
    --sheets "$CD/_archive/render/sheets" --pngs "$CD/_archive/render/png"
SLIDEKIT_MATERIALS="$MAT" PYTHONIOENCODING=utf-8 python img_todo.py --course $C
# Mac 也用 export_pdf.py（LibreOffice；先跑一次 bash "$KIT/scripts/lo_fonts_mac.sh"），再量實排：
PYTHONIOENCODING=utf-8 python check_render.py "$CD/成品/<PPTX 檔名>.pptx" "$CD/成品/<PDF 檔名>.pdf" --warn-pt 4
# 要 PowerPoint 本身定稿才用（第一次會跳 macOS 授權，教師要在電腦前）：bash "$KIT/scripts/ppt_pdf_mac.sh" "$CD/成品/<PPTX 檔名>.pptx"
```

## 素材
- 教科書頁圖與 OCR：course.yaml `textbook.pages_dir`（`../../textbook/<書>_<章>/pages`；印刷頁＝PDF 頁＋<offset>）。
- 教科書切圖：`assets/images/Robbins抽圖/`（`index.json`、`圖片清單.md`、`ovr.json` 手動座標）。
- 舊投影片抽圖：`assets/images/舊講義抽圖/`（`圖片清單.md`；寫明哪些是教師自製、哪些是他人的圖與致謝方式）。
- 開放授權圖：`assets/images/文獻圖/`（授權見 `_archive/gather/lit/*_images.json`）；總表 `assets/images/圖片總表.md`。
- 事實帳：`facts/facts_R.json`、`facts/facts_X.json`、人讀版 `facts/facts.md`。
- 國考題庫：`<kit>/question_banks/<題庫>/`。
- 撰寫 brief（若有）：`<materials>/style_evidence/writer_brief_<課程>.md`。

## 續跑紀錄
工作流的 journal、當次 args 與 DONE 表放 `_archive/journals/`（見 `<kit>/workflows/README.md`「續跑」）。

## 注意（不太變的事）
- 進度、下一步、待辦寫在 `_archive/handoff.md`，不寫在這裡。
- 教師若親手改了成品：先照 `<kit>/docs/SOP_新教案流程.md` 第 11b 步回灌，才可以重產。
- 投影片上的句子由另一個引擎（Antigravity／Gemini）照我們的講述大綱與寫作單先寫，我們核對事實與版面、只改錯的字（`<kit>/AGENTS.md` 硬規則 17、25、SOP 第 9b 步、`<kit>/docs/雙引擎協作工作流.md`）：張序由我們排；交接的檔在 `_archive/gemini_handoff/<deck>/`（`make_gemini_handoff.py` 打包；每一趟由教師貼一行）；放不下就拆張、句子照搬；交草稿前整講通讀。教師參考手冊在他說這一版可以用以後才寫（硬規則 24）。教師對某一講的回答（連接詞留不留；舊課還有原有的並陳句要不要拿掉）只管那一講，他說留的詞逐處寫進 `course.yaml` 的 `style_allow`。舊課或我們臨時加寫的張要請它順過時才用 `rewrite_pack.py`（設定在 `course.yaml` 的 `rewrite:`；重寫包交出去以後、回覆套回來以前，不改那幾張的來源檔）。
- 交出去的檔不放備忘稿（`<kit>/AGENTS.md` 硬規則 18）：gen_pptx 預設不寫；課程自己的產檔程式也不寫，交件前跑 `strip_notes.py --check`。

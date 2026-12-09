# AGENTS.md：病理學教案投影片工具組的操作守則

這個專案照一位病理科教師的風格，用 Robbins 11e 與多代理流程做病理學大堂課的 PowerPoint 投影片（繁體中文、專有名詞中英對照），交給他當草稿，他自己修過才上課。流程與工具的全貌見 `README.md`「這是什麼」。本檔是 kit 操作守則的正本，給所有程式代理（Claude Code、OpenAI Codex、Cursor、GitHub Copilot、Gemini CLI 等）與人讀。Claude Code 經 `CLAUDE.md` 匯入本檔，Gemini CLI 經 `GEMINI.md` 匯入，Copilot 讀 `.github/copilot-instructions.md` 再回到本檔；那三個檔只放各工具自己的附註，規則只寫在這裡。沒有 Claude Code 的工具，另讀 `docs/跨工具做法.md`。舊文件寫「CLAUDE.md 第 N 節」「硬規則 N」「CLAUDE.md 規則 N」，指的都是本檔的同一節、同一號。

本 repo 是 kit 的公開發佈版 `pathology-slide-kit`：維護者在私人的工作版改好、跑過 `check_public.py` 後同步過來，兩邊的規則相同，差別只在代稱、遮蔽與授權。課程內容在兄弟 repo `pathology-slide-materials`（私人）。使用者就是授課教師。

他的本機記憶（例：Claude Code 的記憶檔）在雲端與其他工具都看不到。規則與裁決一律寫進 repo（本 repo 的 `docs/`、`style/guide/`，私人 repo 各課的 `CLAUDE.md`、`brief.md`、`_archive/handoff.md`）；各工具的本機記憶放摘要、repo 不能放的原話與指向，兩邊不一致時以 repo 為準。kit 的上一層資料夾若有 `AGENTS.md`（教師 Mac 上的工作區：本機環境、OneDrive 寫檔規則、禁用檔名），開工時也要讀。

## 1. 開工第一件事：確認環境與 repo

```bash
uname -s 2>/dev/null; echo "$OS"   # Darwin＝Mac；Linux＝雲端容器或其他 Linux；Windows 的 Git Bash 會印 Windows_NT
# PowerShell：$env:OS（Windows 是 Windows_NT）；或不分 shell：python -c "import os,platform; print(os.name, platform.system())"
cd "<kit>/scripts" && PYTHONIOENCODING=utf-8 python -c "import common; print(common.ROOT); print(common.find_materials())"
```

| | Windows 本機 | Mac 本機 | Linux（含雲端 session） |
|---|---|---|---|
| 安裝 | `setup/windows.md` | `setup/mac.md` | `bash setup/cloud-setup.sh`（要 root 或 sudo） |
| PDF 匯出 | `export_pdf.py`（PowerPoint） | `export_pdf.py`（LibreOffice＋PowerPoint 內建的微軟正黑體，斷行與 PowerPoint 相同；第一次先跑 `bash scripts/lo_fonts_mac.sh`，見 `setup/mac.md`）；要 PowerPoint 本身定稿才用 `bash scripts/ppt_pdf_mac.sh <課>/成品/<檔>.pptx`（第一次會跳授權） | 沒有 PowerPoint，用 LibreOffice（`soffice`）；`SLIDEKIT_PDF_ENGINE=auto｜powerpoint｜libreoffice` 可強制指定 |
| 換行量測字型 | 微軟正黑體 | PowerPoint for Mac 內建的微軟正黑體（gen_pptx 自動找） | Noto Sans CJK TC（PPTX 內仍指定微軟正黑體，交件前在 PowerPoint 看一次） |
| `python` 指令 | `python` | `python`（找不到用 `python3`） | `python`（找不到用 `python3`） |
| 工作流腳本檢查 | `node workflows/tools/check_workflows.js`（只用內建參數空跑 kit 的腳本；這次 args 的代理數上限照 `workflows/README.md` 的公式數） | 沒有 node：`osascript -l JavaScript workflows/tools/wf_check_mac.js <腳本> <args.json>`（語法、假代理空跑、代理數、每個代理的 effort） | 同 Windows |
| 編碼 | 一律 `PYTHONIOENCODING=utf-8`（Windows 不設會 cp950 報錯） | 同左 | 同左 |

其他公司的雲端代理（Copilot coding agent、Codex cloud、Cursor background agent 等）多半只看得到一個 repo：在那裡只改 kit 的程式與文件，不做課；環境設定腳本用 `bash setup/cloud-setup.sh`；細節見 `docs/跨工具做法.md` 第 6 節。

找不到私人 repo（`find_materials()` 回 None）時：本機就 `git clone` 到 kit 旁邊；雲端 session 要請使用者把 `pathology-slide-materials` 加進 session（雲端的 GitHub proxy 可能只放行加進 session 的 repo），或設 `SLIDEKIT_MATERIALS`。`find_materials()` 的順序：`SLIDEKIT_MATERIALS` → `<kit>/../pathology-slide-materials` → `<kit>/..`（若含 `courses/`）→ None。語料：`SLIDEKIT_CORPUS` → `<materials>/corpus` → `<kit>/style/corpus`。

**指令的固定寫法**（工作流代理的 prompt 裡也一樣）：

```bash
cd "<kit>/scripts" && SLIDEKIT_MATERIALS="<materials>" PYTHONIOENCODING=utf-8 python <script>.py --course <course> ...
```

只有讀課程設定的工具收 `--course`；哪些收、哪些不收、每支怎麼用，見 `scripts/README.md` 開頭（每支也都有 `--help`）。`<kit>`、`<materials>` 用絕對路徑（先 `pwd`、`ls` 確認實際位置）。課程資料夾＝`<materials>/courses/<course>`。

## 2. 依任務的讀法

每個任務都先讀 `docs/教師偏好與決策.md` 與 `style/guide/01_權威順序.md`，再照下表：

| 任務 | 讀 |
|---|---|
| 接手一門正在做的課 | 該課 `_archive/handoff.md` → 該課 `CLAUDE.md` → `brief.md` → `course.yaml`（課程指引檔名叫 CLAUDE.md，內容對所有工具都適用，自己打開讀） |
| 雙引擎協作做課（2026-12-09 起的分工：研究、講法規格、講述大綱〔張序〕、要圖單與寫作單、核對、量版面、整講通讀、組裝算圖標籤與放雲端由我們這一邊做；另一個引擎〔Antigravity／Gemini〕照要圖單畫沒有字的母圖、照講述大綱與寫作單寫每一張的句子、教師說這一版可以用以後寫教師參考手冊、看算圖以後的頁面檢討視覺設計） | 本檔硬規則 17、23、24、25 → `docs/雙引擎協作工作流.md`（步驟、交接的檔、兩邊怎麼往來）→ `docs/講法與寫法規格.md` → 範本 `templates/lecture_outline.template.md`（講述大綱）、`templates/figure_request.template.md`（要圖單）、`templates/writing_order.template.md`（寫作單）、`templates/exchange_log.template.md`（往來紀錄）→ `docs/多session做法.md` → 工具 `workflows/lecture-outline.js`、`workflows/lecture-verify.js`、`scripts/make_gemini_handoff.py`、`workflows/gemini_stage23.py`（另一個引擎那一邊）、`scripts/debg_schematic.py` |
| 一門課分好幾個 session 做 | `docs/多session做法.md`（四個階段，一個階段一個 session）、範本 `templates/handoff.template.md` |
| 做新教案 | `docs/SOP_新教案流程.md` → `style/guide/00_README.md` 任務 A → 該課的 `CLAUDE.md`、`brief.md`、`course.yaml` |
| 在他的 deck 上改版、衍生給另一班 | `00_README.md` 任務 B → `30_結構/38_課別差異.md` |
| 回灌他親手改過的稿 | `00_README.md` 任務 C → `40_範例/42_改稿前後對照.md`（EDIT-42）→ SOP 第 11 步 |
| 交付前檢查 | `00_README.md` 任務 D → `50_檢查/52_交付前檢查清單.md` |
| 講台教師參考手冊 HTML（大堂課每一講都要有；教師說這一版可以用以後才寫，另一個引擎先寫、我們核對以後產檔） | 本檔硬規則 24 → `docs/雙引擎協作工作流.md` 第 4 節（第二趟）→ `docs/SOP_新教案流程.md` 第 10 步 → `scripts/README.md`（`html_manual.py`） |
| 投影片上的句子（每一講：另一個引擎照寫作單先寫，我們核對事實與版面、只改錯的字；沒有教師自己搬的重寫包） | 本檔硬規則 17、25、第 4.5b 節 → `docs/雙引擎協作工作流.md` → `docs/SOP_新教案流程.md` 第 9b 步 → `scripts/README.md`「另一個引擎寫句子、我們核對」（`rewrite_pack.py` 只留給舊課與我們臨時加寫的張） |
| 中醫系講義（中醫師國考、融合中醫的對照） | 本檔硬規則 19、第 4.5c 節 → `docs/中醫系講義流程.md` → `scripts/README.md`「中醫系講義」、`workflows/README.md`（`tcm-fusion-research`） |
| 只改一張、一句或一個標題 | `00_README.md` 任務 E |
| 改工具、檢查器、rules.yaml | `scripts/README.md`、`00_README.md` 任務 F |
| 跑或續跑工作流 | 本檔第 4 節、`workflows/README.md`、`docs/lessons_learned.md` |
| 雲端 session、費用 | `docs/cloud_session_教學.md`（第 9 節是費用與額度） |

誰說了算：

**說明檔的先後**（不採用「越靠近目前資料夾的檔越優先」）：
1. 教師在對話裡當次的指示（通用的當場寫進 repo）。
2. 本檔的硬規則（事實、隱私、UTF-8、不手改 PPTX 等），課程不能改。
3. 有日期的教師裁決：適用所有課的在 `docs/教師偏好與決策.md` 第 4 節，單課的在該課 `brief.md`；同一件事以較新的為準，單課明令只管那門課；已交件的課要不要照新的全課裁決重做，先問教師（教師偏好第 4 節各條寫了適用範圍）。
4. 風格指南（指南內的衝突照 `01_權威順序.md`）；指南還沒改到的地方以教師偏好第 4 節為準。指南以外的舊說法（舊 ENT 專案 CLAUDE.md 的「硬規則 v3」、舊記憶檔、v0 rules.yaml）排在指南之後。
5. 課程 `CLAUDE.md`、handoff、私人 repo `AGENTS.md` 的做法說明；和 kit 不一致時以 kit 為準，並在那門課的下一個 session 改掉。
6. 工作區 `AGENTS.md`（教師 Mac 上 kit 的上一層）只管那台 Mac 的環境與 OneDrive，這兩件事以它為準。

各工具的入口檔（`CLAUDE.md`、`GEMINI.md`、`.github/copilot-instructions.md`）與全域設定只放工具附註，和 `AGENTS.md` 不一致時以 `AGENTS.md` 為準；記憶與 repo 不一致時以 repo 為準。
- 事實以 Robbins 11e 為準（硬規則 1）。
- 指南裡寫的「CLAUDE.md」若指「硬規則 v3」「國考題節」，指的是舊 ENT 專案的 CLAUDE.md，不是本 repo 的檔。

## 3. 硬規則

1. **事實以 Robbins 11e 為唯一正典。** 每一句都要對得到事實帳（facts_R.json）或已查核的文獻（facts_X.json）。文獻只補充、句內或標題括號附出處、不得蓋過 Robbins。Robbins、文獻、老師舊投影片三者衝突時，選一個做法做進成品，並列進「待教師裁決清單」；不靜默改，也不靜默沿用。Robbins 和新文獻（指引、新分類）不同時依系別（`docs/教師偏好與決策.md` 第 4 節）：醫學系的課在投影片上並列兩者、各附出處，讓學生做文獻評析（2026-10-30「講義上同時列教科書與文獻」）；牙醫系等非醫學系的課直接照 Robbins，文獻的不同說法不上投影片（2026-10-31「文獻評析只對醫學系」）；兩種都仍列進待教師裁決清單。Robbins 自己前後不一（正文、表、KEY CONCEPTS、圖說的數字或說法不同）時，投影片上照正文寫一句，不並陳、句子裡不放頁碼；兩處各怎麼寫、各在哪一頁，寫進教師參考手冊的那一張（一小段「課本前後不一」，兩處各附頁碼；硬規則 24），手冊寫好以前列在待教師裁決清單與參考資料，實驗講義（不做手冊）只列在清單（2026-12-09 教師：「我覺得課本前後不一寫在手冊」；沿革：2026-10-31 他說「robbins前後不一的要前後並陳」，那時的做法是上投影片的那件事前後並陳、各附頁碼、不替學生挑一個，12-09 改成現在的做法）；明顯的印刷錯誤照正確寫法、不照抄。他的錯字照 `24_術語與中英對照.md` TERM-18 處理。
2. **不寫 LLM 語。** 全形雙破折號（U+2014 連寫兩個）、套語（值得注意的是、讓我們、總而言之、扮演…角色、關鍵在於、不僅…更…）、舞台指示、打氣句、戲劇化第二人稱、貫穿全套的比喻一律不寫。他自己的「其實」「不是 X，而是 Y」「因此」「=>」照用（份量見指南 23、25）。清單以 `20_文字/23_禁用語與LLM語.md` 為準。**句子照他自己投影片的文法寫**（2026-11-12 明令，`docs/教師偏好與決策.md` 第 4 節的十點、`22_條列與句型.md` BUL-39）：先講現象再用「稱為」命名、寫有主詞有動詞的完整句子、因果用「因為／所以／因此／造成」寫出來、不用擬人或俚俗的動詞（短命、關起來、救不了、壓得住…）、標題不自創比喻也不掛口號或問句尾、加頻率與推測語；每一張的標題、條列、表格、流程圖的字都要照查，只加「其實」這類記號不算。投影片上的句子由另一個引擎（Gemini）照我們的寫作單先寫、我們核對（硬規則 17；2026-11-21 起是請它重寫，2026-12-09 起改成它先寫）；我們自己寫的字仍照本條寫：講述大綱與寫作單裡「這一張講哪一件事」「怎麼接」的說明（對方才讀得懂每一張要教什麼）、來不及等它或教師臨時加寫的張、核對時換回的字；凡是我們寫、會上投影片的字都算。
3. **字級、中英對照、國考題版式照該課的明令。** 課程有明令（例：immune 的標題 36、內文 28、學生要讀的字 ≥20、出處 14）就照做，寫在該課 course.yaml（`sizes`、`bilingual`、`decks.<deck>.quiz_style`）與 brief.md；不要把某一課的明令套到別的課。兩條適用所有課（`docs/教師偏好與決策.md` 第 4 節）：**每一張的專有名詞都寫「中文(English)」**（2026-10-14；文字、圖上的標籤、表格、流程圖都一樣；course.yaml 一律寫 `bilingual: per_slide`；放不下就拆張，不拿掉英文）；新做的大堂課沒有字級明令時，**內文 24–35pt 依版型選、表格與標籤 24、只有出處行可以更小**（2026-10-14 晚）；**2026-11-24 起新課的預設是重設計版的版面、字大一號**（教師「之後的課都以這個版面的大一號字版本為default」：內文 28、表格 26〔放不下 24〕、標籤 24、出處 16，加上行距、色票、表格與流程圖的樣式；整組在 `templates/course.template.yaml`，緣由在 `docs/教師偏好與決策.md` 第 4 節）；**2026-11-26 起新課的預設再加上 slate 設計**（教師看了 Gemini 給中乙腎臟一的視覺設計與照它做的草稿：「以後把這組設計當成default」「根據這個設計思維重新整理整個slidekit的設計吧」：底色、深板岩色的字、深色表頭的表格、流程圖的卡片與膠囊、承上頁的標示、三種新排法；字級與行距不變；設計的想法、色票與每種元件的用法在 `docs/設計系統.md`）；**實驗講義也是**（教師同日「把以後的實驗講義都改成這個mode」）：`gen_lab_pptx.py` 的版面與字級是 rd 模式的（說明句 24pt、背景張 28pt），2026-11-26 起預設是同一組幾何、換成 slate 色票與表格的 `slate` 模式；2026-11-24 到 11-26 之間產的講義要原樣重產用 `--style rd`，更早的用 `--style classic`。
4. **一張講一個主題，但不要單句張；內容要有深度、統整、連貫。** 2026-10-14 教師看完 uro-a3 毛胚後明令（`docs/教師偏好與決策.md` 第 4 節）：他舊 deck 的單句大字張是他唯一不喜歡的舊風格；每張內容張要有一個以上的重點（封面、分隔張、國考題張除外），照 Robbins 補深度、加比較表與銜接，版面比他的原檔精緻。深度不是把文獻細節搬上投影片（2026-10-20）：例數、試驗期別、體外或小鼠、作者推測放講稿，統整表字要少、語調要像上課講話。真的放不下才拆同標題連張；不做學習目標、大綱、總結、謝謝張；不產「圖片待補」佔位張或佔位框，缺圖寫 `<!-- img_wanted: … -->` 進待補圖清單。
5. **只改來源檔，不手改 PPTX。** 來源檔：`sources/*-pool.md`、`*-script.md`、`sources/decks/*.md`、`course.yaml`、`glossary.md`。藍圖與撰寫 JSON 被審查修改超越後，不要再拿它們重跑 `assemble.py`（會蓋掉 pool.md）。
6. **不覆蓋老師親手改過的檔。** 他改過的 PPTX 要先用 `dump_pptx.py`＋`diff_decks.py` 回灌 pool.md，才能重產；產檔前看 `成品/` 有沒有同名檔（gen_pptx 覆寫既有檔時會印「[注意] 覆寫既有檔」），有就換日期或用 `--name`。只是確認環境時用 `--name _smoketest`。
7. **綠燈不算數。** `check_deck.py`、`style_check.py` 全過之後，還要出逐張 PNG（`export_pdf.py`，Mac 也一樣），跑 `check_render.py` 量實排（框架圖格子溢出、兩段字互壓），再一張一張看溢出、孤字、行首標點、被壓小的圖。估算「放得下」的改法要渲染過才算完成。
8. **工作流的每個代理都寫死模型與強度。** 用 Claude 時一律 `model: 'opus'`，反駁與複查也一樣，不換成比 opus 更貴的型號（教師採用的第 2 條上限；lung 的費用失控在用更貴的型號跑多輪反駁）。例外（教師 2026-11-12）：主 session 用比 opus 高一級的模型時，由它決定工作流的哪個部分也用高一級的模型，判準與目前的分法在 `workflows/README.md`「角色與模型」（規劃〔講述大綱〕、整講的把關〔整講通讀〕，每講兩三個代理；2026-12-09 以前還有整講的文法改寫，句子改由另一個引擎先寫以後不再有這個角色，硬規則 17），報價時逐個列出並寫進該課 `brief.md`；反駁與複查仍一律 opus。主 session 不是高一級的模型時，沒有教師當次的選擇就一律 opus。每個代理明寫 effort：不寫會繼承主 session 當時的強度（2026-10-14 實測繼承到 medium）；各角色用哪一級照 `workflows/README.md`「角色與強度」。用其他公司的工具時，整個階段固定用該家一個主力的推理模型（不用標價更高的頂級型號，反駁與複查也一樣），強度照第 4.0 節的表；交付說明寫出用了什麼模型與設定。同一個階段用同一個工具，要換在階段的邊界換，寫進 handoff（2026-10-14 整理文件時加的，不是教師的上限）；雙引擎的課照硬規則 17、25 的分工，兩個引擎在同一個階段裡交替，誰哪一天交了什麼記在那一講的往來紀錄。
9. **做過的步驟不重做。** 續跑一律靠 DONE 表（`args.done = {label: 輸出檔路徑}`，列在裡面的代理直接沿用舊檔；Claude Code 的 `resumeFromRunId` 見 `CLAUDE.md`）；journal、當次 args 與 DONE 表存在 `<課程資料夾>/_archive/journals/`，重建用 `workflows/tools/done_from_journal.py`（journal 不見時加 `--scan`）。沒有 Workflow 工具時，輸出檔已存在且完整就跳過，DONE 表照 `docs/跨工具做法.md` 第 3 節手寫。
10. **額度保護與開跑前報價。** 任何代理回傳 null（多半是額度用完；沒有 Workflow 工具時，子代理失敗、沒寫出輸出檔、工具回報額度或速率限制，都照 null 處理）就停止派新代理，把完成清單寫成 DONE 表存檔，告訴使用者停在哪裡；額度或時間快用完時停在一個步驟的邊界，不要自行重試。每個工作流開跑前先數出代理數上限（Mac 用 `wf_check_mac.js` 帶這次的 args 空跑；其他環境照 `workflows/README.md` 的公式，沒有 Workflow 工具就列角色表），照上限報代理數、每個角色的強度、約略費用與時間（`workflows/README.md`「代理數與費用」），使用者說好才跑；沒有他同意不自動續跑長工作流。
11. **文字檔一律 UTF-8、LF 換行。** 兩個 repo 根目錄都有 `.gitattributes`（`eol=lf`）；工作流腳本含 `\r` 會被拒絕；Python 在 Windows 寫檔要 `newline="\n"`。長 heredoc（約 100 行以上）在 Windows 的 shell 可能被截斷，反斜線也可能被改寫：大檔先存成檔再執行。
12. **公開與私人的分界。** Robbins 頁圖、切圖、OCR、事實帳、老師與他人的投影片、語料、成品只放私人 repo；kit 不放任何課程內容、個人聯絡方式、教學評量資料或本機絕對路徑。第三人（同事）在公開文件一律用代稱（同事甲、同事乙；對照表只在私人 repo 的 `corpus/pseudonyms.tsv`），他人投影片的引句換成〔他人投影片引句，公開版省略；完整版在私人素材庫 style_evidence〕。**每次 commit 到 kit 前跑 `python check_public.py`，FAIL 要是 0**（它讀私人 repo 的代稱表與他人段落表，所以要在兩個 repo 都在的環境跑）。
13. **修稿取捨順序**：事實 ＞ 術語 ＞ 版面 ＞ 文風；圖片與國考題的修正讓位（`01_權威順序.md` AUTH-07）。
14. **Traditional Chinese（台灣用語）**：投影片、講稿、文件都用繁體中文；dysplasia 寫「分化不良」。
15. **示意圖：影像模型只產沒有字的母圖，標籤由做投影片的代理（或人）加。** Runway 或其他影像模型出母圖；設計標籤位置與引線，用 `scripts/label_image.py` 以微軟正黑體疊上中英對照標籤（至少 24pt）；不讓模型寫字（教師 2026-10-14 明令：「字最清晰」，`docs/教師偏好與決策.md` 第 4 節）。**我們寫的字不燒進圖**（2026-11-12 明令：「流程圖跟圖表盡量用powerpoint可編輯的排版」）：流程圖在素材池寫 `<!-- flow: 規格.json#圖名 -->`，由 gen_pptx 畫成 PowerPoint 原生的框、箭頭與文字方塊（`scripts/flow_shapes.py`），框架圖與表格也用原生圖形，教師要能在 PowerPoint 直接改字；示意圖（影像模型的母圖、程式畫的圖）上的標籤出兩版（2026-11-12）：同一份 `label_image.py` 的規格，素材池加一行 `<!-- labels: 規格.json -->`，gen_pptx 就放沒有字的圖、把標籤畫成文字方塊與指線（`scripts/label_shapes.py`），圖版留給 HTML 版；圖檔只留給照片、截圖、教科書原圖與他的舊圖，`draw_flow.py` 的 PNG 只給 HTML 版用。
16. **反駁與複查有上限**（教師 2026-10-14 採用）。反駁只做一輪：每份批評檔 2 位反駁者（不是每條意見各派一組）。兩位都推翻就丟，一推一留由修訂者回原始資料查過再決定；不反駁反駁者。只有「找新問題」的複查可以重來，最多 2 輪，第 2 輪只看第 1 輪改過的張；第 1 輪沒有事實問題就不跑第 2 輪。理由與實測見 `workflows/README.md`「反駁與複查的上限」。審查（`lecture-review.js`）的第 2 輪也算這裡的第 2 輪：要跑時只跑問題多的面向，另外報價。審查非事實面向減成 1 位是舊有的省錢選項，不屬於上限（那 1 位推翻就丟；用時報價寫明）。 **不重複審查**（2026-10-15）：審查前先列已查過的面向與之後的改動，只跑有變或需新證據的（例：充實後只跑版面、圖片）；`workflows/README.md` 上限第 5 條。
17. **投影片上的句子由另一個引擎（Antigravity／Gemini）在我們排的講述大綱上先寫，我們核對事實與版面、只改錯的字；不再有教師自己搬的重寫包（2026-11-21 定為必備流程；2026-12-09 照新分工改寫，條號不變）。** 沿革：教師 2026-11-21：「請把這個gemini後處理流程列為slidekit的必備流程」。他喜歡 Gemini 寫中文的方式（「我是喜歡gemini的語法的」「實質上是用gemini的話重寫」）。11-21 到 12-08 的做法是我們先寫句子、出重寫包、教師自己拿去 Gemini 跑、回覆回來我們做後處理。2026-12-09 他把這件事併進雙引擎的分工：主 session 問重寫包要不要改走 Antigravity、教師手冊誰寫，他回：「1. 既然用antigravity就沒有所謂重寫包了 2. 我還是想要gemini的文法 所以他先寫 你再核對」；主 session 再問投影片上的句子是不是也「它先寫、我們核對」，他回「甲」（就是：是）。他要 Gemini 的文法這件事沒有變；變的是誰先寫、怎麼交接。步驟與交接的檔在 `docs/雙引擎協作工作流.md`，緣由在 `docs/教師偏好與決策.md` 第 4 節。
    - **誰寫什麼**：每一張的標題、條列、表格、流程圖每一格的字、圖的說明句，由另一個引擎照我們的講述大綱與寫作單寫，用它自己的文法；流程圖每一格與箭頭上的字、矩陣每一格的字寫在各節的 `sec<N>_cells.md`（一格一行），由我們用 `scripts/fill_cells.py` 填進規格（2026-12-09 起試行）。它不排張序，不為了版型輪替或張數調動內容；版型由講述大綱定，它覺得該換可以寫在回條（硬規則 25）。我們不先寫一版草稿句給它改（它會順著我們的句型填字）。封面、分隔張、國考題張（照題庫逐字）、教師自己的句子（寫作單標「照抄」的行）不給它寫。
    - **交給它的**：講述大綱、寫作單（每一張：講哪一件事、從上一張怎麼接、版型與行數上限、配的圖或截圖、對應的事實、教師或課本的特別交代）、事實的中文摘要與英文術語、用語表、講法與寫法的規格（`docs/講法與寫法規格.md`）。不放教科書的英文原句與引句、頁圖、PDF、學生資料與任何私人語料；上課的逐字稿與錄音不給它，只給我們整理過的講法規格。交出去以前用 `scripts/make_gemini_handoff.py` 打包並掃一次（沿用 `rewrite_pack.py` 的掃描規則：連續 10 個以上英文字、或「」裡引英文的行就是 RED）。兩邊之間沒有直接的管道：每一趟由教師貼一行給它，我們不替他呼叫別家的服務。
    - **它交回以後（核對）**：各節的句子檔先跑 `check_written.py` 與 `style_check.py` → 逐張拿它的句子對事實帳與截圖（數字、頁碼、程度詞、時態、誰對誰）→ **事實錯的只改錯的那幾個字**，逐條記下來（張號、原句、改成什麼、依據）→ 量版面：放不下就拆張、句子照搬，不替它壓字或改寫（硬規則 25）→ 壓成半句、文言單字或生造語的張列出來退回，請它自己改；退件寫明哪一張、哪裡不對、要改成怎樣，最多再要一次，還是不行才由我們改，並在給教師的清單註明是我們改的 → 整講通讀 → 組裝、算圖、逐張看。**不由我們改寫句子，也不把它的句子改回「教師的句型」。**
    - **交件**：待教師裁決清單開頭寫明：這一版的句子是誰寫的、我們改過字的張（張號、原句、改成什麼、為什麼）、照抄了哪幾行、它用了哪些我們的檢查會擋的詞、它在回條提的事（放不下建議拆的張、它覺得大綱講不通的地方、課本前後不一）。`style_check.py` 裡「LLM 語」那一類的 RED（它用的連接詞）不自己改，列給教師決定；中英對照、符號等其他 RED 仍要修到 0。
    - **來不及等它的時候**：草稿可以先交（圖用示意圖位；還沒有句子的張由我們照硬規則 2 寫），交件說明寫明哪幾張的句子是我們寫的、還沒有經過另一個引擎；不可以當作流程走完。它交回以後，那幾張照上面的做法換成它的句子，交下一版。
    - **`scripts/rewrite_pack.py` 留著，不再是每一講的步驟**：只在兩種時候當提示檔用：(1) 舊課（句子是我們寫的）要請它順過；(2) 我們自己臨時加寫的張（教師當場要加一節、來不及走寫作單）要請它順過，用 `make --only <張號>`。出包、掃描與套回的檢查（`apply`）照舊：包裡請它整張重寫、附研究資料，只鎖底線（每張的重點、數字與頁碼、專有名詞的中英文、肯定的程度、上色、照抄的行、表格形狀、長度上限）；出包到套回之間不改那幾張的來源檔；只把跑掉的那幾個字換回事實帳的說法；超長或漏東西的張用退回包請它自己修。流程圖改善包（`scripts/flow_pack.py`，2026-11-26）也只留給舊課：新的講，流程圖每一格與箭頭上的字由它寫在 `sec<N>_cells.md`（寫作單列出每一格的代號與上限），我們用 `scripts/fill_cells.py` 填進規格；格子的結構與排法由我們照硬規則 22 定。
    - **不請它排張序或做投影片**（教師 2026-11-24：「gemini重設計包目前還不行 先用gemini重寫包就好了」；2026-12-03 它自己排張序、組裝的兩份講義，教師說「我根本講不下去」）。11-24 同一句他說「但這個重設計版版面我倒是還滿中意的」：那個版面做成 `gen_pptx.py` 的開關（`scripts/README.md`「版面設計開關」），沒開的課照舊；同一天他說「之後的課都以這個版面的大一號字版本為default」，新課的課程範本已經開好（硬規則 3）。緣由在 `docs/教師偏好與決策.md` 第 4 節。2026-11-26 他採用了 Gemini 隨流程圖改善包給的視覺設計當新課的預設（硬規則 3）：採用的是樣式與排法，做成我們自己的程式開關。2026-12-09 起它另有一件事是檢討視覺設計（「喔antigravity還有一個任務是檢討視覺設計」）：它看我們算圖以後的頁面、寫建議，動手改版面與設計系統的是我們（`docs/設計系統.md` 第 9 節）。
    - 教師對某一講的回答只管那一講：它用的連接詞留不留（舊課用重寫包時還有：它改的標題要不要還原、Robbins 前後並陳的句子要不要拿掉；2026-12-09 起新的講不在投影片上並陳，硬規則 1），每一講都列出來問。2026-11-21 他對第一次套用的那一講回「留 不還原 不拿掉 但不當成凡例」，所以這三件不寫成通則、檢查規則也不改；他說留的那幾處逐處寫進該課 `course.yaml` 的 `style_allow`（`style_check.py` 才會放行），別的張與別的講照常檢查。
18. **交出去的檔不放備忘稿（PowerPoint 的講者備註欄；kit 的舊文件叫「備註」）。** 教師 2026-11-21：「備忘稿全清掉 我不用那個東西 也不要讓學生看到」。所有課、所有種類的檔都一樣（大堂課、實驗講義、補充教材、考題）。緣由在 `docs/教師偏好與決策.md` 第 8 節。
    - **產檔**：`gen_pptx.py`、`gen_lab_pptx.py`、`to_claude_slides.py` 預設不寫備忘稿，HTML 版本來就沒有；課程自己寫的產檔程式也不可以寫。`check_deck.py` 看到備忘稿有字就 RED；不經 `check_deck.py` 的檔（實驗講義、課程自己產的檔）交件前跑 `python strip_notes.py --check <檔>`。
    - **原本放在備忘稿的東西**：要給學生看的寫上投影片；給教師看的（待他決定的事、截圖要拍的倍率與視野、來源說明）寫進待教師裁決清單或另一份清單（實驗講義用 `gen_lab_pptx.py --src-list`），不寫進 PPTX。講稿檔（`*-script.md`）與移下投影片的細節還是來源檔：事實的依據、寫作單的事實摘要（舊課是重寫包的研究資料）從那裡來，只是不再放進交出去的檔。
    - **已經有備忘稿的檔**（2026-11-21 以前產的、教師自己改過的定稿）：`python strip_notes.py <來源.pptx> --out <新檔.pptx>` 清掉另存；它只拿掉備忘稿頁，其他零件逐位元不變。不覆寫原檔，新檔照交件規則用新檔名；他自己的檔要不要清、清哪幾份由他說。
    - `course.yaml` 的 `speaker_notes: true` 是給別的老師用這套工具時的選項（照舊把講稿放進備忘稿）；這位教師的課不寫。
    - **參考資料另交 markdown 與講台教師參考手冊 HTML**（2026-11-21 晚：「未來所有教案都不要備忘稿 不要讓學生看到這種東西喔 參考資料寫markdown給我」；2026-11-28 晚追加講台翻頁 HTML 見硬規則 24）：每張背後的出處、移下投影片的細節、文獻和 Robbins 不同的地方，寫成備查的 `成品/參考資料_<deck>.md`（交件檔名 `參考資料_<講題>_草稿N.md`），並必交一份不附原投影片圖、西醫與中醫／國考逐張約 600 字的翻頁式 `成品/教師參考手冊_<deck>.html`（硬規則 24；2026-12-09 起在教師說這一版可以用以後才寫、寫好補交）。PPTX、投影片 HTML 也不放任何給自己看的字（內部編號、待辦、寫給他的話）。給他看的清單與參考資料用我們自己的話寫清楚即可，不必請另一個引擎重寫。
19. **每一講的張數、國考題數與節數（鐵律）。** 教師 2026-11-22：「把110 國考15-18 兩小時的課三節 三小時的課四節 寫進鐵律」。所有課的大堂課都照做；國考複習（整講都是題目）與實驗講義不在內，要套用先問他。張數是上限，不是目標，也不是把主題壓縮的理由：放不下時整個主題拿掉、列進待教師裁決清單，不要把主題壓成只剩結論的一兩張（教師 2026-11-27：「寧可刪主題，也不要壓縮」）。緣由與原話在 `docs/教師偏好與決策.md` 第 4 節。
    - **上限：兩小時的課 110 張、三小時的課 150 張**（2026-11-22「三小時可以到150」）：封面、分隔張、國考題張都算。放不下就把次要的內容移到參考資料，不拆成兩個檔。
    - **國考題每講 15–18 題**：各節大致平均，就近放在教那件事的張後面。用這個班要考的國考：醫學系醫師(一)病理學段、牙醫系牙醫師、**中醫系（B 班）的講義一律用中醫師國考**（2026-11-22「設法找中醫國考來填」「未來的中醫講義也都用中醫國考 寫進規則」；題庫 `question_banks/中醫師/`，六科全收；取代風格指南 EXAM-23「B 班不放醫師國考題」裡「B 班不放國考題」的部分，B 班仍然不放醫師國考題）。中醫師國考沒有病理學科：題庫六科全建，挑題只從中醫臨床醫學(一)～(四)、題目裡有西醫病名、檢查或手術的題（2026-11-22「改放中醫臨床醫學裡和西醫病理有關的題」），照器官或臨床表現放在教那件事的張後面（「不會有病理題 你要用器官去關聯」），題下那一行用我們的話把題目接回這一講、附 Robbins 頁碼。中醫的對照要**融合進原來的講義、少而精、不佔正課**（2026-11-22「我要的是融合進原內容且符合張數跟時間限制 不是另外教中醫喔」「融合部分要少但精 不要耽誤到正課內容」）：幾張融合張（方劑與關鍵組成 → 證型 → 西醫病理的對照表，素材池寫 `<!-- fuse: yes -->`，不算有圖率）、原來的張只在非加不可的地方加一行、國考題下面那一行寫三方對照；不另外做一套教中醫的投影片。教師可以為融合放寬那一講的上限（2026-11-22 中乙泌尿 L1：「可以因為融合的關係放寬到115」「35x3 三節」），寫在 `course.yaml` 的 `decks.<deck>.cap`（附原話），`check_deck.py` 照它查。有症狀、舌、脈的方劑題，題目後面接一張辨證路徑（2026-11-22「(a)臨床疾病 => (b)證型 => (c)方劑」「證型的話你必須要是症狀=>望診=>脈診=>證型，類似history => PE => impression」「主內容就好」）：流程圖規格 `kind: stages`，做法見 `docs/中醫系講義流程.md` 3.8；研究裡的證型分布、病機推論不算這條路。融合的字也要經過 Gemini，而且不只融合、整講也要重寫（2026-11-22「給gemini那個不只融合還要重寫喔」）：2026-12-09 起整講的句子本來就由另一個引擎先寫（硬規則 17），融合的素材（融合對照表裡那幾張的事實與出處）寫進那幾張的寫作單，由它連同整講一起寫；舊課才用 `rewrite_pack.py make --fuse <融合表> --rewrite` 出重寫融合包（`scripts/README.md`）。同一天看了第一版的融合，他又說「我覺得中醫融到10張試試看」「我覺得你要用模型能力發揮一點想像力 想像一下有那些疾病可以對應到證型」：要把這一講的每個病都想一遍會被辨成哪一證；看了照這樣做的版本，他又說「都換換 多查一些文獻 然後重做融合包 32 64 109的加一行都不對證 請拿掉」：放上投影片的證型要有出處（證型分布或證候要素的研究、共識、綜述、教材、國考），病機（例：正虛邪戀）、八綱（例：陰證陽證）或我們自己的類比都不算；10 張是那一講的「試試看」，別講的份量列清單問他。國考題庫與挑題、深度研究、融合張與加一行、版面限制、融合包、教師手冊的做法見 `docs/中醫系講義流程.md`。題目多時先拿掉和別題考同一件事的、答案就寫在標題的；拿掉的題與找不到 15 題的講次都列進待教師裁決清單。取代 2026-10-30 rs-a1 的「國考題全部嵌入、多多益善、每講上限 130」與 EXAM-01 的「每套 0–7 題」。
    - **節數**：兩小時的課分三節、三小時的課分四節（2026-11-22：「我想要兩小時的課每上30分鐘休息十分鐘 上三節」）。所有兩小時的課都是三節、三小時的課都是四節。每節第一張是分隔張，各節的內容張大致相等；**分節不另外標示**（分隔張上不寫「休息」「第幾節」，也不加休息張；2026-11-22「分割不用特別註明」；gen_pptx 換節的分隔張預設不印「第N節」，`course.yaml` 的 `layout.divider_section_label: true` 才印）；`course.yaml` 的 `decks.<deck>` 寫 `hours: 2`（或 3）、`sections: 3`（或 4）、`per_section` 約 `[28, 42]`。他約 100 分鐘認真講約 74 張內容張（30 分鐘約 22 張），超過時列可以先跳過的候選，不自己刪。
    - `check_deck.py` 會查：超過上限（`hours: 3` 是 150，其他 110）RED；國考題多於 18 RED、少於 15 WARN；寫了 `hours` 而節數不對 RED，沒寫 `hours` WARN。
20. **圖的出處只寫版權物與期刊；封面致謝只在真的用到同事的圖時才寫（鐵律）。** 教師 2026-11-22：「runway示意圖跟自有切片圖不用附註來源 只有來自版權物或是期刊的東西才要引用 然後expertpath本來就有浮水印了 既然已經沒有〔同事甲〕的圖 就不用感謝他了」，同一晚又說「這些圖的原則都寫進鐵則」。所有課都照做；緣由在 `docs/教師偏好與決策.md` 第 4 節。
    - **不寫出處**：Runway（或其他影像模型）的示意圖、我們用程式畫的流程圖與示意圖（原生圖形或 PNG）、本科教學片的截圖（自有切片）、ExpertPath 的圖（圖上已經有浮水印）。這些圖的 IMG 行與 `<!-- flow: -->` 行不寫「出處：」；依據（教科書頁碼、Runway 母圖名、ExpertPath）照樣記在 IMG 的「內容：」與 `<!-- robbins: -->`，只是不上投影片。
    - **要寫出處**：教科書的圖（Robbins 等，含教師從教科書裁的圖）、期刊的圖與資料、他人的著作、要求署名的開放授權圖（Wikimedia、OpenStax 等）。寫法照 `style/guide/10_版面/16_出處與引用格式.md`。
    - **照教科書的圖改畫的流程圖或示意圖**要不要寫出處，教師還沒說（2026-11-22 在 rs-a1 的清單問了）；回答之前不寫，回答以後改這一條。
    - **封面致謝**：投影片上真的用了同事的圖，才在封面主標下加一行致謝；圖都換掉了就拿掉。
    - `check_deck.py` 會查：出處行寫了 Runway 或 ExpertPath RED；出處行有「繪製」（我們畫的圖）WARN；封面有「感謝」WARN（確認投影片上真的有那位同事的圖）。
21. **不要 Claude 風的框框（鐵律）。** 教師 2026-11-22：「51跟65這種claude風框框看得很膩了 可以換換口味嗎(也寫進鐵則)」。所有課都照做；緣由在 `docs/教師偏好與決策.md` 第 4 節。
    - **不用**：淡色底、圓角、框裡置中一個大字（大數字或關鍵字）、下面一行小字的卡片，也就是儀表板式的數字卡；一排並列的同款卡片也一樣。
    - **改用**：`gen_pptx.py` 的 stats 版型（條列寫「數字｜說明」）已改成沒有框的數字欄：數字靠左、數字下一條細灰線、說明在線下，欄與欄之間一條直的細灰線，沒有底色、陰影、圓角；HTML 版（`to_claude_slides.py`、`html_deck.py`）同一個排法。其他要強調的數字寫進條列、表格（`<!-- tbl: style=clean -->`）或流程圖，不另外畫卡片。框只用白底細框（0.75–1.5pt 淺灰線）。流程圖的卡片、表格的深色表頭與隔列淡底不算這一條禁的卡片（2026-11-26 他選「流程圖卡片照 Gemini」，`docs/設計系統.md`）。
    - 課程自己寫的產檔程式、示意圖也照這一條；`check_deck.py` 沒有查。
22. **流程圖幾種排法輪流用、不編號、拆兩頁要重疊；括號裡的英文不變淡（通則）。** 教師 2026-11-25 看了照他給的設計參考做的樣張：「張數可以微微放寬 然後各種方式交替使用」「無論你用哪一種 都不要號碼!」「是叫你設計 不是叫你編1 2 3」「當你拆兩張的時候項目應該要有重疊 不然學生沒辦法記得之前發生什麼事」「樣張都很不錯 請寫進通則」，接著：「括號裡的英文拜託不要變淡」。所有課都照做；緣由在 `docs/教師偏好與決策.md` 第 4 節，寫法在 `scripts/README.md`「流程圖與表格的排法」。
    - **輪流、照形狀挑**：同一份講義的流程圖不要全部同一種。每張圖在規格寫 `"style"`：`timeline`｜`spine`｜`stack`｜`steps`｜`merge`｜`fork`，2026-11-26 起加 `cycle`（會回頭的惡性循環）｜`diamond`（一個原因經兩條路造成同一個結果）｜`sieve`（兩道關卡擋住同一個東西）（`scripts/flow_shapes.py`；哪一種形狀用哪一種見 `docs/設計系統.md` 第 4 節）。相鄰兩張不同種；同一個流程拆成兩頁時兩頁用同一種。該並列的不畫成一直線，該回頭的要有回頭的箭頭。
    - **不編號**：節點、卡片、膠囊上不放 1、2、3、①②③ 或「第 N 步」；別家模型的參考有編號也不照抄。
    - **說明寫成膠囊**，不拉到右邊窄欄（窄欄會把英文拆成兩行）；膠囊只寫「為什麼會走到下一步」，不重複格子裡的狀態；最後一格實心深色、白字，寫這一張標題要學生記住的那件事。一格只講一件事、最多兩行。
    - **拆兩頁要重疊**：一頁放不下或太擠的流程圖拆成兩頁，可以為此多幾張（仍在硬規則 19 的上限內）；第二頁從上一頁的最後一格開始，重畫一次（規格 `"carry": 1`；slate 設計是淡藍底、虛線框、右上角寫「承上頁」，之前是灰色）；兩頁放在一起。
    - **括號裡的英文不變淡**：「中文(English)」的英文和前後的字同色、同粗細，標題、條列、表格、流程圖都一樣。`course.yaml` 的 `layout.en_muted`（把括號裡的英文畫成淡灰）是給別的老師用這套工具時的選項，這位教師的課不寫。
    - **表格**：首欄是單一名詞時可以把英文換到下一行（`<!-- tbl: first=stack -->`），隔一張用一次，會讓表格放不下的張不用；放不下的表拆回兩張，不縮字。
    - 仍照硬規則 15（原生圖形、可以在 PowerPoint 改字）、硬規則 3（字 ≥24pt、每次都附英文）、硬規則 21（不做淡色底的數字卡）。把句子改寫成另一種結構（例：左右對照）是改內容，不算排法，要先問教師。
    - `check_deck.py` 沒有查；算圖時逐張看流程圖有沒有編號、相鄰兩張是不是同一種、拆頁有沒有重疊。
23. **版型照這一張要講的事選；非序列內容嚴禁畫成流程圖；獨立病種嚴禁畫合流箭頭；淡藍底色示意圖一律做外圍透明去背（2026-11-28 定案；2026-12-09 改寫版型與說明句的部分；所有課）。** 2026-12-03 教師看了照 11-28 版做的兩份講義：「整體投影片編排是不通順的，我根本講不下去，編排必須根據人類講話的習慣重整」「很多地方有為了限縮張數而把大量內容節錄成一張春秋筆法的可怕LLM文言文，我可不是左丘明啊」。這一條原來的兩句（非序列內容一律拿六種非流程圖的版型輪著用；`flash`、`table3`、`diagram` 的標題與上方的說明句各只能一行）是成因之一，已經拿掉，換成下面第 3 到第 8 點；禁假流程圖、禁跨病種合流、透明去背三段照舊。細則與範例在 `docs/雙引擎協作工作流.md` 第 6 節，改寫的經過在同檔第 9 節，句子的寫法在 `docs/講法與寫法規格.md`，緣由與原話在 `docs/教師偏好與決策.md` 第 4 節。
    - **禁假流程圖**：原生流程圖（`flow_shapes.py`）只用在真正具時間先後或因果推進的病程（一講約 4–6 張）。平行分類、解剖回流對比、年齡與腫瘤分佈、染色組合、鑑別診斷陷阱等非序列內容，畫成流程圖屬於嚴重設計錯誤；這類內容照下面「版型照這一張要講的事選」處理（去背的示意圖或解剖地圖、沒有箭頭的平行鑑別表、講過以後才放的矩陣、寫成完整句子的推演張）。
    - **禁跨病種錯誤合流**：兒童與成人的獨立疾病（例：良性青春期前型畸胎瘤 vs 惡性青春期後型畸胎瘤）必須用無箭頭平行對照表或左右獨立欄切開，嚴禁用 `diamond` 或 `merge` 箭頭合流到其中一邊的治療處置。
    - **版型照這一張要講的事選，不輪流、不湊數**：先決定這一張要講哪一件事（硬規則 25 的講述大綱），再挑放得下這件事的版型（有圖的 `left`、全寬圖 `flash`、表格 `table3`、矩陣 `diagram`、數據欄 `stats`、沒有圖的 `left`）。不為了「每兩三張換一種版型」調動張序或改變內容的形狀；不為了有圖率把沒有圖的內容做成矩陣或數據張（`check_deck.py` 的有圖率只是提醒，不足時照實寫進交件說明）。定義、臨床表現這類沒有圖可以配的內容，就用文字張，寫成三四句完整的句子。
    - **矩陣（`diagram`）只用在複習**：幾樣平行的東西都各自講過以後，才並排成矩陣讓學生對著記；每格寫一句有主詞、有動詞的完整短句，最多六格。不拿矩陣第一次介紹內容、下定義或講機轉。矩陣仍用白底細框（`light: "FFFFFF"`，硬規則 21）。比較表（`table3`）也排在那幾個病都講完以後。
    - **圖和講它的話放同一張**：機轉、分類、比較的說明放在看得到那張圖的同一張，圖講完才換張；「為什麼」的說明併進那張圖，或把圖也放上來，不拆成「圖在這一張、講它的字在另一張」。
    - **說明句寫一到兩個完整的句子**：圖、表格、矩陣上方的說明句，讀出來要是教師開口講的第一句話，不是摘要；不再限一行。有標籤的示意圖（`flash`＋`labels`）說明句最多兩行：標籤的字級固定、不跟著圖縮小，說明句多一行圖就小一號、標籤會互壓。放不下時把次要的那一句移到相鄰的張或參考資料，不壓成半句。
    - **數據張（`stats`）一張最多兩個數字，排在那個病講過以後**：其餘的數字寫進句子或移到參考資料。頂行的大字仍然不超過 6 個字元（多了實排會折行、壓到下面的說明），下面的說明寫成完整的句子。
    - **一張一個大場景，不要多格小圖擠一張**（教師 2026-12-05：「這種好幾張小圖擠在一起的狀況沒有人看得懂 寧可刪主題 也不可以把好幾張小圖擠在一起然後說明不清楚」）：示意圖一張畫一個場景、構造畫大；要比較就用比較表，各個病用自己那一張的照片。已經有的多格圖裁成一格放大、刪張，或改成文字張，同一講裡同類的張一起處理。兩型並排、本身就是一張圖的對照不算，但說明句要短，讓圖夠大。
    - **語法擴張不壓縮**：在 110／150 張上限內寫完整主詞動詞因果句與嚴謹平易近人的台灣醫學中文（適度帶入「其實」「不過」「反過來」「為什麼…？因為…」），禁用生造電報縮語與生硬翻譯腔。放不下時照硬規則 25 拆張或移出主題，不把句子削短。
    - **淡藍底示意圖透明去背**：`slate` 內容張底色為 `#F8FAFC`，所有素雅無字母圖（`*_M.png`）皆須經 `scripts/debg_schematic.py` 做邊界連通洪水去背轉為 `RGBA`（外圍 `alpha = 0`、標籤 JSON `"halo": false`，同時 100% 保留圖內封閉白色胞質、核周空暈與管腔），並將 HTML 專用 `*_標籤.png` 外框同步染為 `#F8FAFC`。去背、標籤的座標與合成由我們這一邊做（硬規則 15）；另一個引擎只交沒有字的母圖。
24. **大堂課每一講都要交 Mac 講台翻頁式「教師參考手冊 HTML」，在教師說這一版可以用以後才寫，由另一個引擎先寫、我們核對以後產檔：不附原投影片截圖、提高原文比例至 30%–40%、重點頁內嵌向量 SVG 示意圖、西醫與中醫／國考逐張全寫（2026-11-28 定案，2026-11-29 升級；2026-12-09 改什麼時候寫與誰寫，格式不變；所有大堂課必備）。** 教師 2026-11-28：「反正我為了轉檔一定會帶mac 不如mac放教師手冊!但字要大一點吧....且教師手冊必須連西醫都寫」「不是提詞200字 反而是參考資料600字才對 而且這網頁也不用附原投影片 請把必須寫這文件這件事情刻進slidekit規定」；2026-11-29 看完兩份手冊後補充：「兩個教師手冊(html)目前我覺得格式沒問題 不過想要原文比例高些 且希望有時候有示意圖」（選定：每張附 Robbins 11e 英文關鍵原句與中醫典籍原文、原文占 30%–40% 並改用自然英文術語；重點頁每講約 15–25 張內嵌深淺色自適應之向量 SVG 結構／機轉／鑑別簡圖）。緣由在 `docs/教師偏好與決策.md` 第 4、8 節，工具是 `scripts/html_manual.py`。
    - **用途與必交定位**：教師在講台上用 iPad（Notability）投影並畫星星／叉叉，旁邊擺 Mac 對照這份單檔翻頁網頁。所有大堂課每一講都要交，什麼時候寫照下一點（repo 內存 `成品/教師參考手冊_<deck>.html`，資料來源存 `_archive/build/manual_<deck>.json`；雲端交件檔名 `教師參考手冊(HTML)_<講題>_<YYYYMMDD>_草稿N.html`）。實驗講義不做（教師 2026-12-02：「教師手冊不用(只有實驗課不用)」）。
    - **什麼時候寫、誰寫（2026-12-09 改；手冊的格式不變）**：教師說這一版投影片可以用以後才寫，不再和投影片同步寫，也不在他看到投影片以前先寫；由另一個引擎先寫（各節一份 JSON），我們對事實帳與定稿核對以後產檔。教師 2026-12-09（主 session 問重寫包要不要改走 Antigravity、教師手冊誰寫）：「1. 既然用antigravity就沒有所謂重寫包了 2. 我還是想要gemini的文法 所以他先寫 你再核對」。原因：2026-12-03 那一講的手冊在他看到投影片以前就寫完 105 張；張序一重排，22 張對不上、約 50 張的字變了，整份等於要重寫。手冊又要和投影片逐張 1 對 1，先寫好的手冊反過來讓組裝的人不敢拆張、不敢移出主題，只好把句子削短（硬規則 25 要避免的事）。做法：(1) 每一版草稿的交件說明與待教師裁決清單開頭寫明「這一版還沒有教師參考手冊」，並問他這一版可不可以用；(2) 他說可以用（或直接說要手冊）以後，我們把那一版的張序與每張的字、事實的中文摘要、查核過的文獻交給另一個引擎（一講的第二趟，`docs/雙引擎協作工作流.md` 第 4 節），它照那一版逐張寫 JSON；(3) 我們核對：張號 1 對 1，每張對事實帳與定稿（數字、頁碼、程度詞），錯的只改錯的字並記進往來紀錄；教科書的英文原句不交給它，它在每張標要引的事實編號，由我們照編號從事實帳把原句與頁碼填進 `quotes`（`make_gemini_handoff.py --fill-quotes`），再跑 `html_manual.py --strict` 產檔、補交；(4) 之後投影片又改了張序或大改了字，改到的張跟著重寫，`html_manual.py` 缺張會報 RED；(5) 來不及寫就上課的講，交件說明照實寫，不可以當作這一條做完了。
    - **不附原投影片截圖，重點頁內嵌向量 SVG 簡圖（`< 650 KB` 單檔秒傳）**：原投影片已在教師的 iPad 上打開，網頁**嚴禁內嵌原投影片縮圖或點陣圖檔**；但在複雜機轉、解剖層次、免疫沉積座標、雙路徑分類與中西雙軸鑑別等重點頁（**每講約 15–25 張**），以 `"svg"` 欄位內嵌純向量 `<svg>` 結構／機轉簡圖（一律使用 `var(--svg-*)` CSS 變數使淺色與深色講台模式自動切換、支援點擊放大，且各張 `<defs>` marker ID 加張號前綴防全覽衝突）。整份單檔維持約 400–650 KB，Dropbox 與 OneDrive 皆一起放入、秒傳不卡。
    - **張號 1 對 1 同步翻頁與講台操控**：由 `scripts/html_manual.py` 對照 `build_deck` 逐張產生（缺任何一張直接報 RED），支援 `←／→／空白鍵／J／K` 單鍵翻頁、分節按鈕、下拉跳張（含示意圖之張標示 `◆`）、`/` 關鍵字搜尋、`A-/A+`（`-／=`）即時調整字級、單雙欄切換（`G`）、全文總覽／列印切換（`P`）、深淺色講台主題切換（`D`），以及底端「上一張／下一張標題預告」。
    - **西醫與中醫／國考逐張全寫，原文比例 30%–40%**：除封面與分節張外，**每一張西醫病理內容張、國考題張、中醫融合張與辨證路徑張都要逐張撰寫**（每張約 600–850 字，拆成上方 `.quote-panel` 原文摘錄＋3–4 個帶小標的解說段落）。西醫張 `"quotes"` 必附 **2–3 條 Robbins 11e（及 WHO／指引文獻）真實逐字英文原句＋精確印刷頁碼**，中醫與國考張必附**核實之典籍／方論條文原文＋對應西醫病理英文原句**；解說段落內自然使用病理英文專業術語（淘汰生硬純中譯詞），使每張**原文閱讀當量比例達 30%–40%**（`html_manual.py --min-orig-pct 28 --strict` 自動檢查）。
    - **課本前後不一寫在手冊（2026-12-09；教師：「我覺得課本前後不一寫在手冊」）**：Robbins 自己前後不一、投影片照正文寫一句的那幾張（硬規則 1），手冊那一張加一段小標「課本前後不一」（`items` 裡 `tag` 就寫這六個字，不另加欄位）：兩處各怎麼寫、各在哪一頁（頁碼寫在這一段裡）；兩處的教科書英文原句照事實編號由我們填進 `quotes`。另一個引擎寫手冊時，從事實摘要的「課本前後不一」那一段（中文、附頁碼與事實編號）寫。
    - **零內部代號與改稿雜訊**：手冊是講台即時參考書，嚴禁出現事實帳編號（`S12-052`）、管線改稿紀錄（`refine 移下`、`revise:`、`fix:deck`）或 HTML 註解（`html_manual.py` 掃到即報 RED；它標的事實編號只放在 `quote_refs` 欄，我們填完原句就拿掉）。解說段落由另一個引擎的主力高強度模型分片根據事實的中文摘要與查核過的文獻撰寫，不得交給輕量的模型濃縮帶過；它來不及或教師當次要我們寫時，由我們這一邊寫（用 Claude 時 `opus`），交件說明寫明是誰寫的。
25. **張序照講話的次序排（講述大綱，由我們這一邊排），交草稿前整講從頭通讀一遍；寫作單裡每一張的長度上限用產檔的量字公式算好、用行數給；放不下就拆張（句子照搬），再放不下把主題移到參考資料並列給教師，不壓縮、不替它改寫（2026-12-09；所有課）。** 教師 2026-12-03 看了另一個引擎排張序、寫句子、組裝的兩份講義：「整體投影片編排是不通順的，我根本講不下去，編排必須根據人類講話的習慣重整」「很多地方有為了限縮張數而把大量內容節錄成一張春秋筆法的可怕LLM文言文，我可不是左丘明啊」「LLM癖的生造語跟翻譯腔還是不時會存在」「請不要只讀"版書經驗"請讀原始transcript」。照下面的做法（張序我們排、整講通讀）重做的那一版，他 2026-12-04 說「成品很不錯」。緣由在 `docs/教師偏好與決策.md` 第 4 節，步驟與交接的檔在 `docs/雙引擎協作工作流.md`，句子的寫法在 `docs/講法與寫法規格.md`。
    - **先有講述大綱，才寫字**：張序由我們這一邊排（主 session，或一個代理；`workflows/lecture-outline.js`），不交給另一個引擎，也不從張數配額、版型輪替或有圖率反推。大綱寫：每一節的那條線（那一節開頭的張把它說出來）；每一張講哪一件事；這一張怎麼從上一張接過來（下一張是在回答上一張留下的問題；寫不出這一句，就是張序錯了，或中間缺一張、多一張）；用哪個版型、配哪張圖或截圖（硬規則 23）；國考題接在講完那件事的張後面；哪些主題不上投影片。講一個病照教師講課的次序：名字與縮寫 → 一句話定義 → 為什麼會這樣 → 長什麼樣子（巨觀、H&E、特殊染色）→ 臨床 → 國考題 → 和前面的病比較；比較表與矩陣排在那幾樣都講過以後，數據排在那個病講過以後。範本 `templates/lecture_outline.template.md`。
    - **排之前先讀他實際怎麼講**：教師最近幾講的上課錄影逐字稿照頁切開讀（每一頁他講了什麼、怎麼接到下一頁、在哪裡來回翻頁），不只讀整理過的上課心得；再讀他把我們的草稿改成定稿的差分（硬規則 6 回灌時留下的）。逐字稿只在教師的電腦上，不進任何 repo、不放雲端同步資料夾、不交給另一個引擎或別家的工具；上課中的電話與私事不讀、不引用；整理出來的結論（講法規格）才寫進課程文件、才交給另一個引擎。
    - **大綱不寫死配額**：只寫每一節大約幾張與估的時間，不替每個病指定張數。句子寫完整以後放不下，照下面「放不下」那一點處理並回頭改大綱；不為了守住大綱的張數把句子削短，也不把兩個獨立的病併成一張。
    - **寫作單的長度上限用行數給**：給另一個引擎的寫作單，每一張的長度上限由我們用產檔程式的量字公式算好（這一張的版型、字級、有沒有圖與標籤，各能放幾行、每行約幾個全形字：`line_budget.py` 照講述大綱逐張算；它和 `fit_capacity.py`、`fit_lines.py`、`check_written.py`、`check_deck.py` 用的是 `gen_pptx.py` 的同一組公式），寫成「最多幾行、每行約幾個字」，不只給字元數；有標籤的示意圖頁說明句最多兩行（硬規則 23）。新的版面元件先用真資料產檔量過，再寫進寫作單。標籤的座標由我們在組裝時定；標籤規格記它假設的說明句行數，行數變了就重看。
    - **核對與修訂的代理要跑不算圖的產檔檢查**：另一個引擎交回的各節句子檔，我們這一邊核對與修訂的代理（`workflows/lecture-verify.js`）自己跑 `check_written.py`（規則、中英對照、照量字公式估行數）與 `dry_build.py`（不算圖的產檔檢查：用 `gen_pptx.py` 在暫存資料夾真的產一次，列出版面的 RED），修到沒有版面的 RED 才交；不要等主 session 組裝時才第一次知道放不下。實排與逐張看圖仍由主 session 在組裝時做（硬規則 7）。
    - **放不下：先拆張（句子照搬），再移出主題，不壓縮、不替它改寫**：它在回條寫「這一張放不下，建議拆成兩張」的、或我們量出來放不下的，拆成兩張，它的句子照搬到兩張上。拆了以後整講超過硬規則 19 的上限，把整個次要的主題移到參考資料（先移沒有國考題靠著、教師多半會帶過的），每一項列在待教師裁決清單最前面（哪個主題、原來在哪幾張、為什麼）；有國考題靠著的主題不移。不可以用矩陣、數據張、半句、文言的單字動詞、斜線並陳或頁碼把內容壓進去，也不由我們替它把句子改短。
    - **交草稿前整講從頭通讀一遍**：核對與修訂做完以後，把整講從封面到最後一張當成講課的人講一遍：每兩張之間說得出接張的那句話；圖和講它的話在同一張；沒有一張只有一包事實而沒有一句可以開口的話；句子裡沒有內部編號，頁碼沒有寫成句子的一部分（課本前後不一不在投影片上並陳，兩處與頁碼寫進教師參考手冊，硬規則 1）。講不下去的地方搬張、補張，或列進退件請它補句子，並列成清單。通讀以後原則上不再改句子；組裝時為了版面動到核對過的句子，逐處記進待教師裁決清單與往來紀錄。機械檢查全綠不算做過這一步（硬規則 7）；交件說明要寫通讀做了沒有、搬了哪些張。
    - **和硬規則 19 的關係**：硬規則 19 定的是上限（兩小時 110 張、三小時 150 張）、國考題數與節數，這一條沒有改它。張數是上限，不是要塞滿的容器，也不是分給各個病的配額。這一條定的是到上限以前與碰到上限時怎麼做：先照講話的次序排、句子寫完整；放不下先拆張（在上限以內多幾張可以）；碰到上限就移出整個主題並列給教師（硬規則 19 的「寧可刪主題，也不要壓縮」）；教師當次放寬上限時寫進 `course.yaml` 的 `decks.<deck>.cap`（附原話）。不為了離上限遠一點先刪主題，也不為了守張數把兩張併成一張。
    - **模型**：講述大綱與整講通讀是一個代理的判斷會傳到整講的兩個點；主 session 用比 opus 高一級的模型時，這兩個角色可以用高一級的模型（硬規則 8 的例外，報價時逐個列出），其餘事實查核、修訂、複查照舊用 opus。
    - 張序與通讀沒有機械檢查；`check_deck.py`、`check_written.py` 查得到的只有版面與字。kit 的通用工作流是 `workflows/lecture-outline.js`（它寫句子以前）與 `workflows/lecture-verify.js`（它交回以後），見 `workflows/README.md`。

## 4. 工作流：多代理的步驟怎麼做

### 4.0 所有工具共通

- **先讀** `docs/多session做法.md` 與 `workflows/README.md`；沒有 Claude Code 的 Workflow 工具時另讀 `docs/跨工具做法.md`。
- **角色**：每個 `workflows/*.js` 裡的 prompt 就是該角色的完整任務說明。prompt 是 JS 樣板字串（`${KIT}`、`${RUN}` 等換成檔頭由 args 算出的值）；變數、`agent`、`parallel`、`pipeline`、`label`、`schema` 與 prompt 裡的工具名（Bash tool、WebSearch 等）怎麼讀，見 `docs/跨工具做法.md` 第 2 節。要看圖或連外網的角色，只交給做得到的工具。課程自己寫的工作流放在 `<materials>/courses/<課>/_archive/journals/*.js`，讀法相同。
- **三種做法，產出的檔相同**：
  1. 有 Claude Code 的 Workflow 工具：直接跑 `.js`。
  2. 能派子代理、但沒有 Workflow 工具：照 `.js` 的順序與平行關係，一個角色派一個子代理，把該角色展開後的 prompt 整段交給它，強度照下表設。
  3. 不能派子代理：每個角色開一個新對話或新 session 做，主對話只排順序、記 DONE 表、彙整；工具不能逐對話設定強度時，整段用這一階段最高的一級，寫進報價與交付說明（`docs/跨工具做法.md` 第 1 節）。
- **換一雙眼睛**：查核、反駁、複查角色要開新的對話或子代理，重新從磁碟讀檔，不憑寫稿時的記憶判斷；反駁者的工作是試著推翻前一個角色的結論；兩位反駁者就做兩次、分開寫檔。
- **強度對照**：各角色的等級照 `workflows/README.md`「角色與強度」，名稱用 Claude 的叫法；本專案的等級名稱最低是 high，對到其他工具時依名次對，可能是該工具叫 medium 的那一級。其他工具照下表設；做不到就用最接近的一級，並在交付說明寫出實際設定。

  | 本專案的等級 | 意思 | Claude `effort` | OpenAI `reasoning.effort`：模型有 xhigh／沒有 xhigh | Gemini（例） |
  |---|---|---|---|---|
  | max | 最高一級 | `max` | `xhigh`／`high` | `thinking_level: high`（Gemini 2.5 見 `docs/跨工具做法.md` 第 4 節） |
  | xhigh | 次高一級；只有三級可選時用最高一級 | `xhigh` | `high`／`high` | `high` |
  | high | 再下一級 | `high` | `medium`／`medium` | `medium`（沒有就 `high`） |

  沒有強度設定的工具，選它主力的推理模型（硬規則 8）。各家有哪些等級、在各工具哪裡設，見 `docs/跨工具做法.md` 第 4 節。kit 2026-09 起的通用工作流除了 lecture-gather（`effort`、`effort_hard`、`effort_light` 分角色）都只吃一個 effort，怎麼對到這張表見 `workflows/README.md`「角色與強度」的「程式現況」；2026-12-09 加的五支（lecture-outline、lecture-verify、lab-handout-outline、lab-handout-verify、exam-items）每個角色有寫死的預設強度，`effort` 是物件、可以逐角色改。
- **模型**：見硬規則 8。
- **上限與報價在每種做法都一樣**（硬規則 10、16）：代理數＝要做幾個角色（每個子代理或每次「換一雙眼睛」算一個）；三種數法見 `workflows/README.md`「開跑前先空跑拿上限」。

下表的檔名取自 immune 課程的實際產出，實際以 `.js` 內 prompt 寫的為準。

### 4.1 蒐集（`lecture-gather.js`；設定在課程的 `gather.json`，格式見 `templates/gather.template.json`）

| 軌 | 每個單位依序做 | 輸出（課程資料夾內） |
|---|---|---|
| 教科書事實 | 每段：抽取 → 反駁 1 → 反駁 2 → 裁決 | `facts/seg/<段>.json`、`<段>_review1.json`、`<段>_review2.json`、`<段>_final.json` |
| 國考題 | 兩個獨立分類 → 核對並選題 | `_archive/gather/exam/classify_a.json`、`classify_b.json`、`exam_candidates.json` |
| 文獻 | 每題：搜尋 → 對 PubMed 摘要逐條查核 → 找開放授權圖；`lit_verifiers: 2` 時查核改成兩位獨立查核 → 裁決 | `_archive/gather/lit/<題>.json`、（兩位查核時）`<題>_verify1.json`、`<題>_verify2.json`、`<題>_verified.json`、`<題>_images.json` |

然後：`python merge_facts.py --course <course>` → `facts/facts_R.json`、`facts_X.json`、`facts/facts.md`。

### 4.2 藍圖（`lecture-blueprint.js`）

glossary → 三個視角的草稿 → 三位評審 → 綜合 → 批評 → 修訂（老師看過 `blueprint_summary.md` 有意見時，把意見寫進 brief.md，再只做「修訂」這一步，把他的意見當最高優先）。輸出在 `_archive/blueprint/`：`draft_<視角>.json`、`judge_1..3.json`、綜合版、`critique.json`、`blueprint.json`、`diagrams.yaml`；glossary 寫在課程的 `glossary.md`。然後：

```bash
python validate_blueprint.py --course <course> "<課程資料夾>/_archive/blueprint/blueprint.json" --diagrams "<課程資料夾>/_archive/blueprint/diagrams.yaml"
```

RED 為 0 才往下；把 diagrams.yaml 的框架圖併進 course.yaml 的 `diagrams`。

### 4.3 撰寫（`lecture-write.js`）

```bash
python make_batches.py "<bp>" "<課程資料夾>/_archive/written/batches.json" --size 16
```

每一批（`batches.json` 的 `batches[k]`）依序：

1. 撰寫 → `_archive/written/batch_<k>_draft.json`，跑 `python check_written.py --course <course> --blueprint "<bp>" <檔>` 修到 RED 0；
2. 三個查核（事實、老師語氣與 LLM 語、中英術語與密度）→ `batch_<k>_check_facts.json`、`_check_voice.json`、`_check_terms.json`；
3. 修訂 → `batch_<k>.json`，再跑 check_written 到 RED 0。

全部批次做完：通讀全套做跨批連貫性修改 → `continuity_report.md`。然後：

```bash
python merge_written.py --course <course> --dir "<課程資料夾>/_archive/written" --blueprint "<bp>"
python assemble.py --course <course> "<bp>" "<課程資料夾>/_archive/written/written.json" --dry-run   # 先看 RED
python assemble.py --course <course> "<bp>" "<課程資料夾>/_archive/written/written.json"
```

### 4.4 產檔與檢查

```bash
python gen_pptx.py --course <course>                 # 產 PPTX 與 _layout.json，自動跑 check_deck
python style_check.py --course <course>              # RED 必須 0
python export_pdf.py "<成品>/<檔名>.pptx" --pdf "<成品>/<PDF 檔名>.pdf" --sheets "<課程資料夾>/_archive/render/sheets" --pngs "<課程資料夾>/_archive/render/png"
python img_todo.py --course <course>
python html_manual.py --course <course> --deck <deck>   # 講台教師參考手冊 HTML（硬規則 24：教師說這一版可以用以後才寫；另一個引擎先寫 JSON、我們核對以後才跑這一行）
```

Mac 也用 `export_pdf.py`（LibreOffice；先跑一次 `bash scripts/lo_fonts_mac.sh`）；要 PowerPoint 本身定稿才用 `bash scripts/ppt_pdf_mac.sh "<成品>/<檔名>.pptx"`。然後 `python check_render.py "<成品>/<檔名>.pptx" "<PDF>" --warn-pt 4`（RED 要 0），再逐張看 `_archive/render/png/` 的 PNG（或縮圖拼板 sheets）。`check_deck.py` 也查備忘稿（硬規則 18）：有字就 RED。

### 4.5 審查（`lecture-review.js`，一到兩輪）

六個面向：facts、voice、terms、layout、exam、images。每個面向：審查 → 兩個獨立反駁 → 最後一個修正者：兩位反駁者都推翻的不套用，都確認的套用，一推一留的回原始資料（教科書頁圖、事實帳、glossary、PNG）查過再決定；改來源檔、重產、修到 check_deck 無 RED 且 style_check RED 0。輸出在 `_archive/review/round<N>/`：`review_<面向>.json`、`verify_<面向>_1.json`、`verify_<面向>_2.json`、`fix_report.md`。第 2 輪是另一次工作流：第 1 輪沒有事實問題就不跑（硬規則 16）；要跑只跑問題多的面向，另外報價。充實後的審查只跑 layout、images（硬規則 16）。

### 4.5b 另一個引擎寫句子與畫圖、我們核對（每一講；硬規則 17、23、24、25）

講述大綱定了以後（我們排的張序；`workflows/lecture-outline.js` 或主 session 自己寫），一講通常和另一個引擎往來兩趟，每一趟由教師貼一行給它。步驟、交接的檔與格式見 `docs/雙引擎協作工作流.md`，逐步的做法見 `docs/SOP_新教案流程.md` 第 9b 步。

```bash
# 第一趟（要圖單與寫作單一起送）：打包並掃英文原句；輸出在 <課>/_archive/gemini_handoff/<deck>/
python make_gemini_handoff.py --course <course> --deck <deck>
# 它交回各節的句子檔以後：流程圖與矩陣格子的字填進規格（先只檢查、再 --write；骨架在第一趟以前用 --skeleton --write 做好）、
# 機械檢查（--md 的報告可以直接貼進退件）與不算圖的產檔檢查
python fill_cells.py --course <course> --deck <deck> --cells <課>/_archive/gemini_handoff/<deck>/sec*_cells.md --md <退件用的報告.md> [--write]
python check_written.py --course <course> --deck <deck> --pool <課>/_archive/gemini_handoff/<deck>/sec*_written.md --md <退件用的報告.md>
python dry_build.py --course <course> --deck <deck> --out <暫存資料夾> --batches <課>/_archive/gemini_handoff/<deck>/sec*_written.md --diagrams <課>/_archive/build/diagrams_<deck>
python style_check.py --course <course> --deck <deck>          # 組裝進來源檔以後
# 第二趟（教師說這一版可以用以後）：請它寫教師參考手冊的 JSON，並看算圖以後的頁面檢討視覺設計
python make_gemini_handoff.py --course <course> --deck <deck> --trip 2 --teacher-ok "<教師哪一天說可以用>"
python make_gemini_handoff.py --course <course> --deck <deck> --fill-quotes <manual_sec*.json …> --write   # 我們核對以後，照它標的事實編號把教科書原句填進 quotes
python html_manual.py --course <course> --deck <deck> --min-orig-pct 28 --min-svgs 15 --strict
```

第一趟以前，寫作單每一張的行數上限用 `python line_budget.py --course <course> <課>/_archive/gemini_handoff/<deck>/outline_<deck>.json --write` 算（硬規則 25；`outline_<deck>.json` 是講述大綱機器讀的那一份，格式 `templates/lecture_outline.schema.json`）。它交回以後的核對（對事實帳與截圖、只改錯的字、放不下拆張而句子照搬、整講通讀、教師版清單與往來紀錄）是 `workflows/lecture-verify.js`，或主 session 自己做；之後照 4.4 組裝、產檔、算圖、逐張看。每一支收哪些格式、每一項檢查在查什麼，以 `scripts/README.md` 與各檔的 `--help` 為準。

`rewrite_pack.py`（2026-11-21 到 12-08 每一講都跑的重寫包）留著，只給舊課與我們臨時加寫的張用（硬規則 17）：

```bash
python rewrite_pack.py make  --course <course> --deck <deck> --only <張號> --out <repo 與雲端同步資料夾以外的資料夾>
python rewrite_pack.py apply --course <course> --deck <deck> <回覆檔 …> --tag gemini1          # 只檢查：對照表、退回包
python rewrite_pack.py apply --course <course> --deck <deck> <回覆檔 …> --tag gemini1 --write --accept soft   # 逐張對過意思以後才套回來源檔
```

出包與套回之間不改那幾張的來源檔。套回以後照 4.4 重產、`style_check.py`（補英文；LLM 語那一類的 RED 列給教師）、算圖、逐張看。輸出在 `_archive/revoice/`：`rewrite_manifest_<deck>.json`、回覆、`rewrite_<tag>_<deck>_對照表.md`、`rewrite_<tag>_<deck>.json`。

### 4.5c 中醫系講義的融合（`tcm-fusion-research.js`；硬規則 19）

中醫系（B 班）的講義在國考題（中醫師國考）放好以後、寫作單交給另一個引擎以前：三方對照（方劑與組成 → 證型 → 西醫病理）的深度研究（每個主題研究 → 查核，組報告 → 批評 → 修訂，融合對照表 → 融合查核，教師手冊；代理數＝2 × 主題數 ＋ 6）→ 融合張、加一行、國考題說明的素材（事實與出處）寫進講述大綱與那幾張的寫作單，由另一個引擎連同整講的句子一起寫（硬規則 17、19）→ 它交回以後照 4.5b 核對 → `deck_moves.py` → 產檔、算圖。舊課（句子是我們寫的）照舊：`fuse_prepare.py` 放進講義 → `deck_moves.py` → 產檔、算圖 → `rewrite_pack.py make --fuse … --rewrite` 出重寫融合包（整講重寫，附了素材的張同時融合）。參數與報價見 `workflows/README.md`，逐步的做法與版面限制見 `docs/中醫系講義流程.md`。

### 4.6 交付與回灌

交付與老師改稿後的回灌步驟見 `docs/SOP_新教案流程.md` 第 10、11 步。

### 4.7 課程自己寫的工作流

撰寫、充實、審查的 ultracode 版目前是課程自寫的腳本（例：私人 repo `courses/uro-a3/_archive/journals/` 的 `uro-write.js`、`uro-deepen.js`、`uro-review.js`），kit 還沒有通用版。做法相同：照腳本的 phases 與 prompt 一個角色一個角色做，強度看腳本裡每個 `agent()` 的 effort（args `effort` 一般、`effort_hard` 查證）；之後寫的腳本，機械性的角色用 `effort_light`（預設 high）。課程腳本或課程文件若還是舊寫法（不寫 effort、反駁 3 位過半成立、複查不設上限），以本檔與 `workflows/README.md` 為準。拿不到私人 repo 的 uro-*.js 時，照 `docs/多session做法.md`「四個階段」與 `workflows/README.md`「角色與強度」的角色排出同樣的結構。

## 5. 產出放哪、怎麼交回

- 中間檔：`<materials>/courses/<course>/_archive/{gather,blueprint,written,review,render,journals}/`；交接檔 `_archive/handoff.md`；和另一個引擎往來的檔在 `_archive/gemini_handoff/<deck>/`（講述大綱、要圖單、寫作單、事實摘要、它交回的句子檔與回條、視覺設計檢討、往來紀錄、手冊的 JSON；`docs/雙引擎協作工作流.md` 第 3 節），和來源檔一起 commit。
- 成品：`<materials>/courses/<course>/成品/`：PPTX、PDF、同名 `_layout.json`（每張的 slug 與張號，回灌用）、`待教師裁決清單.md`、`待補圖清單.md`、參考資料（`參考資料_<deck>.md`，只給教師，硬規則 18）、**講台教師參考手冊 HTML**（`教師參考手冊_<deck>.html`，由 `scripts/html_manual.py` 產出，不附原投影片圖、西醫與中醫／國考逐張約 600 字參考資料；硬規則 24：教師說這一版可以用以後才寫、寫好補交）、投影片 HTML 版（`scripts/html_deck.py`，圖片內嵌的單一檔；教師偏好第 8 節）。PPTX 與 HTML 都不放備忘稿（硬規則 18）。檔名寫課程代碼不寫系名：`病理學{碼}_{講題}(PPTX)_{YYYYMMDD}.pptx`，PDF 同名改 `(PDF)`（`course.yaml` 的 `decks.<deck>.filename`）。
- 舊課與臨時加寫的張用重寫包時（硬規則 17）：重寫包由 `rewrite_pack.py make` 寫到 repo 與雲端同步資料夾以外的資料夾，再交給教師貼給另一個引擎；它隨時可以從來源檔重出，不進 repo。manifest、帶回來的回覆、對照表與套用紀錄放 `<materials>/courses/<course>/_archive/revoice/`，和來源檔一起 commit。
- **交給教師的一律是草稿**：檔名、資料夾、一起交的檔、交件管道（OneDrive、git、Dropbox）照 `docs/教師偏好與決策.md` 第 8 節。放進他的 OneDrive 的步驟與禁用檔名只在他那台 Mac 的工作區 `AGENTS.md`；讀不到那份檔的環境不要寫 OneDrive。用 git 交件的指令見 `docs/SOP_新教案流程.md` 第 10 步。
- 每跑完一個階段（蒐集、藍圖、撰寫、充實、每一輪審查）就 commit＋push 一次 `_archive/`（含 `journals/`）與來源檔：雲端 VM 閒置會被回收，沒 push 的檔案與正在跑的工作流不會回來。雲端 session 只能 push 到 session 目前的工作分支。commit 並 push 到這門課的工作分支（雲端是 session 的分支）不必問；開 PR、合併進 main、直接 push 到 main 照教師當次的指示，沒有指示先問（kit 的工作版同步到公開版，是教師 2026-10-14 已說好的）。
- 最後告訴使用者：分支名稱、成品路徑、張數、檢查結果、待他裁決的項目數。
- kit 的工具若有修改，另外 commit 在 kit（先跑 `check_public.py`）；課程檔案絕不 commit 到 kit。

## 6. 路徑對照（指南與舊文件裡的寫法 → 現在的位置）

| 指南或舊文件寫的 | 現在在哪 |
|---|---|
| `ENT草案/`、`<ROOT>/`（舊專案根目錄） | 本 repo 根目錄（`scripts/`、`style/`、`workflows/`、`question_banks/`、`templates/`） |
| `成品/工具腳本/`（ENT 舊工具：gen_handout.py、gen_teaching_plan.py 等） | 不在任何 repo；ENT 專用的講義與教案產生器沒有搬過來，現行工具只有 `scripts/` |
| `_archive/backup/…`（ENT 舊專案的備份，例 `style_evidence_20260907/`） | 不在任何 repo；需要的證據已整理進 `<materials>/corpus/edits/` 與 `<materials>/style_evidence/` |
| `immune/…`、`<課程>/…` | `<materials>/courses/immune/…`、`<materials>/courses/<課程>/…` |
| `immune/_archive/robbins_png/` | `<materials>/textbook/robbins11e_ch06_immune/pages/`（`pNN_PPP.jpg`＋`.txt`＋`.tsv`；印刷頁 = PDF 頁 + 166）；course.yaml 的 `textbook.pages_dir` |
| `style/corpus/`（decks/、edits/、index.md、corpus_list.tsv） | `<materials>/corpus/` |
| `style/_work/mining/`、`style/_work/writer_brief_immune.md`、`prior_findings_20260924.md`、`rhy_metrics.py` | `<materials>/style_evidence/`（mining/、writer_brief_immune.md、prior_findings_20260924.md、rhy_metrics.py） |
| `style/guide/_review/` | `<materials>/style_evidence/guide_review/` |
| 同事甲、同事乙（指南裡的代稱）；`other_同事甲_…` 代號 | 真名與語料檔名的對照在 `<materials>/corpus/pseudonyms.tsv`；未遮蔽的指南全文在 `<materials>/style_evidence/guide_full_20260925/` |
| `workflows/journals/`、`workflows/resume/` | `<materials>/courses/<課程>/_archive/journals/`（見硬規則 9、`workflows/README.md`「續跑」） |
| 舊專案 CLAUDE.md、本機記憶檔 | `docs/教師偏好與決策.md`、`docs/lessons_learned.md`、`style/guide/` |
| 「CLAUDE.md 第 N 節」「硬規則 N」（本 repo 的） | 本檔同一節、同一號（2026-10-14 起守則正本從 CLAUDE.md 搬到本檔，編號不變） |

## 7. 其他

- 不確定老師要什麼時，照 `style/guide/50_檢查/51_撰寫前檢查清單.md` A 段的預設做，並把問題列進待教師裁決清單；不要停下來等。
- 課程 immune（病理學C 免疫疾病，牙醫系三年級，2026-10-02）是第一套照整條管線做完的課；uro-a3（病理學A3 泌尿，2026-10）是四階段、多 session 做法的範例。公開的精簡範例在 `examples/immune/`。
- 開新課的範本：課程指引 `templates/course.CLAUDE.template.md`、交接檔 `templates/handoff.template.md`。
- 常用程式放 kit，不要每門課各抄一份；兩門課以上用得到的就收進 `scripts/` 或 `workflows/tools/`，課程只留設定檔（教師 2026-10-14，`docs/教師偏好與決策.md` 第 5 節）。每支的用法見 `scripts/README.md`。
- 教師下了新的通用明令：寫進 `docs/教師偏好與決策.md`（正本，連日期與原話），規則有變時改本檔、指南、範本；只管一門課的寫進該課 `brief.md` 與 handoff。各工具的本機記憶放摘要、repo 不能放的原話與指向。
- 硬規則 2、3、4、8、15、16、17、18、19、20、21、22、23、24、25 重述了教師偏好第 4、8 節、`workflows/README.md` 與 `docs/雙引擎協作工作流.md` 的要點（本檔是每個工具都會自動讀的檔，規則要寫完整）；改那幾處時，同一個 commit 改對應的硬規則。

# -*- coding: utf-8 -*-
"""另一個引擎（Antigravity／Gemini）那一邊的分步工作流（`run_workflow` 專用）。2026-12-09 版。

分工（教師 2026-12-09 定；docs/雙引擎協作工作流.md；AGENTS.md 硬規則 17、23、24、25）：
  張序（講述大綱）、要圖單、寫作單由我們這一邊（Claude Code 的主 session）寫；核對、量版面、整講通讀、
  組裝、算圖、標籤、去背、放雲端也在我們這一邊。這支腳本只做另一個引擎的事：

  第一趟（args["trip"] == 1，預設）：
    figs      照要圖單畫示意圖的母圖（只交沒有字的母圖），自己驗圖
    write     一節一個代理：照講述大綱與那一節的寫作單，用自己的文法寫每一張的句子（素材池格式）；
              流程圖與矩陣格子裡的字另寫 sec<N>_cells.md（一格一行；2026-12-09 起試行，我們用 fill_cells.py 填進規格）
    selfread  一節一個全新的代理：把那一節從頭念一遍（順稿），只改念不出來的句子
    design    檢討視覺設計，附 2–3 個新點子（描述＋生成的樣張圖，存 design_ideas/）（交接資料夾的 算圖/ 已經有上一版的算圖才做）
    reply     寫回條
  第二趟（args["trip"] == 2；教師說這一版可以用以後，args["teacher_ok"] 要有字）：
    manual    一節一個代理：教師參考手冊的 JSON（教科書原句不寫，寫 quote_refs，我們核對以後填）
    design    檢討視覺設計，附 2–3 個新點子（算圖/ 有檔才做）
    reply     寫回條

停用的兩步（程式留在最後面，不會被呼叫）：
  D1「它自己排張序、挑版型」：2026-12-03 照那樣做的兩份講義，教師說「整體投影片編排是不通順的，我根本講不下去」。
     張序現在由我們這一邊排成講述大綱（硬規則 25），這一邊不再排。
  E 「最後的組裝、產檔、算圖、交件」：教師 2026-12-03「antigravity的computer use 非常落漆！請盡量把需要computer use的
     工作收回給你自己做」。組裝、算圖、標籤座標、去背、放雲端都收回我們這一邊。
  原來的 D2（生圖）留下來＝figs，但去背與標籤改由我們做；D3、D4（初稿與擴寫）＝write、selfread，改成照寫作單寫；
  D5（手冊）＝manual，改到教師說可以用以後（硬規則 24）。舊版全文在 git 歷史裡。

做法上的原則：
  - 每一步一個全新、乾淨 context 的代理；一節一個，不在同一個長對話裡連著做。
  - 畫圖、寫句子、寫手冊都用主力的高強度模型（model="inherit"），不交給輕量的協調層。
  - 支援 args["done"]（DONE 表續跑）：做過的步驟直接沿用磁碟上的輸出檔。

呼叫範例（Antigravity 的 `run_workflow`；參數檔由我們這一邊的 scripts/make_gemini_handoff.py 寫在交接資料夾）：
  run_workflow(
      ScriptPath="<kit>/workflows/gemini_stage23.py",
      Description="Other-engine side: figures + per-section sentences + reply slip (trip 1) / teacher manual + design review (trip 2)",
      Args=<交接資料夾的 gemini_stage23_args.json 的內容>
      # 必填：kit、materials、course、deck；選填：handoff_dir、trip（1｜2）、sections、teacher_ok、done、done_out、
      #       models（鍵 figs、write、selfread、manual、design、reply；值是 agent() 收的模型名稱；沒給的用 "inherit"）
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
TRIP = int(args.get("trip") or 1)
TEACHER_OK = str(args.get("teacher_ok") or "").strip()
DONE = dict(args.get("done") or {})
DONE_OUT = args.get("done_out") or f"{CD}/_archive/journals/gemini-stage23-{DECK}-trip{TRIP}-done.json"

OUTLINE = f"{HDIR}/講述大綱_{DECK}.md"
FIG_REQ = f"{HDIR}/要圖單_{DECK}.md"
LOG_MD = f"{HDIR}/往來紀錄_{DECK}.md"
REPLY = f"{HDIR}/回條_{DECK}_第{TRIP}趟.md"
DESIGN = f"{HDIR}/視覺設計檢討_{DECK}.md"
RENDER_DIR = f"{HDIR}/算圖"
IDEAS_DIR = f"{HDIR}/design_ideas"
FINAL_ORDER = f"{HDIR}/定稿張序_{DECK}.md"
SPEC_DOC = f"{KIT}/docs/講法與寫法規格.md"
FLOW_DOC = f"{KIT}/docs/雙引擎協作工作流.md"

# 各步驟用哪個模型可以由 args["models"] 指定；沒給的都用 "inherit"（主力的高強度模型）。
# 舊鍵 d2、d3、d4、d5 仍然收（對到 figs、write、selfread、manual）。
MODELS = dict(args.get("models") or {})
_OLD_KEYS = {"figs": "d2", "write": "d3", "selfread": "d4", "manual": "d5"}


def model_for(step):
    return MODELS.get(step) or MODELS.get(_OLD_KEYS.get(step, "")) or "inherit"


def section_ids():
    """有哪幾節：看交接資料夾裡有幾份寫作單（寫作單_<deck>_sec<N>.md）；第二趟或沒有寫作單時用 args["sections"]。"""
    found = []
    for i in range(1, 9):
        if os.path.exists(f"{HDIR}/寫作單_{DECK}_sec{i}.md"):
            found.append(i)
    if found and TRIP == 1:
        return found
    n = int(args.get("sections") or len(found) or 3)
    return list(range(1, n + 1))


def has_render():
    return os.path.isdir(RENDER_DIR) and any(not n.startswith(".") for n in os.listdir(RENDER_DIR))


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


# 每一個寫字的代理都要守的規矩（＝寫作單的固定段；docs/雙引擎協作工作流.md 第 4.2 節）
WRITING_RULES = f"""每一張都要守的規矩（和寫作單的固定段相同；兩邊不一致時以寫作單為準）：
1. 長度上限照寫作單每一張寫的行數（我們這一邊用產檔的量字公式算好的）。放不下時，在回條的筆記寫「這一張放不下，建議拆成兩張」；
   不可以用矩陣、數據張、半句或文言的單字把內容壓進去，也不要自己拆張或併張。
2. 每一句念出來是一句完整的話：主詞、動詞、因果連接詞都在；先把現象講完，再用「稱為」給名字。
   不用文言的單字動詞、不寫削到剩兩個字的寫法、不用斜線或分號把幾件事塞進一句。
3. 不排張序：不搬張、不換版型，也不為了版型或張數調動內容。覺得大綱哪裡講不通，記下來交給回條，不自己改。
4. 只用這一張「對應的事實」裡的事實；程度詞照事實摘要，不加強也不說死。不上網查、不重讀教科書。
5. 課本前後不一：投影片照正文寫一句，不並陳；你看到的出入寫進回條的筆記。兩處各怎麼寫、各在哪一頁，等第二趟寫進教師參考手冊那一張。
6. 不把內部編號（事實編號、張 id、視野代號）與頁碼寫進句子。
7. 專有名詞每次出現都寫「中文(English)」，照課程的 glossary.md；括號裡的英文不省；不自己造詞。
8. 圖和講它的話在同一張：圖、表格、矩陣上方的說明句寫一到兩個完整的句子；有標籤的示意圖頁最多兩行。
9. 標「照抄」的行一個字都不動；封面、分隔張、國考題張不寫。
句子怎麼寫的全文與示意在 `{SPEC_DOC}`，先讀。"""


# ---------------- 第一趟 ----------------
def run_figs():
    out_note = f"{HDIR}/figs_note_第{TRIP}趟.md"
    return run_labeled(
        "figs",
        f"""你負責照要圖單畫示意圖的母圖。請讀：
- `{FIG_REQ}`（固定段與每一張圖的欄位；這是你唯一的規格）
- `{FLOW_DOC}` 第 6.3 節（畫風）
- 工作區的畫風筆記（`.antigravity_memory/nanobanana_robbins_style.md`，有的話）

要做的：
1. 要圖單裡每一張圖，用生圖的工具畫出母圖，存到那一張寫的檔名與位置（不改名；重畫用新檔名，結尾加 `_v2`）。
2. 每一張都照固定段：一張一個大場景、照真的組織學排列、圖上沒有任何字與箭頭、細胞是邊界清楚的示意圖、
   主體在中央約七成而四周各留 12–15% 的白邊、底色純白。
3. 畫完逐張自己驗圖：「必畫」的都在、「不可以畫」的沒有、組織學對不對、要標的那幾個構造夠大而且彼此分開。不合就重畫。
4. 只交母圖：不加標籤、不去背、不合成、不放進投影片、不寫標籤的座標檔。這些由我們這一邊做。
5. 把結果寫成 `{out_note}`：每張一列（檔名、照要圖單畫了什麼、和要圖單不同的地方與理由、驗圖的結果），
   加上你建議我們改要圖單的地方。回條的代理會讀這一份。
回傳 `{{"path": "{out_note}", "count": 畫了幾張, "notes": "有幾張和要圖單不同、有幾張重畫過"}}`。""",
        role=f"Figures ({DECK})",
        model=model_for("figs"),
    )


def make_writer(sidx):
    order = f"{HDIR}/寫作單_{DECK}_sec{sidx}.md"
    out_p = f"{HDIR}/sec{sidx}_written.md"
    cells_p = f"{HDIR}/sec{sidx}_cells.md"
    note_p = f"{HDIR}/sec{sidx}_note.md"
    return run_labeled(
        f"write:sec{sidx}",
        f"""你負責寫 `{DECK}` 第 {sidx} 節每一張投影片上的句子，用你自己的文法。張序、每一張講哪一件事、版型與行數上限都已經定了。
只讀這幾個檔（保持 context 小）：
- `{order}`（這一節的寫作單：固定段＋每一張的欄位）
- `{OUTLINE}`（講述大綱：只看這一講的線與第 {sidx} 節的張序）
- 寫作單「對應的事實」點到的 `{HDIR}/事實摘要/<段>.md` 與 `{HDIR}/lit_verified.md`
- `{CD}/glossary.md`

{WRITING_RULES}

輸出：
- `{out_p}`：這一節的句子，素材池格式（和課程 `sources/*-pool.md` 同一種寫法：`## 投影片 <id>｜<標題>`、`<!-- type: … -->`、
  圖與流程圖的註解行照寫作單給的、條列與表格）。張的次序、id、版型照寫作單，一張都不多、不少。
- `{cells_p}`：這一節流程圖每一格與箭頭上的字、矩陣每一格的字（寫作單有「流程圖或矩陣的格子」一欄的張才有；這一節都沒有就不必建檔）。
  格式照寫作單「流程圖與矩陣的格子」那一節：一張圖一節、標題行照抄那一張給的（`## flow: …` 或 `## diagram: …`），
  一格一行「- 代號：字」，箭頭一行「- 起點 → 終點：字」，格子裡換行寫 ⏎。只寫那一張列的代號，標「已定」的不寫；
  每一格是一句完整的話，不放編號。不寫 JSON、不改規格檔、不加減格子、不換排法（覺得該改寫在筆記）。
- `{note_p}`：筆記，給回條用：哪幾張放不下建議拆（放不下的是什麼、建議怎麼拆）、大綱哪裡你覺得講不通、你看到的課本前後不一、
  你建議我們改寫作單的地方。沒有就寫「無」。
回傳 `{{"path": "{out_p}", "count": 張數, "notes": "放不下建議拆的有幾張"}}`。""",
        role=f"Sec {sidx} Writer",
        model=model_for("write"),
    )


def make_selfreader(sidx):
    order = f"{HDIR}/寫作單_{DECK}_sec{sidx}.md"
    in_p = f"{HDIR}/sec{sidx}_written.md"
    cells_p = f"{HDIR}/sec{sidx}_cells.md"
    note_p = f"{HDIR}/sec{sidx}_note.md"
    return run_labeled(
        f"selfread:sec{sidx}",
        f"""請換一雙眼睛，把 `{in_p}` 當成要上台的人，從這一節第一張念到最後一張（順稿）；流程圖與矩陣的張連同 `{cells_p}`
（有的話）裡那張圖的格子一起念。對照 `{order}` 與 `{SPEC_DOC}`。
1. 每一句念出來是不是一句完整的話？是，而且沒有下面的毛病，就一個字都不改。
2. 只改這幾種：半句、文言的單字動詞、削到剩兩個字的寫法、斜線或分號硬接的幾件事、寫進句子的內部編號與頁碼、
   自己造的詞、翻譯腔。改的時候不加事實、不改數字與程度詞、不超過寫作單給的行數。
3. 改了以後放不下的張：把句子留完整，在 `{note_p}` 加一條「這一張放不下，建議拆成兩張」；不要為了放得下再削回去。
4. 不搬張、不併張、不拆張、不換版型；cells 檔不加減格子、不改代號與標題行。
直接改 `{in_p}`（與 `{cells_p}`）；在 `{note_p}` 最後加一段「順稿」：改了哪幾張、各改了什麼。
回傳 `{{"path": "{in_p}", "count": 改了幾張, "notes": "順稿完成"}}`。""",
        role=f"Sec {sidx} Read-aloud",
        model=model_for("selfread"),
    )


def run_design():
    return run_labeled(
        "design",
        f"""你負責檢討這一講的視覺設計。請看 `{RENDER_DIR}/` 裡的算圖（PDF 或拼板圖；我們這一邊組裝、算圖以後放的），
並讀 `{KIT}/docs/設計系統.md`（現在的設計與每一種元件的用法）。
寫 `{DESIGN}`，格式照 `{FLOW_DOC}` 第 5.4 節：
1. 「這一講要調的」：哪一頁（或哪一種版型）、看到什麼問題、建議改成怎樣（字級、間距、對齊、顏色、圖的大小與位置）。
2. 「設計系統的通則」：哪一種版型或元件、在哪幾頁看到同樣的問題、建議改成怎樣。
3. 「新點子」2–3 個（教師 2026-12-09：「我覺得可以每次都叫antigravity畫幾個新視覺設計點子(就是包含描述與產圖範例)」）：
   每個點子一段描述（用在哪一種內容、和現在的版型差在哪裡、為什麼比較好）加一張你自己生成的樣張圖（這個點子套在一張投影片上的樣子；
   樣張上的字用假字或這一講已經定稿的句子，不放考題）。樣張圖存 `{IDEAS_DIR}/{DECK}_idea<N>_<英文短名>.png`，這一段寫每個點子的圖檔名。
   點子不可以違反下一段那幾項教師已經裁決的事。
4. 「和教師已經裁決的事衝突的建議」另列一段，不混在前面幾段：畫幅 16:9、字級（內文、表格與標籤的下限）、
   不要淡色底的框框式卡片、括號裡的英文不變淡、流程圖要是可以在 PowerPoint 編輯的原生圖形、流程圖不編號。
你只寫建議與樣張：不改投影片的來源檔、不改 kit 的設計系統與產檔程式；採不採用、要不要給教師挑由我們這一邊決定。
回傳 `{{"path": "{DESIGN}", "count": 建議的條數, "notes": "這一講要調的幾條、通則幾條、新點子幾個"}}`。""",
        role=f"Design Review ({DECK})",
        model=model_for("design"),
    )


def run_reply(parts_desc):
    return run_labeled(
        "reply",
        f"""請把這一趟的結果寫成回條 `{REPLY}`（格式在要圖單與寫作單的最後，也在 `{FLOW_DOC}` 第 5.3 節）。
材料：{parts_desc}
回條要有：
1. 圖：每張照要圖單畫了什麼、和要圖單不同的地方與理由、自己驗圖的結果。
2. 句子：放不下、建議拆的張（放不下的是什麼、建議怎麼拆）；大綱哪裡講不通（列出來退回，不自己改張序）；
   課本前後不一的地方；自己順稿的結果。
3. 建議我們改要圖單或寫作單的地方。
4. 沒有做的與原因。
不必寫機械檢查的結果（那些檢查由我們這一邊跑）。寫完在 `{LOG_MD}` 第 1 節的表加一列：日期、誰（另一個引擎）、交了什麼。
回傳 `{{"path": "{REPLY}", "count": 1, "notes": "退回或建議拆的有幾張"}}`。""",
        role=f"Reply Slip ({DECK})",
        model=model_for("reply"),
    )


# ---------------- 第二趟 ----------------
def make_manual_writer(sidx):
    out_p = f"{HDIR}/manual_sec{sidx}.json"
    return run_labeled(
        f"manual:sec{sidx}",
        f"""你負責寫 `{DECK}` 第 {sidx} 節的講台教師參考手冊（AGENTS.md 硬規則 24）。教師已經說這一版可以用（{TEACHER_OK}），所以現在才寫。
請讀：
- `{FINAL_ORDER}`（教師說可以用的那一版：只看第 {sidx} 節每一張的張號、id、標題與字）
- 這一節用到的 `{HDIR}/事實摘要/<段>.md`、`{HDIR}/lit_verified.md`（「手冊用的細節」與「和教科書不同的地方」）
- `{KIT}/scripts/html_manual.py` 檔頭的格式說明

為第 {sidx} 節的**每一張**（封面、分隔張、內容張、國考題張、中醫融合與辨證張，一個 id 都不能少）寫一筆，輸出 JSON 到 `{out_p}`：
`{{ "<張 id>": {{ "cat": "西醫病理｜機轉", "quote_refs": ["事實編號", "事實編號"], "quotes": [], "svg": "<svg viewBox=\\"0 0 880 215\\" ...>...</svg>", "svg_caption": "圖解：...", "items": [ {{"tag": "段標", "text": "段落內文…"}}, ... ] }} }}`

規矩：
1. 封面與分隔張簡述這一節怎麼走（約 150–350 字）；其餘每一張約 600–850 字，`items` 分 3–4 段、每段有小標，自然使用英文的病理術語。
2. **教科書的英文原句不由你寫**：要引原句的地方，在 `quote_refs` 寫 2–3 個事實編號（事實摘要裡的編號）；我們這一邊核對以後，
   會從事實帳把原句與頁碼填進 `quotes`。中醫與國考張要引的典籍條文，照我們給的資料裡核實過的原文寫進 `quotes`
   （`{{"src": "出處", "text": "原文"}}`）；沒有核實過的原文不要自己背。
3. 重點頁（這一節挑 5–8 張：複雜的機轉、解剖層次、沉積的位置、鑑別）加 `svg`：純向量、顏色一律用 `var(--svg-card)`、
   `var(--svg-ink)`、`var(--svg-sec)`、`var(--svg-border)`、`var(--svg-blue)`、`var(--svg-orange)`、`var(--svg-red)`、
   `var(--svg-teal)`、`var(--svg-purple)` 這些 CSS 變數（講台的深淺色會自動切換），`<defs>` 裡的 id 加節號與張號當前綴；不嵌點陣圖。
4. `items` 的內文不放事實編號、改稿紀錄與 HTML 註解（事實編號只放在 `quote_refs`）。
4b. 課本前後不一（教師 2026-12-09：「我覺得課本前後不一寫在手冊」）：事實摘要「課本前後不一」那一段列到的事、而這一張講到的，
   在 `items` 加一段 `{{"tag": "課本前後不一", "text": "…"}}`（算在 3–4 段裡）：兩處各怎麼寫、各在哪一頁（頁碼寫在這一段裡），
   投影片照的是哪一處；兩處的英文原句不寫，把兩處的事實編號放進 `quote_refs`。
5. 只用事實摘要、lit_verified.md 與定稿張序裡的事實；不上網重查；不改定稿張序的張序與字。
寫完用 Python 確認 JSON 合法、每個 `svg` 的 XML 解析得過、這一節的 id 一個都沒少，再回傳
`{{"path": "{out_p}", "count": 張數, "notes": "第 {sidx} 節手冊；加 svg 的有幾張"}}`。""",
        role=f"Sec {sidx} Manual Author",
        model=model_for("manual"),
    )


# ---------------- 執行 ----------------
SECS = section_ids()

if TRIP == 1:
    missing = [p for p in [OUTLINE, FIG_REQ] + [f"{HDIR}/寫作單_{DECK}_sec{i}.md" for i in SECS] if not os.path.exists(p)]
    if missing:
        log("還不能開始：交接資料夾少了 " + "、".join(os.path.basename(p) for p in missing)
            + "。請我們這一邊先寫好講述大綱、要圖單與寫作單，再跑 scripts/make_gemini_handoff.py。")
    else:
        phase("Trip 1: figures || per-section sentences (write -> read aloud)" + (" || design review" if has_render() else ""))

        async def run_text_track():
            await parallel(SECS, make_writer)
            await parallel(SECS, make_selfreader)
            return {"path": f"{HDIR}/sec{SECS[-1]}_written.md", "count": len(SECS), "notes": "sentences done"}

        tracks = ["figs", "text"] + (["design"] if has_render() else [])
        await parallel(
            tracks,
            lambda kind: run_figs() if kind == "figs" else (run_design() if kind == "design" else run_text_track()),
        )
        phase("Trip 1: reply slip")
        parts = (f"`{HDIR}/figs_note_第{TRIP}趟.md`（圖）、" + "、".join(f"`{HDIR}/sec{i}_note.md`" for i in SECS) + "（各節的筆記與順稿）"
                 + (f"、`{DESIGN}`（視覺設計的檢討另成一份，回條只提有這一份）" if has_render() else ""))
        final_res = await run_reply(parts)
        log("Trip 1 complete (figures + sentences + reply slip):", final_res)
else:
    if not TEACHER_OK:
        log("還不能開始第二趟：args['teacher_ok'] 是空的。教師說這一版可以用以後才寫教師參考手冊（AGENTS.md 硬規則 24）。")
    elif not os.path.exists(FINAL_ORDER):
        log(f"還不能開始第二趟：少了 {os.path.basename(FINAL_ORDER)}。請我們這一邊先跑 scripts/make_gemini_handoff.py --trip 2。")
    else:
        phase("Trip 2: teacher manual JSON per section" + (" || design review" if has_render() else ""))

        async def run_manual_track():
            await parallel(SECS, make_manual_writer)
            return {"path": f"{HDIR}/manual_sec{SECS[-1]}.json", "count": len(SECS), "notes": "manual JSON done"}

        tracks = ["manual"] + (["design"] if has_render() else [])
        await parallel(tracks, lambda kind: run_design() if kind == "design" else run_manual_track())
        phase("Trip 2: reply slip")
        parts = ("、".join(f"`{HDIR}/manual_sec{i}.json`" for i in SECS) + "（各節的手冊）"
                 + (f"、`{DESIGN}`（視覺設計的檢討）" if has_render() else "；算圖/ 是空的，視覺設計的檢討這一趟沒有做，回條要寫明"))
        final_res = await run_reply(parts + "。第二趟的回條第 1、2 節改寫：哪幾張的手冊你覺得事實摘要不夠寫、哪幾張加了 svg。")
        log("Trip 2 complete (manual JSON + design review + reply slip):", final_res)
        # 各節的 JSON 不在這裡合併：我們這一邊核對以後用 scripts/make_gemini_handoff.py --fill-quotes 填教科書原句、
        # 併成 <課>/_archive/build/manual_<deck>.json，再跑 html_manual.py。


# ---------------- 停用的兩步（留著不刪，不會被呼叫；理由在檔頭） ----------------
def _disabled_d1_blueprint():
    """停用（2026-12-09）：另一個引擎自己排張序、挑版型。張序現在由我們這一邊排成講述大綱（AGENTS.md 硬規則 25）。
    原來的提示詞要它照張數與版型的配比排出整講的張單；那些要求已經拿掉，這裡只留步驟的骨架當紀錄。"""
    out_p = f"{HDIR}/outline_{DECK}.json"
    return run_labeled(
        "d1:blueprint",
        f"""（停用的步驟，不要執行。）原來的任務：讀交接資料夾的事實摘要與課程設定，設計 `{DECK}` 的完整張單，寫入 `{out_p}`。
現在的做法：張序看 `{OUTLINE}`（我們這一邊寫的講述大綱）；你覺得講不通的地方寫在回條。""",
        role=f"[disabled] Blueprint ({DECK})",
        model=model_for("d1"),
    )


def _disabled_e_assemble():
    """停用（2026-12-09）：最後的組裝、產檔、算圖、產教師手冊的網頁、交件。這些需要操作電腦的事收回我們這一邊
    （教師 2026-12-03）。原來的提示詞要它把各個檢查跑到全部通過再回報；那些檢查抓不到「講不下去」，也已經拿掉。"""
    return run_labeled(
        "e:assemble_and_verify",
        f"""（停用的步驟，不要執行。）原來的任務：把各節的句子組裝進 `{CD}/sources/`、產檔、算圖、產教師手冊的網頁、更新清單。
現在的做法：這些由我們這一邊的主 session 做；你交句子檔、母圖、回條、手冊的 JSON 與視覺設計的檢討就好。""",
        role=f"[disabled] Build & Render ({DECK})",
        model=model_for("e"),
    )

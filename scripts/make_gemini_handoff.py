# -*- coding: utf-8 -*-
"""階段 1 → 階段 2/3 跨工具交接打包器（Claude 研究＋先期構想種子 → Gemini D1–D5 分步產製）。

設計目的（2026-11-28 初版；2026-11-29 納編 `design_seed_<deck>.md` 與 D1–D5）：
  - 階段 0（工具與教科書切圖）與階段 1（教科書事實帳抽取／反駁／裁決、國考選題、文獻查核）在 Claude Code 完成後，
    趁 Claude 完整掌握整章結構，先產出輕量先期構想種子 `design_seed_<deck>.md`（教學取捨動線、自繪示意圖組織學
    必畫／禁畫規格、真流程圖 vs 非流程圖分流、獨立病種防合流紅線；嚴禁預寫逐張電報草稿句），再由本工具將
    `facts_R.json`、`facts_X.json`、`exam_candidates.json` 與構想種子打包至 `<課程>/_archive/gemini_handoff/<deck>/`。
  - 接手的 Gemini 不必重讀整本 OCR、不必上網重做文獻研究，也不必在單一對話塞入上千條事實，拆成 D1–D5 短步驟
    （或透過 `workflows/gemini_stage23.py` 派獨立乾淨 context 代理）即可零壓縮完成投影片與講台教師參考手冊。

產出（位於 `<課程>/_archive/gemini_handoff/<deck>/`）：
  1. `design_seed_<deck>.md`：Claude 先期教學動線與繪圖組織學構想種子（若尚不存在，自動由範本建立骨架提醒補齊）。
  2. `handoff_to_gemini.md`：一頁式執行規格、矛盾裁決摘要、國考題號、可用課本圖清單、D1–D5＋E 分步啟動指令。
  3. `seg_<段號>.md`：各教科書段落的精簡中文事實摘要（自動濾除教科書英文原句，保留頁碼、ID 與關鍵數據）。
  4. `lit_verified.md`：已查核外部文獻摘要（提醒全講附 `<!-- src: -->` 上限 ≤8 張）。
  5. `gemini_stage23_args.json`：供 `workflows/gemini_stage23.py` 分步呼叫的參數檔。

用法：
  cd "<kit>/scripts" && SLIDEKIT_MATERIALS="<materials>" PYTHONIOENCODING=utf-8 \
    python make_gemini_handoff.py --course <course> [--deck <deck>] [--segments S07,S08,S09] [--seed <seed.md>]
"""
import argparse
import glob
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


def _clean_zh_fact(item):
    """取事實條目的中文陳述（絕不輸出教科書英文原句 quote/verbatim）。"""
    for k in ("claim_zh", "fact_zh", "text_zh", "summary_zh", "zh", "claim", "fact", "text"):
        v = item.get(k)
        if isinstance(v, str) and v.strip():
            ascii_letters = sum(1 for c in v if ("A" <= c <= "Z") or ("a" <= c <= "z"))
            cjk = sum(1 for c in v if "\u4e00" <= c <= "\u9fff")
            if cjk == 0 and ascii_letters > 25:
                continue
            return v.strip()
    return ""


def _check_design_seed(text):
    """檢查先期構想種子是否誤放入逐張素材池草稿或純英文原句，回傳 (is_filled, warnings)。"""
    warns = []
    if "（例：先用 3–4 張鋪墊" in text and "`S__–S__`" in text:
        return False, ["尚為空白範本骨架，請由 Claude 主 session 或執行 workflows/lecture-seed.js 填入實質構想後再交棒"]
    if re.search(r"<!--\s*type:\s*(left|flash|table3|diagram|stats|quiz)", text):
        warns.append("偵測到疑似素材池 HTML 版型註解（design_seed 應只寫教學問題意識與繪圖規格，勿預寫逐張草稿以免錨定語法）")
    in_code = False
    for idx, ln in enumerate(text.splitlines(), 1):
        s = ln.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not s or s.startswith("#"):
            continue
        ascii_letters = sum(1 for c in s if ("A" <= c <= "Z") or ("a" <= c <= "z"))
        cjk = sum(1 for c in s if "\u4e00" <= c <= "\u9fff")
        if cjk == 0 and ascii_letters > 45 and "_" not in s and "/" not in s:
            warns.append(f"第 {idx} 行疑似純英文長句（嚴禁放入教科書英文原句）")
            break
    return True, warns


def main():
    ap = argparse.ArgumentParser(description="產出階段 1 → Gemini 階段 2/3（D1–D5）輕量分片交接包")
    ap.add_argument("--course", required=True, help="課程名稱或 course.yaml 路徑")
    ap.add_argument("--deck", help="指定 deck 名稱（預設取第一個 deck）")
    ap.add_argument("--segments", help="只打包這幾段事實（逗號分隔，例 S07,S08,S09；預設全收）")
    ap.add_argument("--topics", help="只打包這幾個文獻主題（逗號分隔，例 mgs_who2022,mgs_descent；預設全收）")
    ap.add_argument("--seed", help="指定既有先期構想種子 .md 路徑（預設讀或建立於交接資料夾內 design_seed_<deck>.md）")
    a = ap.parse_args()

    C = common.load_course(a.course)
    cd = C["dir"]
    cname = os.path.basename(os.path.normpath(cd))
    cfg = dict(C)
    decks = cfg.get("decks") or {}
    deck = a.deck or next(iter(decks.keys()), "main")
    dcfg = decks.get(deck) or {}

    out_dir = os.path.join(cd, "_archive", "gemini_handoff", deck)
    os.makedirs(out_dir, exist_ok=True)

    seg_filter = {x.strip() for x in a.segments.split(",") if x.strip()} if a.segments else None
    top_filter = {x.strip() for x in a.topics.split(",") if x.strip()} if a.topics else None

    # 1. 讀取分段事實檔 facts/seg/*_final.json 或退回 facts/facts_R.json
    seg_files = sorted(glob.glob(os.path.join(cd, "facts", "seg", "*_final.json")))
    seg_summaries = []
    contradictions_all = []

    if seg_files:
        for sf in seg_files:
            sid = os.path.basename(sf).replace("_final.json", "")
            if seg_filter and sid not in seg_filter:
                continue
            data = json.load(open(sf, encoding="utf-8"))
            items = data.get("facts") or data.get("items") or (data if isinstance(data, list) else [])
            contras = data.get("contradictions") or []
            lines = [f"# 段落事實摘要：{sid}", ""]
            qlines = [f"# 講台教師參考手冊專用原文引句索引（僅供 D5 使用）：{sid}", ""]
            cnt = 0
            last_h = None
            for it in items:
                if not isinstance(it, dict):
                    continue
                fid = it.get("id", "")
                pg = it.get("page") or it.get("pages") or ""
                hd = it.get("heading") or ""
                zh = _clean_zh_fact(it)
                if not zh:
                    continue
                if hd and hd != last_h:
                    lines.append(f"\n### {hd}")
                    qlines.append(f"\n### {hd}")
                    last_h = hd
                cnt += 1
                fig_tag = f" [Fig.{it['fig']}]" if it.get("fig") else ""
                lines.append(f"- `{fid}` (p.{pg}{fig_tag})：{zh}")
                qt = str(it.get("quote") or "").strip()
                if qt:
                    qlines.append(f"- (Robbins 11e p.{pg}{fig_tag}) \"{qt}\"")
            if contras:
                lines.append("\n## 課本內部前後不一致（上投影片時須前後並陳並附頁碼）")
                for c in contras:
                    cid = c.get("id", "")
                    desc = _clean_zh_fact(c) or c.get("note", "") or c.get("summary", "")
                    if desc:
                        lines.append(f"- `{cid}`：{desc}")
                        contradictions_all.append(f"- `{sid}` `{cid}`：{desc}")
            seg_out = os.path.join(out_dir, f"seg_{sid}.md")
            open(seg_out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
            q_out = os.path.join(out_dir, f"quotes_{sid}.md")
            open(q_out, "w", encoding="utf-8", newline="\n").write("\n".join(qlines) + "\n")
            seg_summaries.append((sid, cnt, f"seg_{sid}.md"))
    else:
        fr_p = os.path.join(cd, "facts", "facts_R.json")
        if os.path.exists(fr_p):
            fr = json.load(open(fr_p, encoding="utf-8"))
            items = fr.get("facts") or (fr if isinstance(fr, list) else [])
            by_seg = {}
            for it in items:
                if not isinstance(it, dict):
                    continue
                fid = str(it.get("id", "ALL"))
                sid = fid.split("-")[0] if "-" in fid else "ALL"
                if seg_filter and sid not in seg_filter:
                    continue
                by_seg.setdefault(sid, []).append(it)
            for sid, s_items in sorted(by_seg.items()):
                lines = [f"# 段落事實摘要：{sid}", ""]
                qlines = [f"# 講台教師參考手冊專用原文引句索引（僅供 D5 使用）：{sid}", ""]
                cnt = 0
                for it in s_items:
                    zh = _clean_zh_fact(it)
                    if not zh:
                        continue
                    cnt += 1
                    pg = it.get("page", "")
                    lines.append(f"- `{it.get('id','')}` (p.{pg})：{zh}")
                    qt = str(it.get("quote") or "").strip()
                    if qt:
                        qlines.append(f"- (Robbins 11e p.{pg}) \"{qt}\"")
                seg_out = os.path.join(out_dir, f"seg_{sid}.md")
                open(seg_out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
                q_out = os.path.join(out_dir, f"quotes_{sid}.md")
                open(q_out, "w", encoding="utf-8", newline="\n").write("\n".join(qlines) + "\n")
                seg_summaries.append((sid, cnt, f"seg_{sid}.md"))

    # 2. 外部查核文獻 facts_X.json（含投影片精練 claim_zh、講台手冊深層 manual_detail_zh 與課本對照 conflicts）
    fx_p = os.path.join(cd, "facts", "facts_X.json")
    lit_count = 0
    conflict_count = 0
    lit_lines = [
        "# 已經雙重 PubMed／指引查核之外部文獻摘要",
        "",
        "- **投影片使用原則（D3/D4）**：全講附 `<!-- src: -->` 出處上限 **≤ 8 張**（只取精練一句話 `claim_zh`，不把試驗細節搬上投影片）。",
        "- **講台教師參考手冊使用原則（D5，硬規則 24）**：請充分運用下方每條的「手冊深層細節」與「文獻 vs Robbins 對照」寫入每張 600 字參考資料。",
        "",
        "## A. 補充文獻主張（Verified Claims）",
        "",
    ]
    if os.path.exists(fx_p):
        fx = json.load(open(fx_p, encoding="utf-8"))
        x_items = fx.get("claims") or fx.get("facts") or (fx if isinstance(fx, list) else [])
        for it in x_items:
            if not isinstance(it, dict):
                continue
            tpc_field = str(it.get("topic") or "")
            id_prefix = str(it.get("id") or "").split("-")[0]
            if top_filter and (tpc_field not in top_filter) and (id_prefix not in top_filter):
                continue
            fid = it.get("id", "")
            cit = it.get("slide_cite") or ""
            if not cit and isinstance(it.get("citation"), dict):
                cd_d = it["citation"]
                cit = f"{cd_d.get('journal','')} {cd_d.get('year','')}; PMID {cd_d.get('pmid','')}".strip()
            zh = _clean_zh_fact(it)
            if not zh:
                continue
            lit_count += 1
            lit_lines.append(f"- `{fid}` {cit}：{zh}")
            mdet = (it.get("manual_detail_zh") or "").strip()
            if mdet:
                lit_lines.append(f"  - 講台手冊深層細節：{mdet}")

        x_confs = fx.get("conflicts") if isinstance(fx, dict) else []
        if x_confs:
            lit_lines.extend(["", "## B. 最新分類／臨床指引與 Robbins 11e 差異（醫學系並列評析＋講台手冊詳解）", ""])
            for cf in x_confs:
                if not isinstance(cf, dict) or cf.get("verified") is False:
                    continue
                tpc_field = str(cf.get("topic") or "")
                if top_filter and tpc_field not in top_filter:
                    continue
                pg = cf.get("textbook_page") or "?"
                tb_stmt = _clean_zh_fact({"zh": cf.get("robbins") or cf.get("textbook") or ""}) or "見對應頁碼"
                pap_stmt = _clean_zh_fact(cf) or _clean_zh_fact({"zh": cf.get("paper") or ""})
                cit = cf.get("slide_cite") or ""
                if not cit and isinstance(cf.get("citation"), dict):
                    cd_d = cf["citation"]
                    cit = f"{cd_d.get('journal','')} {cd_d.get('year','')}; PMID {cd_d.get('pmid','')}".strip()
                if pap_stmt:
                    conflict_count += 1
                    lit_lines.append(f"- `{tpc_field}` (Robbins p.{pg} vs {cit})：課本「{tb_stmt}」↔ 新文獻／指引「{pap_stmt}」")
                    mdet = (cf.get("manual_detail_zh") or "").strip()
                    if mdet:
                        lit_lines.append(f"  - 講台手冊深層細節：{mdet}")
    open(os.path.join(out_dir, "lit_verified.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lit_lines) + "\n")

    # 3. 國考候選題與圖片清單指標
    exam_p = os.path.join(cd, "_archive", "gather", "exam", "exam_candidates.json")
    exam_info = "`_archive/gather/exam/exam_candidates.json`" if os.path.exists(exam_p) else "見課程 `_archive/exam/` 或 `handoff.md`"
    rob_list_p = os.path.join(cd, "assets", "images", "Robbins抽圖", "圖片清單.md")
    img_info = "`assets/images/Robbins抽圖/圖片清單.md`" if os.path.exists(rob_list_p) else "見 `assets/images/` 各子資料夾"

    hours = dcfg.get("hours", 2)
    sections = dcfg.get("sections", 3 if hours == 2 else 4)
    cap = dcfg.get("cap", 150 if hours == 3 else 110)
    per_sec = dcfg.get("per_section", [28, 45])
    qbank = dcfg.get("question_bank", "醫師")

    # 4. 先期構想種子 design_seed_<deck>.md（處理既有檔或由範本建立骨架）
    seed_filename = f"design_seed_{deck}.md"
    seed_target = os.path.join(out_dir, seed_filename)
    alt_gather_seed = os.path.join(cd, "_archive", "gather", seed_filename)
    if a.seed and os.path.exists(a.seed):
        if os.path.abspath(a.seed) != os.path.abspath(seed_target):
            shutil.copyfile(a.seed, seed_target)
    elif not os.path.exists(seed_target) and os.path.exists(alt_gather_seed):
        shutil.copyfile(alt_gather_seed, seed_target)
    elif not os.path.exists(seed_target):
        tpl_p = os.path.join(common.KIT, "templates", "design_seed.template.md")
        if os.path.exists(tpl_p):
            tpl_txt = open(tpl_p, encoding="utf-8").read()
            tpl_txt = (
                tpl_txt.replace("{course}", cname)
                .replace("{deck}", deck)
                .replace("{cap}", str(cap))
                .replace("{sections}", str(sections))
            )
            open(seed_target, "w", encoding="utf-8", newline="\n").write(tpl_txt)

    seed_filled = False
    seed_warns = []
    if os.path.exists(seed_target):
        seed_txt = open(seed_target, encoding="utf-8").read()
        seed_filled, seed_warns = _check_design_seed(seed_txt)

    seed_status = (
        f"`{seed_filename}`（已填妥先期教學動線與組織學繪圖構想）"
        if seed_filled
        else f"`{seed_filename}`（⚠️ 目前為空白範本骨架，請先在 Claude 填妥或執行 `workflows/lecture-seed.js` 再交棒）"
    )

    seg_table = "\n".join(f"| `{sid}` | {cnt} 條 | `{fn}` |" for sid, cnt, fn in seg_summaries) or "| （無分段檔） | — | 請讀 `facts/facts.md` |"
    contra_block = "\n".join(contradictions_all) if contradictions_all else "- （無紀錄或見 `facts/facts.md`）"

    handoff_md = f"""# Claude → Gemini 跨工具交接單：`{cname}` / `{deck}`

> **核心原則（防 Context 暴漲與語法錨定）**：
> 1. **禁止在 Gemini 重做文獻搜尋或重讀整本 OCR**：階段 1 研究與先期教學／繪圖構想已由 Claude 完成並切分為下方輕量檔案；撰寫哪一節只讀對應的 `seg_S??.md`。
> 2. **先讀 Claude 先期構想種子 `{seed_filename}`**：內含各節張數配速與 0 考題刪減建議、自繪示意圖組織學必畫／禁畫結構（Must-Show / Must-NOT-Draw）、真流程圖 vs 非流程圖分流與獨立病種防合流紅線；但**故意不預寫逐張草稿句**，讓 Gemini `D3` 直接寫出自然台灣醫學中文。
> 3. **嚴格拆成 D1–D5 短步驟（或執行 `workflows/gemini_stage23.py` 派獨立單次代理）**：絕不在單一長對話連續跑完大綱、生圖、百張撰稿、手冊與算圖。
> 4. **Orchestrator（Medium）只做 Step E 機械組裝／算圖／交件**：`D1–D5`（含講台教師參考手冊逐張 600 字內文）一律用高強度模型（High）。

## 1. 本講硬規格與先期構想種子

- **課程資料夾**：`courses/{cname}/`（deck：`{deck}`）
- **Claude 先期教學與繪圖構想種子**：{seed_status}
- **畫幅與設計**：`16:9`（`13.333×7.5`）、`slate` 預設設計（底色 `#F8FAFC`）、大一號字（正文 ≥28pt，表格／標籤 ≥24pt，出處 ≥16pt，零備忘稿）
- **時數與張數上限**：{hours} 小時、分 **{sections} 節**（上限 **{cap} 張**，每節範圍 `{per_sec}`；寧可刪 0 考題次要主題並記待裁決清單，**絕對禁止壓縮核心主題或寫電報體**）
- **雙語與字數門檻**：`bilingual: per_slide`（每次專有名詞皆寫 `中文(English)`，括號英文不變淡；`16:9` 建議 `char_warn: 195, char_red: 230`）
- **國考題庫**：`{qbank}`（目標 15–18 題，題庫不足時全收並列待裁決清單；來源：{exam_info}）
- **可用課本與實拍圖清單**：{img_info}
- **講台教師參考手冊（硬規則 24，必交）**：`_archive/build/manual_{deck}.json` → `成品/教師參考手冊_{deck}.html`（不附原投影片圖，西醫與中醫／國考逐張約 600 字參考資料）

## 2. 已切分之輕量事實帳（撰寫某節時只讀該節檔案）

| 段落 | 條目數 | 輕量摘要檔（同資料夾） |
|---|---|---|
{seg_table}
| 外部文獻 | {lit_count} 條主張＋{conflict_count} 條指引差異 | `lit_verified.md`（投影片附 `src:` ≤8 張；深層細節全數供 D5 教師手冊用） |

### 課本內部前後不一致提醒（上投影片時前後並陳並附頁碼）
{contra_block}

## 3. 視覺設計、寫作語法、生圖去背與講台手冊四大鐵律

1. **嚴禁假流程圖與跨病種錯誤合流（硬規則 23）**：
   - 全講原生流程圖（`flow_shapes.py`）**僅限 4–6 張真正具時間／因果序列的病程**（排法輪流、零編號）。
   - 平行分類、解剖回流對比、年齡分佈、染色組合與鑑別陷阱，必須輪流改用**六種非流程圖設計構想**：①透明去背機轉示意圖(`flash`)、②透明去背解剖地圖＋禁忌推演(`flash`+`left`)、③白底細框結構矩陣(`diagram`，`light: "FFFFFF"`)、④`slate` 無箭頭平行鑑別表(`table3`，**嚴禁把兒童良性病與成人惡性處置畫箭頭合流**)、⑤無框大字數據欄(`stats`，頂行大字 ≤6 字防斷行)、⑥30pt 自問自答推演張(`left`)。
2. **自然嚴謹的台灣醫學中文（消除 terse 電報體與翻譯腔）**：
   - 寫有主詞、動詞與因果連接詞的完整句子，適度帶入自然課堂轉折（「其實」「不過」「反過來」「為什麼…？因為…」與半形括號旁註）。
   - `flash`、`table3`、`diagram` 的標題與上方引導句各控制在 **1 行內**，把垂直空間完整留給圖表。
3. **Robbins 素雅無字母圖 ＋ `RGBA` 外圍透明去背**：
   - 照 `{seed_filename}` 第 2 節的組織學 Must-Show / Must-NOT-Draw 規格產無黑框、低飽和粉彩、零內嵌文字與箭頭之母圖 → 必跑 `python <kit>/scripts/debg_schematic.py --batch-specs "<課程>/_archive/runway/labels_nb/*.json"` 將外圍白底轉為 `RGBA` 透明（`alpha = 0`、`halo: false`，100% 保留內部白色肝醣胞質／空暈／管腔）並將 HTML 版 `*_標籤.png` 外框染為 `#F8FAFC`。
4. **講台教師參考手冊 HTML（硬規則 24）**：
   - 不附原投影片圖，張號 1 對 1 對齊，除封面與分節張外每張目標 **550–680 字**（3–5 段帶小標），零 `Sxx-xxx` 事實代號與改稿標記。

## 4. D1–D5＋E 雙軌平行執行拓樸（可開平行短對話，或直接執行 `workflows/gemini_stage23.py`）

> **平行加速結構（零檔案寫入衝突）**：
> - **`D1` 必須最先跑**（約 3–5 分鐘，鎖定所有投影片 `slug` 與自繪圖檔名 `<name>_M`）。
> - **`D1` 一完成即可雙軌平行開 2 個對話視窗同時做**：
>   - **平行軌 A（`D2` 生圖去背軌）**：只改 `assets/images/生成圖/` 與 `_archive/runway/labels_nb/`。
>   - **平行軌 B（`D3 → D4 → D5` 文字與手冊軌）**：只改 `_archive/gemini_handoff/{deck}/sec*.md` 與 `manual*.json`（`D3` 直接嵌入 `D1` 鎖定的圖檔名即可開寫，不必等 `D2` 畫完；且 `D3`、`D4`、`D5` 各自的各節之間也能橫向開平行對話）。
> - 兩軌都完成後合流至 **`Step E`（Orchestrator 組裝、算圖、`html_manual` 與交件）**。

- **Step D1（起點，高強度 High — 視覺藍圖與矩陣／真流程圖規格）**：
  > 讀 `courses/{cname}/_archive/gemini_handoff/{deck}/handoff_to_gemini.md`、`{seed_filename}`、`brief.md`、`course.yaml` 與各 `seg_*.md` 標題，將先期教學取捨與繪圖規格落實為 `{deck}` Gentle Introduction 完整張單（上限 {cap} 張，真流程圖 ≤6 張，其餘配妥六種非流程圖版型，並鎖定每張示意圖檔名 `<name>_M` 與 `must_show`/`must_not_draw`），輸出 `_archive/gemini_handoff/{deck}/outline_{deck}.json`、`course.yaml` `diagrams` 與 `sources/{deck}-flows.json`（跑 `draw_flow.py` 驗過）後收尾。
- **Step D2（平行軌 A，高強度 High — 素雅示意圖平行生成＋`debg_schematic.py` 透明去背＋雙語標籤）**：
  > 讀 `_archive/gemini_handoff/{deck}/outline_{deck}.json`、`{seed_filename}` 第 2 節組織學規格與 `.antigravity_memory/nanobanana_robbins_style.md`，平行呼叫 `image-generator` 產出無字母圖（嚴格核對 Must-Show 細胞層次與 Must-NOT-Draw 防錯紅線），寫妥 `_archive/runway/labels_nb/*.json`，執行 `debg_schematic.py --batch-specs` 完成 `RGBA` 透明去背與標籤驗證，並寫出 `成品/Runway重繪說明_{deck}.md` 後收尾。
- **Step D3（平行軌 B-1，高強度 High — 按節自然醫學中文初稿撰寫）**：
  > 依 `outline_{deck}.json` 與 `{seed_filename}` 教學轉折問題意識，逐節（各節可平行）只讀對應的 `seg_*.md`、`lit_verified.md` 與 `glossary.md`，從頭以嚴謹平易近人的台灣醫學中文撰寫各節素材池初稿 `sec1_raw.md`…`sec{sections}_raw.md`（單行標題與引導句、獨立病種零合流）。
- **Step D4（平行軌 B-2，高強度 High — 換一雙眼睛按節 Deep Rephrase 與事實守門）**：
  > 逐節（各節可平行）換一雙眼睛審閱 `sec*_raw.md` 對照事實帳，消除任何殘留電報體、LLM 套語或直譯腔，核對數字／頁碼／程度詞無誤，定稿寫入 `sec1_polished.md`…`sec{sections}_polished.md`。
- **Step D5（平行軌 B-3，高強度 High — 按節撰寫講台教師參考手冊 JSON，硬規則 24）**：
  > 逐節（各節可平行，且不必等 D2 圖片）對照 `sec*_polished.md`、事實帳、`lit_verified.md` 深層細節與國考候選題，撰寫講台參考資料並合併為 `_archive/build/manual_{deck}.json`（不附原投影片圖，西醫與中醫／國考逐張約 600 字〔目標 550–680 字〕，零 `Sxx-xxx` 代號與改稿雜訊）。
- **Step E（合流收尾，Orchestrator / Medium — 機械組裝、LibreOffice 實排檢查、`html_manual` 與雲端交件）**：
  > 將 `sec*_polished.md` 組裝入課程素材池與 `sources/decks/{deck}.md`（保護同課程其他講次行號），依序執行 `style_check.py`、`gen_pptx.py`、`strip_notes.py --check`、`export_pdf.py`、`check_render.py`、`html_deck.py`、**`html_manual.py`**，目視檢查縮圖拼板、產出 `參考資料` 與 `待教師裁決清單`（含 `.docx`），並照工作區 `AGENTS.md` 第 7 節單次複製交件。
"""

    handoff_path = os.path.join(out_dir, "handoff_to_gemini.md")
    open(handoff_path, "w", encoding="utf-8", newline="\n").write(handoff_md)

    wf_args = {
        "kit": common.KIT,
        "materials": os.path.dirname(os.path.dirname(cd)),
        "course": cname,
        "deck": deck,
        "handoff_dir": out_dir,
        "design_seed": seed_target,
        "cap": cap,
        "sections": sections,
        "segments": [s[0] for s in seg_summaries],
        "done": {},
    }
    open(os.path.join(out_dir, "gemini_stage23_args.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(wf_args, ensure_ascii=False, indent=2) + "\n"
    )
    print(f"OK -> {handoff_path}（分段摘要 {len(seg_summaries)} 份、外部文獻 {lit_count} 條、構想種子 {'已備妥' if seed_filled else '骨架待填'}）")
    for w in seed_warns:
        print(f"  [注意] {seed_filename}: {w}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

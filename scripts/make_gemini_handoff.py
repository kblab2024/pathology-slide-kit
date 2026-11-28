# -*- coding: utf-8 -*-
"""階段 1 → 階段 2 跨工具交接打包器（Claude 研究收尾 → Gemini 分步撰寫／生圖／擴寫）。

設計目的（2026-11-28）：
  - 階段 0（工具與教科書切圖）與階段 1（教科書事實帳抽取／反駁／裁決、國考選題、文獻查核）在 Claude Code 完成後，
    執行本工具把龐大的 `facts_R.json`、`facts_X.json`、`exam_candidates.json` 與圖片清單，切分成**輕量、無英文原句、
    按段落分片**的交接資料夾 `<課程>/_archive/gemini_handoff/<deck>/`。
  - 接手的 Gemini 不必重讀整本 OCR、不必上網重做文獻研究，也不必在單一對話塞入上千條事實，徹底消除長對話頻繁壓縮（compact）。

產出（位於 `<課程>/_archive/gemini_handoff/<deck>/`）：
  1. `handoff_to_gemini.md`：一頁式執行規格、矛盾裁決摘要、國考題號、可用課本圖清單、四步拆解啟動指令。
  2. `seg_<段號>.md`：各教科書段落的精簡中文事實摘要（自動濾除教科書英文原句，保留頁碼、ID 與關鍵數據）。
  3. `lit_verified.md`：已查核外部文獻摘要（提醒全講附 `<!-- src: -->` 上限 ≤8 張）。
  4. `gemini_stage23_args.json`：供多代理執行器分步呼叫的參數檔。

用法：
  cd "<kit>/scripts" && SLIDEKIT_MATERIALS="<materials>" PYTHONIOENCODING=utf-8 \
    python make_gemini_handoff.py --course <course> [--deck <deck>] [--segments S07,S08,S09]
"""
import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


def _clean_zh_fact(item):
    """取事實條目的中文陳述（絕不輸出教科書英文原句 quote/verbatim）。"""
    for k in ("claim_zh", "fact_zh", "text_zh", "summary_zh", "zh", "claim", "fact", "text"):
        v = item.get(k)
        if isinstance(v, str) and v.strip():
            # 若整句幾乎是純英文（可能是原文 quote），跳過
            ascii_letters = sum(1 for c in v if ("A" <= c <= "Z") or ("a" <= c <= "z"))
            cjk = sum(1 for c in v if "\u4e00" <= c <= "\u9fff")
            if cjk == 0 and ascii_letters > 25:
                continue
            return v.strip()
    return ""


def main():
    ap = argparse.ArgumentParser(description="產出階段 1 → Gemini 階段 2/3 輕量分片交接包")
    ap.add_argument("--course", required=True, help="課程名稱或 course.yaml 路徑")
    ap.add_argument("--deck", help="指定 deck 名稱（預設取第一個 deck）")
    ap.add_argument("--segments", help="只打包這幾段事實（逗號分隔，例 S07,S08,S09；預設全收）")
    ap.add_argument("--topics", help="只打包這幾個文獻主題（逗號分隔，例 mgs_who2022,mgs_descent；預設全收）")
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
                    last_h = hd
                cnt += 1
                fig_tag = f" [Fig.{it['fig']}]" if it.get("fig") else ""
                lines.append(f"- `{fid}` (p.{pg}{fig_tag})：{zh}")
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
                cnt = 0
                for it in s_items:
                    zh = _clean_zh_fact(it)
                    if not zh:
                        continue
                    cnt += 1
                    lines.append(f"- `{it.get('id','')}` (p.{it.get('page','')})：{zh}")
                seg_out = os.path.join(out_dir, f"seg_{sid}.md")
                open(seg_out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
                seg_summaries.append((sid, cnt, f"seg_{sid}.md"))

    # 2. 外部查核文獻 facts_X.json
    fx_p = os.path.join(cd, "facts", "facts_X.json")
    lit_count = 0
    lit_lines = ["# 已查核外部文獻摘要（全講附 src 出處上限 ≤ 8 張）", ""]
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
    open(os.path.join(out_dir, "lit_verified.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lit_lines) + "\n")

    # 3. 國考候選題與圖片清單指標
    exam_p = os.path.join(cd, "_archive", "gather", "exam", "exam_candidates.json")
    exam_info = f"`_archive/gather/exam/exam_candidates.json`" if os.path.exists(exam_p) else "見課程 `_archive/exam/` 或 `handoff.md`"
    rob_list_p = os.path.join(cd, "assets", "images", "Robbins抽圖", "圖片清單.md")
    img_info = "`assets/images/Robbins抽圖/圖片清單.md`" if os.path.exists(rob_list_p) else "見 `assets/images/` 各子資料夾"

    hours = dcfg.get("hours", 2)
    sections = dcfg.get("sections", 3 if hours == 2 else 4)
    cap = dcfg.get("cap", 150 if hours == 3 else 110)
    per_sec = dcfg.get("per_section", [28, 45])
    qbank = dcfg.get("question_bank", "醫師")

    seg_table = "\n".join(f"| `{sid}` | {cnt} 條 | `{fn}` |" for sid, cnt, fn in seg_summaries) or "| （無分段檔） | — | 請讀 `facts/facts.md` |"
    contra_block = "\n".join(contradictions_all) if contradictions_all else "- （無紀錄或見 `facts/facts.md`）"

    handoff_md = f"""# Claude → Gemini 跨工具交接單：`{cname}` / `{deck}`

> **核心原則（防 Context 暴漲與頻繁壓縮）**：
> 1. **禁止在 Gemini 重做文獻搜尋或重讀整本 OCR**：階段 1 研究已由 Claude 完成並切分為下方輕量段落檔；撰寫哪一節只讀對應的 `seg_S??.md`。
> 2. **嚴格拆步執行（4 個短步驟或透過 `workflows/gemini_stage23.py` 派獨立單次代理）**：絕不在同一個長對話裡連續跑完大綱、20 張生圖、百張撰稿與算圖。
> 3. **Orchestrator（Medium）只做機械組裝／算圖／交件**：醫學內容撰寫、圖表邏輯與深度語法擴寫一律用高強度模型（High）。

## 1. 本講硬規格

- **課程資料夾**：`courses/{cname}/`（deck：`{deck}`）
- **畫幅與設計**：`16:9`（`13.333×7.5`）、`slate` 預設設計（底色 `#F8FAFC`）、大一號字（正文 ≥28pt，表格／標籤 ≥24pt，出處 ≥16pt，零備忘稿）
- **時數與張數上限**：{hours} 小時、分 **{sections} 節**（上限 **{cap} 張**，每節範圍 `{per_sec}`；寧可刪 0 考題次要主題並記待裁決清單，**絕對禁止壓縮核心主題或寫電報體**）
- **雙語與字數門檻**：`bilingual: per_slide`（每次專有名詞皆寫 `中文(English)`，括號英文不變淡；`16:9` 建議 `char_warn: 195, char_red: 230`）
- **國考題庫**：`{qbank}`（目標 15–18 題，題庫不足時全收並列待裁決清單；來源：{exam_info}）
- **可用課本與實拍圖清單**：{img_info}

## 2. 已切分之輕量事實帳（撰寫某節時只讀該節檔案）

| 段落 | 條目數 | 輕量摘要檔（同資料夾） |
|---|---|---|
{seg_table}
| 外部文獻 | {lit_count} 條 | `lit_verified.md`（全講附 `src:` 上限 ≤8 張） |

### 課本內部前後不一致提醒（上投影片時前後並陳並附頁碼）
{contra_block}

## 3. 視覺設計、寫作語法與生圖去背三大鐵律（`uro2` 草稿 4 定版）

1. **嚴禁假流程圖（硬規則 23）**：
   - 全講原生流程圖（`flow_shapes.py`）**僅限 4–6 張真正具時間／因果序列的病程**（排法輪流、零編號）。
   - 平行分類、解剖回流對比、年齡分佈、染色組合與鑑別陷阱，必須輪流改用**六種非流程圖設計構想**：①透明去背機轉示意圖(`flash`)、②透明去背解剖地圖＋禁忌推演(`flash`+`left`)、③白底細框結構矩陣(`diagram`，`light: "FFFFFF"`)、④`slate` 無箭頭平行鑑別表(`table3`，**嚴禁把兒童良性病與成人惡性治療畫箭頭合流**)、⑤無框大字數據欄(`stats`，頂行大字 ≤6 字防斷行)、⑥30pt 自問自答推演張(`left`)。
2. **自然嚴謹的台灣醫學中文（消除 terse 電報體與翻譯腔）**：
   - 寫有主詞、動詞與因果連接詞的完整句子，適度帶入自然課堂轉折（「其實」「不過」「反過來」「為什麼…？因為…」與半形括號旁註）。
   - `flash`、`table3`、`diagram` 的標題與上方引導句各控制在 **1 行內**，把垂直空間完整留給圖表。
3. **Robbins 素雅無字母圖 ＋ `RGBA` 外圍透明去背**：
   - 影像模型產無黑框、低飽和粉彩、零內嵌文字與箭頭之母圖 → 必跑 `python <kit>/scripts/debg_schematic.py --spec <標籤.json>` 將外圍白底轉為 `RGBA` 透明（`alpha = 0`、`halo: false`，100% 保留內部白色肝醣胞質／空暈／管腔）並將 HTML 版 `*_標籤.png` 外框染為 `#F8FAFC`、驗證左右標籤白邊不壓圖。

## 4. 四步短 Context 執行流程（可直接複製啟動各步對話，或執行 `workflows/gemini_stage23.py`）

- **Step D1（高強度 High — 視覺藍圖與矩陣／真流程圖規格）**：
  > 讀 `courses/{cname}/_archive/gemini_handoff/{deck}/handoff_to_gemini.md`、`brief.md`、`course.yaml` 與各 `seg_*.md` 標題，排定 `{deck}` 三節 Gentle Introduction 完整張單（上限 {cap} 張，真流程圖 ≤6 張，其餘配妥六種非流程圖版型與待生圖清單），寫入 `_archive/gemini_handoff/{deck}/outline.json`、`course.yaml` `diagrams` 與 `*-flows.json` 後收尾。
- **Step D2（高強度 High — 素雅示意圖平行生成＋`debg_schematic.py` 透明去背＋雙語標籤）**：
  > 讀 `_archive/gemini_handoff/{deck}/outline.json` 的待生圖清單與 `.antigravity_memory/nanobanana_robbins_style.md`，平行呼叫 `image-generator` 產出無字母圖，寫妥 `_archive/runway/labels_nb/*.json`，執行 `debg_schematic.py --batch-specs` 完成 `RGBA` 透明去背與標籤驗證，並寫出 `Runway重繪說明` 後收尾。
- **Step D3（高強度 High — 分節自然醫學中文撰稿＋Deep Rephrase）**：
  > 依 `_archive/gemini_handoff/{deck}/outline.json`，逐節只讀對應的 `seg_*.md` 與 `lit_verified.md` 撰寫各節素材池，接著換一雙眼睛逐節做 Deep Rephrase（擴張電報體、消除翻譯腔、確認兒童／成人路線零錯誤合流、確認單行標題與引導句），寫入 `_archive/gemini_handoff/{deck}/pool_{deck}.md` 與 `sources/decks/{deck}.md`。
- **Step E（Orchestrator / Medium — 組裝產檔、LibreOffice 實排檢查與雲端交件）**：
  > 將 `pool_{deck}.md` 併入課程素材池（嚴格保護其他講次行號），依序執行 `draw_flow.py`、`style_check.py`、`gen_pptx.py`、`strip_notes.py --check`、`export_pdf.py`、`check_render.py`、`html_deck.py`，目視檢查縮圖拼板、產出 `參考資料` 與 `待教師裁決清單`（含 `.docx`），並照工作區 `AGENTS.md` 第 7 節單次複製交件。
"""

    handoff_path = os.path.join(out_dir, "handoff_to_gemini.md")
    open(handoff_path, "w", encoding="utf-8", newline="\n").write(handoff_md)

    wf_args = {
        "kit": common.KIT,
        "materials": os.path.dirname(os.path.dirname(cd)),
        "course": cname,
        "deck": deck,
        "handoff_dir": out_dir,
        "cap": cap,
        "sections": sections,
        "segments": [s[0] for s in seg_summaries],
        "done": {},
    }
    open(os.path.join(out_dir, "gemini_stage23_args.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(wf_args, ensure_ascii=False, indent=2) + "\n"
    )
    print(f"OK -> {handoff_path}（分段摘要 {len(seg_summaries)} 份、外部文獻 {lit_count} 條）")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

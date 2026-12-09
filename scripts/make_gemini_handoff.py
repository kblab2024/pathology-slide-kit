# -*- coding: utf-8 -*-
"""雙引擎交接的打包器（2026-12-09 版；規則在 AGENTS.md 硬規則 17、24、25，做法在 docs/雙引擎協作工作流.md）。

分工（教師 2026-12-09 定）：張序（講述大綱）、要圖單與寫作單由我們這一邊寫；另一個引擎（Antigravity／Gemini）照要圖單
畫沒有字的母圖、照寫作單寫每一張的句子；教師說這一版可以用以後，它寫教師參考手冊的 JSON、檢討視覺設計；我們核對、組裝。
這支程式做四件事，都不用代理：

  1. 第一趟（預設）：把交接資料夾備齊。講述大綱、要圖單、寫作單、往來紀錄還沒有的放骨架（範本在 templates/）；
     事實帳抽成不含教科書英文原句的中文摘要（有 make_facts_slim.py 就用它的 --no-en，沒有就用內建的抽法）；
     查核過的文獻寫成 lit_verified.md；寫一頁「給另一個引擎_第一趟」（最上面是教師要貼的那一行）；
     寫 workflows/gemini_stage23.py 的參數檔；最後掃一次交接資料夾有沒有教科書的英文原句。
  2. --check：只檢查交接資料夾（三份單子填了沒、欄位齊不齊、有沒有英文原句），不寫任何檔。
  3. --trip 2 --teacher-ok "<教師哪一天說這一版可以用>"：第二趟。把那一版的張序與每張的字列成「定稿張序」，
     寫一頁「給另一個引擎_第二趟」（教師參考手冊的 JSON 怎麼寫、視覺設計的檢討看哪些檔）。沒有 --teacher-ok 不做
     （硬規則 24：教師說這一版可以用以後才寫手冊）。
  4. --fill-quotes <manual_sec*.json …>：它交回的手冊 JSON 經我們核對以後，照每張的 quote_refs（事實編號）
     從事實帳把教科書原句與頁碼填進 quotes、拿掉 quote_refs，併成 <課>/_archive/build/manual_<deck>.json
     （加 --write 才寫檔）。教科書的英文原句不交給另一個引擎，所以由這一步填。

交接資料夾：<課>/_archive/gemini_handoff/<deck>/（--out 可以改到別處，例：試跑時不寫進課程資料夾）。
  我們寫的：講述大綱_<deck>.md、要圖單_<deck>.md、寫作單_<deck>_sec<N>.md、事實摘要/<段>.md、lit_verified.md、
            給另一個引擎_第一趟_<deck>.md、給另一個引擎_第二趟_<deck>.md、定稿張序_<deck>.md、算圖/（主 session 放）、
            gemini_stage23_args.json
  它交回的：sec<N>_written.md（各節的句子檔，素材池格式）、sec<N>_cells.md（流程圖與矩陣格子裡的字，一格一行；
            2026-12-09 起試行，我們用 fill_cells.py 填進規格）、回條_<deck>_第<N>趟.md、視覺設計檢討_<deck>.md（含 2–3 個
            新點子，樣張圖在 design_ideas/）、manual_sec<N>.json；母圖照要圖單寫的位置（預設 <課>/_archive/runway/raw/）
  兩邊都寫：往來紀錄_<deck>.md

不放進交接資料夾的：教科書的英文原句與引句、頁圖、PDF；上課的逐字稿與錄音；學生資料。掃描規則沿用 rewrite_pack.py
（連續 10 個以上英文字、或「」裡引英文的行）：掃到就是 RED、結束碼 1，先拿掉再交。

用法（在 <kit>/scripts 跑）：
  SLIDEKIT_MATERIALS=<教材庫> python make_gemini_handoff.py --course <課> --deck <deck> [--segments S07,S08] [--topics …] [--out <資料夾>]
  SLIDEKIT_MATERIALS=<教材庫> python make_gemini_handoff.py --course <課> --deck <deck> --check [--out <資料夾>]
  SLIDEKIT_MATERIALS=<教材庫> python make_gemini_handoff.py --course <課> --deck <deck> --trip 2 --teacher-ok "<原話或日期>" [--out <資料夾>]
  SLIDEKIT_MATERIALS=<教材庫> python make_gemini_handoff.py --course <課> --deck <deck> --fill-quotes <manual_sec*.json …> [--manual-out <檔>] [--write]
結束碼：0＝可以交；1＝有英文原句（RED）；2＝還有骨架沒填、欄位不齊，或缺 --teacher-ok（還不能交）。

沿革：2026-11-28、11-29 版打包的是先期構想種子 design_seed_<deck>.md 與「D1–D5＋E」的啟動指令，張序交給另一個引擎排。
2026-12-03 照那樣做的兩份講義教師說講不下去，12-09 改成現在的分工（docs/雙引擎協作工作流.md 第 9 節）。舊版在 git 歷史裡。
"""
import argparse
import datetime
import glob
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

try:  # 掃描規則和重寫包相同（2026-11-24 起）
    from rewrite_pack import en_quote_line  # noqa: E402
except Exception:  # pragma: no cover - rewrite_pack 載不起來時用同一條規則的複本
    _EN_QUOTE = re.compile(r"「([^」]*)」")
    _EN_RUN = re.compile(r"([A-Za-z]+[ ,;]+){10,}")

    def en_quote_line(ln):
        for q in _EN_QUOTE.findall(ln):
            cjk = sum("一" <= ch <= "鿿" for ch in q)
            if cjk <= 2 and sum(ch.isascii() and ch.isalpha() for ch in q) >= 20:
                return True
        return bool(_EN_RUN.search(ln)) and not ln.lstrip().startswith("#")


SKELETON_MARK = "骨架待填"
# 另一個引擎交回的檔與給它看的算圖：不是我們交出去的字，掃英文原句時不掃
THEIR_FILES = re.compile(r"^(sec\d+_written.*\.md|sec\d+_cells.*\.md|回條_.*\.md|視覺設計檢討_.*\.md|manual_.*\.json)$")
FIG_FIELDS = ["檔名與存哪裡", "畫什麼", "必畫", "不可以畫", "和哪一頁或哪張截圖並排", "長寬比", "留白", "底色",
              "預計標幾個標籤", "這一頁的說明句假設幾行"]
SLIDE_FIELDS = ["這一張講哪一件事", "從上一張怎麼接", "版型與行數上限", "配的圖或截圖", "對應的事實", "教師或課本的特別交代"]
CELLS_FIELD = "流程圖或矩陣的格子"     # 只有流程圖與矩陣的張才有（2026-12-09 起試行；字寫在 sec<N>_cells.md、fill_cells.py 填進規格）


def wr(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text if text.endswith("\n") else text + "\n")


def rd(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _clean_zh_fact(item):
    """取事實條目的中文陳述（不輸出教科書英文原句 quote、en）。"""
    for k in ("zh", "claim_zh", "fact_zh", "text_zh", "summary_zh", "claim", "fact", "text"):
        v = item.get(k)
        if isinstance(v, str) and v.strip():
            ascii_letters = sum(1 for c in v if ("A" <= c <= "Z") or ("a" <= c <= "z"))
            cjk = sum(1 for c in v if "一" <= c <= "鿿")
            if cjk == 0 and ascii_letters > 25:
                continue
            return v.strip()
    return ""


# ---------------- 事實帳 ----------------
def seg_files(cd, seg_filter=None):
    out = []
    for sf in sorted(glob.glob(os.path.join(cd, "facts", "seg", "*_final.json"))):
        sid = os.path.basename(sf).replace("_final.json", "")
        if seg_filter and sid not in seg_filter:
            continue
        out.append((sid, sf))
    return out


def load_fact_items(cd, seg_filter=None):
    """回傳 [(段, [事實條目…])]。有 facts/seg/*_final.json 用它，沒有就退回 facts/facts_R.json（照編號的段分）。"""
    segs = []
    files = seg_files(cd, seg_filter)
    if files:
        for sid, sf in files:
            data = json.load(open(sf, encoding="utf-8"))
            items = data.get("facts") or data.get("items") or (data if isinstance(data, list) else [])
            segs.append((sid, [it for it in items if isinstance(it, dict)]))
        return segs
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
        segs = sorted(by_seg.items())
    return segs


def write_fact_summaries(course_arg, cd, out_dir, seg_filter):
    """事實的中文摘要 → <out>/事實摘要/<段>.md。先試 make_facts_slim.py --no-en（kit 共用的抽法），不行就用內建的。
    回傳 [(段, 條數, 相對檔名)], 用了哪一種抽法。"""
    fdir = os.path.join(out_dir, "事實摘要")
    os.makedirs(fdir, exist_ok=True)
    slim = os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_facts_slim.py")
    files = seg_files(cd, seg_filter)
    if os.path.isfile(slim) and files:
        cmd = [sys.executable, slim, "--course", course_arg, "--out", fdir, "--no-en", "--segments"] + [s for s, _ in files]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=600)
            made = [(sid, os.path.join(fdir, f"{sid}.md")) for sid, _ in files]
            if r.returncode == 0 and all(os.path.isfile(p) for _, p in made):
                rows = []
                for sid, p in made:
                    n = sum(1 for ln in rd(p).splitlines() if re.match(r"^\s*[-*]?\s*`?S?\w+-\d+", ln))
                    rows.append((sid, n, f"事實摘要/{sid}.md"))
                return rows, "make_facts_slim.py --no-en"
            print("  [注意] make_facts_slim.py 沒有跑成功，改用內建的抽法：" + (r.stderr or r.stdout or "").strip()[-300:])
        except Exception as e:  # pragma: no cover
            print(f"  [注意] make_facts_slim.py 跑不起來（{e}），改用內建的抽法")
    rows = []
    for sid, items in load_fact_items(cd, seg_filter):
        lines = [f"# 事實摘要：{sid}", "",
                 "每條：`編號`（教科書印刷頁）中文摘要。只給中文與英文術語；教科書的英文原句不在這裡。",
                 "編號與頁碼只用來對照，不寫進投影片的句子。", ""]
        cnt, last_h = 0, None
        for it in items:
            zh = _clean_zh_fact(it)
            if not zh:
                continue
            hd = it.get("heading") or ""
            if hd and hd != last_h:
                lines.append(f"\n### {hd}")
                last_h = hd
            cnt += 1
            pg = it.get("page") or it.get("pages") or ""
            fig = it.get("fig")
            fig_tag = f"；圖 {fig}" if fig and str(fig) != "None" else ""
            lines.append(f"- `{it.get('id', '')}`（p.{pg}{fig_tag}）：{zh}")
        wr(os.path.join(fdir, f"{sid}.md"), "\n".join(lines))
        rows.append((sid, cnt, f"事實摘要/{sid}.md"))
    return rows, "內建的抽法"


def _short_cite(cit):
    """出處裡的文件標題太長（連續 10 個以上英文字）會被掃成英文原句：英文字連續超過 8 個的部分收成「…」，年份與 PMID 照留。"""
    out, run, cut = [], 0, False
    for t in str(cit).split():
        if re.fullmatch(r"[A-Za-z]+[,;]?", t):
            run += 1
            if run > 8:
                if not cut:
                    out.append("…")
                    cut = True
                continue
        else:
            run, cut = 0, False
        out.append(t)
    return " ".join(out)


def write_lit(cd, out_dir, top_filter):
    """查核過的外部文獻 → lit_verified.md（投影片一句話＋教師手冊用的深層細節＋和教科書不同的地方）。回傳 (主張數, 差異數)。"""
    fx_p = os.path.join(cd, "facts", "facts_X.json")
    lit_count = conflict_count = 0
    lines = [
        "# 查核過的外部文獻摘要",
        "",
        "- 投影片（第一趟寫句子）：文獻每個主題最多一句或一格，只用下面每條的那一句話；試驗細節不上投影片。哪一張用哪一條，照寫作單「對應的事實」。",
        "- 教師參考手冊（第二趟）：可以用每條底下的「手冊用的細節」與第 B 節「和教科書不同的地方」。",
        "",
        "## A. 文獻的主張",
        "",
    ]
    if os.path.exists(fx_p):
        fx = json.load(open(fx_p, encoding="utf-8"))
        x_items = fx.get("claims") or fx.get("facts") or (fx if isinstance(fx, list) else [])
        for it in x_items:
            if not isinstance(it, dict):
                continue
            tpc = str(it.get("topic") or "")
            id_prefix = str(it.get("id") or "").split("-")[0]
            if top_filter and (tpc not in top_filter) and (id_prefix not in top_filter):
                continue
            cit = it.get("slide_cite") or ""
            if not cit and isinstance(it.get("citation"), dict):
                c_d = it["citation"]
                cit = f"{c_d.get('journal', '')} {c_d.get('year', '')}; PMID {c_d.get('pmid', '')}".strip()
            zh = _clean_zh_fact(it)
            if not zh:
                continue
            lit_count += 1
            lines.append(f"- `{it.get('id', '')}` {_short_cite(cit)}：{zh}")
            mdet = (it.get("manual_detail_zh") or "").strip()
            if mdet:
                lines.append(f"  - 手冊用的細節：{mdet}")
        x_confs = fx.get("conflicts") if isinstance(fx, dict) else []
        if x_confs:
            lines.extend(["", "## B. 新分類／臨床指引和教科書不同的地方", ""])
            for cf in x_confs:
                if not isinstance(cf, dict) or cf.get("verified") is False:
                    continue
                tpc = str(cf.get("topic") or "")
                if top_filter and tpc not in top_filter:
                    continue
                pg = cf.get("textbook_page") or "?"
                tb_stmt = _clean_zh_fact({"zh": cf.get("robbins") or cf.get("textbook") or ""}) or "見對應頁碼"
                pap_stmt = _clean_zh_fact(cf) or _clean_zh_fact({"zh": cf.get("paper") or ""})
                cit = cf.get("slide_cite") or ""
                if not cit and isinstance(cf.get("citation"), dict):
                    c_d = cf["citation"]
                    cit = f"{c_d.get('journal', '')} {c_d.get('year', '')}; PMID {c_d.get('pmid', '')}".strip()
                if pap_stmt:
                    conflict_count += 1
                    lines.append(f"- `{tpc}`（教科書 p.{pg} 對 {_short_cite(cit)}）：教科書「{tb_stmt}」；文獻或指引「{pap_stmt}」")
                    mdet = (cf.get("manual_detail_zh") or "").strip()
                    if mdet:
                        lines.append(f"  - 手冊用的細節：{mdet}")
    wr(os.path.join(out_dir, "lit_verified.md"), "\n".join(lines))
    return lit_count, conflict_count


# ---------------- 三份單子與往來紀錄 ----------------
def fill_tpl(name, repl):
    txt = rd(os.path.join(common.KIT, "templates", name))
    for k, v in repl.items():
        txt = txt.replace("{" + k + "}", str(v))
    return txt


def ensure_doc(path, tpl_name, repl, write):
    """檔在不在、填了沒。不在而且 write=True 就放骨架。回傳 'ok'｜'skeleton'｜'missing'。"""
    if os.path.isfile(path):
        return "skeleton" if SKELETON_MARK in rd(path) else "ok"
    if write:
        wr(path, fill_tpl(tpl_name, repl))
        return "skeleton"
    return "missing"


def blocks(text, head_re):
    """把 markdown 照「### …」切成一塊一塊，只留標題符合 head_re 的。固定段與回條格式（``` 裡）不算。"""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    parts = re.split(r"(?m)^###\s+", text)[1:]
    out = []
    for p in parts:
        head, _, body = p.partition("\n")
        body = re.split(r"(?m)^(?:##\s|---\s*$)", body)[0]
        if re.match(head_re, head.strip()):
            out.append((head.strip(), body))
    return out


def field_value(body, name):
    m = re.search(r"\*\*" + re.escape(name) + r"[^*]*\*\*\s*[:：]\s*(.*?)(?=\n- \*\*|\Z)", body, re.S)
    return m.group(1).strip() if m else None


def check_figure_request(text):
    warns = []
    figs = blocks(text, r"圖\s*\d+")
    if not figs:
        return 0, ["沒有任何一張圖（「### 圖 N：檔名」）；這一講不要新圖時，在檔頭寫明並刪掉骨架那一行"]
    for head, body in figs:
        for f in FIG_FIELDS:
            v = field_value(body, f)
            if v is None:
                warns.append(f"{head}：少了欄位「{f}」")
            elif not re.sub(r"[（(].*?[)）]|[\d.\s]", "", v):
                warns.append(f"{head}：「{f}」還沒有填")
    return len(figs), warns


def check_writing_order(text, label):
    warns = []
    slides = blocks(text, r"張\s*\d+")
    if not slides:
        return 0, [f"{label}：沒有任何一張（「### 張 N｜id」）"]
    for head, body in slides:
        for f in SLIDE_FIELDS:
            v = field_value(body, f)
            if v is None:
                warns.append(f"{label} {head}：少了欄位「{f}」")
            elif not re.sub(r"[（(].*?[)）]|\s|`S__-___`[:：]?|-", "", v):
                warns.append(f"{label} {head}：「{f}」還沒有填")
        cap = field_value(body, "版型與行數上限") or ""
        cap = re.sub(r"[（(]例.*?[)）]", "", cap, flags=re.S)
        if cap.strip() and not re.search(r"\d+\s*(行|列)", cap):
            warns.append(f"{label} {head}：「版型與行數上限」要用行數給（硬規則 25），現在沒有「幾行」")
        cv = field_value(body, CELLS_FIELD)
        cv_core = re.sub(r"[（(][^（）()]*[)）]|\s", "", cv or "")
        if cv_core.startswith("無"):
            pass
        elif cv_core:
            if not re.search(r"##\s*(flow|diagram)\s*[:：]", cv):
                warns.append(f"{label} {head}：「{CELLS_FIELD}」要有標題行（## flow: <規格檔>#<圖名> 或 ## diagram: <名稱>）")
            if not re.search(r"(?m)^\s*\|\s*(N\d|R\d|S\b)", cv):
                warns.append(f"{label} {head}：「{CELLS_FIELD}」沒有列格子的代號（fill_cells.py --codes 印得出來）")
        elif re.search(r"流程圖|diagram|flow", re.sub(r"[（(][^（）()]*[)）]", "", cap)):   # 括號裡的旁註（例：「不是矩陣」）不算
            warns.append(f"{label} {head}：這一張是流程圖或矩陣，要加「{CELLS_FIELD}」一欄（標題行、每一格的代號與上限；"
                         "fill_cells.py --codes 印得出來）；沿用、字不給它寫的圖寫「無」")
    return len(slides), warns


def check_outline(text):
    rows = [ln for ln in text.splitlines() if re.match(r"^\|\s*\d+\s*\|", ln)]
    filled = [ln for ln in rows if len([c for c in ln.strip().strip("|").split("|") if c.strip()]) >= 4]
    warns = []
    if not filled:
        warns.append("講述大綱第 2 節的張序表還沒有填（每一張：id、講哪一件事、怎麼接、版型）")
    return len(filled), warns


def scan_english(out_dir):
    """掃我們交出去的 .md：像教科書英文原句的行（rewrite_pack.en_quote_line）。回傳 [(相對檔名, 行號, 行)]。"""
    bad = []
    for root, dirs, files in os.walk(out_dir):
        dirs[:] = [d for d in dirs if d not in ("算圖", "design_ideas")]
        for fn in sorted(files):
            if not fn.endswith(".md") or THEIR_FILES.match(fn):
                continue
            p = os.path.join(root, fn)
            in_code = False
            for i, ln in enumerate(rd(p).splitlines(), 1):
                if ln.strip().startswith("```"):
                    in_code = not in_code
                    continue
                if in_code:
                    continue
                if en_quote_line(ln):
                    bad.append((os.path.relpath(p, out_dir), i, ln.strip()[:110]))
    return bad


# ---------------- 給另一個引擎的一頁說明 ----------------
def note_trip1(cname, deck, out_dir, n_sec, fact_rows, lit_count, conflict_count, cap, hours, has_render):
    seg_table = "\n".join(f"| `{sid}` | {cnt} | `{fn}` |" for sid, cnt, fn in fact_rows) or "| （沒有分段的事實帳） | | |"
    sec_files = "、".join(f"`寫作單_{deck}_sec{i}.md`" for i in range(1, n_sec + 1))
    out_files = "、".join(f"`sec{i}_written.md`" for i in range(1, n_sec + 1))
    cells_files = "、".join(f"`sec{i}_cells.md`" for i in range(1, n_sec + 1))
    design_line = (
        "5. **檢討視覺設計**（`算圖/` 裡已經有上一版的算圖）：看那些頁面，另寫一份 `視覺設計檢討_" + deck + ".md`，分成「這一講要調的」「設計系統的通則」「新點子」三段（格式見 `docs/雙引擎協作工作流.md` 第 5.4 節）；新點子 2–3 個，每個一段描述加一張你生成的樣張圖，圖存 `design_ideas/`。你只寫建議；動手改版面與設計系統的是我們。\n"
        if has_render else
        "5. 視覺設計的檢討這一趟先不做：我們組裝、算圖以後會把 PDF 或拼板圖放進 `算圖/`，下一趟請你一起看。\n"
    )
    return f"""# 給另一個引擎：`{cname}` / `{deck}` 第一趟（要圖單＋寫作單）

**教師要貼的那一行**：

> 請讀 `{out_dir}/給另一個引擎_第一趟_{deck}.md`，照裡面寫的做；做完把回條寫在同一個資料夾。

---

這一份是我們這一邊（在 Claude Code 做事的主 session）打包的。兩邊的分工、交接的檔與格式在 kit 的 `docs/雙引擎協作工作流.md`，規則在 kit 的 `AGENTS.md` 硬規則 17、23、24、25，句子怎麼寫在 kit 的 `docs/講法與寫法規格.md`；先讀這三份。

## 你這一趟做的事

1. **畫圖**：照 `要圖單_{deck}.md` 畫示意圖的母圖。只交沒有字的母圖（純白底、主體在中央約七成、四周留白）；檔名與位置照每張寫的。不加標籤、不去背、不合成。
2. **寫句子**：照 `講述大綱_{deck}.md` 與各節的寫作單（{sec_files}）寫每一張投影片上的字，用你自己的文法。一節寫一個檔（{out_files}），素材池格式，放在這個資料夾。流程圖每一格與箭頭上的字、矩陣每一格的字另寫 {cells_files}（一格一行；寫作單有「流程圖或矩陣的格子」一欄的節才有，格式在寫作單「流程圖與矩陣的格子」那一節）。
3. **自己順稿**：每一節寫完，從頭念一遍，確認每一句念出來是一句完整的話；改過哪幾張寫進回條。
4. **寫回條** `回條_{deck}_第1趟.md`（格式在要圖單與寫作單的最後）：每張圖畫了什麼、和要圖單不同的地方與理由、驗圖的結果；哪幾張放不下建議拆、大綱哪裡講不通、課本前後不一；建議我們改要圖單或寫作單的地方。
{design_line}6. 在 `往來紀錄_{deck}.md` 第 1 節加一列（日期、你交了什麼）。

## 不做的事

- **不排張序**：不搬張、不併張、不自己拆張、不換版型，也不為了版型輪替或張數調動內容。講不通的地方列在回條退回。
- **放不下不壓縮**：長度上限是寫作單每一張寫的行數。放不下時在回條寫「這一張放不下，建議拆成兩張」；不可以用矩陣、數據張、半句或文言的單字把內容壓進去。
- **不做研究**：不上網查文獻、不重讀教科書；事實只用 `事實摘要/` 與 `lit_verified.md` 裡的。
- **不寫流程圖與矩陣的規格檔**：結構與排法是我們定的；格子裡的字寫在 `sec<N>_cells.md`，我們用程式填進去（2026-12-09 起試行；你覺得直接寫規格檔比較順手，寫在回條或回覆裡）。
- **不操作電腦的事**：不組裝、不產檔、不算圖、不定標籤的座標、不去背、不放雲端。這些在我們這一邊。
- 不必回報機械檢查是不是全綠；那些檢查由我們跑。
- 不改 kit 的流程與規則檔；意見寫在回條，或 `往來紀錄_{deck}.md` 第 5 節。

## 這一講的規格

- 課程資料夾 `courses/{cname}/`，deck `{deck}`；{hours} 小時、{n_sec} 節；張數上限 {cap} 張是上限，不是要塞滿的容器。
- 畫幅 16:9；每次出現的專有名詞都寫「中文(English)」，括號裡的英文不省；用語照課程的 `glossary.md`。
- 國考題張、封面、分隔張、寫作單標「照抄」的行不寫。

## 事實（只有中文摘要與英文術語；沒有教科書的英文原句）

| 段 | 條數 | 檔 |
|---|---|---|
{seg_table}
| 外部文獻 | {lit_count} 條主張、{conflict_count} 條和教科書不同的地方 | `lit_verified.md` |

寫某一節時只讀那一節寫作單點到的段，不必整包讀。編號與頁碼只用來對照，不寫進投影片的句子。

## 怎麼做比較穩

- 一步一個全新的對話或代理：畫圖一個、每一節的句子各一個、回條一個；不要在同一個長對話裡連著做完。可以用 kit 的 `workflows/gemini_stage23.py`（參數檔是這個資料夾的 `gemini_stage23_args.json`），或照它的步驟分幾個短對話做。
- 畫圖、寫句子都用你主力的高強度模型，不交給輕量的協調層。
"""


def note_trip2(cname, deck, out_dir, n_sec, teacher_ok, n_slides, has_render):
    out_files = "、".join(f"`manual_sec{i}.json`" for i in range(1, n_sec + 1))
    render_line = ("`算圖/` 裡是這一版組裝、算圖以後的頁面（PDF 或拼板圖）。"
                   if has_render else "`算圖/` 現在還是空的：主 session 放好這一版的 PDF 或拼板圖以後再開始這一項。")
    return f"""# 給另一個引擎：`{cname}` / `{deck}` 第二趟（教師參考手冊＋檢討視覺設計）

**教師要貼的那一行**：

> 請讀 `{out_dir}/給另一個引擎_第二趟_{deck}.md`，照裡面寫的做；做完把回條寫在同一個資料夾。

---

教師說這一版可以用了（{teacher_ok}），所以現在才寫教師參考手冊（kit `AGENTS.md` 硬規則 24）。這一版的張序與每一張的字在 `定稿張序_{deck}.md`（{n_slides} 張）。

## 你這一趟做的事

1. **教師參考手冊的 JSON**：一節一個檔（{out_files}），放在這個資料夾。格式照 kit 的 `scripts/html_manual.py`（檔頭有範例）與 `docs/雙引擎協作工作流.md` 第 5.6 節：
   `{{ "<張 id>": {{ "cat": "…", "quote_refs": ["事實編號", …], "quotes": [], "svg": "<svg …>", "svg_caption": "…", "items": [ {{"tag": "段標", "text": "內文"}}, … ] }} }}`
   - `定稿張序_{deck}.md` 的每一張都要有一筆，張 id 1 對 1，一張都不能少；封面與分隔張簡述這一節怎麼走就好。
   - 內容張、國考題張、中醫融合與辨證張：每張約 600–850 字，`items` 分 3–4 段、每段有小標；自然使用英文的病理術語。
   - **教科書的英文原句不由你寫**：要引原句的地方，在 `quote_refs` 寫 2–3 個事實編號（`事實摘要/` 裡的編號），我們核對以後會從事實帳把原句與頁碼填進 `quotes`。中醫與國考張要引的典籍條文，照 `lit_verified.md` 與課程中醫研究裡核實過的原文寫進 `quotes`（`{{"src": "出處", "text": "原文"}}`）。
   - 重點頁（整講約 15–25 張：複雜的機轉、解剖層次、沉積的位置、鑑別）加 `svg`：`<svg viewBox="0 0 880 215" xmlns="http://www.w3.org/2000/svg">`，顏色一律用 `var(--svg-*)` 的 CSS 變數（深淺色自動切換），`<defs>` 裡的 id 加節號與張號當前綴；不嵌點陣圖。
   - 內文不放事實編號、改稿紀錄與 HTML 註解（事實編號只放在 `quote_refs`）。
   - **課本前後不一寫在手冊**（教師 2026-12-09：「我覺得課本前後不一寫在手冊」）：投影片上照正文只寫一句的事，手冊那一張加一段 `{{"tag": "課本前後不一", "text": "…"}}`（算在 3–4 段裡）：兩處各怎麼寫、各在哪一頁（頁碼寫在這一段裡）、投影片照的是哪一處。材料在 `事實摘要/` 各段最後的「課本前後不一」（中文、頁碼、兩處的事實編號）；兩處的英文原句不寫，把事實編號放進 `quote_refs`。
   - 只用 `事實摘要/`、`lit_verified.md` 與 `定稿張序_{deck}.md` 裡的事實；不上網重查。
2. **檢討視覺設計**：{render_line}看過以後寫 `視覺設計檢討_{deck}.md`，分成「這一講要調的」「設計系統的通則」「新點子」三段，每一條寫哪一頁或哪一種版型、看到什麼問題、建議改成怎樣（字級、間距、對齊、顏色、圖的大小與位置）；和教師已經裁決的事衝突的建議另列一段（畫幅 16:9、字級、不要框框式的卡片、括號裡的英文不變淡、流程圖要是可編輯的原生圖形）。你只寫建議；採不採用、動手改版面與設計系統的是我們。
   - **新點子 2–3 個**（教師 2026-12-09：「我覺得可以每次都叫antigravity畫幾個新視覺設計點子(就是包含描述與產圖範例)」）：每個點子一段描述（用在哪一種內容、和現在的版型差在哪裡、為什麼比較好）加一張你自己生成的樣張圖（這個點子套在一張投影片上的樣子；樣張上的字用假字或 `定稿張序_{deck}.md` 裡已經定稿的句子，不放考題）。樣張圖存在這個資料夾的 `design_ideas/`（檔名 `<deck>_idea<N>_<英文短名>.png`），檢討檔「新點子」那一段寫每個點子的圖檔名。點子不可以違反上面那幾項教師已經裁決的事；我們整理成清單連同樣張給教師挑。
3. **回條** `回條_{deck}_第2趟.md`：哪幾張的手冊你覺得事實摘要不夠寫、哪幾張加了 `svg`、沒有做的與原因。
4. 在 `往來紀錄_{deck}.md` 第 1 節加一列。

## 不做的事

不改 `定稿張序_{deck}.md` 的張序與字；不產 HTML（`html_manual.py` 由我們跑）；不操作電腦的事；不改 kit 的流程與規則檔。

## 怎麼做比較穩

一節一個全新的對話或代理；用主力的高強度模型。可以用 kit 的 `workflows/gemini_stage23.py`（這個資料夾的 `gemini_stage23_args.json`，`trip` 是 2）。
"""


def final_order_md(c, deck):
    """教師說可以用的那一版：每一張的張號、id、版型、標題與字（從素材池與選單組出來；國考題只列題號）。"""
    built = common.build_deck(c, deck)
    lines = [f"# 定稿張序：{os.path.basename(os.path.normpath(c['dir']))} / {deck}", "",
             "教師說可以用的那一版。張號與 id 要和教師參考手冊的 JSON 1 對 1；這一份只給你對照，不要改。", ""]
    cur = None
    for s in built["slides"]:
        if s.get("section_title") != cur:
            cur = s.get("section_title")
            lines.append(f"\n## {cur}\n")
        title = common.strip_markup(s.get("title") or "") or ("（封面）" if s.get("type") == "title" else "（分隔張）")
        lines.append(f"### #{s['num']}｜`{s['id']}`｜{s.get('type') or ''}｜{title}")
        if s.get("quiz"):
            lines.append(f"- 國考題：{s['quiz']}" + (f"；題下那一行：{common.strip_markup(s.get('quiz_note') or '')}" if s.get("quiz_note") else ""))
        for b in s.get("bullets") or []:
            lines.append(f"- {common.strip_markup(b.strip().lstrip('- ').strip())}")
        tbl = s.get("table") or []
        for row in tbl:
            lines.append("| " + " | ".join(common.strip_markup(str(x)) for x in row) + " |")
        for t in s.get("flow_text") or []:
            lines.append(f"- 流程圖：{common.strip_markup(str(t))}")
        for t in s.get("label_text") or []:
            lines.append(f"- 圖上的標籤：{common.strip_markup(str(t))}")
        for im in s.get("imgs") or []:
            if im.get("desc"):
                lines.append(f"- 圖：{im['desc']}")
        lines.append("")
    return "\n".join(lines), len(built["slides"])


# ---------------- 填教科書原句 ----------------
def cmd_fill_quotes(a, c, cd, deck):
    book = "Robbins 11e"
    ref = str((c.get("textbook") or {}).get("ref") or "")
    m = re.match(r"\s*([A-Za-z][\w&.' -]*?\s*\d+e)\b", ref)
    if m:
        book = m.group(1).strip()
    qmap = {}
    for _sid, items in load_fact_items(cd):
        for it in items:
            q = str(it.get("quote") or "").strip()
            if it.get("id") and q:
                qmap[str(it["id"])] = (str(it.get("page") or it.get("pages") or ""), q)
    merged, missing, filled, no_ref = {}, [], 0, []
    for p in a.fill_quotes:
        part = json.load(open(p, encoding="utf-8"))
        if not isinstance(part, dict):
            print(f"[RED] {p} 不是「張 id → 內容」的物件")
            return 1
        for slug, entry in part.items():
            if not isinstance(entry, dict):
                merged[slug] = entry
                continue
            refs = entry.pop("quote_refs", None) or []
            quotes = list(entry.get("quotes") or [])
            have = {str(q.get("text", "")).strip().strip('"') for q in quotes if isinstance(q, dict)}
            for r in refs:
                r = str(r).strip()
                if r not in qmap:
                    missing.append(f"{slug}: {r}")
                    continue
                pg, q = qmap[r]
                if q in have:
                    continue
                quotes.append({"src": f"{book} p.{pg}", "text": f"\"{q}\""})
                have.add(q)
                filled += 1
            if quotes:
                entry["quotes"] = quotes
            elif not refs and entry.get("items"):
                no_ref.append(slug)
            merged[slug] = entry
    out_p = a.manual_out or os.path.join(cd, "_archive", "build", f"manual_{deck}.json")
    print(f"讀了 {len(a.fill_quotes)} 個檔、{len(merged)} 張；填進 {filled} 條原句。")
    if missing:
        print(f"[注意] 事實帳找不到原句的編號 {len(missing)} 個（編號寫錯，或那一條沒有原句）：" + "、".join(missing[:12]) + ("…" if len(missing) > 12 else ""))
    if no_ref:
        print(f"[注意] 沒有 quote_refs 也沒有 quotes 的張 {len(no_ref)} 張（封面與分隔張可以沒有）：" + "、".join(no_ref[:12]) + ("…" if len(no_ref) > 12 else ""))
    if a.write:
        if os.path.exists(out_p):
            print(f"[注意] 覆寫既有檔 {out_p}")
        wr(out_p, json.dumps(merged, ensure_ascii=False, indent=2))
        print(f"OK -> {out_p}（接著跑 html_manual.py --strict）")
    else:
        print(f"（沒有寫檔；加 --write 才寫到 {out_p}）")
    return 0


# ---------------- 主程式 ----------------
def main():
    ap = argparse.ArgumentParser(description="雙引擎交接的打包器：第一趟（要圖單＋寫作單）、第二趟（教師手冊＋視覺設計檢討）、檢查、填教科書原句")
    ap.add_argument("--course", required=True, help="課程名稱或 course.yaml 路徑")
    ap.add_argument("--deck", help="deck 名稱（預設第一個 deck）")
    ap.add_argument("--trip", type=int, choices=[1, 2], default=1, help="第幾趟：1＝要圖單＋寫作單（預設）；2＝教師手冊＋視覺設計檢討")
    ap.add_argument("--teacher-ok", help="第二趟必填：教師哪一天、怎麼說這一版可以用（寫進交接單與往來紀錄）")
    ap.add_argument("--segments", help="只抽這幾段事實（逗號分隔，例 S07,S08；預設全部）")
    ap.add_argument("--topics", help="只收這幾個文獻主題（逗號分隔；預設全部）")
    ap.add_argument("--out", help="交接資料夾（預設 <課>/_archive/gemini_handoff/<deck>）")
    ap.add_argument("--check", action="store_true", help="只檢查交接資料夾，不寫任何檔")
    ap.add_argument("--fill-quotes", nargs="+", metavar="manual.json", help="把教科書原句照 quote_refs 填進手冊的 JSON（核對以後才跑）")
    ap.add_argument("--manual-out", help="--fill-quotes 的輸出檔（預設 <課>/_archive/build/manual_<deck>.json）")
    ap.add_argument("--write", action="store_true", help="--fill-quotes 時真的寫檔")
    a = ap.parse_args()

    c = common.load_course(a.course)
    cd = c["dir"]
    cname = os.path.basename(os.path.normpath(cd))
    decks = c.get("decks") or {}
    deck = a.deck or next(iter(decks.keys()), "main")
    dcfg = decks.get(deck) or {}
    hours = dcfg.get("hours", 2)
    n_sec = int(dcfg.get("sections", 4 if hours == 3 else 3))
    cap = dcfg.get("cap", 150 if hours == 3 else 110)

    if a.fill_quotes:
        return cmd_fill_quotes(a, c, cd, deck)

    out_dir = os.path.abspath(a.out) if a.out else os.path.join(cd, "_archive", "gemini_handoff", deck)
    write = not a.check
    if write:
        os.makedirs(out_dir, exist_ok=True)
    elif not os.path.isdir(out_dir):
        print(f"[還不能交] 交接資料夾不存在：{out_dir}")
        return 2
    today = datetime.date.today().isoformat()
    repl = {"course": cname, "deck": deck, "cap": cap, "sections": n_sec, "date": today}
    seg_filter = {x.strip() for x in a.segments.split(",") if x.strip()} if a.segments else None
    top_filter = {x.strip() for x in a.topics.split(",") if x.strip()} if a.topics else None
    not_ready = []

    if a.trip == 2 and not (a.teacher_ok or "").strip():
        print("[還不能交] 第二趟要給 --teacher-ok：教師說這一版可以用以後才寫教師參考手冊（AGENTS.md 硬規則 24）。")
        return 2

    # 1. 事實的中文摘要與文獻
    fact_rows, how, lit_count, conflict_count = [], "", 0, 0
    if write:
        fact_rows, how = write_fact_summaries(a.course, cd, out_dir, seg_filter)
        lit_count, conflict_count = write_lit(cd, out_dir, top_filter)
    else:
        for p in sorted(glob.glob(os.path.join(out_dir, "事實摘要", "*.md"))):
            fact_rows.append((os.path.basename(p)[:-3], 0, "事實摘要/" + os.path.basename(p)))

    # 2. 三份單子與往來紀錄
    status = {}
    status["講述大綱"] = ensure_doc(os.path.join(out_dir, f"講述大綱_{deck}.md"), "lecture_outline.template.md", repl, write)
    status["要圖單"] = ensure_doc(os.path.join(out_dir, f"要圖單_{deck}.md"), "figure_request.template.md", repl, write)
    for i in range(1, n_sec + 1):
        status[f"寫作單 第 {i} 節"] = ensure_doc(os.path.join(out_dir, f"寫作單_{deck}_sec{i}.md"),
                                               "writing_order.template.md", dict(repl, sec=i), write)
    status["往來紀錄"] = ensure_doc(os.path.join(out_dir, f"往來紀錄_{deck}.md"), "exchange_log.template.md", repl, write)

    warns = []
    counts = {}
    if a.trip == 1:
        for k, st in status.items():
            if k == "往來紀錄":
                continue
            if st != "ok":
                not_ready.append(f"{k}：{'還是骨架，沒有填' if st == 'skeleton' else '檔不存在'}")
        if status["講述大綱"] == "ok":
            counts["講述大綱（張）"], w = check_outline(rd(os.path.join(out_dir, f"講述大綱_{deck}.md")))
            warns += w
        if status["要圖單"] == "ok":
            counts["要圖單（圖）"], w = check_figure_request(rd(os.path.join(out_dir, f"要圖單_{deck}.md")))
            warns += w
        n_w = 0
        for i in range(1, n_sec + 1):
            if status[f"寫作單 第 {i} 節"] == "ok":
                n, w = check_writing_order(rd(os.path.join(out_dir, f"寫作單_{deck}_sec{i}.md")), f"寫作單第 {i} 節")
                n_w += n
                warns += w
        counts["寫作單（張）"] = n_w

    has_render = os.path.isdir(os.path.join(out_dir, "算圖")) and any(os.scandir(os.path.join(out_dir, "算圖")))

    # 3. 一頁說明、參數檔
    n_slides = 0
    if write:
        if a.trip == 1:
            wr(os.path.join(out_dir, f"給另一個引擎_第一趟_{deck}.md"),
               note_trip1(cname, deck, out_dir, n_sec, fact_rows, lit_count, conflict_count, cap, hours, has_render))
        else:
            order_md, n_slides = final_order_md(c, deck)
            wr(os.path.join(out_dir, f"定稿張序_{deck}.md"), order_md)
            wr(os.path.join(out_dir, f"給另一個引擎_第二趟_{deck}.md"),
               note_trip2(cname, deck, out_dir, n_sec, a.teacher_ok.strip(), n_slides, has_render))
        wf_args = {
            "kit": common.KIT,
            "materials": os.path.dirname(os.path.dirname(cd)),
            "course": cname,
            "deck": deck,
            "handoff_dir": out_dir,
            "trip": a.trip,
            "sections": n_sec,
            "teacher_ok": (a.teacher_ok or "").strip(),
            "segments": [s[0] for s in fact_rows],
            "done": {},
        }
        wr(os.path.join(out_dir, "gemini_stage23_args.json"), json.dumps(wf_args, ensure_ascii=False, indent=2))

    # 4. 掃英文原句
    bad = scan_english(out_dir)

    # 5. 回報
    print(f"交接資料夾：{out_dir}（第 {a.trip} 趟{'；只檢查' if a.check else ''}）")
    if write:
        print(f"  事實摘要 {len(fact_rows)} 段（{how}）、外部文獻 {lit_count} 條主張＋{conflict_count} 條差異")
        if a.trip == 2:
            print(f"  定稿張序 {n_slides} 張；教師說可以用：{a.teacher_ok.strip()}")
    for k, st in status.items():
        print(f"  {k}：{ {'ok': '已填', 'skeleton': '骨架待填', 'missing': '沒有這個檔'}[st] }")
    for k, v in counts.items():
        print(f"  {k}：{v}")
    print(f"  算圖/：{'有檔（請它檢討視覺設計）' if has_render else '空的（視覺設計的檢討等算圖以後）'}")
    for w in warns:
        print(f"  [WARN] {w}")
    if bad:
        print(f"[RED] 交接資料夾有 {len(bad)} 行像教科書的英文原句（不可以交出去；先找出來源、拿掉再打包）：")
        for fn, i, ln in bad[:20]:
            print(f"    {fn}:{i}: {ln}")
        if len(bad) > 20:
            print(f"    …（還有 {len(bad) - 20} 行）")
        return 1
    print("  沒有英文原句（連續 10 個以上英文字、或「」裡引英文的行）")
    if not_ready or (a.trip == 1 and warns):
        print("[還不能交] " + "；".join(not_ready + ([f"有 {len(warns)} 條 WARN 要先補"] if warns else [])))
        return 2
    print("OK：可以請教師貼「給另一個引擎_第" + ("一" if a.trip == 1 else "二") + f"趟_{deck}.md」最上面那一行。")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

# -*- coding: utf-8 -*-
"""撰寫的自我檢查與驗收：對撰寫結果套用 style/rules.yaml、glossary 逐張中英對照、行數（放不放得下）、條數上限。
不必先組裝素材池：撰寫代理寫完一批就能跑；另一個引擎交回的各節句子檔，我們也用這支（加 style_check.py）驗收。

用法：
  python check_written.py --course <course> --blueprint <blueprint.json> <batch.json> [<batch2.json> …]   撰寫工作流的批次 JSON
  python check_written.py --course <course> [--deck <deck>] --pool <批檔.md> [<批檔2.md> …]             素材池格式的批檔
      （「## 投影片 slug｜標題」＋<!-- type: -->、IMG、labels、條列、表格；例：課程 _archive/written/w_*.md、另一個引擎交回的各節句子檔；
        圖、標籤規格的相對路徑以課程資料夾為準。--deck 不給就用第一張的 aud）
  --md <輸出.md>：另寫一份退件用的 markdown（每張一節，每一條寫哪一句、哪裡不對、要怎麼改），可以直接貼進退件或往來紀錄。
輸出：每一條一行，[RED]／[WARN] 開頭，寫成可以直接貼進退件的樣子：
      第幾張 slug（版型｜標題）在哪一句：「那一句」→ 哪裡不對、要怎麼改
      最後一行 JSON 摘要 {"slides":n,"red":n,"warn":n,"bilingual":…,"input":"json"|"pool"}。結束碼：有 RED 為 1。
檢查項：
  - 放不放得下（照行數；fit_lines.py 用 gen_pptx 的量字公式，版面照 course.yaml 與 decks.<deck> 的覆寫）：
      表格估算超出 RED；其他版型超出 15% 以上 RED、15% 以內 WARN（和 check_deck 讀 _layout.json 的判準相同）；
      有標籤（<!-- labels: -->）的 flash 說明句超過 2 行 RED（多一行圖就小一號，標籤會互壓）；其他 flash／pair／robbins 的
      說明句超過 3 行 WARN；標題超過 2 行 WARN。行數上限和 line_budget.py 給寫作單的是同一組數字（fit_lines.LINE_CAPS）。
      放不下就拆張（句子照搬）或把次要的內容移到參考資料；不要削字、不要改成矩陣、數據張或半句。
      JSON 模式只知道藍圖寫的圖（img），流程圖與標籤要組裝以後才量得到（check_deck 讀 _layout.json）。
  - 可見字元 > char_warn、> char_red：只是提醒（WARN；2026-12-09 起。放不放得下看行數，不要為了字數削字）
  - rules.yaml 的 phrase／regex 規則（scope slide＝標題＋條列＋表格＋流程圖＋標籤；title；notes＝JSON 的 notes＋handout）；
    報出那一個字在哪一句
  - glossary（依 course.yaml bilingual）：per_slide＝中文詞無英文、英文詞無中文、縮寫無中文、禁用變體；
    first_per_deck（預設）與 off＝只查禁用變體（首見率要整套才算得出，組裝後由 style_check.py 查）；國考題張除外；
    相鄰兩個詞拼出 glossary 的詞（「長出血管」裡的「出血」）不算（style_check.ZH_SPLIT_MASK、course.yaml bilingual_mask）
  - 條列 > 3 WARN、> 5 RED；flash／pair／robbins 說明 > 2 條 WARN；標題 > title_warn_chars WARN；table3 沒有表格 RED
  - 強調標記格式 [[藍:…]]
  - JSON 模式：藍圖裡有、批次裡沒寫的 slug（或反之）
  - 流程圖規格的骨架還沒填字（格子裡是「〔待填 代號〕」；2026-12-09）：不當成內容查，另印一行 [提醒]
    （字由另一個引擎寫在 sec<N>_cells.md，我們用 fill_cells.py --write 填進規格以後再跑一次）。摘要多一個 "unfilled"。
    矩陣（<!-- diagram: -->）格子裡的字這一支本來就不查（產檔時 gen_pptx 量格子放不放得下；缺、多、太長由 fill_cells.py 報）。
"""
import argparse
import json
import os
import re
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, _expand, load_course, strip_markup  # noqa: E402
from style_check import (bilingual_mode, bilingual_reject, check_bilingual_mode, excerpt, load_glossary,  # noqa: E402
                         locate, reject_line, slide_fields, slide_text)
import fit_lines  # noqa: E402

PH_RE = re.compile(r"〔待填[^〕]*〕")       # 流程圖規格的骨架裡還沒填的格子（fill_cells.py）
MARK_OK = re.compile(r"\[\[(藍|紅|橘|青|灰)[:：][^\[\]]+?\]\]")
NOT_CONTENT = ("quiz", "title", "divider")
SPLIT_HINT = "放不下就拆成兩張（句子照搬），或把次要的內容移到參考資料；不要削字、不要改成矩陣、數據張或半句"


def slides_from_json(course, bp_path, batches, reds):
    """撰寫工作流的批次 JSON ＋ 藍圖 → 和 build_deck 一樣的投影片清單（給量行數與退件格式用）。"""
    bp = {s["slug"]: s for s in json.load(open(bp_path, encoding="utf-8"))["slides"]}
    out, notes, n = [], {}, 0
    for p in batches:
        for w in json.load(open(p, encoding="utf-8"))["slides"]:
            sid = w["slug"]
            b = bp.get(sid)
            if not b:
                reds.append(f"{sid}：不在藍圖（slug 寫錯，或藍圖沒有這一張）")
                continue
            imgs = []
            for im in b.get("img") or []:
                pth = im.get("path", "")
                absp = pth if os.path.isabs(pth) else os.path.join(course["dir"], pth)
                imgs.append({"path": pth, "abspath": absp, "exists": os.path.exists(absp), "src": im.get("src", ""),
                             "label": im.get("label", ""), "desc": ""})
            bullets = [x if re.match(r"^(  )+- ", x) else re.sub(r"^\s*-\s*", "", x) for x in (w.get("bullets") or [])]
            s = {"id": sid, "type": b["type"], "title": w.get("title", ""), "bullets": bullets,
                 "table": w.get("table_rows") or [], "imgs": imgs, "flow": None, "labels": [], "labels_unmatched": [],
                 "flow_text": [], "label_text": [], "src": w.get("src") or [], "tbl": b.get("tbl", ""),
                 "left_frac": b.get("left_frac", ""), "order": b.get("order", ""), "diagram": b.get("diagram", ""),
                 "aud": b.get("aud") if isinstance(b.get("aud"), list) else
                 [x for x in re.split(r"[,，\s]+", b.get("aud") or "") if x], "title_ov": {}}
            notes[sid] = "\n".join([w.get("notes") or ""] + list(w.get("handout") or []))
            for e in _expand(s, course, None, None):
                n += 1
                out.append(dict(e, num=n))
    # 一批只寫藍圖的一部分，所以這裡不報「藍圖有、批次沒寫」；整套的缺漏由 merge_written.py／assemble.py 查
    return out, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--course", required=True)
    ap.add_argument("--blueprint", default=None)
    ap.add_argument("--pool", nargs="+", default=None, help="素材池格式的批檔")
    ap.add_argument("--deck", default=None)
    ap.add_argument("--md", default=None, help="另寫一份退件用的 markdown")
    ap.add_argument("batches", nargs="*")
    ap.add_argument("--rules", default=os.path.join(ROOT, "style", "rules.yaml"))
    a = ap.parse_args()
    if bool(a.pool) == bool(a.blueprint):
        ap.error("給 --blueprint <bp.json> <batch.json…>（批次 JSON），或 --pool <批檔.md…>（素材池格式），二選一")
    if a.blueprint and not a.batches:
        ap.error("--blueprint 後面要接至少一個批次 JSON")
    c = load_course(a.course)
    S = c.sizes
    pre_reds = []
    if a.pool:
        slides, notes = fit_lines.pool_slides(c, a.pool, a.deck), {}
        deck = a.deck or fit_lines.guess_deck(c, slides)
    else:
        slides, notes = slides_from_json(c, a.blueprint, a.batches, pre_reds)
        deck = a.deck or fit_lines.guess_deck(c, slides)
    fit_lines.setup(c, deck)
    unfilled = []        # (張, 還沒填的格子數)：骨架的佔位字不當成內容查
    for s in slides:
        ph = [t for t in s.get("flow_text") or [] if PH_RE.search(str(t))]
        if ph:
            unfilled.append((s, len(ph)))
            s["flow_text"] = [t for t in s["flow_text"] if not PH_RE.search(str(t))]
    rules = yaml.safe_load(open(a.rules, encoding="utf-8"))["rules"]
    gloss = load_glossary(c.path("glossary"))
    wl = {x.lower() for x in c.get("bilingual_whitelist", [])}
    mode = bilingual_mode(c)
    issues = []          # (等級, 投影片, 在哪裡, 那一句, 問題)
    by_num = {s["num"]: s for s in slides}

    def add(lv, s, where, sent, problem):
        issues.append((lv, s, where, sent, problem))

    for s in slides:
        typ = s["type"]
        fields = slide_fields(s)
        for t in [s["title"]] + list(s["bullets"]):
            if "[[" in MARK_OK.sub("", t) or "]]" in MARK_OK.sub("", t):
                add("RED", s, "強調標記", excerpt(t, "[["), "強調標記格式錯：寫成 [[藍:字]]（藍、紅、橘、青、灰），前後的括號要成對")
        if typ != "quiz":
            text = slide_text(s)
            for r in rules:
                if r["kind"] not in ("phrase", "regex"):
                    continue
                pat = re.compile(re.escape(r["pattern"]) if r["kind"] == "phrase" else r["pattern"])
                targets = []
                if r["scope"] in ("slide", "all"):
                    targets.append(("投影片", text))
                if r["scope"] == "title":
                    targets.append(("標題", strip_markup(s["title"])))
                if r["scope"] in ("notes", "all") and notes.get(s["id"].split("~")[0], "").strip():
                    targets.append(("講稿", notes[s["id"].split("~")[0]]))
                for kind, t in targets:
                    for hit in dict.fromkeys(m.group(0) for m in pat.finditer(t)):
                        if kind == "投影片":
                            where, sent = locate(s, hit, fields, pat=pat)
                        else:
                            where, sent = kind, excerpt(t, hit)
                        add("RED" if r["level"] == "RED" else "WARN", s, where, sent,
                            f"對到「{hit}」（{r['id']}）：{r['message']}")
        if typ in NOT_CONTENT:
            continue
        # 放不放得下（照行數）
        f = fit_lines.fit_slide(s)
        if f["title"] and f["title"]["lines"] > 2:
            add("WARN", s, "標題", excerpt(strip_markup(s["title"]), ""),
                f"標題排成 {f['title']['lines']} 行（{f['title']['pt']}pt）：標題寫這一張講的那一件事，一兩行就好")
        for p in f["parts"]:
            for lv, kind, msg in fit_lines.judge(p):
                longest = max(p["items"], key=lambda x: x[2]) if p["items"] else None
                sent = excerpt(strip_markup(longest[1]), "") if longest else ""
                where = (longest[0] + "（行數最多的那一句）") if longest and len(p["items"]) > 1 else (longest[0] if longest else p["what"])
                problem = (fit_lines.describe(p) + "。" + SPLIT_HINT) if kind == "overflow" else (msg + "。" + SPLIT_HINT)
                add(lv, s, where, sent, problem)
        # 字元數只是提醒
        body = strip_markup("".join([s["title"]] + [x for x in s["bullets"]]))
        n = len(re.sub(r"\s", "", body))
        if n > S["char_warn"]:
            lim = S["char_red"] if n > S["char_red"] else S["char_warn"]
            add("WARN", s, "整張", "", f"可見字元 {n} > {lim}（只是提醒：放不放得下看上面的行數；放得下就不用改，不要為了字數削字）")
        nb = len(s["bullets"])
        if nb > 5:
            add("RED", s, "條列", "", f"條列 {nb} 條，超過 5 條：拆成兩張（句子照搬）")
        elif nb > 3:
            add("WARN", s, "條列", "", f"條列 {nb} 條（新寫的張 0–3 條）")
        if typ in ("flash", "pair", "robbins") and nb > 2:
            add("WARN", s, "說明句", "", f"{typ} 版型的說明句 {nb} 條（最多 2 條）")
        if len(strip_markup(s["title"])) > S["title_warn_chars"]:
            add("WARN", s, "標題", excerpt(strip_markup(s["title"]), ""), f"標題 {len(strip_markup(s['title']))} 字（上限 {S['title_warn_chars']}）")
        if typ == "table3" and not s.get("table"):
            add("RED", s, "表格", "", "table3 版型沒有表格（JSON 寫 table_rows，素材池寫 | 表格 |）")
    # 中英對照
    # per_slide：逐張中英對照；first_per_deck／off：只查禁用變體（首見率要整套才算得出，組裝後由 style_check.py 查）
    chk = [s for s in slides if s["type"] != "quiz"]
    r2 = check_bilingual_mode(chk, gloss, wl, mode, c.get("bilingual_mask"), detail=True)[0] if gloss else []
    reds_text = list(pre_reds)
    warns_text = []
    for lv, s, where, sent, problem in issues:
        (reds_text if lv == "RED" else warns_text).append(reject_line(s, where, sent, problem))
    for h in r2:
        reds_text.append(bilingual_reject(h, by_num) if h.get("num") else h["msg"])
    for s, n in unfilled:
        fname = (s.get("flow") or {}).get("name", "")
        print(f"[提醒] 第 {s['num']} 張 {s['id']}：流程圖 {fname} 還有 {n} 格的字沒填（等 sec<N>_cells.md 交回以後跑 fill_cells.py --write）")
    for m in warns_text:
        print("[WARN]", m)
    for m in reds_text:
        print("[RED]", m)
    if a.md:
        write_md(a.md, slides, issues, r2, by_num, pre_reds, deck, a, unfilled)
    print(json.dumps({"slides": len(slides), "red": len(reds_text), "warn": len(warns_text), "bilingual": mode,
                      "input": "pool" if a.pool else "json", "deck": deck, "unfilled": len(unfilled)}, ensure_ascii=False))
    return 1 if reds_text else 0


def write_md(path, slides, issues, bil, by_num, pre_reds, deck, a, unfilled=()):
    """退件用的 markdown：每張一節，RED 在前。"""
    rows = {}
    for lv, s, where, sent, problem in issues:
        rows.setdefault(s["num"], []).append((lv, where, sent, problem))
    for h in bil:
        s = by_num.get(h.get("num"))
        if s is None:
            continue
        line = bilingual_reject(h, by_num)
        rows.setdefault(s["num"], []).append(("RED", "中英對照", "", line.split("→ ", 1)[-1]))
    src = "、".join(os.path.basename(p) for p in (a.pool or a.batches))
    nred = sum(1 for v in rows.values() for x in v if x[0] == "RED") + len(pre_reds)
    nwarn = sum(1 for v in rows.values() for x in v if x[0] == "WARN")
    L = [f"# 驗收：{src}（deck {deck}）", "",
         f"check_written.py 產生。RED（要改）{nred} 條、WARN（提醒，看過再決定）{nwarn} 條。",
         "放不下的張請拆成兩張、句子照搬，或把次要的內容列進「建議移到參考資料」；不要削字、不要改成矩陣、數據張或半句。", ""]
    for m in pre_reds:
        L.append(f"- 【RED】{m}")
    for s, n in unfilled:
        L.append(f"- 【提醒】第 {s['num']} 張 {s['id']}：流程圖還有 {n} 格的字沒填（給我們看的：cells 檔交回以後跑 fill_cells.py --write 再查）")
    for num in sorted(rows):
        s = by_num[num]
        L += [f"## 第 {num} 張 {s['id']}（{s['type']}）{strip_markup(s['title'])}", ""]
        for lv, where, sent, problem in sorted(rows[num], key=lambda x: x[0] != "RED"):
            L.append(f"- 【{lv}】{where}" + (f"：「{sent}」" if sent else "") + f"\n  → {problem}")
        L.append("")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(L))
    print(f"退件用的 markdown：{path}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

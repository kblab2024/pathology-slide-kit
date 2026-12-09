#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把每一講講義的文字層整理成「逐頁、逐段、可以逐字比對」的來源檔（出題的地基：題目只能出自學生拿到的那一份講義）。

輸入：<工作資料夾>/sources/raw/<講>.json：學生拿到的那一份 PPTX 的傾印（kit scripts/dump_pptx.py；頁碼＝講義頁碼）；
      只有 PDF 的講義（例：別的老師的）用 pdf_raw.py 整理成同樣的結構。raw 還沒有時，這支照設定檔的 pptx（或 from_pdf 時的 pdf）先做。
輸出：<工作資料夾>/sources/<講>.json（check_items.py 讀）、sources/<講>.md（出題的人讀）

每一頁分成「段」（unit）：標題、條列或說明句（一段一個）、表格的每一格、圖上的標籤與流程圖的節點（一個圖形一個）。
每一段有一個編號（頁.序號），並標明可不可以當出處（ok）。不當出處的：封面、講義上的國考題張、
中醫的張與中醫的句子（設定檔 aud 的 no_tcm 為真的考卷，例：中乙後中）、教師打叉或說不出的頁與句子（no_pages、no_quotes）、
圖的出處行。備忘稿不算講義。

用法（工作資料夾放 exam_config.json，或用 --config 指）：
  python build_sources.py [--config <exam_config.json>] [講 …]      （不給就設定檔 order 裡的每一講）
2026-12-04 第一次出題時寫的；2026-12-09 收進 kit 的 examkit/：設定改讀 exam_config.json，raw 沒有時自己傾印。
"""
import json
import os
import re
import sys
import unicodedata

import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from exam_config import LECTURES, ORDER, AUD, TCM_WORDS, TCM_SUFFIX, WORK  # noqa: E402

RAW = os.path.join(WORK, "sources", "raw")
OUT = os.path.join(WORK, "sources")
KIT_SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")


def ensure_raw(key):
    """sources/raw/<講>.json 還沒有就做：PPTX 用 kit 的 dump_pptx.py，from_pdf 的講用 pdf_raw.py。"""
    p = os.path.join(RAW, key + ".json")
    if os.path.exists(p):
        return p
    os.makedirs(RAW, exist_ok=True)
    cfg = LECTURES[key]
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    if cfg.get("from_pdf"):
        cmd = [sys.executable, "-I", os.path.join(HERE, "pdf_raw.py"), key, cfg["pdf"]]
    else:
        cmd = [sys.executable, os.path.join(KIT_SCRIPTS, "dump_pptx.py"), cfg["pptx"], os.path.join(RAW, key)]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if r.returncode != 0 or not os.path.exists(p):
        raise SystemExit("做不出 %s：%s" % (p, (r.stderr or r.stdout)[-400:]))
    return p

_PUNCT = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-", "−": "-", "‐": "-", "‑": "-",
                        "‧": "·", "•": "", "∙": "·", "～": "~", "〜": "~", "﹣": "-", "→": "→", "＞": ">", "＜": "<",
                        "≧": "≥", "≦": "≤", "​": "", "﻿": "", "­": "", "‎": "", "‏": ""})


def norm(s):
    """比對用的正規化：全半形、空白、換行、引號與連字號統一；英文不分大小寫。中文字、數字、名詞一個都不動。"""
    s = unicodedata.normalize("NFKC", s or "")
    s = s.translate(_PUNCT)
    s = re.sub(r"\s+", "", s)
    return s.lower()


def has_tcm(text):
    for w in TCM_WORDS:
        if len(w) == 1 and w in TCM_SUFFIX:
            continue
        if w in text:
            return w
    m = re.search(r"[一-鿿]{2,}[%s](?![一-鿿])" % TCM_SUFFIX, text)
    if m and not re.search(r"(喝湯|飲水|飲食|飲酒|藥丸|睪丸|擴散|分散|彌散|瀰散|播散|消散|鬆散|疏散|零散)$", m.group(0)):
        return m.group(0)
    return None


EXAM_TITLE = re.compile(r"^(\d{2,3}\s*-\s*\d|\d{3}\s*年第|國考題)|中醫師")
TCM_TITLE = re.compile(r"辨證|辯證|證型|方劑|中醫|三方對照")
CREDIT = re.compile(r"^(圖|圖片|表|出處|來源|資料來源|Source|Fig)\s*[：:]|Robbins\s*(11e|第)|^Robbins|pp?\.\s*\d|©|CC BY|Wikimedia|doi", re.I)


def page_units(slide, aud_no_tcm, en_only=False):
    title = (slide.get("title") or "").strip()
    units, seq = [], 0
    tcount = 0
    for sh in slide["shapes"]:
        if sh.get("table"):
            tcount += 1
            for r, row in enumerate(sh["table"], 1):
                for c, cell in enumerate(row, 1):
                    t = " ".join(p["text"].strip() for p in cell.get("paras", []) if p["text"].strip()) or cell.get("text", "").strip()
                    if not t:
                        continue
                    seq += 1
                    units.append({"kind": "cell", "text": t, "table": tcount, "row": r, "col": c, "header": r == 1})
            continue
        paras = [p["text"].strip() for p in (sh.get("paras") or []) if p["text"].strip()]
        if not paras:
            continue
        joined = "".join(paras)
        is_title = bool(title) and norm(joined) == norm(title)
        small = sh.get("kind") == "AUTO_SHAPE" or (len(paras) >= 2 and all(len(p) <= 34 for p in paras) and not any(p.startswith("•") for p in paras) and (sh.get("w") or 99) < 5.5)
        if is_title:
            units.append({"kind": "title", "text": " ".join(paras)})
        elif small and len(paras) >= 1 and sh.get("kind") in ("AUTO_SHAPE", "TEXT_BOX") and (sh.get("kind") == "AUTO_SHAPE" or len(paras) <= 3):
            # 標籤、流程圖節點：一個圖形當一段（中文與括號英文常分兩行）
            units.append({"kind": "label" if sh.get("kind") == "TEXT_BOX" else "node", "text": " ".join(paras)})
        else:
            for p in paras:
                units.append({"kind": "text", "text": re.sub(r"^[•‧·\-–]\s*", "", p)})
    for i, u in enumerate(units, 1):
        u["u"] = "%d.%d" % (slide["n"], i)
        u["ok"] = True
        if u["kind"] != "cell" and CREDIT.search(u["text"]) and len(u["text"]) < 90:
            u["ok"], u["why"] = False, "圖表的出處行"
        elif aud_no_tcm:
            w = has_tcm(u["text"])
            if w:
                u["ok"], u["why"] = False, "中醫的句子（%s）" % w
        if u["ok"] and en_only and len(u["text"]) >= 60 and len(re.findall(r"[\u4e00-\u9fff]", u["text"])) * 10 < len(u["text"]):
            u["ok"], u["why"] = False, "整段英文的圖說或參考表"
    return title, units


def classify(slide, title, units, cfg, no_tcm):
    n = slide["n"]
    texts = [u["text"] for u in units]
    joined = "\n".join(texts)
    opts = len(re.findall(r"(?m)^\(?[A-D]\)", joined))
    if n == 1:
        return "cover", False, "封面"
    if EXAM_TITLE.search(title) or opts >= 3:
        return "exam", False, "講義上的國考題張（不照抄、不當出處）"
    if no_tcm and TCM_TITLE.search(title):
        return "tcm", False, "中醫的張"
    if no_tcm:
        body = [u for u in units if u["kind"] != "title"]
        bad = [u for u in body if not u["ok"] and "中醫" in u.get("why", "")]
        if body and len(bad) * 2 >= len(body):
            return "tcm", False, "中醫的張（一半以上的句子是中醫）"
    if n in cfg.get("no_pages", {}):
        return "content", False, "不出：" + cfg["no_pages"][n]
    if re.search(r"牙醫師國考[:：]", title):
        return "meta", False, "講考試的說明張"
    return "content", True, ""


def build(key):
    cfg = LECTURES[key]
    no_tcm = AUD[cfg["aud"]]["no_tcm"]
    raw = json.load(open(ensure_raw(key), encoding="utf-8"))
    pages = []
    nq = [norm(q) for q in cfg.get("no_quotes", [])]
    for s in raw["slides"]:
        title, units = page_units(s, no_tcm, bool(cfg.get("from_pdf")))
        cls, ok, why = classify(s, title, units, cfg, no_tcm)
        for u in units:
            if not ok:
                u["ok"] = False
                u.setdefault("why", why)
            elif any(q and q in norm(u["text"]) for q in nq):
                u["ok"], u["why"] = False, "教師說不出或定稿有問題的句子"
        stars = [st["id"] for st in cfg.get("stars", []) if s["n"] in st["pages"]]
        pages.append({"page": s["n"], "title": title, "class": cls, "ok": ok, "why": why, "pics": s.get("pics", 0), "stars": stars, "units": units})
    # 星星的原句要真的印在那幾頁
    star_report = []
    for st in cfg.get("stars", []):
        for q in st["quotes"]:
            hit = [p["page"] for p in pages if p["page"] in st["pages"] and any(norm(q) in norm(u["text"]) for u in p["units"])]
            star_report.append((st["id"], q, hit))
    doc = {"lecture": key, "name": cfg["name"], "date": cfg["date"], "aud": cfg["aud"], "exam": cfg["exam"], "pptx": cfg.get("pptx") or cfg.get("pdf"),
           "n_pages": len(pages), "stars": cfg.get("stars", []), "ban": cfg.get("ban", []), "notes": cfg.get("notes", ""),
           "memo_status": cfg.get("memo_status", ""), "pages": pages}
    json.dump(doc, open(os.path.join(OUT, key + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_md(key, doc)
    return doc, star_report


def write_md(key, doc):
    L = []
    cfg = LECTURES[key]
    L.append("# 講義文字層：%s（%s，%s 上課；%s）" % (doc["name"], key, doc["date"], AUD[doc["aud"]]["name"]))
    L.append("")
    L.append("這一份是學生拿到的那一份 PPTX 的文字層，程式傾印的。**出題的出處只有這一份裡標「可出」的段。** 每一段前面的編號是「頁.序號」；引用原句時照抄那一段裡連續的一串字（不可以跨段、不可以改字）。")
    L.append("表格一列一行，格子之間用「｜」分開（引用時一格一格引，不要連「｜」一起抄）。〔標籤〕〔節點〕是圖上可以選取的字與流程圖的格子。圖片裡燒死的字不在這裡，不算出處。")
    L.append("")
    if doc["stars"]:
        L.append("## 星星（教師上課打的；每一個考點都要有題）")
        for st in doc["stars"]:
            L.append("- `%s` 第 %s 頁：%s" % (st["id"], "、".join(map(str, st["pages"])), st["what"]))
        L.append("")
    else:
        L.append("## 星星")
        L.append("- " + doc["memo_status"])
        L.append("")
    if cfg.get("no_pages") or doc["ban"] or doc["notes"]:
        L.append("## 不出的頁與內容")
        if cfg.get("no_pages"):
            L.append("- 整張不出：" + "；".join("第 %d 頁（%s）" % (p, w) for p, w in sorted(cfg["no_pages"].items())))
        if doc["ban"]:
            L.append("- 題幹與選項都不可以出現的詞：" + "、".join(doc["ban"]))
        if doc["notes"]:
            L.append("- " + doc["notes"])
        L.append("")
    for p in doc["pages"]:
        tag = "可出" if p["ok"] else "不出：" + p["why"]
        star = ("　★" + "、".join(p["stars"])) if p["stars"] else ""
        L.append("## 第 %d 頁｜%s　〔%s〕%s" % (p["page"], p["title"] or "（沒有標題）", tag, star))
        if not p["ok"] and p["class"] in ("exam", "tcm", "cover", "meta"):
            L.append("（%d 段，略）" % len(p["units"]))
            L.append("")
            continue
        cur = None
        for u in p["units"]:
            mark = "" if u["ok"] else "　〔不出：%s〕" % u.get("why", "")
            if u["kind"] == "cell":
                rk = (u["table"], u["row"])
                if rk != cur:
                    cur = rk
                    row = [x for x in p["units"] if x["kind"] == "cell" and (x["table"], x["row"]) == rk]
                    L.append("- 表%d 第%d列%s： " % (u["table"], u["row"], "（欄名）" if u["header"] else "") + " ｜ ".join("[%s] %s%s" % (x["u"], x["text"], "" if x["ok"] else "〔不出〕") for x in row))
                continue
            cur = None
            kind = {"title": "〔標題〕", "text": "", "label": "〔標籤〕", "node": "〔節點〕"}[u["kind"]]
            L.append("- [%s] %s%s%s" % (u["u"], kind, u["text"], mark))
        L.append("")
    open(os.path.join(OUT, key + ".md"), "w", encoding="utf-8").write("\n".join(L))


if __name__ == "__main__":
    keys = sys.argv[1:] or ORDER
    for k in keys:
        doc, rep = build(k)
        cls = {}
        for p in doc["pages"]:
            cls[p["class"]] = cls.get(p["class"], 0) + 1
        okp = sum(1 for p in doc["pages"] if p["ok"])
        oku = sum(1 for p in doc["pages"] for u in p["units"] if u["ok"])
        chars = sum(len(u["text"]) for p in doc["pages"] for u in p["units"] if u["ok"])
        print("[%s] %d 頁：%s；可出 %d 頁、%d 段、%d 字；md %d KB" % (k, doc["n_pages"], cls, okp, oku, chars, os.path.getsize(os.path.join(OUT, k + ".md")) // 1024))
        for sid, q, hit in rep:
            if not hit:
                print("   ✗ 星星 %s 的原句在指定的頁找不到：%s" % (sid, q))

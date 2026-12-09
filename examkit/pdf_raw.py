#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""別的老師的講義只有 PDF（PowerPoint 匯出、有文字層）：把每頁的文字層整理成和 dump_pptx.py 一樣的結構，
寫到 <工作資料夾>/sources/raw/<講>.json，讓 build_sources.py 照樣處理。頁碼＝PDF 頁碼（學生拿到的那一份）。

一個文字方塊（PDF 的 block）裡，行首是項目符號或編號的另起一段；其他的行接在上一行後面（講義的自動換行）。
圖片裡的字不在文字層，不會出現在這裡。

用法：python -I pdf_raw.py [--config <exam_config.json>] <講> <pdf>      （-I：外面來的檔；build_sources.py 會自己叫它）
2026-12-04 第一次出題時寫的（別的老師只有 PDF 的講義；PyMuPDF 自己分的 block 會把一段拆成好幾行，所以自己照行距、字級、左右位置接段）；
2026-12-09 收進 kit 的 examkit/。
"""
import json
import os
import re
import sys

import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from exam_config import WORK  # noqa: E402

BUL = re.compile(r"^\s*(?:[•●○◆◇■□▪‧·–—\-＊*➢➤✓]|[0-9０-９]{1,2}\s*[.．、)]|[（(][0-9０-９一二三四五六七八九十]{1,2}[)）]|[a-zA-Z]\s*[.．)]|[壹貳參肆伍陸柒捌玖拾一二三四五六七八九十]{1,3}\s*、)")


def join(a, b):
    if not a:
        return b
    if re.search(r"[A-Za-z0-9,;:)\]]$", a) and re.match(r"[A-Za-z0-9(\[]", b):
        return a + " " + b
    return a + b


def page_shapes(page):
    """把整頁的行照閱讀順序接成段：行首是項目符號或編號、上下隔得遠、字級差很多、左右不在同一欄，就另起一段。
    （PyMuPDF 自己分的 block 會把同一段的幾行拆開，所以不用它的 block。）"""
    d = page.get_text("dict")
    lines = []
    for bl in d["blocks"]:
        if bl.get("type") != 0:
            continue
        for ln in bl["lines"]:
            t = "".join(sp["text"] for sp in ln["spans"]).strip()
            if not t:
                continue
            sz = max(sp["size"] for sp in ln["spans"] if sp["text"].strip())
            x0, y0, x1, y1 = ln["bbox"]
            lines.append({"t": t, "sz": sz, "x0": x0, "y0": y0, "x1": x1, "y1": y1})
    # 同一列（y 很接近）的片段先由左到右排
    lines.sort(key=lambda l: (round(l["y0"] / 4), l["x0"]))
    paras = []
    for l in lines:
        bul = bool(BUL.match(l["t"]))
        text = re.sub(r"^\s*[•●○◆◇■□▪‧·–—＊*➢➤✓]\s*", "", l["t"]) if bul else l["t"]
        cur = paras[-1] if paras else None
        new = cur is None or bul
        if cur is not None and not new:
            gap = l["y0"] - cur["y1"]
            h = max(l["y1"] - l["y0"], 1)
            same_row = abs(l["y0"] - cur["ly0"]) < h * 0.5
            overlap = min(l["x1"], cur["x1"]) - max(l["x0"], cur["x0"])
            if same_row:
                new = (l["x0"] - cur["lx1"]) > h * 2.5          # 同一列但是隔很遠：表格的另一格、另一欄
            elif gap > h * 0.9 or gap < -h * 0.5:
                new = True                                      # 隔得遠，或跳回上面（另一欄）
            elif abs(l["sz"] - cur["sz"]) > cur["sz"] * 0.18:
                new = True
            elif overlap < min(l["x1"] - l["x0"], cur["x1"] - cur["x0"]) * 0.3:
                new = True
            elif re.search(r"[。！？!?]$", cur["text"]) and l["x0"] > cur["x0"] + h * 1.2:
                new = True
        if new:
            paras.append({"text": text, "sz": l["sz"], "x0": l["x0"], "y0": l["y0"], "x1": l["x1"], "y1": l["y1"], "ly0": l["y0"], "lx1": l["x1"]})
        else:
            cur["text"] = join(cur["text"], text)
            cur["x0"], cur["x1"], cur["y1"] = min(cur["x0"], l["x0"]), max(cur["x1"], l["x1"]), max(cur["y1"], l["y1"])
            cur["ly0"], cur["lx1"] = l["y0"], l["x1"]
    shapes = []
    for q in paras:
        if not q["text"].strip():
            continue
        shapes.append({"name": "para", "kind": "TEXT_BOX", "x": round(q["x0"] / 72, 2), "y": round(q["y0"] / 72, 2), "w": round((q["x1"] - q["x0"]) / 72, 2),
                       "h": round((q["y1"] - q["y0"]) / 72, 2), "sz": q["sz"], "paras": [{"lvl": 0, "text": q["text"]}]})
    return shapes


def main(key, pdf):
    doc = fitz.open(pdf)
    slides = []
    for i, page in enumerate(doc, 1):
        shapes = page_shapes(page)
        title = ""
        top = [s for s in shapes if s["y"] < 1.6 and len("".join(p["text"] for p in s["paras"])) <= 60]
        if top:
            t = max(top, key=lambda s: s["sz"])
            title = " ".join(p["text"] for p in t["paras"])
        slides.append({"n": i, "layout": "pdf", "title": title, "title_src": "pdf", "pics": len(page.get_images()), "smartart": False,
                       "shapes": [{k: v for k, v in s.items() if k != "sz"} for s in shapes], "notes": ""})
    out = os.path.join(WORK, "sources", "raw", key + ".json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump({"file": os.path.basename(pdf), "w": round(doc[0].rect.width / 72, 2), "h": round(doc[0].rect.height / 72, 2), "slides": slides},
              open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n_txt = sum(1 for s in slides if s["shapes"])
    print("%s：%d 頁（有字 %d 頁、只有圖 %d 頁）→ %s" % (key, len(slides), n_txt, len(slides) - n_txt, out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

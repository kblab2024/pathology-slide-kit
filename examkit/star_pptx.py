#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""在投影片上把考點打上機器星星（教師 2026-12-04：「中乙腎臟二出完以後要在原投影片上面打機器星星 這樣我去上課不會漏掉重點」）。
還沒上的講先出題時用：考點打成星星，教師上課才不會漏講（考題的題幹與選項都要在講義上找得到，出題規格.md）。

  python star_pptx.py <來源.pptx> <輸出.pptx> --items <工作資料夾>/items/<講>.json [--list <星星清單.md>] [--title <清單的標題>] [--tight 頁,頁]
    --tight  這幾頁的星星後面不留空白、星星縮成六成大（多一格會把最後一個字擠到下一行；先產一次看算圖再決定）

每一題的考點（key：頁碼＋講義原句）→ 找到那一張上含這句話的那一段（條列、說明句、表格的格子、流程圖的節點、標籤），
在那一段最前面加一個紅色的「★」。星星是原生的文字（一個獨立的 run），教師可以在 PowerPoint 直接刪。
同一段只打一顆。不改別的字、不動版面；來源檔不覆寫（輸出檔已經存在就停）。
從來源檔重產的新版不會有星星（星星只在這份複本上）：重產以後要重打，考點的頁碼也要照新版重對。
2026-12-04 第一次出題時寫的；2026-12-09 收進 kit 的 examkit/（清單標題改成參數）。
"""
import copy
import json
import os
import sys

from pptx import Presentation
from pptx.util import Pt

import re
import unicodedata

# 比對用的正規化：和 build_sources.py 的 norm 相同（這裡複製一份，打星星不需要出題的設定檔）
_PUNCT = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-", "−": "-", "‐": "-", "‑": "-",
                        "‧": "·", "•": "", "∙": "·", "～": "~", "〜": "~", "﹣": "-", "→": "→", "＞": ">", "＜": "<",
                        "≧": "≥", "≦": "≤", "​": "", "﻿": "", "­": "", "‎": "", "‏": ""})


def norm(s):
    """比對用的正規化：全半形、空白、換行、引號與連字號統一；英文不分大小寫。中文字、數字、名詞一個都不動。"""
    s = unicodedata.normalize("NFKC", s or "")
    s = s.translate(_PUNCT)
    s = re.sub(r"\s+", "", s)
    return s.lower()

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
STAR, COLOR = "★", "DC2626"


def text_frames(shapes):
    for sh in shapes:
        if sh.shape_type == 6:  # 群組
            yield from text_frames(sh.shapes)
        elif getattr(sh, "has_table", False) and sh.has_table:
            for row in sh.table.rows:
                for cell in row.cells:
                    yield cell.text_frame
        elif sh.has_text_frame:
            yield sh.text_frame


def add_star(par, tight=False):
    """在段落最前面（項目符號那個 run 的後面）插一個 ★ 的 run；已經有星就不加。回傳有沒有加。"""
    runs = par._p.findall(A + "r")
    if not runs:
        return False
    if any(STAR in (r.findtext(A + "t") or "") for r in runs[:2]):
        return False
    first = runs[0]
    anchor = first
    after = False
    if (first.findtext(A + "t") or "").strip() in ("•", "‧", "·", "-", "–") and len(runs) > 1:
        after = True          # 第一個 run 是項目符號：星星放在它後面
    r = copy.deepcopy(runs[1] if after else first)
    t = r.find(A + "t")
    t.text = STAR if tight else STAR + " "
    rpr = r.find(A + "rPr")
    if rpr is None:
        rpr = r.makeelement(A + "rPr", {})
        r.insert(0, rpr)
    for tag in ("solidFill", "gradFill", "noFill", "highlight"):
        for e in rpr.findall(A + tag):
            rpr.remove(e)
    fill = rpr.makeelement(A + "solidFill", {})
    clr = fill.makeelement(A + "srgbClr", {"val": COLOR})
    fill.append(clr)
    # solidFill 要排在 rPr 的子元素最前面（ln 之後）；直接插在最前面即可
    rpr.insert(0, fill)
    rpr.set("b", "1")
    if tight and rpr.get("sz"):   # 擠的那幾頁：星星縮成六成大，最後一個字才不會掉到下一行
        rpr.set("sz", str(int(int(rpr.get("sz")) * 0.6)))
    if after:
        first.addnext(r)
    else:
        first.addprevious(r)
    return True


def main():
    a = sys.argv[1:]
    src, dst = a[0], a[1]
    items_p = a[a.index("--items") + 1]
    list_p = a[a.index("--list") + 1] if "--list" in a else None
    tight = {int(x) for x in a[a.index("--tight") + 1].split(",")} if "--tight" in a else set()
    title = a[a.index("--title") + 1] if "--title" in a else os.path.splitext(os.path.basename(src))[0]   # 這幾頁的星星後面不留空白（多一格會把最後一個字擠到下一行）
    if os.path.exists(dst):
        print("輸出檔已經存在，不覆寫：%s" % dst)
        sys.exit(2)
    items = json.load(open(items_p, encoding="utf-8"))["items"]
    prs = Presentation(src)
    slides = list(prs.slides)
    done, miss, rows = set(), [], []
    for it in items:
        if it.get("backup"):
            continue
        k = it.get("key") or {}
        pg, q = k.get("page"), norm(k.get("quote", ""))
        if not pg or not q or pg > len(slides):
            miss.append((it["id"], pg, k.get("quote")))
            continue
        hit = None
        for tf in text_frames(slides[pg - 1].shapes):
            paras = list(tf.paragraphs)
            for p in paras:
                if q in norm("".join(r.text for r in p.runs)):
                    hit = p
                    break
            if hit is None and q in norm("".join("".join(r.text for r in p.runs) for p in paras)):
                hit = next((p for p in paras if p.runs), None)   # 標籤：中文與括號英文分兩行，星打在第一行
            if hit is not None:
                break
        if hit is None:
            miss.append((it["id"], pg, k.get("quote")))
            continue
        pid = (pg, id(hit._p))
        txt = "".join(r.text for r in hit.runs)
        if pid not in done:
            add_star(hit, pg in tight)
            done.add(pid)
        rows.append((pg, it["id"], it.get("paper", ""), it.get("topic", ""), txt[:60]))
    prs.save(dst)
    print("打了 %d 顆星（%d 題的考點；同一段只打一顆），在 %d 張上 → %s" % (len(done), len(rows), len({p for p, _ in done}), dst))
    for m in miss:
        print("✗ 找不到考點的那一段：%s 第 %s 頁「%s」" % m)
    if list_p:
        L = ["# %s：機器星星清單" % title, "", "星星打在每一題考點的那一段最前面（紅色的 ★，在 PowerPoint 可以直接刪）。頁碼是這一份投影片的頁碼。", "",
             "| 頁 | 打星的那一段（開頭） | 哪一題 | 卷 | 考點 |", "|---|---|---|---|---|"]
        for pg, iid, paper, topic, txt in sorted(rows):
            L.append("| %d | %s | %s | %s | %s |" % (pg, txt.replace("|", "｜"), iid, paper, topic))
        open(list_p, "w", encoding="utf-8").write("\n".join(L) + "\n")
    sys.exit(1 if miss else 0)


if __name__ == "__main__":
    main()

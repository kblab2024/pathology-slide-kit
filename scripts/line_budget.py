#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""排講述大綱時，替每一張算「最多幾行、每行約幾個全形字」：寫作單裡的長度上限就用這個（硬規則 25）。

為什麼（2026-12-03 大修兩講的教訓）：給寫字的人（另一個引擎或我們的代理）只給字元數上限，寫出來放進版面才知道放不下：
有標籤的示意圖頁說明句寫成三行、圖被擠小、標籤互壓；表格超出頁面。長度上限要用產檔程式的量字公式給、用行數講。
這支在還沒有字的時候算（照每一張的版型、有沒有圖、有沒有標籤）；字寫好以後量實際排幾行用 fit_lines.py 與 check_written.py，
真的產一次看版面用 dry_build.py。數字來自 fit_capacity.py（gen_pptx 的 n_lines、line_h 與版面幾何），不是另一套估法。

每一種版型給的上限（「標題一行」的情形；標題寫成兩行時，各版型少一行）：
  left 有圖     文字欄 47% 的每行字數與行數（gen_pptx 放不下會自動加寬到 65%，也列出 65% 的每行字數）
  left 沒有圖   全寬的每行字數與行數
  flash／pair／robbins  圖上方的說明句：有標籤（labels）最多 2 行；沒有標籤最多 3 行（講法與寫法規格：一到兩個完整的句子）
  table3        照 table_cols（沒寫當 3 欄）的平均欄寬：每格每行幾字；每列一行時最多幾列、每列兩行時最多幾列（不含表頭）
  stats         一張最多兩個數字；頂行的大字最多 6 個字元
  diagram       最多 6 格、每格一句完整的短句（格子的字由 gen_pptx 產檔時量）
  big           不建議（教師不要單句張）
  title／divider／quiz  不給上限（封面、分隔張、國考題照題庫）
英文約 2 個字母算 1 個全形字寬；中英對照的詞照實際長度算。

用法（在 <kit>/scripts 跑）：
  SLIDEKIT_MATERIALS=<教材庫> python line_budget.py --course <課> <講述大綱.json> [--write] [--out <新檔.json>] [--md <表.md>]
    講述大綱.json：templates/lecture_outline.schema.json 的格式（也吃 blueprint.schema.json 的藍圖）：slides[] 每張有 slug、type，
                   可以有 img（陣列）、labels（標籤數或標籤的陣列）、caption_lines（假設說明句幾行）、table_cols（表格幾欄）。
    --write：把每一張的上限寫回大綱的 budget 欄（{"lines": 最多行數, "chars_per_line": 每行字數, "text": 寫作單上那一句}）。
    --out：寫成另一個檔（不改原檔）。都沒給就只印表。
    --md：另寫一份 markdown 表（張號、slug、版型、上限），寫作單可以直接引用。
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fit_capacity  # noqa: E402

try:
    from fit_lines import LINE_CAPS  # 有標籤的示意圖頁說明句最多幾行（和檢查器同一個數字）
except Exception:  # fit_lines.py 還沒有的版本
    LINE_CAPS = {"flash_labels": 2}
FLASH_PLAIN_MAX = 3          # 沒有標籤的 flash 說明句最多幾行（講法與寫法規格：一到兩個完整的句子，最多用到三行）
STATS_MAX_NUMBERS, STATS_TOP_CHARS = 2, 6
DIAGRAM_MAX_CELLS = 6
NO_BUDGET = {"title", "divider", "quiz"}


def n_labels(s):
    lab = s.get("labels")
    if isinstance(lab, list):
        return len(lab)
    if isinstance(lab, (int, float)):
        return int(lab)
    return 1 if lab else 0


def has_img(s):
    return bool(s.get("img") or s.get("imgs") or s.get("flow") or s.get("fig"))


def budget_for(s, cap):
    typ = s.get("type") or ""
    t1 = cap["types"]["by_title"]["標題1行"]
    if typ in NO_BUDGET:
        return None
    if typ == "left" and has_img(s):
        a, b = t1["left有圖47%"], t1["left有圖65%"]
        return {"lines": a["最多行數(單條)"], "chars_per_line": a["每行字數"],
                "text": f"文字欄最多 {a['最多行數(單條)']} 行、每行約 {a['每行字數']} 字（字多時文字欄會加寬到每行約 {b['每行字數']} 字、圖跟著變小）；"
                        f"兩到三個完整的句子"}
    if typ == "left":
        a = t1["left無圖"]
        return {"lines": a["最多行數(單條)"], "chars_per_line": a["每行字數"],
                "text": f"最多 {a['最多行數(單條)']} 行、每行約 {a['每行字數']} 字；三四個完整的句子；前後不要連兩張沒有圖"}
    if typ in ("flash", "pair", "robbins"):
        key = "pair說明句" if typ == "pair" else "flash說明句"
        a = t1[key]
        labs = n_labels(s)
        want = int(s.get("caption_lines") or 0)
        mx = LINE_CAPS.get("flash_labels", 2) if (labs and typ == "flash") else min(FLASH_PLAIN_MAX, a["最多行數"])
        if want:
            mx = min(mx, want)
        why = "有標籤：說明句多一行圖就小一號、24pt 的標籤會互壓" if labs and typ == "flash" else "一到兩個完整的句子，讀出來就是開口的第一句"
        return {"lines": mx, "chars_per_line": a["每行字數"],
                "text": f"圖上方的說明句最多 {mx} 行、每行約 {a['每行字數']} 字（{why}）"}
    if typ == "table3":
        ncol = int(s.get("table_cols") or 3)
        ncol = min(max(ncol, 2), 4)
        a = t1["table3"][f"{ncol}欄"]
        r1, r2 = a["一行列最多列數(不含表頭)"], a["兩行列最多列數(不含表頭)"]
        mr = cap.get("table_max_rows")
        extra = f"；表格超過 {mr} 列會自動拆成同標題的兩張" if mr else ""
        return {"lines": None, "chars_per_line": a["每格每行字數"], "rows_one_line": r1, "rows_two_lines": r2,
                "text": f"{ncol} 欄平均欄寬：每格每行約 {a['每格每行字數']} 字；每列一行時最多 {r1} 列、每列兩行時最多 {r2} 列（不含表頭）{extra}；"
                        f"比較表排在那幾樣都講過以後"}
    if typ == "stats":
        return {"lines": None, "chars_per_line": None,
                "text": f"最多 {STATS_MAX_NUMBERS} 個數字，頂行的大字最多 {STATS_TOP_CHARS} 個字元，下面的說明寫完整的句子、各最多 2 行；排在那個病講過以後"}
    if typ == "diagram":
        return {"lines": None, "chars_per_line": None,
                "text": f"矩陣只用在講過以後的複習：最多 {DIAGRAM_MAX_CELLS} 格，每格一句有主詞有動詞的短句、最多 2 行"}
    if s.get("flow") and typ in ("big", "diagram"):
        return {"lines": None, "chars_per_line": None,
                "text": "流程圖：每一格一句話、最多 2 行，箭頭上的膠囊只寫為什麼會走到下一步；不編號（硬規則 22）"}
    if typ == "big":
        a = t1["big(不建議)"]
        return {"lines": None, "chars_per_line": a["每行字數"], "text": "教師不要單句張；改成有圖的 left（文字欄最多 10 行）或文字張"}
    return {"lines": None, "chars_per_line": None, "text": f"版型 {typ}：沒有現成的上限（先當最多 6 行寫），產檔後看 dry_build.py"}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--course", required=True)
    ap.add_argument("outline")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--md")
    a = ap.parse_args()
    cap = fit_capacity.capacity(a.course)
    d = json.load(open(a.outline, encoding="utf-8"))
    slides = d.get("slides") or []
    rows = []
    for k, s in enumerate(slides, 1):
        b = budget_for(s, cap)
        if b is not None:
            s["budget"] = b
        rows.append((k, s.get("slug") or s.get("id") or "", s.get("type") or "", b["text"] if b else "（不給上限）"))
    t = cap["types"]["title"]
    print(f"# 每一張的長度上限（{a.course}；標題每行約 {t['每行字數']} 字、最多 2 行；以下是標題一行的情形，標題兩行時各少一行）")
    for k, sid, typ, txt in rows:
        print(f"{k:3d}｜{sid}｜{typ}｜{txt}")
    if a.md:
        L = [f"# 每一張的長度上限（{a.course}）", "",
             f"用 gen_pptx 的量字公式算的（scripts/line_budget.py）。標題每行約 {t['每行字數']} 字、最多兩行；下面是標題一行的情形，標題寫成兩行時各版型少一行。",
             "英文約 2 個字母算 1 個全形字寬。放不下就在回條寫「這一張放不下，建議拆成兩張」，不要把句子削短。", "",
             "| 序 | slug | 版型 | 上限 |", "|---|---|---|---|"]
        L += [f"| {k} | {sid} | {typ} | {txt} |" for k, sid, typ, txt in rows]
        with open(a.md, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(L) + "\n")
        print("寫了 " + a.md)
    if a.write or a.out:
        dst = a.out or a.outline
        with open(dst, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=1)
        print(f"寫了 {dst}（{sum(1 for s in slides if 'budget' in s)} 張有 budget）")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

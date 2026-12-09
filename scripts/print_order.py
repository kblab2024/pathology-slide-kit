#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""照現在的來源檔（素材池＋選單，含已經放進去的國考題張）印出一講全講的次序與每一張的字；不寫任何檔。

給整講通讀的人（我們這一邊的代理或主 session）從封面一路讀到最後一張用（硬規則 25：交草稿前整講從頭通讀一遍），
也給教師的清單查「第幾張是哪一張」。張號與 gen_pptx 產出的張號相同（同一個 build_deck）。
2026-12-06 一講改稿時課程自寫的版本讀的是課程自己的批檔格式；2026-12-09 收進 kit，改成讀 kit 的來源檔。

用法（在 <kit>/scripts 跑）：
  SLIDEKIT_MATERIALS=<教材庫> python print_order.py --course <課> --deck <deck> [--ids] [--from N] [--to M] [--notes]
    --ids     只印張號、節、slug、版型與標題（一張一行）
    --from/--to 只印這一段張號
    --notes   每張後面附講稿檔（*-script.md）裡那一張的備註（只給我們看；交出去的檔不放備忘稿，硬規則 18）
  另一講的課程資料夾（例：dry_build.py 組出來的暫時課程）可以用 --course <資料夾路徑>。
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import build_deck, load_course, parse_script, strip_markup  # noqa: E402


def body_lines(s, qs):
    out = []
    for b in s.get("bullets") or []:
        out.append("- " + strip_markup(b))
    for r in s.get("table") or []:
        out.append("| " + " | ".join(strip_markup(str(c)) for c in r) + " |")
    if s.get("quiz"):
        q = qs.get(s["quiz"]) if isinstance(qs, dict) else None
        stem = ""
        if isinstance(q, dict):
            stem = q.get("question") or q.get("stem") or ""
            opts = q.get("options") or {}
            if isinstance(opts, dict):
                stem += "　" + "　".join(f"({k}) {v}" for k, v in opts.items())
            if q.get("answer"):
                stem += f"　答案 {q['answer']}"
        out.append(f"（國考題 {s['quiz']}）{strip_markup(stem)}")
        if s.get("quiz_note"):
            out.append("（題下那一行）" + strip_markup(s["quiz_note"]))
    for x in s.get("imgs") or []:
        p = x.get("path") if isinstance(x, dict) else str(x)
        out.append(f"［圖］{os.path.basename(p or '')}")
    if s.get("flow"):
        f = s["flow"]
        name = f.get("name") if isinstance(f, dict) else str(f)
        out.append(f"［流程圖］{name}：" + "／".join(strip_markup(t) for t in (s.get("flow_text") or [])))
    if s.get("label_text"):
        out.append("［標籤］" + "、".join(strip_markup(t) for t in s["label_text"]))
    if s.get("diagram"):
        out.append(f"［矩陣］{s['diagram']}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--course", required=True)
    ap.add_argument("--deck", required=True)
    ap.add_argument("--ids", action="store_true")
    ap.add_argument("--from", dest="lo", type=int, default=1)
    ap.add_argument("--to", dest="hi", type=int, default=10 ** 6)
    ap.add_argument("--notes", action="store_true")
    a = ap.parse_args()
    course = load_course(a.course)
    built = build_deck(course, a.deck)
    script = {}
    if a.notes:
        try:
            script = parse_script(course)
        except Exception as e:  # 沒有講稿檔的課
            print(f"（沒有講稿檔：{e}）", file=sys.stderr)
    kinds = {}
    sec_no = {t: k for k, (_, _, t) in enumerate(built["sections"], 1)}
    for s in built["slides"]:
        n = s["num"]
        typ = s.get("type") or ""
        kinds[typ] = kinds.get(typ, 0) + 1
        if n < a.lo or n > a.hi:
            continue
        sec = f"第{sec_no.get(s.get('section_title') or s.get('section'), '?')}節"
        sid = s.get("id") or s.get("slug") or ""
        if a.ids:
            print(f"{n:3d} {sec}｜{sid}｜{typ}｜{strip_markup(s.get('title', ''))}")
            continue
        print(f"===== 第 {n} 張（{sec}；{typ}）{sid}｜{strip_markup(s.get('title', ''))}")
        for ln in body_lines(s, built.get("questions") or {}):
            print(ln)
        if a.notes:
            e = script.get(sid) or {}
            if e.get("notes"):
                print("（備註）" + strip_markup(e["notes"]))
        print()
    secs = "、".join(f"{t}（第 {lo}–{hi} 張，{hi - lo + 1} 張）" for lo, hi, t in built["sections"])
    print(f"共 {len(built['slides'])} 張；{secs}；版型 " + "、".join(f"{k or '?'} {v}" for k, v in sorted(kinds.items())),
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把上課錄影的本機語音辨識逐字稿，照「每一秒停在哪一頁（或哪一片）」切開：每一次停在某一頁，列出頁碼、標題、起訖與那段時間講的話。

為什麼（2026-12-03 大修兩講時學到的；教師：「請不要只讀"版書經驗"請讀原始transcript」）：
寫講法規格與排講述大綱以前，要看他每一頁實際講了什麼、怎麼接到下一頁、在哪裡來回翻頁（docs/講法與寫法規格.md、硬規則 25）。
整理過的上課心得看不到這些。

逐字稿與錄音的規矩（工作區 AGENTS.md 第 1 節「_上課分析_」那一列）：只在教師的電腦上，不進任何 repo、不放雲端同步資料夾、
不交給另一個引擎或別家的工具；上課中的電話與私事不讀、不引用（用 --skip 把那幾段換成「這一段略去」再給代理讀）。
所以這支的輸出只能寫在上課分析的工作資料夾或它底下（寫進 git repo 或雲端同步資料夾會直接停）。

兩種時間表（實驗課兩種都有，可以同一節混用）：
  講義的頁   lecture_timeline.py 的 page_timeline.json：{"<節>": {"runs": [[頁, 起秒, 迄秒], …], "frames": 秒數}}；
             頁的標題與種類讀 page_table.py 的 page_table.json（[{"page", "title", "kind"}]；沒有就只印頁碼）。
             實驗課一支錄影裡先講義後看片時，用 --hand 限定講義那一段的起訖（看片那一段的頁碼不可靠）。
  看片的片   wsi_runs.py／wsi_runs_rs.py 的 wsi_runs.json：{"<節>": [[片的代號, 起秒, 迄秒, 認到幾格], …]}，
             或 wsi_title_timeline.py 的逐格紀錄 vid/ocr_s<節>.json：[{"t": 秒, "slide": 代號或 null}, …]（這支自己接成段）。
             代號 LIST＝切片伺服器的資料夾列表（在換片），印成「（資料夾列表）」。
逐字稿：run_asr.py 的 asr/s<節>.json：{"segments": [{"start", "end", "text"}, …]}；一段話歸到它的中點落在的那一頁。

用法（從工作區的 kit 執行；路徑可以是相對於 --work 的）：
  python per_page_transcript.py --work <上課分析的工作資料夾> [--segments 1 2 3] [--out <輸出.md>]
      [--timeline vid/page_timeline.json] [--timeline-of 4=vid/tl4/page_timeline.json …] [--page-table vid/page_table.json]
      [--wsi vid/wsi_runs.json] [--wsi-ocr 'vid/ocr_s{}.json'] [--asr 'asr/s{}.json']
      [--hand 4:7.7:510.9 …] [--skip 1:215-318 …] [--min-flip 4] [--stats-only]
  python per_page_transcript.py --deck <deck> [--ws <工作區>] …      工作資料夾＝<工作區>/_上課分析_<deck>_<日期>（同名有好幾個時取日期最新的）
    --segments    要切的節（錄影的支數）；不給就用時間表裡有的全部。
    --hand        <節>:<講義起秒>:<講義迄秒>：這一節只有這一段算講義的頁（實驗課講義與看片同一支錄影時）。
    --skip        <節>:<起秒>-<迄秒>：這一段的逐字稿不印，換成「（這一段略去）」（上課中的電話、私事；可以給好幾個）。
    --min-flip    停不到這麼多秒、又沒有講話的翻頁，併成一行註記（預設 4）。
    --stats-only  只印每一節的頁數、段數與秒數，不寫逐字稿（先確認時間表與逐字稿對得上）。
輸出：預設 <工作資料夾>/逐頁逐字稿.md。
2026-12-03 大修時寫的（那一次只有講義的頁）；2026-12-09 收進 kit，加看片的片、--hand、--skip。
"""
import argparse
import glob
import json
import os
import re
import sys


def mmss(t):
    t = int(round(float(t)))
    return f"{t // 60}:{t % 60:02d}"


def rd(p):
    return json.load(open(p, encoding="utf-8"))


def find_work(ws, deck):
    c = sorted(glob.glob(os.path.join(ws, f"_上課分析_{deck}_*")))
    c = [x for x in c if os.path.isdir(x)]
    return c[-1] if c else None


def unsafe_out(path):
    """輸出不可以進 git repo 或雲端同步資料夾。回傳理由或 None。"""
    p = os.path.abspath(path)
    if re.search(r"CloudStorage|Dropbox|OneDrive|iCloud|Mobile Documents", p):
        return "雲端同步資料夾"
    d = os.path.dirname(p)
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return f"git repo（{d}）"
        nd = os.path.dirname(d)
        if nd == d:
            return None
        d = nd


def parse_triplets(vals, sep):
    out = {}
    for v in vals or []:
        seg, rest = v.split(":", 1)
        out.setdefault(seg, []).append(rest)
    return out


def wsi_from_ocr(rows):
    runs = []
    for r in sorted(rows, key=lambda x: x.get("t", 0)):
        s = r.get("slide")
        if not s:
            continue
        t = float(r.get("t", 0))
        if runs and runs[-1][0] == s:
            runs[-1][2] = t + 2
        else:
            runs.append([s, t, t + 2])
    return runs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work")
    ap.add_argument("--deck")
    ap.add_argument("--ws", help="工作區（預設：SLIDEKIT_MATERIALS 的上一層）")
    ap.add_argument("--segments", nargs="*")
    ap.add_argument("--out")
    ap.add_argument("--timeline", default="vid/page_timeline.json")
    ap.add_argument("--timeline-of", nargs="*", default=[], help="<節>=<page_timeline.json>（這一節用自己的時間表，取檔裡第一個鍵）")
    ap.add_argument("--page-table", default="vid/page_table.json")
    ap.add_argument("--wsi", default="vid/wsi_runs.json")
    ap.add_argument("--wsi-ocr", default="vid/ocr_s{}.json")
    ap.add_argument("--asr", default="asr/s{}.json")
    ap.add_argument("--hand", nargs="*", default=[])
    ap.add_argument("--skip", nargs="*", default=[])
    ap.add_argument("--min-flip", type=float, default=4.0)
    ap.add_argument("--stats-only", action="store_true")
    a = ap.parse_args()

    work = a.work
    if not work and a.deck:
        ws = a.ws or os.path.dirname(os.path.abspath(os.environ.get("SLIDEKIT_MATERIALS", "") or "."))
        work = find_work(ws, a.deck)
    if not work or not os.path.isdir(work):
        print("[RED] 找不到上課分析的工作資料夾（給 --work，或 --deck＋--ws）")
        return 1
    J = lambda p: p if os.path.isabs(p) else os.path.join(work, p)

    timelines = {}
    if os.path.exists(J(a.timeline)):
        for k, v in rd(J(a.timeline)).items():
            timelines[str(k)] = v.get("runs") or []
    for spec in a.timeline_of:
        seg, p = spec.split("=", 1)
        d = rd(J(p))
        first = next(iter(d.values()))
        timelines[seg] = first.get("runs") or []
    titles = {}
    if os.path.exists(J(a.page_table)):
        for p in rd(J(a.page_table)):
            titles[int(p["page"])] = ((p.get("title") or "").replace("\n", " "), p.get("kind") or "")
    wsi = {}
    if os.path.exists(J(a.wsi)):
        for k, v in rd(J(a.wsi)).items():
            wsi[str(k)] = [list(x[:3]) for x in v]
    hand = {k: [tuple(float(x) for x in r.split(":")) for r in v] for k, v in parse_triplets(a.hand, ":").items()}
    skip = {}
    for k, v in parse_triplets(a.skip, ":").items():
        skip[k] = [tuple(float(x) for x in r.split("-")) for r in v]

    segs = a.segments or sorted(set(timelines) | set(wsi), key=lambda s: (len(s), s))
    if not segs:
        print("[RED] 沒有任何時間表（page_timeline.json、wsi_runs.json 都沒有）")
        return 1
    if not a.stats_only:
        out = a.out or os.path.join(work, "逐頁逐字稿.md")
        why = unsafe_out(out)
        if why:
            print(f"[RED] 輸出不可以寫進{why}：{out}（逐字稿只留在上課分析的工作資料夾）")
            return 1

    lines = ["# 逐頁逐字稿（本機語音辨識，有錯字；只在教師的電腦上，不進 repo、不放雲端、不交給別的工具）", ""]
    stats = []
    for s in segs:
        events = []
        for (pg, t0, t1) in timelines.get(s, []):
            for (h0, h1) in (hand.get(s) or [(-1e9, 1e9)]):
                a0, a1 = max(float(t0), h0), min(float(t1), h1)
                if a1 > a0:
                    events.append(("page", pg, a0, a1))
        wr = wsi.get(s)
        if wr is None and os.path.exists(J(a.wsi_ocr.format(s))):
            wr = wsi_from_ocr(rd(J(a.wsi_ocr.format(s))))
        for (sid, t0, t1) in (wr or []):
            events.append(("wsi", sid, float(t0), float(t1)))
        events.sort(key=lambda e: e[2])
        asr_p = J(a.asr.format(s))
        segs_asr = rd(asr_p)["segments"] if os.path.exists(asr_p) else []
        skips = skip.get(s, [])

        def said(t0, t1):
            buf, skipped = [], False
            for x in segs_asr:
                mid = (float(x["start"]) + float(x["end"])) / 2
                if not (t0 <= mid < t1):
                    continue
                if any(k0 <= mid < k1 for k0, k1 in skips):
                    if not skipped:
                        buf.append("（這一段略去）")
                        skipped = True
                    continue
                skipped = False
                buf.append(x["text"].strip())
            return "，".join(t for t in buf if t)

        dur_all = sum(e[3] - e[2] for e in events)
        stats.append((s, len(events), len(segs_asr), int(dur_all)))
        if a.stats_only:
            continue
        lines.append(f"\n################ 第 {s} 節（{len(events)} 段、{mmss(dur_all)}）################\n")
        for kind, key, t0, t1 in events:
            dur = t1 - t0
            txt = said(t0, t1)
            if dur < a.min_flip and not txt.strip("，"):
                what = f"第 {key} 頁" if kind == "page" else ("資料夾列表" if key == "LIST" else f"切片 {key}")
                lines.append(f"  （翻過{what}，{int(dur)} 秒）")
                continue
            if kind == "page":
                t, k = titles.get(int(key), ("", ""))
                lines.append(f"\n=== 第 {key} 頁［{k}］{t}（{mmss(t0)}–{mmss(t1)}，{int(dur)} 秒）")
            else:
                name = "（資料夾列表）" if key == "LIST" else f"切片 {key}"
                lines.append(f"\n=== 看片：{name}（{mmss(t0)}–{mmss(t1)}，{int(dur)} 秒）")
            lines.append(txt)
    for s, ne, na, du in stats:
        print(f"第 {s} 節：{ne} 段（頁或片）、逐字稿 {na} 句、共 {mmss(du)}")
    if a.stats_only:
        return 0
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"寫了 {out}（{sum(len(x) for x in lines):,} 字）")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

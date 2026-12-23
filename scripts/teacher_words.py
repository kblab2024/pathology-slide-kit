# -*- coding: utf-8 -*-
"""把教師在某個 Claude Code session 打的字與問答框的答案，逐字抄出來（讀本機對話紀錄）。

  python teacher_words.py [session]                         印出來；不給 session＝自己
  python teacher_words.py <session> --since "2026-12-23 16:30"   只抄這個時刻（本機時間）以後的
  python teacher_words.py <session> --append <教師的話.md>    接在檔尾；已經抄過的不重抄

只抄標明是人打的訊息（origin.kind＝human）：別的 session 寄來的、系統通知、代理的回報都不算。
問答框的題目是 session 寫的，照抄並標明；「教師的答案」才是他的話。圖片與附檔只記「[圖]」「[附檔]」。
出題與課後整理的 session（專案代號結尾是 exams、review）預設不抄：裡面有考題與私事，
由那個 session 自己記。在別的資料夾開、但做的是這兩類事的 session，程式認不出來，不要對它跑。
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

import cc_transcript as T

PRIVATE = re.compile(r"-(exams|review)$")


def text_of(c):
    if isinstance(c, str):
        return c.strip()
    parts = []
    for x in c or []:
        k = x.get("type")
        if k == "text":
            parts.append(x.get("text", ""))
        elif k == "image":
            parts.append("[圖]")
        elif k == "document":
            parts.append("[附檔]")
    # 系統夾在同一則裡的提醒不是他的話
    return "\n".join(p for p in parts if not p.lstrip().startswith("<system-reminder>")).strip()


def is_human(o):
    return isinstance(o, dict) and o.get("kind") == "human"


def entries(path):
    """[(時間 datetime, 記號, 種類, 內文 markdown)]"""
    for d in T.rows(path):
        if d.get("isSidechain") or not d.get("timestamp"):
            continue
        when = dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).astimezone()
        mark = (d.get("uuid") or "")[:8]
        att = d.get("attachment") or {}
        res = d.get("toolUseResult")
        if d.get("type") == "user" and is_human(d.get("origin")):
            s = text_of((d.get("message") or {}).get("content"))
            if s:
                yield when, mark, "打字", f"教師（逐字）：「{s}」"
        elif att.get("type") == "queued_command" and is_human(att.get("origin")):
            s = text_of(att.get("prompt"))
            if s:
                yield when, mark, "打字（回合中途）", f"教師（逐字）：「{s}」"
        elif d.get("type") == "user" and isinstance(res, dict) and isinstance(res.get("answers"), dict):
            notes = res.get("annotations") or {}
            for i, (q, ans) in enumerate(res["answers"].items()):
                ans = ans if isinstance(ans, str) else json.dumps(ans, ensure_ascii=False)
                body = f"題目（session 寫的）：{q}\n\n教師的答案（逐字）：「{ans}」"
                note = (notes.get(q) or {}).get("notes")
                if note:
                    body += f"\n\n教師的附註（逐字）：「{note}」"
                yield when, f"{mark}-{i}", "問答框", body


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session", nargs="?", help="session_…（執行中的）、對話紀錄檔名的前幾碼，或 .jsonl 路徑；不給＝自己")
    ap.add_argument("--since", help="只抄這個時刻以後的（本機時間，例 2026-12-23 16:30）")
    ap.add_argument("--label", help="寫在每一則標題裡的 session 名稱（預設用給的 id）")
    ap.add_argument("--append", metavar="檔", help="接在這個檔的最後（檔要已經存在）")
    a = ap.parse_args()
    path = T.find(a.session)
    if PRIVATE.search(os.path.basename(os.path.dirname(os.path.abspath(path)))):
        sys.exit("這是出題或課後整理的 session，不抄；由那個 session 自己把他的話記下來。")
    since = dt.datetime.fromisoformat(a.since).astimezone() if a.since else None
    label = a.label or a.session or os.path.basename(path)[:8]
    if label.endswith(".jsonl"):
        label = os.path.basename(label)[:8]
    old = ""
    if a.append:
        if not os.path.isfile(a.append):
            sys.exit(f"{a.append} 不存在；先用範本建好再抄。")
        with open(a.append, encoding="utf-8") as fh:
            old = fh.read()
    out, skipped = [], 0
    for when, mark, kind, body in entries(path):
        if since and when < since:
            continue
        if f"〔{mark}〕" in old:
            skipped += 1
            continue
        out.append(f"## {when:%Y-%m-%d %H:%M:%S} {kind}｜{label} 〔{mark}〕\n{body}\n")
    if a.append:
        if out:
            with open(a.append, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(("" if not old or old.endswith("\n") else "\n") + "\n" + "\n".join(out))
        print(f"接了 {len(out)} 則，跳過已經抄過的 {skipped} 則：{a.append}")
    else:
        print("\n".join(out) or "沒有找到教師的話。")


if __name__ == "__main__":
    main()

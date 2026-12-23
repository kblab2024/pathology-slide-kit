# -*- coding: utf-8 -*-
"""ctx_usage.py 與 teacher_words.py 共用：找到並讀 Claude Code 的本機對話紀錄（只讀）。

對話紀錄在 ~/.claude/projects/<專案代號>/<uuid>.jsonl，一行一筆。
遙控 session 的 id（session_…）和檔名（uuid）的對應寫在 ~/.claude/sessions/<pid>.json，
只有還在執行的 session 查得到；已經結束的要給本機代號（uuid 前 8 碼）。
所以每個 session 開工時把 `ctx_usage.py` 印的本機代號寫進紀錄檔。
"""
import glob
import json
import os
import sys

HOME = os.path.expanduser("~")
PROJECTS = os.path.join(HOME, ".claude", "projects")
SESSIONS = os.path.join(HOME, ".claude", "sessions")


def live_sessions():
    """執行中的 session：[{sessionId, bridgeSessionId, cwd, status}]；只取這四欄。"""
    rows = []
    for f in glob.glob(os.path.join(SESSIONS, "*.json")):
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        rows.append({k: d.get(k) for k in ("sessionId", "bridgeSessionId", "cwd", "status")})
    return rows


def find(ref=None):
    """ref：不給＝自己；session_…＝執行中的遙控 session；uuid 或它的前幾碼；或 .jsonl 路徑。"""
    if not ref:
        ref = os.environ.get("CLAUDE_CODE_SESSION_ID")
        if not ref:
            sys.exit("不知道自己是哪個 session（沒有 CLAUDE_CODE_SESSION_ID），請給 id。")
    if ref.endswith(".jsonl") and os.path.isfile(ref):
        return ref
    if ref.startswith("session_"):
        hit = [s["sessionId"] for s in live_sessions() if s["bridgeSessionId"] == ref]
        if not hit:
            sys.exit(f"{ref} 不在執行中的清單裡（可能已經結束）。改給它的本機代號（對話紀錄檔名的前 8 碼；紀錄檔裡有，沒有就看檔案時間找）。")
        ref = hit[0]
    files = glob.glob(os.path.join(PROJECTS, "*", glob.escape(ref) + "*.jsonl"))
    if len(files) != 1:
        sys.exit(f"{ref} 找到 {len(files)} 個對話紀錄，要剛好一個。" + "".join("\n  " + f for f in files))
    return files[0]


def rows(path):
    """逐行讀；正在寫的最後一行可能不完整，跳過。"""
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if isinstance(d, dict):
                yield d

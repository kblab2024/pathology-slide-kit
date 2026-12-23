# -*- coding: utf-8 -*-
"""量 Claude Code session 的上下文用量（讀本機對話紀錄，只讀不寫）。

  python ctx_usage.py                     自己這個 session
  python ctx_usage.py session_01…         執行中的另一個遙控 session
  python ctx_usage.py 1a2b3c4d            任何 session（對話紀錄檔名的前幾碼）
  python ctx_usage.py --list [--cwd 字串]  執行中的 session 各用了多少

每次回應的用量＝input_tokens＋cache_read_input_tokens＋cache_creation_input_tokens。
只算主對話，不算它派的代理。壓縮過的 session，「最近」會比「最高」小。
門檻（docs/分層與換任.md）：六成五準備、七成五以前交接完。
"""
import argparse
import os
import sys

import cc_transcript as T


def usage(path):
    """[(時間, 用量)]，同一次回應拆成好幾行的只算一次。"""
    out, seen = [], set()
    for d in T.rows(path):
        if d.get("type") != "assistant" or d.get("isSidechain"):
            continue
        m = d.get("message") or {}
        u = m.get("usage") or {}
        n = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        if not n or m.get("id") in seen:
            continue
        seen.add(m.get("id"))
        out.append((d.get("timestamp", ""), n))
    return out


def verdict(pct, prep, hand):
    if pct >= hand:
        return f"已過 {hand:g}%：現在就交接"
    if pct >= prep:
        return f"已過 {prep:g}%：把檢查點或現況檔寫到最新，不接新的長事"
    return "還沒到門檻"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session", nargs="?", help="session_…、對話紀錄檔名的前幾碼，或 .jsonl 路徑；不給＝自己")
    ap.add_argument("--window", type=int, default=400000, help="上下文大小（預設 400000）")
    ap.add_argument("--prep", type=float, default=65, help="開始準備的百分比（預設 65）")
    ap.add_argument("--hand", type=float, default=75, help="以前要交接完的百分比（預設 75）")
    ap.add_argument("--list", action="store_true", help="列出執行中的 session")
    ap.add_argument("--cwd", default="", help="--list 時只列工作資料夾含這個字串的")
    a = ap.parse_args()
    if a.window <= 0:
        ap.error("--window 要大於 0")
    if a.list:
        for s in T.live_sessions():
            if a.cwd not in (s["cwd"] or ""):
                continue
            try:
                u = usage(T.find(s["sessionId"]))
            except SystemExit:
                u = []
            n = u[-1][1] if u else 0
            print(f"{n / a.window:5.0%} {n:>8,}  {s['status'] or '?':<6} {s['sessionId'][:8]}  {s['bridgeSessionId'] or '-'}  {s['cwd']}")
        return
    path = T.find(a.session)
    u = usage(path)
    if not u:
        sys.exit("對話紀錄裡還沒有用量。")
    print(f"本機代號：{os.path.basename(path)[:8]}")
    for name, (t, n) in (("第一次", u[0]), ("最近", u[-1]), ("最高", max(u, key=lambda x: x[1]))):
        print(f"{name}：{n:>8,}／{a.window:,}（{n / a.window:.1%}） {t}")
    print(verdict(u[-1][1] / a.window * 100, a.prep, a.hand))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""從工作流的本機紀錄估每個代理的牌價金額（給報價、跑完的心得與「代理數與費用」的實測用；是估算，不是帳單）。

用法：
  python agent_costs.py <run 資料夾> [<run 資料夾> …] [--prices <價目.json>] [--md <輸出.md>]
    <run 資料夾>：Claude Code 的 ~/.claude/projects/<專案代號>/<session id>/subagents/workflows/<run id>/
                  （裡面有 journal.jsonl 與 agent-<id>.jsonl）。
    --prices：價目表（每百萬 token 的美元，輸入／輸出），例
              {"opus": [5, 25], "<另一個型號的 ID 裡的一段字>": [3, 15], "*": [10, 50]}
              鍵是模型 ID 裡的一段字（不分大小寫）；"*" 是對不到任何鍵的模型（例：比 opus 高一級的模型）。
              沒給就用下面的 PRICE；對不到的模型照 opus 的兩倍估，標「未列價」。
    --md：另寫一份 markdown 表（可以直接貼進課程的 handoff 或心得）。

讀法：journal.jsonl 的 started 事件給 agentId ↔ label；agent-<id>.jsonl 每一則訊息的 usage，同一個 message id 取 output 最大的一筆。
金額＝輸入×價＋快取寫入×價×1.25＋快取讀取×價×0.1＋輸出×價。本機紀錄的 output 可能比實際少（串流開頭就記），所以金額偏低；
用量（方案的週上限用了幾成）照 docs/cloud_session_教學.md 第 9 節另外看，這支不算。
2026-12-03 大修兩講時寫的（腎臟二 13 個代理約 US$182、呼吸實驗二 8 個約 US$78 就是用它估的）；2026-12-09 收進 kit。
"""
import argparse
import glob
import json
import os
import sys

PRICE = {"opus": (5.0, 25.0)}   # kit 的工作流一律用 opus（硬規則 8）；其他型號用 --prices 給
OTHER = (10.0, 50.0)   # 對不到的模型（例：比 opus 高一級的模型）：照 opus 的兩倍估


def tier(model, prices):
    m = (model or "").lower()
    for k in prices:
        if k != "*" and k.lower() in m:
            return k
    return "*"


def one_run(d, prices):
    labels, order = {}, []
    jp = os.path.join(d, "journal.jsonl")
    if os.path.exists(jp):
        for ln in open(jp, encoding="utf-8"):
            try:
                e = json.loads(ln)
            except Exception:
                continue
            if e.get("type") == "started" and e.get("agentId"):
                labels[e["agentId"]] = e.get("label", "")
                order.append(e["agentId"])
    rows = []
    for p in glob.glob(os.path.join(d, "agent-*.jsonl")):
        aid = os.path.basename(p)[len("agent-"):-len(".jsonl")]
        seen, model, t0, t1 = {}, None, None, None
        for ln in open(p, encoding="utf-8"):
            try:
                e = json.loads(ln)
            except Exception:
                continue
            ts = e.get("timestamp")
            if ts:
                t0 = t0 or ts
                t1 = ts
            msg = e.get("message") or {}
            u = msg.get("usage")
            if not u or not msg.get("id"):
                continue
            model = msg.get("model") or model
            prev = seen.get(msg["id"])
            if prev is None or (u.get("output_tokens") or 0) >= (prev.get("output_tokens") or 0):
                seen[msg["id"]] = u
        i = sum(u.get("input_tokens") or 0 for u in seen.values())
        cw = sum(u.get("cache_creation_input_tokens") or 0 for u in seen.values())
        cr = sum(u.get("cache_read_input_tokens") or 0 for u in seen.values())
        o = sum(u.get("output_tokens") or 0 for u in seen.values())
        t = tier(model, prices)
        pi, po = prices.get(t, OTHER)
        cost = (i * pi + cw * pi * 1.25 + cr * pi * 0.1 + o * po) / 1e6
        rows.append({"order": order.index(aid) if aid in order else 999, "label": labels.get(aid, aid),
                     "tier": "未列價" if t == "*" else t, "turns": len(seen), "in": i, "cw": cw, "cr": cr, "out": o,
                     "cost": cost, "t0": (t0 or "")[11:16], "t1": (t1 or "")[11:16]})
    return sorted(rows, key=lambda r: (r["order"], r["label"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--prices")
    ap.add_argument("--md")
    a = ap.parse_args()
    prices = dict(PRICE)
    if a.prices:
        raw = json.load(open(a.prices, encoding="utf-8"))
        prices = {k: tuple(v) for k, v in raw.items()}
    prices.setdefault("*", OTHER)
    md = []
    grand = 0.0
    for d in a.runs:
        if not os.path.isdir(d):
            print(f"[RED] 不是資料夾：{d}")
            return 1
        rows = one_run(d, prices)
        tot = sum(r["cost"] for r in rows)
        grand += tot
        by = {}
        for r in rows:
            by[r["tier"]] = by.get(r["tier"], 0) + r["cost"]
        head = f"## {os.path.basename(os.path.normpath(d))}（{len(rows)} 個代理）"
        print(head)
        print("label｜模型｜回合｜輸入｜快取寫入｜快取讀取｜輸出｜估牌價 US$｜起訖")
        md += [head, "", "| label | 模型 | 回合 | 輸入 | 快取寫入 | 快取讀取 | 輸出 | 估牌價 US$ | 起訖 |", "|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            cells = [r["label"], r["tier"], str(r["turns"]), f"{r['in']:,}", f"{r['cw']:,}", f"{r['cr']:,}", f"{r['out']:,}",
                     f"{r['cost']:.1f}", f"{r['t0']}–{r['t1']}"]
            print("｜".join(cells))
            md.append("| " + " | ".join(cells) + " |")
        line = "合計 US$%.1f（%s）" % (tot, "、".join(f"{k} {v:.1f}" for k, v in by.items()))
        print(line)
        md += ["", line, ""]
    if len(a.runs) > 1:
        print("全部合計 US$%.1f" % grand)
        md.append("全部合計 US$%.1f" % grand)
    if a.md:
        with open(a.md, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# 工作流代理的估牌價（本機紀錄；偏低，不是帳單）\n\n" + "\n".join(md) + "\n")
        print("寫了 " + a.md)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

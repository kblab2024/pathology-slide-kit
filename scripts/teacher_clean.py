#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把工作流寫給我們看的紀錄（移出的主題、前後不一、講不下去清單、往來紀錄的摘要…）整理成教師讀得懂的 markdown。

為什麼（2026-12-03 大修一講時學到的）：代理的紀錄有檔名、內部代號、事實帳編號、排版記號與「規格列為優先移出」
這種話，不能直接給教師；那一次主 session 手工整理了約 20 分鐘。之後工作流的最後一個角色直接寫教師版
（workflows/lecture-verify.js 的「教師版清單」），這支是保險：把剩下的記號與內部用語機械地拿掉，再接到參考資料或清單後面。
它只拿掉記號、不改句子；拿掉以後讀不通的地方仍要人看。

拿掉或換掉的：
  - 素材池的註解行（<!-- … -->）、強調標記 [[色:字]]（留字）、手動換行記號 ⏎（換成「／」）、程式碼框
  - 矩陣的 YAML 規格 → 只留格子裡的中文（一格一條）
  - 「## 投影片 <slug>｜<標題>」→ 粗體的標題；反引號裡的 slug、檔名（*.md、*.json、*.yaml）
  - 事實帳編號（S20-104、S20-A01、S20-C1 這種，連同括號）、「主 session」→「我」
  - --replace 給的對照（例：--replace "規格列為優先移出=" "w_tub_notes.md=講義補充"）

用法：
  python teacher_clean.py <輸入.md …> --out <輸出.md> [--title "<放在最前面的一行標題>"] [--banner <說明.md>] [--replace 原字=新字 …]
  python teacher_clean.py --check <檔.md …>      只檢查還有沒有內部記號（有就列出來、結束碼 1）
輸入照給的次序接起來；每個輸入檔的第一行標題（# …）拿掉，改成「## <檔名去掉副檔名>」，可以用 --heading 檔名=標題 改。
2026-12-04 一講交件時課程自寫（make_ref_delivery.py）；2026-12-09 收進 kit，拿掉寫死的課程代號。
"""
import argparse
import os
import re
import sys

import yaml

SLUG = r"[a-z][a-z0-9]*(?:-[a-z0-9]+){1,}"
FACT_ID = r"S\d\d-(?:C?\d+|A\d+)"
LEFT = [
    (re.compile(r"<!--.*?-->", re.S), "註解"),
    (re.compile(r"\[\[[^:\]]+:"), "強調標記"),
    (re.compile(FACT_ID), "事實帳編號"),
    (re.compile(r"`[^`]*\.(?:md|json|yaml|py|js)`"), "檔名"),
    (re.compile(r"主 session"), "內部用語"),
]


def _yaml_block(m):
    """矩陣的 YAML 規格 → 只留格子裡的字（一格一條）。解析不了就原樣留著。"""
    try:
        d = yaml.safe_load(m.group(1))
    except Exception:
        return m.group(0)
    out, seen = [], set()

    def walk(x, key=""):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("groups", "main", "light", "group", "orient", "style"):
                    continue
                walk(v, k)
        elif isinstance(x, list):
            for v in x:
                walk(v, key)
        elif isinstance(x, str) and re.search(r"[一-鿿]", x):
            s = re.sub(r"\s*\n\s*", "", x.strip())
            if s not in seen:
                seen.add(s)
                out.append(("- **" + s + "**") if key in ("label", "name") else ("  - " + s if key == "cells" else "- " + s))
    walk(d)
    return "\n".join(out) + "\n"


def clean(t, replaces):
    t = re.sub(r"(?ms)^```yaml\n(.*?)^```\n", _yaml_block, t)
    t = re.sub(r"(?m)^[ \t]*<!--.*?-->[ \t]*\n", "", t)
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"\[\[[^:\]]+:([^\]]*)\]\]", r"\1", t)
    t = t.replace("⏎", "／")
    t = re.sub(r"(?m)^```(?:markdown|json|text)?\s*\n", "", t)
    t = re.sub(r"(?m)^#{2,3} 投影片 \S+?｜(.*)$", r"**\1**", t)
    t = re.sub(r"`(" + SLUG + r")`", r"\1", t)
    t = re.sub(r"[（(]?(?:事實帳[：:]?)?(?:" + FACT_ID + r"[、 ，,]*)+[）)]?", "", t)
    t = re.sub(r"`[^`]*\.(?:md|json|yaml|py|js)`", "", t)
    t = t.replace("主 session", "我")
    for a, b in replaces:
        t = t.replace(a, b)
    t = re.sub(r"（\s*）|\(\s*\)", "", t)
    t = re.sub(r"[，、；]\s*(?=[。；，）])", "", t)          # 拿掉記號以後留下的「，。」「，；」
    t = re.sub(r"(?<=[\u4e00-\u9fff]) {2,}(?=[\u4e00-\u9fff])", "", t)   # 拿掉檔名以後中文字之間多出來的空白
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip() + "\n"


def leftovers(text):
    out = []
    for i, ln in enumerate(text.splitlines(), 1):
        for rx, what in LEFT:
            if rx.search(ln):
                out.append((i, what, ln.strip()[:80]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--title")
    ap.add_argument("--banner")
    ap.add_argument("--heading", nargs="*", default=[], help="檔名=標題")
    ap.add_argument("--replace", nargs="*", default=[], help="原字=新字")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        bad = 0
        for p in a.inputs:
            for i, what, ln in leftovers(open(p, encoding="utf-8").read()):
                print(f"{os.path.basename(p)}:{i}：還有{what}｜{ln}")
                bad += 1
        print(f"內部記號 {bad} 處")
        return 1 if bad else 0
    if not a.out:
        print("[RED] 要給 --out")
        return 2
    heads = dict(x.split("=", 1) for x in a.heading)
    reps = [tuple(x.split("=", 1)) for x in a.replace]
    parts = []
    if a.title:
        parts.append(f"# {a.title}\n")
    if a.banner:
        parts.append(open(a.banner, encoding="utf-8").read().rstrip() + "\n")
    for p in a.inputs:
        t = open(p, encoding="utf-8").read()
        if t.startswith("# "):
            t = t.split("\n", 1)[1] if "\n" in t else ""
        name = os.path.splitext(os.path.basename(p))[0]
        t = re.sub(r"(?m)^## ", "### ", t)
        parts.append(f"## {heads.get(os.path.basename(p), heads.get(name, name))}\n\n" + clean(t, reps))
    text = "\n".join(parts)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    left = leftovers(text)
    print(f"寫了 {a.out}（{len(text.splitlines())} 行）；還留著的內部記號 {len(left)} 處" + ("（用 --check 看）" if left else ""))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

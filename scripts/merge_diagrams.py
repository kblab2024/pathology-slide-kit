#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把工作流寫的矩陣規格（<資料夾>/diagrams_*.json：{名稱: 規格}）併進課程 course.yaml 的 diagrams:。

為什麼：course.yaml 有很多註解與手排的格式，用 yaml 整檔重寫會把它們全部弄掉；代理也不該直接改 course.yaml
（同一講的幾節可能同時要改）。所以代理把要改或新增的矩陣寫成 diagrams_<節>.json，由這支只在 diagrams: 這一段裡
把同名的那一塊換掉、新的名稱接在這一段最後。寫完重新解析比對：這幾個名稱等於給的規格、其他所有東西和原來相同；
不同就不寫。原檔先備份到 <資料夾>/course.yaml.before_merge（已經有就不再蓋）。
（2026-12-03 一講大修時寫的；2026-12-09 收進 kit。矩陣只用在講過以後的複習：硬規則 23。）

用法（在 <kit>/scripts 跑）：
  SLIDEKIT_MATERIALS=<教材庫> python merge_diagrams.py --course <課> --src <放 diagrams_*.json 的資料夾> [--deck <deck>] [--prefix <名稱前綴>] [--dry]
    --prefix 不給時：有 --deck 就用「<deck>_」，都沒給就不限前綴。名稱不是這個前綴開頭的整批不併（防止改到別講的矩陣）。
    --dry    只比對、印出會換掉與新增的名稱，不寫檔。
結束碼：有 RED（前綴不對、兩個檔的同名規格不同、併完重新解析不對）回 1。
"""
import argparse
import glob
import json
import os
import re
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_course  # noqa: E402


def block(name, spec):
    body = yaml.safe_dump(spec, allow_unicode=True, sort_keys=False, default_flow_style=False, width=10000)
    return f"  {name}:\n" + "".join("    " + ln + "\n" for ln in body.splitlines())


def merge_text(text, new):
    """回傳 (新的全文, 換掉的名稱, 新增的名稱)；course.yaml 沒有 diagrams: 時回傳 None。"""
    m = re.search(r"(?m)^diagrams:[^\n]*\n", text)
    if not m:
        return None
    start = m.end()
    nxt = re.search(r"(?m)^[A-Za-z_][^\n]*:", text[start:])
    end = start + nxt.start() if nxt else len(text)
    seg = text[start:end]
    tail_blank = len(seg) - len(seg.rstrip("\n"))
    seg_body, seg_tail = (seg[:-tail_blank], seg[-tail_blank:]) if tail_blank else (seg, "")
    replaced, added = [], []
    for name, spec in new.items():
        pat = re.compile(rf"(?ms)^  {re.escape(name)}:.*?(?=^  [^\s#][^\n]*:|\Z)")
        if pat.search(seg_body + "\n"):
            seg_body = pat.sub(lambda _: block(name, spec), seg_body + "\n", count=1).rstrip("\n")
            replaced.append(name)
        else:
            seg_body = seg_body.rstrip("\n") + "\n" + block(name, spec).rstrip("\n")
            added.append(name)
    out = text[:start] + seg_body.rstrip("\n") + "\n" + (seg_tail if seg_tail.strip("\n") == "" and seg_tail else "\n") + text[end:]
    return out, replaced, added


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--course", required=True)
    ap.add_argument("--src", required=True, help="放 diagrams_*.json 的資料夾")
    ap.add_argument("--deck")
    ap.add_argument("--prefix")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    course = load_course(a.course)
    prefix = a.prefix if a.prefix is not None else (f"{a.deck}_" if a.deck else "")
    new = {}
    files = sorted(glob.glob(os.path.join(a.src, "diagrams_*.json")))
    for p in files:
        d = json.load(open(p, encoding="utf-8"))
        for k, v in d.items():
            if prefix and not k.startswith(prefix):
                print(f"[RED] {os.path.basename(p)}：名稱「{k}」不是 {prefix} 開頭，整批不併")
                return 1
            if k in new and new[k] != v:
                print(f"[RED] 「{k}」在兩個檔裡的規格不同（{os.path.basename(p)}）")
                return 1
            new[k] = v
        print(f"{os.path.basename(p)}：{len(d)} 個（{'、'.join(d) or '沒有'}）")
    if not new:
        print(f"沒有要併的矩陣（{a.src} 底下沒有 diagrams_*.json，或檔是空的）")
        return 0
    yp = os.path.join(course["dir"], "course.yaml")
    text = open(yp, encoding="utf-8").read()
    old = yaml.safe_load(text)
    r = merge_text(text, new)
    if r is None:
        print("[RED] course.yaml 沒有 diagrams:（先手動加一行 diagrams: 再併）")
        return 1
    out, replaced, added = r
    chk = yaml.safe_load(out)
    bad = [k for k, v in new.items() if (chk.get("diagrams") or {}).get(k) != v]
    rest_old = {k: v for k, v in old.items() if k != "diagrams"}
    rest_new = {k: v for k, v in chk.items() if k != "diagrams"}
    dg_old = {k: v for k, v in (old.get("diagrams") or {}).items() if k not in new}
    dg_new = {k: v for k, v in (chk.get("diagrams") or {}).items() if k not in new}
    if bad or rest_old != rest_new or dg_old != dg_new:
        print(f"[RED] 併完重新解析不對：規格不符 {bad}；其他段落相同 {rest_old == rest_new}；其他矩陣相同 {dg_old == dg_new}。沒有寫檔。")
        return 1
    print(f"換掉 {len(replaced)} 個（{'、'.join(replaced) or '沒有'}）、新增 {len(added)} 個（{'、'.join(added) or '沒有'}）；重新解析比對通過")
    if a.dry:
        print("（--dry：沒有寫檔）")
        return 0
    bk = os.path.join(a.src, "course.yaml.before_merge")
    if not os.path.exists(bk):
        with open(bk, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    with open(yp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(out)
    print(f"已寫 {yp}（原檔備份 {bk}）")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

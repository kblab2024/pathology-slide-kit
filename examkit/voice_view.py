#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""語言通讀用：只把題幹與選項的字抽出來給通讀的人讀，改的字用程式套回去並當場核對。

  python voice_view.py [--config <exam_config.json>] export   → out/voice_view.md（每一講的題幹與選項，沒有答案、沒有引文）
  python voice_view.py apply <edits.json> → 套用；每一題改完馬上跑 check_items 的單題核對，
                                            多出 ✗ 的那一題整題退回原樣，並列出原因（改別的寫法再送一次）

edits.json：[{"id": "kid2-03", "field": "stem_zh", "new": "…", "why": "…"}, …]
field：stem_zh、stem_en、A.zh、A.en、B.zh …（選項用字母）。只能改句子；名詞、數字、英文詞動了，核對就不會過。
套用前的題目檔備份在 out/before_voice/（只在第一次套用時備份）。路徑都從工作資料夾（exam_config.json 所在）算。
為什麼：語言通讀的代理只讀題幹與選項（一次約 20 KB），不讀整批題目檔（含引文約 400 KB）；它改的字用程式套回並當場核對，
動到講義的字（名詞、數字、英文詞）的那一題整題退回。2026-12-04 第一次出題時寫的；2026-12-09 收進 kit 的 examkit/。
"""
import copy
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from exam_config import LECTURES, ORDER, AUD, WORK  # noqa: E402
from check_items import Checker, LETTERS  # noqa: E402


def items_path(k):
    return os.path.join(WORK, "items", k + ".json")


def export():
    L = ["# 通讀用：題幹與選項（沒有答案、沒有引文）", "",
         "一題一段。只改句子的寫法；名詞、數字、英文詞、程度詞不可以動（它們要和講義一樣）。已經通順的不要動。", ""]
    n = 0
    for k in ORDER:
        if not os.path.exists(items_path(k)):
            continue
        d = json.load(open(items_path(k), encoding="utf-8"))
        L.append("## %s（%s；%s）" % (LECTURES[k]["name"], k, AUD[LECTURES[k]["aud"]]["name"]))
        L.append("")
        for it in d["items"]:
            n += 1
            L.append("### %s　%s%s%s" % (it["id"], it.get("type", ""), "　%s 卷" % it["paper"] if it.get("paper") else "", "（備選）" if it.get("backup") else ""))
            L.append("- stem_zh：%s" % it.get("stem_zh", ""))
            L.append("- stem_en：%s" % it.get("stem_en", ""))
            for c, o in zip(LETTERS, it.get("options", [])):
                L.append("- %s.zh：%s　｜　%s.en：%s" % (c, o.get("zh", ""), c, o.get("en", "")))
            L.append("")
    p = os.path.join(WORK, "out", "voice_view.md")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write("\n".join(L))
    print("寫了 %s（%d 題）" % (p, n))


def set_field(it, field, new):
    if field in ("stem_zh", "stem_en"):
        it[field] = new
        return True
    if len(field) >= 4 and field[0] in LETTERS and field[1] == "." and field[2:] in ("zh", "en"):
        it["options"][LETTERS.index(field[0])][field[2:]] = new
        return True
    return False


def item_reds(k, it):
    c = Checker(k)
    c.item(it)
    return sorted(m for iid, m in c.red if iid == it.get("id"))


def apply(path):
    edits = json.load(open(path, encoding="utf-8"))
    bdir = os.path.join(WORK, "out", "before_voice")
    os.makedirs(bdir, exist_ok=True)
    by_lec = {}
    for k in ORDER:
        if os.path.exists(items_path(k)):
            if not os.path.exists(os.path.join(bdir, k + ".json")):
                shutil.copy(items_path(k), os.path.join(bdir, k + ".json"))
            by_lec[k] = json.load(open(items_path(k), encoding="utf-8"))
    where = {it["id"]: (k, it) for k, d in by_lec.items() for it in d["items"]}
    grouped = {}
    for e in edits:
        grouped.setdefault(e.get("id"), []).append(e)
    ok_n = back_n = 0
    for iid, es in grouped.items():
        if iid not in where:
            print("✗ 沒有這一題：%s" % iid)
            continue
        k, it = where[iid]
        before = item_reds(k, it)
        trial = copy.deepcopy(it)
        bad_field = [e.get("field") for e in es if not set_field(trial, e.get("field", ""), e.get("new", ""))]
        if bad_field:
            print("✗ [%s] field 寫錯：%s（整題沒有套用）" % (iid, bad_field))
            back_n += 1
            continue
        after = item_reds(k, trial)
        new_red = [m for m in after if m not in before]
        if new_red:
            back_n += 1
            print("✗ [%s] 退回（改了以後核對多出 ✗）：" % iid)
            for m in new_red:
                print("     " + m)
            continue
        it.clear()
        it.update(trial)
        ok_n += len(es)
    for k, d in by_lec.items():
        json.dump(d, open(items_path(k), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("套用 %d 處；退回 %d 題。退回的題改別的寫法再送一次（只送那幾題）。" % (ok_n, back_n))


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "export":
        export()
    elif len(sys.argv) >= 3 and sys.argv[1] == "apply":
        apply(sys.argv[2] if os.path.isabs(sys.argv[2]) else os.path.join(WORK, sys.argv[2]) if not os.path.exists(sys.argv[2]) else sys.argv[2])
    else:
        print(__doc__)
        sys.exit(2)

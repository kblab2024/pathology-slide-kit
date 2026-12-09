#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把事實帳的定稿（<課>/facts/seg/S<nn>_final.json）抽成一段一份的精簡檔，給代理逐句對，或給另一個引擎當事實摘要。

為什麼（2026-12-03 大修一講時學到的）：
- _final.json 一段 90–140 KB（八段約 900 KB），一半是查核紀錄與圖的長描述；整份給代理讀會吃掉大半個 context。
- 同一個資料夾還有沒有 _final 的原始檔（S<nn>.json）與 _review 檔，代理可能讀到沒有改過的原始檔
  （那一次有一段 41 條在定稿時改過）。精簡檔只從 _final 抽，檔頭寫明「以這一份為準」。
- 那一次精簡檔讓事實查核降一級強度、一節只要原來的一半，三節都沒有漏查。

兩種輸出：
- 預設（給我們這一邊的查核、修訂、通讀）：每一條「`編號`｜頁｜種類｜中文 ⟦英文原意⟧」，後面附表格、圖說、課本前後不一
  （2026-12-09 起投影片照正文寫一句，兩處與頁碼寫進教師參考手冊那一張；硬規則 1）。
  英文原意只用來對程度詞、數字與因果的方向，不抄進投影片。
- --no-en（給另一個引擎的寫作單用；docs/雙引擎協作工作流.md：交給它的事實只給中文摘要與英文術語）：
  只留「`編號`｜頁｜種類｜中文」；英文的表格、圖說、前後不一的英文紀錄都不放（只留標題與頁碼；前後不一另列兩處的頁碼、
  短的位置名稱與事實編號，給它寫手冊那一段用）；
  最後再用 rewrite_pack.py 的掃描規則（「」裡引英文、連續 10 個以上英文字）掃一遍，掃到的行拿掉並報數字。
不放當時的「處理建議」（resolution）：那是寫事實帳當時的做法，之後的裁決可能不同，給代理會混淆。

用法（在 <kit>/scripts 跑）：
  SLIDEKIT_MATERIALS=<教材庫> python make_facts_slim.py --course <課> --out <輸出資料夾> [--segments S10 S19 …] [--no-en]
  SLIDEKIT_MATERIALS=<教材庫> python make_facts_slim.py --course <課> --out <輸出資料夾> --files <事實檔.json …> [--no-en]
    --segments 不給就抽 facts/seg/ 底下所有的 S<nn>_final.json。
    --files    其他格式的事實檔（例：lecture-gather 合併的 facts/facts_R.json；別的課的事實帳）：
               JSON 是 {"facts": [...]} 或事實的陣列；每一條至少有 id、zh。一個檔出一份 <檔名>.md。
    --out      放在課程的 _archive/ 底下（我們這一邊）或交接資料夾 _archive/gemini_handoff/<deck>/（--no-en）；不要放進 facts/seg/。
輸出：<out>/<段>.md，一段一份；最後印每段的條數與大小。--no-en 時有拿掉的英文行會列數字（結束碼仍是 0）。
"""
import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_course  # noqa: E402

try:
    from rewrite_pack import en_quote_line  # noqa: E402  掃描規則和重寫包相同（2026-11-24 起的規則）
except Exception:  # pragma: no cover - rewrite_pack 載不起來時用同一條規則的複本
    _EN_QUOTE = re.compile(r"「([^」]*)」")
    _EN_RUN = re.compile(r"([A-Za-z]+[ ,;]+){10,}")

    def en_quote_line(ln):
        for q in _EN_QUOTE.findall(ln):
            cjk = sum("一" <= ch <= "鿿" for ch in q)
            if cjk <= 2 and sum(ch.isascii() and ch.isalpha() for ch in q) >= 20:
                return True
        return bool(_EN_RUN.search(ln)) and not ln.lstrip().startswith("#")


def mostly_cjk(s):
    """中文字比英文字母多（或沒有英文）：可以給另一個引擎看的中文說明。"""
    s = s or ""
    cjk = sum("一" <= ch <= "鿿" for ch in s)
    asc = sum(ch.isascii() and ch.isalpha() for ch in s)
    return cjk > 0 and cjk * 2 >= asc


def load_any(path):
    d = json.load(open(path, encoding="utf-8"))
    if isinstance(d, list):
        return {"facts": d}
    if isinstance(d, dict) and isinstance(d.get("facts"), list):
        return d
    raise ValueError(f"{path}：看不懂的格式（要 {{\"facts\": [...]}} 或事實的陣列）")


def render(d, name, src_note, with_en=True):
    facts = d.get("facts") or []
    L = [f"# 事實帳精簡版：{name}（來源 {src_note}；以這一份為準）", ""]
    if with_en:
        L.append("每一條：`編號`｜頁｜種類｜中文 ⟦英文原意⟧。英文只用來對程度詞、數字、因果的方向，不抄進任何檔。")
    else:
        L.append("每一條：`編號`｜頁｜種類｜中文。這一份只有中文摘要與括號裡的英文術語，沒有教科書的英文原句；"
                 "編號與頁碼是給核對用的，不寫上投影片。")
    L.append("")
    head = None
    for f in facts:
        h = f.get("heading") or ""
        if h != head:
            L += ["", f"## {h}" if h else "## （沒有小節標題）"]
            head = h
        extra = ""
        if f.get("fig"):
            extra += f"｜圖 {f['fig']}"
        if f.get("table"):
            extra += f"｜表 {f['table']}"
        zh = re.sub(r"\s+", " ", (f.get("zh") or f.get("claim_zh") or "").strip())
        en = re.sub(r"\s+", " ", (f.get("en") or "").strip())
        tail = f" ⟦{en}⟧" if (with_en and en) else ""
        page = f.get("page")
        L.append(f"- `{f.get('id')}`｜p.{page if page is not None else '?'}｜{f.get('kind') or ''}{extra}｜{zh}{tail}")
    if d.get("tables"):
        L += ["", "## 表格"]
        for t in d["tables"]:
            title = t.get("title") or ""
            L += ["", f"### 表 {t.get('table') or t.get('id') or ''}（p.{t.get('page')}）{title if (with_en or mostly_cjk(title)) else ''}"]
            md = (t.get("markdown") or t.get("md") or "").strip()
            if with_en or mostly_cjk(md):
                L += ["", md]
            else:
                L.append("（表格是課本的英文原文，不放；表裡的事寫在上面的事實條目）")
    if d.get("figures"):
        L += ["", "## 圖說"]
        for g in d["figures"]:
            if with_en:
                cap = (g.get("caption_en") or g.get("caption") or "").strip()
                what = (g.get("what_it_shows") or "").strip()
                body = "；".join(x for x in (cap, what) if x)
            else:
                body = "；".join(x for x in ((g.get("what_it_shows") or "").strip(), (g.get("teaching_use") or "").strip()) if x and mostly_cjk(x))
                body = body or "（圖說是課本的英文原文，不放）"
            L.append(f"- 圖 {g.get('fig')}（p.{g.get('page')}）：{body}")
    if d.get("contradictions"):
        L += ["", "## 課本前後不一（查核時記下的）", "",
              "投影片照正文寫一句，不並陳、句子裡不放頁碼；兩處各怎麼寫、各在哪一頁，寫進教師參考手冊那一張的一段「課本前後不一」"
              "（硬規則 1；教師 2026-12-09：「我覺得課本前後不一寫在手冊」）。"
              + ("手冊寫好以前，每一處列在待教師裁決清單與參考資料。" if with_en else
                 "寫句子時看到的出入寫進回條；寫手冊時照下面的頁碼與事實編號寫（那幾條的中文在上面），英文原句不寫、把事實編號放進 quote_refs。"),
              ""]
        for c in d["contradictions"]:
            if not isinstance(c, dict):
                # 舊的事實帳有的把前後不一直接寫成一句話（字串），不是物件
                s = str(c).strip()
                if s:
                    L.append(f"- {s}" if (with_en or mostly_cjk(s)) else "- （說明是英文紀錄，不放）")
                continue
            topic = c.get("topic") or ""
            # 兩種格式：places［{page, where, quote, fact_ids}…］，或舊的 place_1／place_2［{page, where, fact}］
            places = ([p for p in c["places"] if isinstance(p, dict)] if isinstance(c.get("places"), list)
                      else [c.get(k) for k in ("place_1", "place_2") if isinstance(c.get(k), dict) and c.get(k)])
            pages = [f"p.{p.get('page')}" for p in places if p.get("page") is not None]
            if with_en:
                L.append(f"- `{c.get('id')}`｜{c.get('type') or ''}｜{topic}")
                for i, p in enumerate(places):
                    ids = "、".join(str(x) for x in (p.get("fact_ids") or []))
                    L.append(f"  - {'一處' if i == 0 else '另一處'}：p.{p.get('page')}，{p.get('where') or ''}"
                             f"（{p.get('fact') or p.get('quote') or ''}）" + (f"；事實 {ids}" if ids else ""))
            else:
                desc = topic if mostly_cjk(topic) else "（說明是英文紀錄，不放）"
                L.append(f"- `{c.get('id')}`｜{'、'.join(pages)}｜{desc}")
                for i, p in enumerate(places):
                    where = str(p.get("where") or "").strip()
                    where = where if (where and (mostly_cjk(where) or len(where.split()) <= 4)) else ""
                    ids = "、".join(f"`{x}`" for x in (p.get("fact_ids") or []))
                    L.append(f"  - {'一處' if i == 0 else '另一處'}：p.{p.get('page')}" + (f"，{where}" if where else "")
                             + (f"；看事實 {ids}" if ids else ""))
    text = "\n".join(L) + "\n"
    dropped = 0
    if not with_en:
        keep = []
        for ln in text.split("\n"):
            if en_quote_line(ln):
                dropped += 1
                continue
            keep.append(ln)
        text = "\n".join(keep)
    return facts, text, dropped


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--course", required=True)
    ap.add_argument("--out", required=True, help="輸出資料夾（一段一份 <段>.md）")
    ap.add_argument("--segments", nargs="*", default=None, help="例 S10 S19；不給就全部的 S<nn>_final.json")
    ap.add_argument("--files", nargs="*", default=None, help="其他格式的事實檔（facts_R.json 等）")
    ap.add_argument("--no-en", action="store_true", help="給另一個引擎：不附英文原意、英文表格與圖說")
    a = ap.parse_args()
    course = load_course(a.course)
    seg_dir = os.path.join(course["dir"], "facts", "seg")
    jobs = []
    if a.files:
        for p in a.files:
            p = p if os.path.isabs(p) else os.path.join(course["dir"], p)
            jobs.append((os.path.splitext(os.path.basename(p))[0], p, os.path.relpath(p, course["dir"])))
    if a.segments or not a.files:
        if a.segments:
            segs = a.segments
        else:
            segs = sorted(re.match(r"(S\d+)_final\.json$", os.path.basename(p)).group(1)
                          for p in glob.glob(os.path.join(seg_dir, "S*_final.json"))
                          if re.match(r"S\d+_final\.json$", os.path.basename(p)))
        for s in segs:
            jobs.append((s, os.path.join(seg_dir, f"{s}_final.json"), f"facts/seg/{s}_final.json；不要讀沒有 _final 的原始檔與 _review 檔"))
    if not jobs:
        print(f"[RED] {seg_dir} 沒有 S<nn>_final.json，也沒有給 --files")
        return 1
    os.makedirs(a.out, exist_ok=True)
    bad = 0
    for name, p, note in jobs:
        if not os.path.exists(p):
            print(f"[RED] 沒有 {p}（段落只抽 _final；原始檔與 _review 檔不抽）")
            bad += 1
            continue
        try:
            d = load_any(p)
        except ValueError as e:
            print(f"[RED] {e}")
            bad += 1
            continue
        facts, text, dropped = render(d, name, note, not a.no_en)
        q = os.path.join(a.out, f"{name}.md")
        with open(q, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        msg = f"{name}：{len(facts)} 條，{os.path.getsize(q):,} bytes（原檔 {os.path.getsize(p):,}）→ {q}"
        if a.no_en:
            msg += f"；拿掉像英文原句的行 {dropped} 行"
        print(msg)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

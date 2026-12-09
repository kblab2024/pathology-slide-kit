#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""不算圖的產檔檢查：用 gen_pptx 本身把一講（或幾個句子檔）真的產一次，列出版面的 RED／WARN；產物只放暫存資料夾。

為什麼（2026-12-03 大修一講的教訓；硬規則 25）：撰寫的工作流從頭到尾只看字，第一次組裝才發現示意圖頁的說明句寫成三行、
表格與條列超出；主 session 事後修了半小時，還要動查核過的句子。核對與修訂的代理（workflows/lecture-verify.js）交稿前要自己量版面。
fit_lines.py、check_written.py 是照量字公式估；這一支用 gen_pptx 的同一套量字與排版真的產一次（含 check_deck 讀 _layout.json 的判法），
量到的就是組裝時會報的。不算圖（不開 LibreOffice）；實排與逐張看圖仍由主 session 在組裝時做（硬規則 7）。

做法：在 --out 底下做一個「影子教材庫」：課程的 course.yaml、assets/、facts/、_archive/ 裡的東西都用捷徑指回原來的檔
（圖、標籤規格、流程圖規格照原來的相對路徑找得到），只有 sources/（複製一份）與 成品/（空的）是影子自己的。
所以要量的句子組進影子的來源檔，產出的 PPTX 與 _layout.json 都在影子裡；課程的 sources/、成品/、_archive/ 一個檔都不動。

用法（在 <kit>/scripts 跑）：
  SLIDEKIT_MATERIALS=<教材庫> python dry_build.py --course <課> --deck <deck> --out <暫存資料夾> --batches <句子檔.md …>
      素材池格式的句子檔（「## 投影片 <slug>｜<標題>」＋版型等註解＋條列、表格；另一個引擎交回的 sec<N>_written.md、
      課程自己的批檔都是這個格式）：照給的先後組成暫時的素材池與選單，一個檔一節。
      只看每一張的版面：張數、國考題、節數、有圖率這些整講的數字在這個模式沒有意義，不報。
  SLIDEKIT_MATERIALS=<教材庫> python dry_build.py --course <課> --deck <deck> --out <暫存資料夾> --blueprint <講述大綱.json> --written <batch.json …>
      kit 的 JSON 格式（written.schema.json 的批次檔）：先照 merge_written 的規則併成一份，再用 assemble.py 組進影子的來源檔，整講都報。
  SLIDEKIT_MATERIALS=<教材庫> python dry_build.py --course <課> --deck <deck> --out <暫存資料夾>
      用課程現在的來源檔整講產一次（例：主 session 改了字以後先量）。
  其他：--no-style（不跑 style_check）、--keep-pptx（留下影子裡的 PPTX；預設刪掉，只留 _layout.json 與報告）、--quiet（只印 RED 與總結）
  --diagrams <diagrams_*.json 或放它們的資料夾 …>：還沒併進 course.yaml 的矩陣規格（{名稱: 規格}；fill_cells.py 的骨架與填好的版本，
      在 <課>/_archive/build/diagrams_<deck>/；給資料夾就讀裡面所有的 diagrams_*.json）。只疊進影子的 course.yaml（影子那一份是複本），
      課程的 course.yaml 不動；不存在的檔或資料夾略過。
流程圖與矩陣規格的骨架還沒填字（格子裡是「〔待填 代號〕」，2026-12-09）：不報成 RED，改列在報告的「提醒」
  （「這張圖的字還沒填」；另一個引擎交回 sec<N>_cells.md、跑 fill_cells.py --write 以後再量一次）。組裝時 check_deck 照樣擋。
輸出：<暫存資料夾>/dry_<deck>_report.md、dry_<deck>_layout.json、gen.log、style.log；結束碼：有版面的 RED 回 1。
--out 不可以在課程資料夾裡（會被當成課程的檔）。
"""
import argparse
import copy
import glob
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import find_materials, load_course  # noqa: E402

PH_RE = re.compile(r"〔待填[^〕]*〕")
FLOW_REF = re.compile(r"<!--\s*flow:\s*([^#｜|>]+)#\s*([^\s｜|>]+)")
DIA_REF = re.compile(r"<!--\s*diagram:\s*([^｜|>]+?)\s*(?:[｜|][^>]*)?-->")

HEAD = re.compile(r"(?m)^(?=##\s*投影片\s)")
AUD = re.compile(r"<!--\s*aud:\s*([^>]*?)\s*-->")
LAYOUT_HINT = re.compile(r"估算需|渲染錯誤|放不下|說明句超過|標籤|溢出|超出|行數")
WHOLE_DECK = re.compile(r"張數|國考題|節數|要分 \d+ 節|有圖率|per_section|上限|hours|備忘稿|封面")   # 「要分 N 節」：一個句子檔當一節時不報（2026-12-09 補）


def slide_blocks(path):
    raw = open(path, encoding="utf-8").read()
    out = []
    for part in HEAD.split(raw):
        m = re.match(r"##\s*投影片\s*([^｜\s]+)", part)
        if m:
            out.append((m.group(1), part.rstrip() + "\n"))
    return out


def make_shadow(course, out, overlay=None):
    """影子教材庫：<out>/m/courses/<課>/；回傳 (影子教材庫, 影子課程資料夾)。overlay＝{矩陣名稱: 規格}：疊進影子 course.yaml 的複本。"""
    real_cd = course["dir"]
    real_m = course.get("materials") or find_materials() or os.path.dirname(os.path.dirname(real_cd))
    name = os.path.basename(real_cd)
    m = os.path.join(out, "m")
    if os.path.exists(m):
        shutil.rmtree(m)
    os.makedirs(os.path.join(m, "courses"))
    for e in os.listdir(real_m):
        if e != "courses" and not e.startswith(".git"):
            os.symlink(os.path.join(real_m, e), os.path.join(m, e))
    cd = os.path.join(m, "courses", name)
    os.makedirs(cd)
    for e in os.listdir(real_cd):
        src = os.path.join(real_cd, e)
        if e in ("sources", "成品", "_archive"):
            continue
        if e == "course.yaml" and overlay:
            import yaml
            cfg = yaml.safe_load(open(src, encoding="utf-8")) or {}
            cfg["diagrams"] = dict(cfg.get("diagrams") or {}, **overlay)
            with open(os.path.join(cd, e), "w", encoding="utf-8", newline="\n") as fh:
                yaml.safe_dump(cfg, fh, allow_unicode=True, sort_keys=False, width=10000)
            continue
        os.symlink(src, os.path.join(cd, e))
    shutil.copytree(os.path.join(real_cd, "sources"), os.path.join(cd, "sources"), symlinks=False)
    os.makedirs(os.path.join(cd, "成品"))
    ad = os.path.join(cd, "_archive")
    os.makedirs(ad)
    if os.path.isdir(os.path.join(real_cd, "_archive")):
        for e in os.listdir(os.path.join(real_cd, "_archive")):
            os.symlink(os.path.join(real_cd, "_archive", e), os.path.join(ad, e))
    return m, cd


def batch_pool(course, shadow_course, deck, batches):
    """素材池格式的句子檔 → 影子的素材池（只放這幾檔的張）與選單（一個檔一節）。回傳 (每節的 slug, 略過的 slug)。"""
    pool_lines, sections, skipped, seen = [f"# 暫時的素材池（dry_build；{deck}）\n"], [], [], set()
    for b in batches:
        ids = []
        for sid, blk in slide_blocks(b):
            m = AUD.search(blk)
            auds = [x.strip() for x in re.split(r"[,，、\s]+", m.group(1)) if x.strip()] if m else None
            if auds is not None and deck not in auds:
                skipped.append((sid, "aud 沒有 " + deck))
                continue
            if sid in seen:
                skipped.append((sid, "slug 重複（只留第一次）"))
                continue
            if auds is None:
                blk = blk.rstrip("\n") + f"\n<!-- aud: {deck} -->\n"
            seen.add(sid)
            ids.append(sid)
            pool_lines.append("\n" + blk)
        sections.append((os.path.splitext(os.path.basename(b))[0], ids))
    rel_pool = course["paths"]["pool"]
    rel_decks = course["paths"]["decks_dir"]
    with open(os.path.join(shadow_course, rel_pool), "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(pool_lines))
    ddir = os.path.join(shadow_course, rel_decks)
    os.makedirs(ddir, exist_ok=True)
    with open(os.path.join(ddir, f"{deck}.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# {deck} 選單（dry_build）\n\n")
        for name, ids in sections:
            f.write(f"## {name}\n" + "".join(f"- {i}\n" for i in ids) + "\n")
    return sections, skipped


def load_overlay(paths, notes):
    got = {}
    files = []
    for p in paths or []:
        files += sorted(glob.glob(os.path.join(p, "diagrams_*.json"))) if os.path.isdir(p) else [p]
    for p in files:
        if not os.path.isfile(p):
            notes.append(f"略過 --diagrams {p}：檔不存在")
            continue
        d = json.load(open(p, encoding="utf-8"))
        got.update(d if isinstance(d, dict) else {})
        notes.append(f"矩陣規格（還沒併進 course.yaml）：{os.path.basename(p)}（{'、'.join(d) if isinstance(d, dict) else ''}）")
    return got


def unfilled_refs(cd, course, batches, overlay):
    """句子檔裡用到的流程圖與矩陣，規格還有〔待填〕的：[(slug, 流程圖／矩陣, 名稱)]。"""
    out = []
    dias = dict(course.get("diagrams") or {}, **(overlay or {}))
    for b in batches:
        for sid, blk in slide_blocks(b):
            for m in FLOW_REF.finditer(blk):
                path, name = m.group(1).strip(), m.group(2).strip()
                p = path if os.path.isabs(path) else os.path.join(cd, path)
                try:
                    fig = (json.load(open(p, encoding="utf-8")).get("figures") or {}).get(name)
                except Exception:
                    fig = None
                if fig is not None and PH_RE.search(json.dumps(fig, ensure_ascii=False)):
                    out.append((sid, "流程圖", name))
            for m in DIA_REF.finditer(blk):
                name = m.group(1).strip()
                if name in dias and PH_RE.search(json.dumps(dias[name], ensure_ascii=False)):
                    out.append((sid, "矩陣", name))
    return out


def merge_batches(paths):
    got = {}
    for p in paths:
        for s in json.load(open(p, encoding="utf-8")).get("slides", []):
            got[s["slug"]] = s
    return {"slides": list(got.values())}


def run(cmd, env, log):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=HERE)
    with open(log, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(r.stdout + ("\n" + r.stderr if r.stderr else ""))
    return r.returncode, (r.stdout + "\n" + r.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--course", required=True)
    ap.add_argument("--deck", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--batches", nargs="*")
    ap.add_argument("--blueprint")
    ap.add_argument("--written", nargs="*")
    ap.add_argument("--no-style", action="store_true")
    ap.add_argument("--keep-pptx", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--diagrams", nargs="*", help="還沒併進 course.yaml 的矩陣規格 diagrams_*.json（疊進影子的 course.yaml）")
    a = ap.parse_args()
    course = load_course(a.course)
    out = os.path.abspath(a.out)
    if os.path.commonpath([out, course["dir"]]) == course["dir"]:
        print(f"[RED] --out 不可以在課程資料夾裡：{out}")
        return 2
    os.makedirs(out, exist_ok=True)
    notes = []
    overlay = load_overlay(a.diagrams, notes)
    m, cd = make_shadow(course, out, copy.deepcopy(overlay))
    env = dict(os.environ, SLIDEKIT_MATERIALS=m, PYTHONIOENCODING="utf-8")
    mode = "whole"
    if a.batches:
        mode = "batches"
        miss = [b for b in a.batches if not os.path.exists(b)]
        if miss:
            print("[RED] 句子檔不存在：" + "、".join(miss))
            return 2
        sections, skipped = batch_pool(course, cd, a.deck, a.batches)
        notes.append("句子檔：" + "；".join(f"{n}（{len(ids)} 張）" for n, ids in sections))
        notes += [f"略過 {sid}：{why}" for sid, why in skipped]
    elif a.blueprint and a.written:
        mode = "json"
        wpath = os.path.join(cd, "_archive", "dry_written.json")
        with open(wpath, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(merge_batches(a.written), fh, ensure_ascii=False, indent=1)
        rc, txt = run([sys.executable, "assemble.py", "--course", cd, a.blueprint, wpath, "--deck", a.deck], env,
                      os.path.join(out, "assemble.log"))
        if rc != 0:
            print(f"[RED] assemble.py 沒有過（{os.path.join(out, 'assemble.log')}）：")
            print("\n".join(ln for ln in txt.splitlines() if "RED" in ln)[:2000])
            return 1
    rc, gen = run([sys.executable, "gen_pptx.py", "--course", cd, "--deck", a.deck, "--name", f"dry_{a.deck}"], env,
                  os.path.join(out, "gen.log"))
    lay = sorted(glob.glob(os.path.join(cd, "成品", "*_layout.json")))
    if lay:
        shutil.copy(lay[-1], os.path.join(out, f"dry_{a.deck}_layout.json"))
    style = ""
    if not a.no_style:
        _, style = run([sys.executable, "style_check.py", "--course", cd, "--deck", a.deck], env, os.path.join(out, "style.log"))
    if not a.keep_pptx:
        for p in glob.glob(os.path.join(cd, "成品", "*.pptx")):
            os.remove(p)
    reds, warns, todo = [], [], []
    if a.batches:
        todo += [f"{sid}：{kind} {name} 的字還沒填（等 sec<N>_cells.md 交回以後跑 fill_cells.py --write 再量）"
                 for sid, kind, name in unfilled_refs(course["dir"], course, a.batches, overlay)]
    for ln in gen.splitlines():
        s = ln.strip()
        lv = "RED" if s.startswith("[RED]") else ("WARN" if s.startswith("[WARN]") else None)
        if not lv:
            if "Traceback" in s or s.startswith("KeyError") or s.startswith("ValueError"):
                reds.append("gen_pptx 跑不完：" + s)
            continue
        msg = s.split("]", 1)[1].strip()
        if "還沒填" in msg:
            if not todo:
                todo.append("產檔｜" + msg)
            continue    # 骨架還沒填字：提醒，不是 RED（組裝時 check_deck 照樣擋）
        if mode == "batches" and ((WHOLE_DECK.search(msg) and not LAYOUT_HINT.search(msg))
                                  or re.search(r"：\d+ 張，超出 \d+–\d+", msg)):
            continue    # 一個句子檔當一節：張數、國考題、每節張數這些整講的數字不報
        (reds if lv == "RED" else warns).append("產檔｜" + msg)
    for ln in style.splitlines():
        s = ln.strip()
        if s.startswith("[RED]"):
            reds.append("用字｜" + s[5:].strip())
    if rc not in (0, 1) and not reds:
        reds.append(f"gen_pptx 結束碼 {rc}（看 {os.path.join(out, 'gen.log')}）")
    L = [f"# 不算圖的產檔檢查：{a.deck}（{ {'batches': '句子檔', 'json': '講述大綱＋批次檔', 'whole': '整講'}[mode] }）", ""]
    L += [f"- {n}" for n in notes]
    L += ["", f"RED {len(reds)}、WARN {len(warns)}、提醒 {len(todo)}（產檔＝gen_pptx 與 check_deck；用字＝style_check 的 RED）", ""]
    L += ["## RED"] + [f"- {x}" for x in reds] + ["", "## WARN"] + [f"- {x}" for x in warns]
    L += ["", "## 提醒（流程圖與矩陣的字還沒填；不是 RED）"] + [f"- {x}" for x in todo]
    L += ["", "影子課程資料夾（可以刪）：" + cd]
    rp = os.path.join(out, f"dry_{a.deck}_report.md")
    with open(rp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")
    if not a.quiet:
        for x in warns:
            print("[WARN] " + x)
    for x in todo:
        print("[提醒] " + x)
    for x in reds:
        print("[RED] " + x)
    print(f"dry_build {a.deck}：RED {len(reds)}、WARN {len(warns)}、提醒 {len(todo)} → {rp}")
    return 1 if reds else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

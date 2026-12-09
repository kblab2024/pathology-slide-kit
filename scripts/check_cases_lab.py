# -*- coding: utf-8 -*-
"""檢查實驗講義的各例檔（雙引擎做法：另一個引擎照寫作單寫回 cases_raw/；我們核對、修訂以後是 cases/；組裝前再查一次）。

查的是機械的事（句子對不對圖、對不對事實由我們這一邊的看圖複核另外做）：
  結構     每例一個檔、id 對、每頁有 id／kind／title；頁的 id 不重複、以例的 id 開頭
  截圖頁   id 是 shots/<ID>/crops.json 裡的視野、img.path 是 ../shots/<ID>/<id>.jpg、出處行「圖：實驗課切片 …」；說明句兩點
  簡介頁   圖檔存在、有出處行
  對照頁   kind sc、text 是空的、pair.view 是同一份講義裡的截圖頁；示意圖的規格在 shots/SC/annot.json（還沒畫好只算 WARN）
  用字     說明句與標題裡不可以有事實帳編號（S11-068 這種）、全形雙破折號、教科書的英文原句（和事實帳 quote 連續 6 個英文字相同）
  版面     kit 的 gen_lab_pptx.py --fit（說明句最多 8 行、標題最多兩行）
  照抄的例 骨架檔 locked 的例（教師的定稿）不可以被改：和 locked_sha256 比
  --dir cases 而且 cases_raw/ 有同一例：核對的人只可以改字（原來只准改 title 與 text；2026-12-03 放寬，見下），其他欄位要和 cases_raw 相同
  有張單（gemini_handoff/<deck>/outline_<deck>.json）時：每例的頁 id 與 kind 要和張單相同

2026-12-03 大修（教師：編排不通順、講不下去）以後放寬三條，因為主 session 這一邊會重排頁序、對照頁加引言、簡介可以拆兩頁：
  和 cases_raw 比   改成照頁的 id 對：可以改 title、text、table、lead、sources 與頁的先後；可以多一頁 <ID>-IN2（其他欄位同 IN1）；不可以少頁
  和張單比         頁的 id 與 kind 的集合要相同（多的只可以是 <ID>-IN2）；先後不同只提醒（WARN）
  對照頁           text 仍然要是空的；說明寫在 lead（標題下面的引言，lab_pair.py 畫）：沒有 lead＝WARN、超過兩行＝RED、
                   標題兩行又有引言＝WARN（圖會縮到 82–90%，圖上的標籤可能重疊；docs/講法與寫法規格.md 第 6 節第 1 點）

2026-12-06 加「三格頁」（對照頁多一個 food：食物圖｜H&E 示意圖｜截圖；寫法與版面見 lab_pair.py 檔頭）。只放寬這幾件：
  sc 頁可以有 food；有 food 的頁 img.slot 寫 mid、img.path 可以直接指沒有字的母圖（不必是 ../shots/SC/，不查 annot.json）、
  food 與 img 要有 cap（圖說，最多 10 個全形字、一行放得下）；pair 要直接給 path、credit（出處行「圖：…」）與 marks
  （三格的截圖標籤另外挑）；三格每一格最多兩個標籤。和 cases_raw 比的時候，三格頁不比 img、pair、food 三欄
  （那三欄照上面的三格規則查）。沒有 food 的頁，slot 寫 mid＝RED。其他規則不變。

用法（在 <kit>/scripts 跑）：
  SLIDEKIT_MATERIALS=<教材庫> python check_cases_lab.py --course <課> --deck <deck> [--dir cases_raw|cases] [--cases MC01 MC02 …] [--no-fit]
  SLIDEKIT_MATERIALS=<教材庫> python check_cases_lab.py --course <課> --deck <deck> --outline-only      只查講述大綱（張單）
    --config  這一份講義的骨架（封面、分節、每節有哪幾例、照抄的例與它的 sha256、style）；預設 <課>/_archive/build/deck_<deck>.json
    --outline 講述大綱（張單）；預設 <課>/_archive/gemini_handoff/<deck>/outline_<deck>.json
    --facts   事實帳（查「和教科書原句連續 6 個英文字相同」用；每一條的 quote 欄）。預設：骨架檔的 "facts_files"（相對於課程資料夾），
              沒寫就用 <課>/facts/facts_R.json 與 facts/seg/S*_final.json 裡有的。
    截圖頁出處行的開頭預設「圖：實驗課切片 」，骨架檔可以用 "shot_credit_prefix" 改。
各例檔在 <課>/_archive/written/<dir>/<ID>.json；截圖在 <課>/_archive/shots/<ID>/（crops.json、annot.json）；
簡介頁的圖路徑從教材庫根目錄算（或寫絕對路徑）。版面用同一個資料夾的 gen_lab_pptx.py --fit 與 lab_pair.py 量。
RED 不是 0 時結束碼 1。
（2026-12-02 一份實驗講義課程自寫；12-03 大修後放寬、12-06 加三格頁；2026-12-09 收進 kit：改成收 --course／--deck，路徑都從課程算。）
"""
import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import find_materials  # noqa: E402

CD = W = MAT = None            # main() 照 --course 設
CREDIT_PREFIX = "圖：實驗課切片 "
FACT_ID = re.compile(r"S\d{2}-(?:\d{3}|A\d{2})")
N_SHINGLE = 6
TERM_MAX = 8      # 連著的英文不超過這麼多個字、而且是括號或格子裡的片語，當成名詞對照，不掃
KINDS = {"shot", "gx", "sc", "bg"}
MARK_TYPES = {"arrow", "span", "line", "circle", "label"}


def load_quotes(paths):
    """事實帳的每一條（只用 quote 欄）。paths：事實檔（{"facts": [...]} 或陣列）。"""
    out = {}
    for p in paths:
        d = json.load(open(p, encoding="utf-8"))
        for it in (d.get("facts") if isinstance(d, dict) else d) or []:
            if it.get("id"):
                out[it["id"]] = it
    return out


def quote_shingles(facts):
    """事實帳所有原句的「連續 N 個英文字」集合。"""
    sh = set()
    for it in facts.values():
        w = re.findall(r"[a-z0-9]+", str(it.get("quote") or "").lower())
        for i in range(len(w) - N_SHINGLE + 1):
            sh.add(tuple(w[i:i + N_SHINGLE]))
    return sh


def quote_hit(text, sh):
    """text 裡有沒有一段**連著的英文**和原句連續 N 個字相同（中文隔開的括號英文不算連著：
    「吸入性毒素(inhaled toxins)、藥物(drugs)」這種中英對照的列舉不是抄原句）。回傳命中的那 N 個字或 None。"""
    for run in re.split(r"[\u3400-\u9fff\u3000-\u303f\uff00-\uffef|]+", str(text)):
        w = re.findall(r"[a-z0-9]+", run.lower())
        r0 = run.strip(" 　,;:.、")
        if len(w) <= TERM_MAX and (not r0 or r0[0] in "(（" or "(" not in r0):
            continue      # 短的英文片語（括號裡的對照、表格的一格、小節標題的一段）是名詞，不是句子
        for i in range(len(w) - N_SHINGLE + 1):
            if tuple(w[i:i + N_SHINGLE]) in sh:
                return " ".join(w[i:i + N_SHINGLE])
    return None


def check_tri(s):
    """三格頁（有 food）：食物圖｜示意圖（slot mid）｜截圖。回傳問題（都算 RED）。圖說的寬度由 lab_pair.run_leads 量。"""
    import lab_pair as LP
    out = []
    food, img, pair = s.get("food") or {}, s.get("img") or {}, s.get("pair") or {}
    if img.get("slot") != "mid":
        out.append("三格頁的示意圖 img.slot 要寫 mid")
    if pair.get("view") or not pair.get("path"):
        out.append("三格頁的 pair 要直接給 path、credit、marks（截圖上的標籤另外挑，最多兩個），不用 view")
    elif not str(pair.get("credit") or "").startswith("圖："):
        out.append("三格頁截圖那一格要有出處行 pair.credit「圖：…」")
    for nm, part in (("食物圖", food), ("示意圖", img), ("截圖", pair)):
        p = part.get("path") or ""
        if not p or not os.path.exists(os.path.normpath(os.path.join(W, p))):
            out.append(f"{nm}的圖檔不存在：{p or '（沒寫）'}")
        if nm != "截圖":
            cap = str(part.get("cap") or "").strip()
            if not cap:
                out.append(f"{nm}沒有圖說（cap）")
            elif LP.cap_units(cap) > LP.TRI_CAP_MAX:
                out.append(f"{nm}的圖說「{cap}」超過 {LP.TRI_CAP_MAX} 個全形字")
        marks = part.get("marks") or []
        n_lab = sum(1 for m in marks if m.get("type") == "label")
        if n_lab > LP.TRI_MAX_LABELS:
            out.append(f"{nm}有 {n_lab} 個標籤（三格頁一格最多 {LP.TRI_MAX_LABELS} 個）")
        for m in marks:
            t = m.get("type")
            if t not in MARK_TYPES:
                out.append(f"{nm}的標籤：不認得的 type「{t}」")
            elif t == "label" and (not m.get("at") or not (m.get("text") or m.get("lines") or (m.get("zh") and m.get("en")))):
                out.append(f"{nm}的標籤要有 at，以及 zh＋en（只有中文的寫 text）")
            elif t in ("arrow", "span", "line") and not (m.get("from") and m.get("to")):
                out.append(f"{nm}的箭頭要有 from、to")
            for k in ("at", "from", "to", "c"):
                if k in m and not all(0.0 <= float(v) <= 1.0 for v in m[k]):
                    out.append(f"{nm}的標籤座標要在 0–1（{k}＝{m[k]}）")
    return out


def check_outline(p, cfg, locked, all_ids):
    """講述大綱（張單）：例與次序照骨架、截圖頁的 id 是視野、示意圖頁對得到清單與並排的視野。"""
    red, warn = [], []
    if not os.path.exists(p):
        print(f"RED  缺張單 {p}")
        return 1
    try:
        o = json.load(open(p, encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"RED  張單不是合法的 JSON（{e}）")
        return 1
    cases = o.get("cases") or {}
    want = [i for i in all_ids if i not in locked]
    for cid in cases:
        if cid in locked:
            red.append(f"{cid} 是照抄的例，不排進張單")
        elif cid not in want:
            red.append(f"{cid} 不在骨架裡")
    schem = o.get("schematics_needed") or []
    names = [x.get("name") for x in schem]
    if len(names) != len(set(names)):
        red.append("schematics_needed 的 name 重複")
    all_shots = {s.get("id") for c in cases.values() for s in c.get("slides", []) if (s.get("kind") or "shot") == "shot"}
    for x in schem:
        for k in ("name", "case", "pair_view", "draw", "must_show", "must_not_draw", "labels_zh_en"):
            if not x.get(k):
                red.append(f"示意圖 {x.get('name', '?')}：缺 {k}")
        if x.get("pair_view") and x["pair_view"] not in all_shots:
            red.append(f"示意圖 {x.get('name', '?')}：pair_view「{x['pair_view']}」不是張單裡的截圖頁")
    seen, used_sc, n = set(), set(), 0
    for cid in want:
        c = cases.get(cid)
        if not c or not c.get("slides"):
            red.append(f"{cid}：張單沒有這一例的頁")
            continue
        cp = os.path.join(CD, "_archive", "shots", cid, "crops.json")
        views = {x["id"] for x in json.load(open(cp, encoding="utf-8"))["shots"]} if os.path.exists(cp) else set()
        for s in c["slides"]:
            sid, kind = s.get("id", ""), s.get("kind") or "shot"
            n += 1
            if not sid.startswith(cid + "-") or sid in seen:
                red.append(f"{cid} {sid}：id 要以「{cid}-」開頭而且不重複")
            seen.add(sid)
            if kind not in KINDS:
                red.append(f"{cid} {sid}：kind「{kind}」不認得")
            if not str(s.get("teach") or "").strip():
                warn.append(f"{cid} {sid}：沒有寫這一頁要教的那一件事（teach）")
            if kind == "shot":
                if sid not in views or (s.get("view") or sid) != sid:
                    red.append(f"{cid} {sid}：截圖頁的 id 要等於 shots/{cid}/crops.json 裡的視野檔名")
            elif kind == "sc":
                if s.get("schematic") not in names:
                    red.append(f"{cid} {sid}：schematic「{s.get('schematic')}」不在 schematics_needed")
                used_sc.add(s.get("schematic"))
                if s.get("pair_view") not in all_shots:
                    red.append(f"{cid} {sid}：pair_view「{s.get('pair_view')}」不是張單裡的截圖頁")
            elif kind == "gx":
                ip = s.get("img") or ""
                if not ip or not os.path.exists(ip if os.path.isabs(ip) else os.path.join(MAT, ip)):
                    red.append(f"{cid} {sid}：簡介圖不存在 {ip or '（沒寫）'}（路徑從 materials 根目錄算或寫絕對路徑）")
        unused = sorted(views - {s.get("id") for s in c["slides"]})
        if unused:
            warn.append(f"{cid}：沒有排進張單的視野：{'、'.join(unused)}（講述大綱或看圖事實單說不放的才可以不排）")
    for nm in names:
        if nm not in used_sc:
            red.append(f"示意圖 {nm} 沒有對應的 sc 頁")
    for w_ in warn:
        print("WARN " + w_)
    for r_ in red:
        print("RED  " + r_)
    print(f"張單：{n} 頁（不含封面、分隔與照抄的例）、示意圖 {len(names)} 張；RED {len(red)}、WARN {len(warn)}")
    return 1 if red else 0


def main():
    global CD, W, MAT, CREDIT_PREFIX
    ap = argparse.ArgumentParser()
    ap.add_argument("--course", required=True)
    ap.add_argument("--deck", required=True)
    ap.add_argument("--dir", default="cases", choices=["cases_raw", "cases"])
    ap.add_argument("--cases", nargs="*")
    ap.add_argument("--no-fit", action="store_true")
    ap.add_argument("--outline-only", action="store_true", help="只查講述大綱（張單）")
    ap.add_argument("--config")
    ap.add_argument("--outline")
    ap.add_argument("--facts", nargs="*")
    a = ap.parse_args()
    # 實驗講義的課程資料夾多半沒有 course.yaml（設定在骨架檔），所以直接找資料夾：給路徑就用路徑，給名字就是 <教材庫>/courses/<名字>
    MAT = find_materials()
    CD = os.path.abspath(a.course) if os.path.isdir(a.course) else os.path.join(MAT or "", "courses", a.course)
    if not os.path.isdir(CD):
        print(f"RED  找不到課程資料夾 {CD}（設 SLIDEKIT_MATERIALS，或 --course 給課程資料夾的路徑）")
        return 1
    MAT = MAT or os.path.dirname(os.path.dirname(CD))
    W = os.path.join(CD, "_archive", "written")
    cfg_p = a.config or os.path.join(CD, "_archive", "build", f"deck_{a.deck}.json")
    if not os.path.exists(cfg_p):
        print(f"RED  缺骨架檔 {cfg_p}（封面、分節、每節有哪幾例；格式見 workflows/lab-handout-outline.js 開頭）")
        return 1
    cfg = json.load(open(cfg_p, encoding="utf-8"))
    CREDIT_PREFIX = cfg.get("shot_credit_prefix") or CREDIT_PREFIX
    locked = cfg.get("locked", {})
    all_ids = [i for sec in cfg["sections"] for i in sec["ids"]]
    todo = [i for i in all_ids if i not in locked and (not a.cases or i in a.cases)]
    red, warn = [], []
    out_p = a.outline or os.path.join(CD, "_archive", "gemini_handoff", a.deck, f"outline_{a.deck}.json")
    if a.outline_only:
        return check_outline(out_p, cfg, locked, all_ids)

    fpaths = [p if os.path.isabs(p) else os.path.join(CD, p) for p in (a.facts or cfg.get("facts_files") or [])]
    if not fpaths:
        fpaths = [p for p in [os.path.join(CD, "facts", "facts_R.json")] if os.path.exists(p)]
        fpaths += sorted(glob.glob(os.path.join(CD, "facts", "seg", "S*_final.json")))
    miss_f = [p for p in fpaths if not os.path.exists(p)]
    if miss_f:
        print("RED  事實帳不存在：" + "、".join(miss_f))
        return 1
    if not fpaths:
        warn.append("沒有事實帳可以比對教科書原句（給 --facts，或骨架檔寫 facts_files）")
    sh = quote_shingles(load_quotes(fpaths))

    outline = json.load(open(out_p, encoding="utf-8")).get("cases", {}) if os.path.exists(out_p) else {}
    sc_spec = os.path.join(CD, "_archive", "shots", "SC", "annot.json")
    sc_outs = set()
    if os.path.exists(sc_spec):
        s = json.load(open(sc_spec, encoding="utf-8"))
        sc_outs = {os.path.basename(x["out"]) for x in (s["shots"] if "shots" in s else [s])}

    # 整份講義裡所有截圖頁的 id（pair.view 要對得到；照抄的例也算）
    loaded = {}
    for cid in all_ids:
        d = a.dir if cid not in locked else "cases"
        p = os.path.join(W, d, f"{cid}.json")
        if os.path.exists(p):
            try:
                loaded[cid] = json.load(open(p, encoding="utf-8"))
            except json.JSONDecodeError as e:
                red.append(f"{cid}：{d}/{cid}.json 不是合法的 JSON（{e}）")
    shot_ids = {s.get("id") for c in loaded.values() for s in c.get("slides", []) if (s.get("kind") or "shot") == "shot"}

    for cid, sha in (cfg.get("locked_sha256") or {}).items():
        p = os.path.join(W, "cases", f"{cid}.json")
        if not os.path.exists(p) or hashlib.sha256(open(p, "rb").read()).hexdigest() != sha:
            red.append(f"{cid}：照抄的例（教師的定稿）被改過或不見了：written/cases/{cid}.json")

    seen = set()
    for cid in todo:
        c = loaded.get(cid)
        if c is None:
            if not any(r.startswith(cid + "：") for r in red):
                red.append(f"{cid}：缺 {a.dir}/{cid}.json")
            continue
        where0 = f"{a.dir}/{cid}.json"
        if c.get("id") != cid:
            red.append(f"{where0}：id 應該是 {cid}")
        slides = c.get("slides") or []
        if not slides:
            red.append(f"{where0}：沒有任何頁")
        views = set()
        cp = os.path.join(CD, "_archive", "shots", cid, "crops.json")
        if os.path.exists(cp):
            views = {x["id"] for x in json.load(open(cp, encoding="utf-8"))["shots"]}
        for s in slides:
            sid, kind = s.get("id", ""), s.get("kind") or "shot"
            where = f"{where0} {sid}"
            if not sid or not sid.startswith(cid + "-"):
                red.append(f"{where}：頁的 id 要以「{cid}-」開頭")
            if sid in seen:
                red.append(f"{where}：id 重複")
            seen.add(sid)
            if kind not in KINDS:
                red.append(f"{where}：kind「{kind}」不認得（shot、gx、sc、bg）")
            if not str(s.get("title") or "").strip():
                red.append(f"{where}：沒有標題")
            text = [t for t in (s.get("text") or []) if str(t).strip()]
            img = s.get("img") or {}
            path = img.get("path") or ""
            ap_ = os.path.normpath(os.path.join(W, path)) if path else ""
            if kind == "shot":
                if sid not in views:
                    red.append(f"{where}：不是 shots/{cid}/crops.json 裡的視野（截圖頁的 id 要等於視野檔名）")
                if path != f"../shots/{cid}/{sid}.jpg":
                    red.append(f"{where}：img.path 要是 ../shots/{cid}/{sid}.jpg（現在是 {path or '空的'}）")
                if not str(img.get("credit") or "").startswith(CREDIT_PREFIX):
                    red.append(f"{where}：出處行要以「{CREDIT_PREFIX}」開頭（例：{CREDIT_PREFIX}MCnn（伺服器上的檔名））")
                if len(text) != 2:
                    warn.append(f"{where}：說明句 {len(text)} 點（照例兩點）")
            elif kind == "gx":
                if not ap_ or not os.path.exists(ap_):
                    red.append(f"{where}：圖檔不存在 {path}")
                if not str(img.get("credit") or "").strip():
                    red.append(f"{where}：開放授權圖要有出處行 img.credit")
            elif kind == "sc":
                pair = s.get("pair") or {}
                if text:
                    red.append(f"{where}：示意圖對照頁不放說明句（text 要是空的）")
                if pair.get("view") and pair["view"] not in shot_ids:
                    red.append(f"{where}：pair.view「{pair['view']}」不是這份講義裡的截圖頁")
                if not pair:
                    warn.append(f"{where}：示意圖頁沒有 pair（沒有並排的截圖）")
                if s.get("food"):
                    red.extend(f"{where}：{x}" for x in check_tri(s))
                elif img.get("slot") == "mid":
                    red.append(f"{where}：img.slot 寫 mid 只用在三格頁（有 food 的頁）")
                elif not path.startswith("../shots/SC/"):
                    red.append(f"{where}：示意圖的 img.path 要是 ../shots/SC/<名>.jpg")
                elif os.path.basename(path) not in sc_outs:
                    warn.append(f"{where}：示意圖 {os.path.basename(path)} 的規格還不在 shots/SC/annot.json（D2 還沒畫好？）")
            elif kind == "bg" and not text and not s.get("table") and not s.get("tree"):
                red.append(f"{where}：文字頁要有 text 或 table")
            cells = [str(x) for row in (s.get("table") or []) for x in row]
            if s.get("lead") and not s.get("pair"):
                red.append(f"{where}：lead（引言）只有並排兩張圖的頁（有 pair）會畫出來；這一頁的話寫進 text")
            for t in [str(s.get("title") or ""), str(s.get("lead") or "")] + [str(x) for x in (s.get("text") or [])] + cells:
                if FACT_ID.search(t):
                    red.append(f"{where}：投影片上的字有事實帳編號：{t[:50]}")
                if "——" in t:
                    red.append(f"{where}：全形雙破折號：{t[:50]}")
                if quote_hit(t, sh):
                    red.append(f"{where}：和教科書原句連續 {N_SHINGLE} 個英文字相同：{t[:70]}")
        if cid in outline:
            want = [(x.get("id"), x.get("kind") or "shot") for x in outline[cid].get("slides", [])]
            got = [(x.get("id"), x.get("kind") or "shot") for x in slides]
            extra = [g for g in got if g not in want]
            miss = [w for w in want if w not in got]
            if miss or [e for e in extra if not (e[0] == f"{cid}-IN2" and e[1] == "gx")]:
                red.append(f"{where0}：頁的 id 與 kind 和張單不同（少 {[x[0] for x in miss]}；多 {[x[0] for x in extra]}；多的只可以是 {cid}-IN2）")
            elif [g for g in got if g in want] != want:
                warn.append(f"{where0}：頁的先後和張單不同（大修重排過的例才應該這樣）：{[x[0] for x in got]}")
        if a.dir == "cases":
            rp = os.path.join(W, "cases_raw", f"{cid}.json")
            if os.path.exists(rp):
                r = json.load(open(rp, encoding="utf-8"))
                FREE = ("title", "text", "table", "lead", "sources")
                TRI_FREE = ("img", "pair", "food")     # 三格頁的這三欄照 check_tri 查，不和 cases_raw 比
                tri_ids = {s_.get("id") for s_ in slides if s_.get("food")}
                strip = lambda s_: {k: v for k, v in s_.items()
                                    if k not in FREE and not (s_.get("id") in tri_ids and k in TRI_FREE)}
                r_by = {s_.get("id"): strip(s_) for s_ in r.get("slides", [])}
                c_by = {s_.get("id"): strip(s_) for s_ in slides}
                for sid_ in r_by:
                    if sid_ not in c_by:
                        red.append(f"{where0} {sid_}：cases_raw 有這一頁、這個檔沒有（不可以少頁）")
                    elif r_by[sid_] != c_by[sid_]:
                        diff = sorted(k for k in set(r_by[sid_]) | set(c_by[sid_]) if r_by[sid_].get(k) != c_by[sid_].get(k))
                        red.append(f"{where0} {sid_}：只可以改 {'、'.join(FREE)} 與頁的先後；這幾欄和 cases_raw 不同：{'、'.join(diff)}")
                for sid_ in c_by:
                    if sid_ in r_by:
                        continue
                    in1 = c_by.get(f"{cid}-IN1")
                    if sid_ != f"{cid}-IN2" or in1 is None or {k: v for k, v in c_by[sid_].items() if k != "id"} != {k: v for k, v in in1.items() if k != "id"}:
                        red.append(f"{where0} {sid_}：多出來的頁只可以是 {cid}-IN2，而且除了 id、title、text 以外要和 {cid}-IN1 相同")
        if not a.no_fit:
            import lab_pair as LP
            for sid_, tl, ll, sc_, prob in LP.run_leads([os.path.join(W, a.dir, f"{cid}.json")], cfg.get("style", "slate")):
                if "三格：" in prob:
                    red.extend(f"{where0} {sid_} 版面：{x}" for x in prob.split("；") if x.startswith("三格："))
                    prob = "；".join(x for x in prob.split("；") if not x.startswith("三格："))
                if prob.startswith("引言超過"):
                    red.append(f"{where0} {sid_} 版面：引言 {ll} 行（最多兩行）")
                elif prob.startswith("lead 只有"):
                    pass        # 上面已經列過
                elif prob:
                    warn.append(f"{where0} {sid_}：{prob}")
                elif tl > 1:
                    warn.append(f"{where0} {sid_} 版面：標題 {tl} 行又有引言 {ll} 行，兩張圖會縮到 {sc_ * 100:.0f}%（標籤可能重疊；對照頁的標題收成一行）")
                elif sc_ < 0.999:
                    warn.append(f"{where0} {sid_} 版面：引言 {ll} 行，兩張圖縮到 {sc_ * 100:.0f}%（產檔後看這一頁的標籤有沒有重疊）")
            r = subprocess.run([sys.executable, os.path.join(HERE, "gen_lab_pptx.py"), "--fit",
                                os.path.join(W, a.dir, f"{cid}.json"), "--bullets", "--style", cfg.get("style", "slate")],
                               capture_output=True, text=True, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            bad = [ln for ln in r.stdout.splitlines() if "[overflow]" in ln or "[rule]" in ln]
            for ln in bad:
                (red if "[overflow]" in ln else warn).append(f"{where0} 版面：{ln.strip()[:110]}")
            if r.returncode not in (0, 1) or (r.returncode and not bad):
                red.append(f"{where0}：gen_lab_pptx.py --fit 失敗：{(r.stderr or r.stdout).strip()[-200:]}")

    for w_ in warn:
        print("WARN " + w_)
    for r_ in red:
        print("RED  " + r_)
    print(f"check_cases_lab（{a.dir}；{'、'.join(todo)}）：RED {len(red)}、WARN {len(warn)}")
    return 1 if red else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

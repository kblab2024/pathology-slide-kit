#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""流程圖與矩陣格子裡的字：另一個引擎寫在 sec<N>_cells.md（一格一行），我們用這一支填進規格。2026-12-09 起試行的預設。

為什麼（AGENTS.md 硬規則 17；docs/雙引擎協作工作流.md 第 3、4 節）：投影片上的句子由另一個引擎寫，流程圖每一格與箭頭上的字、
矩陣每一格的字也是。可是它交回的句子檔 sec<N>_written.md 是素材池格式，流程圖只有一行 <!-- flow: 規格.json#圖名 -->、
矩陣只有一行 <!-- diagram: 名稱 -->，格子裡的字放不進去。做法：
  - 結構是我們的：流程圖有幾格、哪一格接哪一格、用哪一種排法（硬規則 22），矩陣有幾列幾欄、每格放哪一樣東西，
    寫在講述大綱（outline_<deck>.json 那一張的 cells、flow_style、flow_opts、diagram_opts）與寫作單裡；
    規格的骨架（結構與排法齊全、字先放佔位的字「〔待填 代號〕」）由這一支的 --skeleton 照大綱做，它交回以前就有。
  - 字是它的：它只寫一個純文字檔，不寫 JSON、不改規格檔。
  - 這一支把字填進規格，報告缺的格子、多出來的格子、超過上限的格子（每一條都寫成可以直接貼進退件的句子）。
給另一個引擎的詳情紀錄已經問它這些字想怎麼交；它覺得直接寫規格檔（一節一檔）比較順手，回覆以後再改。

cells 檔的格式（另一個引擎寫；一節一份 sec<N>_cells.md，和 sec<N>_written.md 放在同一個交接資料夾）：
  ## flow: _archive/build/flow_<deck>_sec2.json#<圖名>      ← 一張圖一節；標題行照抄寫作單給的那一行
  - N1：第一格的字
  - N1 → N2：第一格到第二格的箭頭上的字
  - N2：第二格的字⏎格子裡要換行就寫 ⏎
  ## diagram: <deck>_<名稱>
  - R1N2：第 1 列（面向）、第 2 個項目那一格的字
  - 一格一行「- 代號：字」；箭頭一行「- 起點 → 終點：字」（→ 也可以寫 ->）。只寫寫作單列的代號；寫作單標「已定」的格子不寫。
  - 「# …」標題、空行與 <!-- … --> 不算。代號與字中間的冒號全形、半形都可以；字裡面可以再有冒號。

代號（流程圖）：節點照規格的先後 N1、N2、N3…；一個節點畫成好幾個並排小格的（merge 的第一個節點、fork 的第二個節點、
  diamond 中間那一層、sieve 的兩道關卡），每一小格是 N<k>a、N<k>b…；箭頭 N<k>→N<k+1>（diamond 的左右兩支是 N1→N2a、N1→N2b）；
  cycle 回頭的箭頭是 N<最後>→N1（規格的 loop）；sieve 左邊的來源是 S（規格的 source）。骨架裡沒有字的箭頭（"arrow": []）不算格子。
  辨證路徑（"kind": "stages"）不在這個做法裡（國考題張與辨證張由我們放）。
代號（矩陣，course.yaml diagrams 的格式）：項目（nodes 的 label）N1、N2…；面向（rows 的 name）R1、R2…；格子 R<i>N<j>。
  矩陣的骨架與填好的規格寫在 <課>/_archive/build/diagrams_<deck>/diagrams_sec<N>.json（{名稱: 規格}；名稱用 <deck>_ 開頭），
  主 session 組裝時用 merge_diagrams.py --src 那個資料夾 --deck <deck> 併進 course.yaml；在那以前 dry_build.py 用 --diagrams 讀它。

上限：大綱那一格寫了 max_lines（最多幾行，預設 2；回頭箭頭與來源 4、sieve 的關卡 3）與 max_chars（最多約幾個全形字），就照它；
  沒寫 max_chars 就照排法估每行約幾個全形字（下面的 CPL；16:9 全寬的流程圖、節點 28pt、膠囊 24pt；left 右欄的流程圖乘 0.45；
  矩陣照格子寬與字級算）。英文約 2 個字母算 1 個全形字。這只是估計：真的放不放得下由 dry_build.py 用 gen_pptx 量。
  太長時不要由我們削字：請它改成一句比較短但完整的話（退件），或由我們把這張圖拆成兩頁（第二頁 carry 上一頁最後一格，硬規則 22）。

用法（在 <kit>/scripts 跑；--handoff 預設 <課>/_archive/gemini_handoff/<deck>，--outline 預設 <handoff>/outline_<deck>.json）：
  SLIDEKIT_MATERIALS=<教材庫> python fill_cells.py --course <課> --deck <deck> --skeleton [--write] [--force]
      照大綱做規格的骨架：大綱裡有 cells 的流程圖張，寫進它 flow 欄的規格檔（要在 <課>/_archive/ 底下，建議一節一檔
      _archive/build/flow_<deck>_sec<N>.json）；矩陣張寫進 diagrams_<deck>/diagrams_sec<N>.json。已經有的圖：結構相同就只更新排法與
      我們定的字；結構變了而格子裡已經有它的字，要加 --force 才重做。另外提醒相鄰兩張流程圖用了同一種排法（硬規則 22）。
  SLIDEKIT_MATERIALS=<教材庫> python fill_cells.py --course <課> --deck <deck> --codes [--sec N] [--md <檔.md>]
      印出寫作單「流程圖或矩陣的格子」那一欄（標題行、排法、每一格的代號、這一格講哪一件事、上限），寫作單照貼。
  SLIDEKIT_MATERIALS=<教材庫> python fill_cells.py --course <課> --deck <deck> [--cells <sec<N>_cells.md …>] [--md <退件用的報告.md>] [--write]
      把 cells 檔的字填進規格（預設只檢查、不寫檔；加 --write 才寫）。--cells 不給就讀交接資料夾的 sec*_cells.md。
      節號照檔名的 sec<N>（例 sec2_cells.md、sec2_cells_checked.md），不是這種檔名時用 --sec。
      --write 時：對得上的格子都填（太長的也填，報告照列）；多出來的、不能換行卻換了行的不填；缺的格子留著佔位的字。
      流程圖規格檔寫入時加鎖（同一個檔的 .lock），先寫暫存檔再換名，幾節同時跑不會互相蓋掉；只寫 <課>/_archive/ 底下的檔。
  其他：--diagram-dir <資料夾>（矩陣規格放哪；預設 <課>/_archive/build/diagrams_<deck>）、--quiet（只印問題與總結）。
輸出：每一條一行「[缺]／[多]／[太長]／[格式]／[提醒] 第 N 節｜流程圖 <圖名>（張 <slug>）｜<代號>：哪裡不對、要怎麼改」，最後一行 JSON 摘要。
結束碼：0＝沒有問題；1＝有缺、多、太長或格式的問題；2＝讀不到大綱、cells 檔或規格。
"""
import argparse
import contextlib
import copy
import glob
import json
import math
import os
import re
import sys
import time
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_course  # noqa: E402

PH_RE = re.compile(r"〔待填[^〕]*〕")
BR = "⏎"
FLOW_STYLES = ("timeline", "spine", "stack", "steps", "merge", "fork", "cycle", "diamond", "sieve", "axis")
# 每行約幾個全形字（估計值；見檔頭「上限」）
CPL = {
    "node": {"stack": 26, "spine": 26, "timeline": 28, "steps": 13, "cycle": 22, "axis": 22, None: 22},
    "box": {"merge": 14, "fork": 14, "diamond": 13, "sieve": 7},
    "single": {"merge": 11, "fork": 11, "diamond_top": 14, "diamond_bottom": 17, "sieve": 7},
    "arrow": 20, "branch": 15, "blocked": 18, "loop": 5, "source": 6,
}
MAX_LINES = {"node": 2, "box": 2, "sieve_box": 3, "arrow": 2, "branch": 1, "loop": 4, "source": 4, "cell": 2, "label": 2, "name": 3}
PALETTE = ["2563EB", "C2410C", "334155", "0F766E", "7C3AED", "B45309"]
NUMBERING = re.compile(r"^\s*(?:\d+\s*[.、．)）]|[①-⑳]|[(（]\d+[)）]|第\s*[一二三四五六七八九十\d]+\s*步)")
HDR = re.compile(r"^\s*#{2,4}\s*(flow|diagram|流程圖|矩陣)\s*[:：]\s*(.+?)\s*$", re.I)
CELL = re.compile(r"^\s*[-*•]\s*(.+?)\s*[:：]\s?(.*)$")
ARROW_ALT = re.compile(r"\s*(?:→|->|=>|—>|－>|➔|⟶|⇒)\s*")


def ph(code):
    return f"〔待填 {code}〕"


def is_ph(text):
    return bool(PH_RE.search(str(text or "")))


def width(t):
    """全形字寬：中日韓字與全形符號算 1，其他（英文、數字、半形符號、空白）算 0.5。⏎ 不算。"""
    return sum(1.0 if unicodedata.east_asian_width(ch) in ("W", "F") else 0.5 for ch in str(t) if ch != BR)


def est_lines(text, cpl):
    parts = [p for p in str(text).split(BR)] or [""]
    return sum(max(1, math.ceil(width(p) / max(1, cpl) - 0.05)) for p in parts)


def norm_code(raw):
    s = unicodedata.normalize("NFKC", str(raw)).strip().strip("`").strip()
    s = ARROW_ALT.sub("→", s)
    s = re.sub(r"\s+", "", s).upper()
    return re.sub(r"(N\d+)([A-Z])(?=$|→)", lambda m: m.group(1) + m.group(2).lower(), s)


def norm_text(raw):
    t = str(raw).strip()
    t = t.replace("\\n", BR).replace("<br>", BR).replace("<br/>", BR).replace("<br />", BR)
    return BR.join(p.strip() for p in t.split(BR))


# ---------------- 流程圖：結構 → 格子 ----------------
def run_text(line):
    if isinstance(line, dict):
        line = line.get("inhibit", [])
    if isinstance(line, str):
        return line
    return "".join(r if isinstance(r, str) else str(r.get("t", "")) for r in (line or []))


def eff_style(fig, style):
    """實際畫成哪一種：規格的結構對不上那種排法時，flow_shapes.py 會退回別種（sieve → merge，merge／fork／diamond／steps → stack）。"""
    nodes = [it["node"] for it in fig.get("items", []) if "node" in it]
    carry = int(fig.get("carry", 0) or 0)
    if style == "sieve" and not (len(nodes) == 2 and len(nodes[0]) == 2):
        style = "merge"
    if style == "diamond" and not (len(nodes) == 3 and len(nodes[1]) == 2):
        style = "stack"
    if style == "merge" and not (len(nodes[carry:]) == 2 and len(nodes[carry:][0]) >= 2 and carry <= 1):
        style = "stack"
    if style == "fork" and not (len(nodes) == 2 and len(nodes[1]) >= 2):
        style = "stack"
    if style == "steps" and (len(nodes) != 2 + carry or carry > 1):
        style = "stack"
    return style


def multi_index(fig, eff):
    """哪一個節點畫成好幾個並排小格（0 起算；None＝沒有）。eff 是 eff_style() 的結果。"""
    return {"sieve": 0, "diamond": 1, "fork": 1, "merge": int(fig.get("carry", 0) or 0)}.get(eff)


def flow_slots(fig, style, narrow=False):
    """規格 → [格子]：每一格 {code, kind, idx, j, text, brk(可以換行), cpl, max_lines}。"""
    items = fig.get("items", [])
    eff = eff_style(fig, style)
    mi = multi_index(fig, eff)
    node_idx = [i for i, it in enumerate(items) if "node" in it]
    n_nodes = len(node_idx)
    first_arrow = next((i for i, it in enumerate(items) if "arrow" in it and it.get("arrow")), None)
    k_scale = 0.45 if narrow else 1.0
    out, k = [], 0

    def cpl_of(v):
        return max(3, int(round(v * k_scale)))

    for idx, it in enumerate(items):
        if "node" in it:
            k += 1
            lines = list(it.get("node") or [])
            if mi is not None and k - 1 == mi:
                for j, t in enumerate(lines):
                    out.append({"code": f"N{k}{chr(97 + j)}", "kind": "box", "idx": idx, "j": j, "text": str(t),
                                "brk": eff in ("diamond", "sieve"), "cpl": cpl_of(CPL["box"].get(eff, 14)),
                                "max_lines": MAX_LINES["sieve_box" if eff == "sieve" else "box"]})
            else:
                if eff in ("merge", "fork") and mi is not None:
                    c = CPL["single"][eff]
                elif eff == "diamond" and mi is not None:
                    c = CPL["single"]["diamond_top"] if k == 1 else CPL["single"]["diamond_bottom"]
                elif eff == "sieve" and mi is not None:
                    c = CPL["single"]["sieve"]
                else:
                    c = CPL["node"].get(eff, CPL["node"][None])
                out.append({"code": f"N{k}", "kind": "node", "idx": idx, "j": None, "text": BR.join(str(t) for t in lines),
                            "brk": True, "cpl": cpl_of(c), "max_lines": MAX_LINES["node"]})
        elif "arrow" in it:
            lines = it.get("arrow") or []
            if not lines:
                continue
            a = f"N{k}" if k else ""
            b = f"N{k + 1}" if k < n_nodes else ""
            if eff == "diamond" and mi == 1 and idx == first_arrow and k == 1:
                for j, ln in enumerate(lines):
                    out.append({"code": f"{a}→{b}{chr(97 + j)}", "kind": "branch", "idx": idx, "j": j, "text": run_text(ln),
                                "brk": False, "cpl": cpl_of(CPL["branch"]), "max_lines": MAX_LINES["branch"]})
            else:
                c = CPL["blocked"] if eff == "sieve" and mi is not None else CPL["arrow"]
                out.append({"code": f"{a}→{b}", "kind": "arrow", "idx": idx, "j": None,
                            "text": BR.join(run_text(ln) for ln in lines), "brk": True, "cpl": cpl_of(c), "max_lines": MAX_LINES["arrow"]})
    if fig.get("loop") and n_nodes:
        out.append({"code": f"N{n_nodes}→N1", "kind": "loop", "idx": None, "j": None, "text": BR.join(str(t) for t in fig["loop"]),
                    "brk": True, "cpl": CPL["loop"], "max_lines": MAX_LINES["loop"]})
    if fig.get("source"):
        out.append({"code": "S", "kind": "source", "idx": None, "j": None, "text": BR.join(str(t) for t in fig["source"]),
                    "brk": True, "cpl": CPL["source"], "max_lines": MAX_LINES["source"]})
    return out


def _run_like(text, r):
    return {"t": text, "s": r["s"]} if isinstance(r, dict) and r.get("s") else text


def _make_line(text, tmpl):
    if isinstance(tmpl, dict) and "inhibit" in tmpl:
        runs = tmpl.get("inhibit") or []
        return {"inhibit": [_run_like(text, runs[0] if runs else None)]}
    if isinstance(tmpl, list) and tmpl:
        return [_run_like(text, tmpl[0])]
    return [text]


def flow_set(fig, slot, text):
    """把一格的字填進規格（就地改 fig）。"""
    parts = [p for p in text.split(BR) if p.strip()] or [text]
    kind = slot["kind"]
    items = fig.get("items", [])
    if kind == "node":
        items[slot["idx"]]["node"] = parts
    elif kind == "box":
        items[slot["idx"]]["node"][slot["j"]] = BR.join(parts)
    elif kind == "branch":
        lines = items[slot["idx"]]["arrow"]
        lines[slot["j"]] = _make_line(parts[0], lines[slot["j"]])
    elif kind == "arrow":
        old = items[slot["idx"]].get("arrow") or [[""]]
        items[slot["idx"]]["arrow"] = [_make_line(p, old[min(i, len(old) - 1)]) for i, p in enumerate(parts)]
    elif kind == "loop":
        fig["loop"] = parts
    elif kind == "source":
        fig["source"] = parts


# ---------------- 矩陣：結構 → 格子 ----------------
def diagram_slots(spec, sizes):
    nodes = spec.get("nodes") or []
    rows = spec.get("rows") or []
    W, gap, pad = 12.33, float(spec.get("gap", 0.10)), float(spec.get("pad", 0.07))
    cs = float(spec.get("cell_pt") or sizes.get("min", 24) or 24)
    lab = float(spec.get("label_pt") or sizes.get("label", 24) or 24)
    rn = float(spec.get("name_pt") or cs)
    per = lambda w_in, pt: max(2, int((w_in - 2 * pad) / (pt / 72.0)))
    if spec.get("orient") == "rows":
        nc = max(1, len(rows))
        w0 = float(spec.get("node_w", 3.0))
        cw = (W - w0 - nc * gap) / nc
        c_cell, c_lab, c_name = per(cw, cs), per(w0, lab), per(cw, rn)
    else:
        n = max(1, len(nodes))
        lbl_w = float(spec.get("label_w", 0.95)) if rows else 0.0
        nw = (W - lbl_w - (n - 1) * gap) / n
        c_cell, c_lab, c_name = per(nw, cs), per(nw, lab), max(2, int((lbl_w - 0.08) / (rn / 72.0)))
    out = []
    for j, nd in enumerate(nodes):
        out.append({"code": f"N{j + 1}", "kind": "label", "j": j, "text": str(nd.get("label", "")).replace("\n", BR),
                    "brk": True, "cpl": c_lab, "max_lines": MAX_LINES["label"]})
    for i, r in enumerate(rows):
        out.append({"code": f"R{i + 1}", "kind": "name", "i": i, "text": str(r.get("name", "")).replace("\n", BR),
                    "brk": True, "cpl": c_name, "max_lines": MAX_LINES["name"]})
        cells = r.get("cells") or []
        for j in range(len(nodes)):
            t = cells[j] if j < len(cells) else ""
            out.append({"code": f"R{i + 1}N{j + 1}", "kind": "cell", "i": i, "j": j, "text": str(t).replace("\n", BR),
                        "brk": True, "cpl": c_cell, "max_lines": MAX_LINES["cell"]})
    return out


def diagram_set(spec, slot, text):
    t = "\n".join(p for p in text.split(BR) if p.strip()) or text
    if slot["kind"] == "label":
        spec["nodes"][slot["j"]]["label"] = t
    elif slot["kind"] == "name":
        spec["rows"][slot["i"]]["name"] = t
    else:
        cells = spec["rows"][slot["i"]].setdefault("cells", [])
        while len(cells) < len(spec.get("nodes") or []):
            cells.append("")
        cells[slot["j"]] = t


# ---------------- 讀寫檔 ----------------
@contextlib.contextmanager
def locked(path, timeout=60):
    lock = path + ".lock"
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    t0 = time.time()
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            break
        except FileExistsError:
            if time.time() - t0 > timeout:
                raise RuntimeError(f"{lock} 一直在（別的程式在寫這個檔？確定沒有就刪掉它再跑）")
            time.sleep(0.2)
    try:
        yield
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.remove(lock)


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, path)


def load_json(path, default=None):
    if not os.path.isfile(path):
        return copy.deepcopy(default)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def under_archive(cd, path):
    a = os.path.abspath(os.path.join(cd, "_archive"))
    return os.path.commonpath([a, os.path.abspath(path)]) == a


# ---------------- 大綱 ----------------
class Outline:
    def __init__(self, path):
        self.path = path
        self.ok = bool(path) and os.path.isfile(path)
        self.data = load_json(path, {}) if self.ok else {}
        sec_of_seg = {}
        for i, sec in enumerate(self.data.get("sections") or [], 1):
            for sg in sec.get("segments") or []:
                sec_of_seg[sg.get("id") if isinstance(sg, dict) else sg] = i
        self.figs = {}
        self.order = []
        for s in self.data.get("slides") or []:
            sec = sec_of_seg.get(s.get("segment"))
            if s.get("flow"):
                spec, _, name = str(s["flow"]).partition("#")
                key = ("flow", name.strip())
                self.figs[key] = {"slide": s, "sec": sec, "spec": spec.strip(), "name": name.strip(), "kind": "flow"}
                self.order.append(key)
            if s.get("diagram"):
                key = ("diagram", str(s["diagram"]).strip())
                self.figs[key] = {"slide": s, "sec": sec, "name": key[1], "kind": "diagram"}
                self.order.append(key)

    def cells(self, key):
        f = self.figs.get(key)
        if not f or not isinstance(f["slide"].get("cells"), list):
            return None
        out = {}
        for e in f["slide"]["cells"]:
            if isinstance(e, dict) and e.get("code"):
                out[norm_code(e["code"])] = e
        return out


# ---------------- 報告 ----------------
class Report:
    TAGS = ("缺", "多", "太長", "格式", "提醒")

    def __init__(self):
        self.items = []

    def add(self, tag, sec, kind, name, slug, code, msg):
        self.items.append((tag, sec, kind, name, slug, code, msg))

    def line(self, it):
        tag, sec, kind, name, slug, code, msg = it
        where = f"第 {sec} 節｜" if sec else ""
        fig = f"{'流程圖' if kind == 'flow' else '矩陣'} {name}" + (f"（張 {slug}）" if slug else "")
        return f"[{tag}] {where}{fig}" + (f"｜{code}" if code else "") + f"：{msg}"

    def count(self, tag):
        return sum(1 for it in self.items if it[0] == tag)

    def bad(self):
        return any(it[0] in ("缺", "多", "太長", "格式") for it in self.items)

    def write_md(self, path, title, intro):
        L = [f"# {title}", "", intro, ""]
        groups = {}
        for it in self.items:
            groups.setdefault((it[1], it[2], it[3], it[4]), []).append(it)
        for (sec, kind, name, slug), its in groups.items():
            L += [f"## {'第 ' + str(sec) + ' 節｜' if sec else ''}{'流程圖' if kind == 'flow' else '矩陣'} {name}" + (f"（張 {slug}）" if slug else ""), ""]
            order = {t: i for i, t in enumerate(self.TAGS)}
            for tag, _, _, _, _, code, msg in sorted(its, key=lambda x: order[x[0]]):
                L.append(f"- 【{tag}】" + (f"{code}：" if code else "") + msg)
            L.append("")
        if not self.items:
            L.append("沒有問題。")
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(L) + "\n")


def cap_text(slot, entry):
    ml = int((entry or {}).get("max_lines") or slot["max_lines"])
    mc = (entry or {}).get("max_chars")
    s = f"最多 {ml} 行、每行約 {slot['cpl']} 字"
    return s + (f"、全格約 {int(mc)} 字" if mc else "")


def check_text(rep, sec, kind, name, slug, slot, entry, text):
    """一格的字：太長、換行、編號。回傳 False＝不填（不能換行卻換了行）。"""
    if BR in text and not slot["brk"]:
        rep.add("格式", sec, kind, name, slug, slot["code"],
                "這一格是箭頭旁的小膠囊或並排的小格，不能換行（⏎）；請寫成一句。這一行沒有填進去。")
        return False
    if any(NUMBERING.match(p) for p in text.split(BR)):
        rep.add("格式", sec, kind, name, slug, slot["code"], "格子裡不放編號（1.、①、第 N 步；硬規則 22）；請拿掉編號。")
    ml = int((entry or {}).get("max_lines") or slot["max_lines"])
    mc = (entry or {}).get("max_chars")
    w = width(text)
    n = est_lines(text, slot["cpl"])
    over = n > ml or (mc and w > float(mc) + 0.5)
    if over:
        rep.add("太長", sec, kind, name, slug, slot["code"],
                f"約 {math.ceil(w)} 個全形字，估計排成 {n} 行（{cap_text(slot, entry)}）。請改成一句比較短但完整的話，"
                "不要削成半句或文言的單字；一格要講兩件事時，在回條建議拆成兩格或把這張圖拆成兩頁。")
    return True


# ---------------- cells 檔 ----------------
def parse_cells(path, rep, sec=None):
    """回傳 [{kind, ref, line, cells: [(code, text, lineno)]}]。"""
    figs, cur = [], None
    with open(path, encoding="utf-8") as fh:
        raw = fh.read()
    raw = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), raw, flags=re.S)
    for n, ln in enumerate(raw.splitlines(), 1):
        s = ln.strip()
        if not s:
            continue
        m = HDR.match(ln)
        if m:
            kind = "flow" if m.group(1).lower() in ("flow", "流程圖") else "diagram"
            ref = re.split(r"[｜|]", m.group(2))[0].strip().strip("`").strip()
            cur = {"kind": kind, "ref": ref, "line": n, "cells": []}
            figs.append(cur)
            continue
        if s.startswith("#"):
            continue
        m = CELL.match(ln)
        if m and cur is not None:
            cur["cells"].append((norm_code(m.group(1)), norm_text(m.group(2)), n))
        elif m:
            rep.add("格式", sec, "flow", os.path.basename(path), "", "", f"第 {n} 行不在任何一張圖底下（先寫「## flow: …」或「## diagram: …」那一行）：「{s[:40]}」")
        else:
            rep.add("格式", sec, (cur or {}).get("kind", "flow"), (cur or {}).get("ref", os.path.basename(path)), "", "",
                    f"第 {n} 行看不懂（一格一行，寫成「- 代號：字」）：「{s[:40]}」")
    return figs


def sec_of_file(path, override):
    if override:
        return int(override)
    m = re.search(r"sec(\d+)_cells", os.path.basename(path))
    return int(m.group(1)) if m else None


class Ctx:
    def __init__(self, a):
        self.c = load_course(a.course)
        self.cd = self.c["dir"]
        decks = self.c.get("decks") or {}
        self.deck = a.deck or next(iter(decks.keys()), "main")
        self.handoff = os.path.abspath(a.handoff) if a.handoff else os.path.join(self.cd, "_archive", "gemini_handoff", self.deck)
        self.outline = Outline(os.path.abspath(a.outline) if a.outline else os.path.join(self.handoff, f"outline_{self.deck}.json"))
        self.ddir = os.path.abspath(a.diagram_dir) if a.diagram_dir else os.path.join(self.cd, "_archive", "build", f"diagrams_{self.deck}")
        L = dict(self.c.get("layout") or {})
        L.update(((decks.get(self.deck) or {}).get("layout")) or {})
        self.default_style = L.get("flow_style")
        self.sizes = self.c.get("sizes") or {}

    def abs_spec(self, rel):
        return rel if os.path.isabs(rel) else os.path.join(self.cd, rel)

    def style_of(self, fig, slide=None):
        return fig.get("style") or (slide or {}).get("flow_style") or self.default_style

    def find_flow(self, ref):
        """標題行 → (規格檔的絕對路徑, 圖名, 大綱的那一張)；找不到回 (None, 圖名, …)。"""
        path, _, name = ref.partition("#")
        if not name:
            path, name = "", ref
        name = name.strip()
        of = self.outline.figs.get(("flow", name))
        if path.strip():
            return self.abs_spec(path.strip()), name, of
        if of and of.get("spec"):
            return self.abs_spec(of["spec"]), name, of
        for wf in sorted(glob.glob(os.path.join(self.handoff, "sec*_written.md"))):
            for m in re.finditer(r"<!--\s*flow:\s*([^#｜|>]+)#\s*([^\s｜|>]+)", open(wf, encoding="utf-8").read()):
                if m.group(2).strip() == name:
                    return self.abs_spec(m.group(1).strip()), name, of
        hits = []
        for p in glob.glob(os.path.join(self.cd, "_archive", "build", "*.json")) + glob.glob(os.path.join(self.cd, "sources", "*.json")):
            try:
                if name in (load_json(p, {}).get("figures") or {}):
                    hits.append(p)
            except Exception:
                continue
        return (hits[0] if len(hits) == 1 else None), name, of

    def find_diagram(self, name, sec):
        """回傳 (規格, 來源檔或 None＝course.yaml, 要寫回的檔)。"""
        own = os.path.join(self.ddir, f"diagrams_sec{sec}.json") if sec else None
        cands = ([own] if own else []) + sorted(glob.glob(os.path.join(self.ddir, "diagrams_*.json")))
        for p in cands:
            if p and os.path.isfile(p):
                d = load_json(p, {})
                if name in d:
                    return d[name], p, p
        spec = (self.c.get("diagrams") or {}).get(name)
        if spec is not None:
            return copy.deepcopy(spec), None, own or os.path.join(self.ddir, f"diagrams_{self.deck}.json")
        return None, None, None


# ---------------- 填字 ----------------
def cmd_fill(a, X):
    rep = Report()
    files = a.cells or sorted(glob.glob(os.path.join(X.handoff, "sec*_cells*.md")))
    files = [f for f in files if os.path.isfile(f)]
    if not files:
        print(f"[RED] 沒有 cells 檔（{X.handoff}/sec<N>_cells.md）。這一節沒有流程圖或矩陣就不必有這個檔。")
        return 2
    stats = {"figures": 0, "filled": 0}
    seen_figs = set()
    flow_writes, dia_writes = {}, {}       # 規格檔 → {圖名: (slots, values)}
    for f in files:
        sec = sec_of_file(f, a.sec)
        for fg in parse_cells(f, rep, sec):
            stats["figures"] += 1
            kind = fg["kind"]
            if kind == "flow":
                spath, name, of = X.find_flow(fg["ref"])
                key = ("flow", name)
                fig = ((load_json(spath, {}) or {}).get("figures") or {}).get(name) if spath and os.path.isfile(spath) else None
                if fig is None:
                    rep.add("格式", sec, kind, name, "", "", f"找不到這張圖的規格（{os.path.relpath(spath, X.cd) if spath else '沒有寫規格檔'}）："
                            "標題行要照抄寫作單的那一行（## flow: <規格檔>#<圖名>）；整張圖沒有填。")
                    continue
                if fig.get("kind") == "stages":
                    rep.add("提醒", sec, kind, name, "", "", "辨證路徑（kind: stages）由我們放，不在這個做法裡；沒有填。")
                    continue
                slide = (of or {}).get("slide") or {}
                slots = flow_slots(fig, X.style_of(fig, slide), narrow=(slide.get("type") == "left"))
            else:
                name = fg["ref"].strip()
                key = ("diagram", name)
                of = X.outline.figs.get(key)
                spec, src, dest = X.find_diagram(name, sec or (of or {}).get("sec"))
                if spec is None:
                    rep.add("格式", sec, kind, name, "", "", f"找不到這個矩陣的規格（{os.path.relpath(X.ddir, X.cd)}/diagrams_*.json 與 course.yaml 都沒有）："
                            "標題行要照抄寫作單的那一行（## diagram: <名稱>）；整個矩陣沒有填。")
                    continue
                slide = (of or {}).get("slide") or {}
                slots = diagram_slots(spec, X.sizes)
            seen_figs.add(key)
            slug = slide.get("slug", "")
            by = {s["code"]: s for s in slots}
            oc = X.outline.cells(key)
            fixed = {c: e for c, e in (oc or {}).items() if e.get("text")}
            if oc is not None:
                expected = [c for c in oc if c not in fixed]
                unknown_in_outline = [c for c in oc if c not in by]
                if unknown_in_outline:
                    rep.add("提醒", sec, kind, name, slug, "", "大綱列了規格裡沒有的格子 " + "、".join(unknown_in_outline)
                            + "：規格的骨架和大綱不一致，先重跑 fill_cells.py --skeleton。")
            else:
                expected = [s["code"] for s in slots if is_ph(s["text"])]
            given, values = {}, {}
            for code, text, ln in fg["cells"]:
                if code in given:
                    rep.add("格式", sec, kind, name, slug, code, f"這一格寫了兩次（第 {given[code]}、{ln} 行），用最後一次；請只留一行。")
                given[code] = ln
                if code in fixed:
                    rep.add("多", sec, kind, name, slug, code, f"這一格的字是我們定好的（「{fixed[code]['text']}」），不必寫；這一行沒有填進去。")
                    continue
                if code not in by:
                    m = re.fullmatch(r"N(\d+)→N(\d+)", code)
                    allc = "、".join(s["code"] for s in slots if s["code"] not in fixed)
                    if kind == "flow" and m and int(m.group(2)) == int(m.group(1)) + 1:
                        msg = "這一支箭頭在寫作單裡沒有要寫字（箭頭上不放膠囊）；請拿掉這一行，覺得要加寫在回條，由我們改圖的結構。"
                    else:
                        msg = f"這張圖沒有這一格（要寫的格子是 {allc}）；請拿掉這一行。覺得要多一格或換排法，寫在回條，由我們改圖的結構。"
                    rep.add("多", sec, kind, name, slug, code, msg)
                    continue
                if not text.strip():
                    continue
                entry = (oc or {}).get(code)
                if check_text(rep, sec, kind, name, slug, by[code], entry, text):
                    values[code] = text
            for code in expected:
                if code not in values and code in by and not any(it[0] == "格式" and it[5] == code and it[3] == name for it in rep.items):
                    e = (oc or {}).get(code) or {}
                    what = e.get("what")
                    rep.add("缺", sec, kind, name, slug, code,
                            "缺這一格的字。" + (f"這一格要講：{what}；" if what else "") + f"上限 {cap_text(by[code], e)}。請照寫作單補上，一格一句完整的話。")
            stats["filled"] += len(values)
            if kind == "flow":
                flow_writes.setdefault(spath, {})[name] = values
            else:
                dia_writes.setdefault(dest, {})[name] = (values, src)
    # 大綱有、cells 檔沒有的圖（只看 cells 檔所屬的那幾節）
    secs = {sec_of_file(f, a.sec) for f in files}
    for key, f in X.outline.figs.items():
        if X.outline.cells(key) and f["sec"] in secs and key not in seen_figs:
            need = [c for c, e in X.outline.cells(key).items() if not e.get("text")]
            if need:
                rep.add("缺", f["sec"], f["kind"], f["name"], f["slide"].get("slug", ""), "",
                        f"這一節的 cells 檔沒有這張圖（寫作單列了 {len(need)} 個格子：{'、'.join(need)}）。請照寫作單的標題行補上整節。")
    written = []
    if a.write:
        for spath, figs in flow_writes.items():
            if not any(figs.values()):
                continue
            if not under_archive(X.cd, spath):
                rep.add("格式", None, "flow", os.path.relpath(spath, X.cd), "", "",
                        "規格檔不在 _archive/ 底下，沒有寫（交給另一個引擎寫字的流程圖，規格放 _archive/build/flow_<deck>_sec<N>.json；sources/ 裡的是沿用的圖）。")
                continue
            with locked(spath):
                data = load_json(spath, {"figures": {}})
                for name, values in figs.items():
                    fig = (data.get("figures") or {}).get(name)
                    if fig is None:
                        continue
                    of = X.outline.figs.get(("flow", name)) or {}
                    slide = of.get("slide") or {}
                    by = {s["code"]: s for s in flow_slots(fig, X.style_of(fig, slide), narrow=(slide.get("type") == "left"))}
                    for code, text in values.items():
                        if code in by:
                            flow_set(fig, by[code], text)
                write_json(spath, data)
            written.append(spath)
        for dest, figs in dia_writes.items():
            if not any(v for v, _ in figs.values()):
                continue
            if not under_archive(X.cd, dest):
                rep.add("格式", None, "diagram", os.path.relpath(dest, X.cd), "", "", "矩陣規格檔不在 _archive/ 底下，沒有寫。")
                continue
            with locked(dest):
                data = load_json(dest, {}) or {}
                for name, (values, src) in figs.items():
                    spec = data.get(name)
                    if spec is None:
                        spec = copy.deepcopy((load_json(src, {}) or {}).get(name) if src else (X.c.get("diagrams") or {}).get(name))
                    if spec is None:
                        continue
                    by = {s["code"]: s for s in diagram_slots(spec, X.sizes)}
                    for code, text in values.items():
                        if code in by:
                            diagram_set(spec, by[code], text)
                    data[name] = spec
                write_json(dest, data)
            written.append(dest)
    for it in rep.items:
        if not (a.quiet and it[0] == "提醒"):
            print(rep.line(it))
    if a.md:
        rep.write_md(a.md, "流程圖與矩陣的格子：" + "、".join(os.path.basename(f) for f in files),
                     "fill_cells.py 產生。【缺】【多】【太長】【格式】可以直接貼進退件；【提醒】是給我們看的。太長的格子請它改成一句比較短但完整的話，"
                     "不要削成半句；真的放不放得下以 dry_build.py 量到的為準。")
    for p in written:
        print(f"已寫 {os.path.relpath(p, X.cd)}")
    if not a.write:
        print("（只檢查，沒有寫檔；加 --write 才把字填進規格）")
    summ = {"figures": stats["figures"], "filled": stats["filled"], "missing": rep.count("缺"), "extra": rep.count("多"),
            "too_long": rep.count("太長"), "format": rep.count("格式"), "written": [os.path.relpath(p, X.cd) for p in written]}
    print(json.dumps(summ, ensure_ascii=False))
    return 1 if rep.bad() else 0


# ---------------- 骨架 ----------------
CODE_NODE = re.compile(r"N(\d+)([a-z]?)")
CODE_ARROW = re.compile(r"N(\d+)→N(\d+)([a-z]?)")


def flow_from_codes(codes, style, opts, issues):
    """大綱的代號 → 規格（字都是佔位的字）。issues 收結構上的問題（給人讀的句子）。"""
    nodes, arrows, loop, source = {}, {}, None, False
    for c in codes:
        if c == "S":
            source = True
            continue
        m = CODE_NODE.fullmatch(c)
        if m:
            nodes.setdefault(int(m.group(1)), []).append(m.group(2))
            continue
        m = CODE_ARROW.fullmatch(c)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if b == a + 1:
                arrows.setdefault(a, []).append((m.group(3), c))
            elif b == 1 and a > 1 and not m.group(3):
                loop = c
            else:
                issues.append(f"{c}：箭頭只能接下一格（例 N2→N3），或循環圖由最後一格接回第一格（N<最後>→N1）")
            continue
        issues.append(f"{c}：看不懂的代號（流程圖用 N1、N1a、N1→N2、N<最後>→N1、S）")
    if not nodes:
        issues.append("沒有任何節點（N1…）")
        return None
    K = max(nodes)
    miss = [k for k in range(1, K + 1) if k not in nodes]
    if miss:
        issues.append("節點要從 N1 連續編到 N%d，少了 %s" % (K, "、".join(f"N{k}" for k in miss)))
    items = []
    for k in range(1, K + 1):
        letters = sorted(x for x in nodes.get(k, [""]) if x)
        if letters:
            if letters != [chr(97 + i) for i in range(len(letters))]:
                issues.append(f"N{k} 的小格要從 a 連續編（現在是 {'、'.join(letters)}）")
            if "" in nodes.get(k, []):
                issues.append(f"N{k} 同時有整格與小格（N{k} 與 N{k}a），只能選一種")
            items.append({"node": [ph(f"N{k}{x}") for x in letters]})
        else:
            items.append({"node": [ph(f"N{k}")]})
        if k < K:
            arr = sorted(arrows.get(k, []))
            if any(x for x, _ in arr):
                items.append({"arrow": [[ph(code)] for _, code in arr]})
            elif arr:
                items.append({"arrow": [[ph(arr[0][1])]]})
            else:
                items.append({"arrow": []})
    fig = {"style": style} if style else {}
    for k2, v in (opts or {}).items():
        fig[k2] = v
    fig["items"] = items
    if loop:
        fig["loop"] = [ph(loop)]
    if source:
        fig["source"] = [ph("S")]
    # 排法和結構對不對得上（對不上 flow_shapes.py 會退回 stack）
    multi = [k for k in range(1, K + 1) if any(nodes.get(k, []))]
    carry = int((opts or {}).get("carry", 0) or 0)
    want = {
        "merge": lambda: K - carry == 2 and multi == [1 + carry],
        "fork": lambda: K == 2 and multi == [2],
        "diamond": lambda: K == 3 and multi == [2] and len(nodes[2]) == 2 and len(arrows.get(1, [])) == 2,
        "sieve": lambda: K == 2 and multi == [1] and len(nodes[1]) == 2 and source,
        "steps": lambda: K == 2 + carry and not multi,
    }
    if style in want and not want[style]():
        hint = {"merge": "兩個節點、第一個（承上頁之後）分成 N1a、N1b…", "fork": "兩個節點、第二個分成 N2a、N2b…",
                "diamond": "三個節點、中間分成 N2a、N2b，箭頭 N1→N2a、N1→N2b", "sieve": "兩個節點、第一個分成 N1a、N1b（兩道關卡），加 S（來源）",
                "steps": "剛好兩個節點（carry 時三個），不分小格"}[style]
        issues.append(f"排法 {style} 的結構是：{hint}；現在的代號對不上，產檔時會退回 stack")
    if style not in want and multi:
        issues.append(f"排法 {style or '（沒寫）'} 不畫並排的小格；{'、'.join(f'N{k}' for k in multi)} 不要分 a、b")
    if loop and style != "cycle":
        issues.append(f"{loop} 是回頭的箭頭，只有排法 cycle 會畫")
    if source and style != "sieve":
        issues.append("S（來源）只有排法 sieve 會畫")
    return fig


def diagram_from_codes(codes, fixed, opts, issues):
    rows_n, nodes_n, cells = 0, 0, set()
    for c in codes:
        m = re.fullmatch(r"R(\d+)N(\d+)", c) or re.fullmatch(r"R(\d+)", c) or re.fullmatch(r"N(\d+)", c)
        if not m:
            issues.append(f"{c}：看不懂的代號（矩陣用 N1 項目、R1 面向、R1N2 格子）")
            continue
        if c.startswith("R") and "N" in c:
            i, j = map(int, re.findall(r"\d+", c))
            rows_n, nodes_n = max(rows_n, i), max(nodes_n, j)
            cells.add(c)
        elif c.startswith("R"):
            rows_n = max(rows_n, int(c[1:]))
        else:
            nodes_n = max(nodes_n, int(c[1:]))
    if not nodes_n:
        issues.append("沒有任何項目（N1…）")
        return None
    for j in range(1, nodes_n + 1):
        if f"N{j}" not in codes:
            issues.append(f"N{j}（第 {j} 個項目的名字）沒有列在 cells：我們定的寫 text，請它寫的也要列")
    for i in range(1, rows_n + 1):
        if f"R{i}" not in codes:
            issues.append(f"R{i}（第 {i} 列的面向）沒有列在 cells：我們定的寫 text，請它寫的也要列")
    if len(cells) > 6:
        issues.append(f"格子有 {len(cells)} 格：矩陣最多六格（硬規則 23），多的拆成兩張或改成表格")
    opts = dict(opts or {})
    node_groups = opts.pop("node_groups", None)
    groups = opts.pop("groups", None) or {f"g{j}": {"main": PALETTE[(j - 1) % len(PALETTE)], "light": "FFFFFF"} for j in range(1, nodes_n + 1)}
    for g in groups.values():
        if isinstance(g, dict) and str(g.get("light", "FFFFFF")).upper() != "FFFFFF":
            issues.append("矩陣用白底細框：groups 的 light 一律 FFFFFF（硬規則 21、23）")
            break
    gnames = list(groups)
    spec = {"orient": "cols"}
    spec.update(opts)
    spec["groups"] = groups
    spec["nodes"] = [{"label": ph(f"N{j}"), "group": (node_groups[j - 1] if node_groups and j - 1 < len(node_groups) else gnames[(j - 1) % len(gnames)])}
                     for j in range(1, nodes_n + 1)]
    spec["rows"] = [{"name": ph(f"R{i}"), "cells": [ph(f"R{i}N{j}") if f"R{i}N{j}" in cells else "" for j in range(1, nodes_n + 1)]}
                    for i in range(1, rows_n + 1)]
    return spec


def has_their_text(slots, fixed):
    return any(not is_ph(s["text"]) and s["code"] not in fixed and str(s["text"]).strip() for s in slots)


def cmd_skeleton(a, X):
    if not X.outline.ok:
        print(f"[RED] 讀不到講述大綱 {X.outline.path}（--outline 指定）")
        return 2
    rep = Report()
    plan_flow, plan_dia = {}, {}            # 規格檔 → {圖名: (規格, 動作)}
    created = updated = 0
    for key in X.outline.order:
        f = X.outline.figs[key]
        oc = X.outline.cells(key)
        if oc is None:
            continue
        slide, sec, name = f["slide"], f["sec"], f["name"]
        slug = slide.get("slug", "")
        codes = list(oc)
        fixed = {c: e for c, e in oc.items() if e.get("text")}
        issues = []
        if f["kind"] == "flow":
            style = slide.get("flow_style") or X.default_style
            if style and style not in FLOW_STYLES:
                issues.append(f"排法 {style} 不認得（{'、'.join(FLOW_STYLES)}）")
            if not f.get("spec") or not f["spec"].lower().endswith(".json"):
                rep.add("格式", sec, "flow", name, slug, "", "大綱的 flow 要寫「<規格檔.json>#<圖名>」（建議 _archive/build/flow_<deck>_sec<N>.json）。")
                continue
            spath = X.abs_spec(f["spec"])
            if not under_archive(X.cd, spath):
                rep.add("格式", sec, "flow", name, slug, "", f"規格檔 {f['spec']} 不在 _archive/ 底下：交給另一個引擎寫字的流程圖放 _archive/build/flow_<deck>_sec<N>.json"
                        "（sources/ 裡的是沿用的圖，字不給它寫，大綱那一張不要寫 cells）。")
                continue
            new = flow_from_codes(codes, style, slide.get("flow_opts"), issues)
            for msg in issues:
                rep.add("格式", sec, "flow", name, slug, "", msg)
            if new is None:
                continue
            nslots = flow_slots(new, style, narrow=(slide.get("type") == "left"))
            nby = {s["code"]: s for s in nslots}
            bad = [c for c in codes if c not in nby]
            for c in bad:
                rep.add("格式", sec, "flow", name, slug, c, "這個代號在這種排法裡畫不出來（看上一條）。")
            if issues or bad:
                rep.add("提醒", sec, "flow", name, slug, "", "結構有問題，這張圖沒有做骨架：先改大綱那一張的 cells 或 flow_style 再跑。")
                continue
            for c, e in fixed.items():
                if c in nby:
                    flow_set(new, nby[c], norm_text(e["text"]))
            cur_all = plan_flow.get(spath) or load_json(spath, {"slot_w": 9.0, "figures": {}})
            old = (cur_all.get("figures") or {}).get(name)
            if old is None:
                action = "新增"
            else:
                oslots = flow_slots(old, X.style_of(old, slide), narrow=(slide.get("type") == "left"))
                same = [s["code"] for s in oslots] == [s["code"] for s in nslots]
                if same:
                    keep = copy.deepcopy(old)
                    if style:
                        keep["style"] = style
                    keep.update(slide.get("flow_opts") or {})
                    kby = {s["code"]: s for s in flow_slots(keep, X.style_of(keep, slide), narrow=(slide.get("type") == "left"))}
                    for c, e in fixed.items():
                        if c in kby:
                            flow_set(keep, kby[c], norm_text(e["text"]))
                    keep["items"] = keep.pop("items")
                    new, action = keep, "更新排法與我們定的字"
                elif has_their_text(oslots, fixed) and not a.force:
                    rep.add("格式", sec, "flow", name, slug, "", "大綱的格子和規格現在的結構不同，而規格裡已經有另一個引擎的字：沒有重做（確定要重做加 --force；它的字要重寫）。")
                    continue
                else:
                    action = "重做（結構變了）"
            cur_all.setdefault("figures", {})[name] = new
            plan_flow[spath] = cur_all
        else:
            dest = os.path.join(X.ddir, f"diagrams_sec{sec}.json" if sec else f"diagrams_{X.deck}.json")
            if not name.startswith(f"{X.deck}_"):
                rep.add("提醒", sec, "diagram", name, slug, "", f"矩陣的名稱建議用 {X.deck}_ 開頭（merge_diagrams.py --deck {X.deck} 只併這個前綴的）。")
            new = diagram_from_codes(codes, fixed, slide.get("diagram_opts"), issues)
            for msg in issues:
                rep.add("格式", sec, "diagram", name, slug, "", msg)
            if new is None:
                continue
            if issues:
                rep.add("提醒", sec, "diagram", name, slug, "", "結構有問題，這個矩陣沒有做骨架：先改大綱那一張的 cells 再跑。")
                continue
            nby = {s["code"]: s for s in diagram_slots(new, X.sizes)}
            for c, e in fixed.items():
                if c in nby:
                    diagram_set(new, nby[c], norm_text(e["text"]))
            cur_all = plan_dia.get(dest) or load_json(dest, {}) or {}
            old = cur_all.get(name)
            if old is None:
                action = "新增"
            else:
                oslots = diagram_slots(old, X.sizes)
                if [s["code"] for s in oslots] == [s["code"] for s in diagram_slots(new, X.sizes)]:
                    keep = copy.deepcopy(old)
                    for k2, v in (slide.get("diagram_opts") or {}).items():
                        if k2 != "node_groups":
                            keep[k2] = v
                    kby = {s["code"]: s for s in diagram_slots(keep, X.sizes)}
                    for c, e in fixed.items():
                        if c in kby:
                            diagram_set(keep, kby[c], norm_text(e["text"]))
                    new, action = keep, "更新設定與我們定的字"
                elif has_their_text(oslots, fixed) and not a.force:
                    rep.add("格式", sec, "diagram", name, slug, "", "大綱的格子和規格現在的結構不同，而規格裡已經有另一個引擎的字：沒有重做（確定要重做加 --force）。")
                    continue
                else:
                    action = "重做（結構變了）"
            cur_all[name] = new
            plan_dia[dest] = cur_all
        created += action == "新增"
        updated += action != "新增"
        rep.add("提醒", sec, f["kind"], name, slug, "", f"{action}（{len([c for c in codes if c not in fixed])} 格給另一個引擎寫、{len(fixed)} 格我們定）")
    # 相鄰兩張流程圖不要同一種排法（同一個流程拆兩頁、第二頁 carry 的除外；硬規則 22）
    prev = None
    for key in X.outline.order:
        f = X.outline.figs[key]
        if f["kind"] != "flow":
            continue
        st = f["slide"].get("flow_style") or X.default_style
        carry = int((f["slide"].get("flow_opts") or {}).get("carry", 0) or 0)
        if prev and st and st == prev[1] and not carry:
            rep.add("提醒", f["sec"], "flow", f["name"], f["slide"].get("slug", ""), "",
                    f"和前一張流程圖（{prev[0]}）都是 {st}：相鄰兩張流程圖要換一種排法（硬規則 22；同一個流程拆成兩頁、第二頁寫 carry 的才用同一種）。")
        prev = (f["name"], st)
    if a.write:
        for spath, data in plan_flow.items():
            with locked(spath):
                disk = load_json(spath, {"slot_w": 9.0, "figures": {}})
                disk.setdefault("figures", {}).update(data.get("figures") or {})
                write_json(spath, disk)
            print(f"已寫 {os.path.relpath(spath, X.cd)}")
        for dest, data in plan_dia.items():
            with locked(dest):
                disk = load_json(dest, {}) or {}
                disk.update(data)
                write_json(dest, disk)
            print(f"已寫 {os.path.relpath(dest, X.cd)}")
    for it in rep.items:
        if not (a.quiet and it[0] == "提醒"):
            print(rep.line(it))
    if a.md:
        rep.write_md(a.md, f"規格的骨架：{X.deck}", "fill_cells.py --skeleton 產生（給我們看的；【格式】要先改大綱的 cells 再重跑）。")
    if not a.write:
        print("（只檢查，沒有寫檔；加 --write 才寫骨架）")
    print(json.dumps({"created": created, "updated": updated, "format": rep.count("格式"),
                      "flow_files": [os.path.relpath(p, X.cd) for p in plan_flow], "diagram_files": [os.path.relpath(p, X.cd) for p in plan_dia]},
                     ensure_ascii=False))
    return 1 if rep.count("格式") else 0


# ---------------- 寫作單那一欄 ----------------
def cmd_codes(a, X):
    if not X.outline.ok:
        print(f"[RED] 讀不到講述大綱 {X.outline.path}（--outline 指定）")
        return 2
    L = []
    for key in X.outline.order:
        f = X.outline.figs[key]
        oc = X.outline.cells(key)
        if oc is None or (a.sec and f["sec"] != int(a.sec)):
            continue
        slide = f["slide"]
        style = slide.get("flow_style") or X.default_style
        if f["kind"] == "flow":
            fig = ((load_json(X.abs_spec(f["spec"]), {}) or {}).get("figures") or {}).get(f["name"]) if f.get("spec") else None
            if fig is None:
                tmp = []
                fig = flow_from_codes(list(oc), style, slide.get("flow_opts"), tmp) or {"items": []}
            by = {s["code"]: s for s in flow_slots(fig, X.style_of(fig, slide), narrow=(slide.get("type") == "left"))}
            head = f"## flow: {f['spec']}#{f['name']}"
            how = f"排法 `{X.style_of(fig, slide) or '（課程預設）'}`" + ("；第一格是承上頁（上一頁的最後一格）" if (slide.get("flow_opts") or {}).get("carry") else "")
        else:
            spec, _, _ = X.find_diagram(f["name"], f["sec"])
            if spec is None:
                spec = diagram_from_codes(list(oc), {}, slide.get("diagram_opts"), []) or {"nodes": [], "rows": []}
            by = {s["code"]: s for s in diagram_slots(spec, X.sizes)}
            head = f"## diagram: {f['name']}"
            how = "N＝項目、R＝面向、R<i>N<j>＝第 i 列第 j 個項目那一格"
        L += [f"### 張 `{slide.get('slug', '')}`（第 {f['sec'] or '?'} 節）", "",
              "- **流程圖或矩陣的格子**：（字寫在 `sec{0}_cells.md`；標題行照抄，一格一行「- 代號：字」，格子裡換行寫 ⏎）".format(f["sec"] or "<N>"),
              f"  - 標題行：`{head}`",
              f"  - {how}（結構與排法是我們定的，不改；覺得該換寫在回條）", "",
              "  | 代號 | 這一格講哪一件事 | 上限 |", "  |---|---|---|"]
        for c, e in oc.items():
            s = by.get(c)
            cap = cap_text(s, e) if s else "（規格裡沒有這一格：先重跑 --skeleton）"
            if e.get("text"):
                L.append(f"  | {c} | 已定，不必寫：「{e['text']}」 | |")
            else:
                L.append(f"  | {c} | {e.get('what') or '（大綱沒寫）'} | {cap} |")
        L.append("")
    out = "\n".join(L) if L else "（大綱裡沒有寫了 cells 的流程圖或矩陣張）"
    if a.md:
        with open(a.md, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(out + "\n")
        print(f"寫了 {a.md}")
    else:
        print(out)
    return 0


def main():
    ap = argparse.ArgumentParser(description="流程圖與矩陣格子裡的字：cells 檔 → 規格（另有 --skeleton 做骨架、--codes 印寫作單那一欄）")
    ap.add_argument("--course", required=True)
    ap.add_argument("--deck")
    ap.add_argument("--handoff", help="交接資料夾（預設 <課>/_archive/gemini_handoff/<deck>）")
    ap.add_argument("--outline", help="講述大綱 JSON（預設 <交接資料夾>/outline_<deck>.json）")
    ap.add_argument("--cells", nargs="+", help="cells 檔（預設交接資料夾的 sec*_cells.md）")
    ap.add_argument("--sec", help="節號（cells 檔名不是 sec<N>_cells… 時；--codes 只印這一節）")
    ap.add_argument("--diagram-dir", help="矩陣規格的資料夾（預設 <課>/_archive/build/diagrams_<deck>）")
    ap.add_argument("--skeleton", action="store_true", help="照大綱做規格的骨架")
    ap.add_argument("--codes", action="store_true", help="印寫作單「流程圖或矩陣的格子」那一欄")
    ap.add_argument("--force", action="store_true", help="--skeleton：結構變了也重做（會蓋掉它已經寫的字）")
    ap.add_argument("--md", help="另寫一份 markdown（退件用的報告，或 --codes 的輸出）")
    ap.add_argument("--write", action="store_true", help="真的寫檔（預設只檢查）")
    ap.add_argument("--quiet", action="store_true", help="不印【提醒】")
    a = ap.parse_args()
    X = Ctx(a)
    if a.skeleton:
        return cmd_skeleton(a, X)
    if a.codes:
        return cmd_codes(a, X)
    return cmd_fill(a, X)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

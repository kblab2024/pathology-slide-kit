# -*- coding: utf-8 -*-
"""量行數：照 gen_pptx 的量字公式，估每一張的字會排成幾行、要多高、放不放得下。

check_deck.py、check_written.py 共用；撰寫、修訂的人（或另一個引擎交回的句子）也可以單獨跑。
2026-12-09 從腎臟二大修時臨時寫的 tbl_lines.py、bul_lines.py（uro-kidney-b2 `_archive/build/`）整理進 kit。
那一次的教訓：代理只看字數，寫的字放進版面才知道放不下（示意圖頁的說明句寫成三行、表格超出頁面），
主 session 事後修版面還要動查核過的句子；字數過關不等於放得下，放不下也不該削字，要拆張或把主題移出去。

用法：
  python fit_lines.py --course <course> --deck <deck> [--slug <slug> …]        量組裝好的這一講（素材池＋選單）
  python fit_lines.py --course <course> [--deck <deck>] --pool <批檔.md> …     量素材池格式的批檔（例：_archive/written/w_*.md）
  每張印：標題幾行；條列／說明句／表格每一條（每一列）幾行、共幾行、這個版面最多約幾行、要幾吋、可用幾吋；放不下的標「放不下」。

量法（都呼叫 gen_pptx 的函式：n_lines、line_h、bullets_need 的寫法、TABLE_LINE_K、BULLET_W_K、_fig_fit_w、tbl_opts、_stack_first）：
  - 版面設定照 gen_pptx.build_pptx：course.yaml 的 sizes／layout／design，加上 decks.<deck>.layout／design 的覆寫（所以要給 deck）。
  - left 有圖：文字欄寬照 L_left 的找法（47% 起，放不下加寬到 65%；left_min_frac、<!-- left_frac -->、layout.left_fit_image 都照算）。
  - left 無圖、stats 的一般條列：全寬、body_noimg。
  - flash／pair／robbins：標題下的說明句全寬、lead 字級；行數上限 LINE_CAPS：有標籤（<!-- labels: -->）的 flash 最多 2 行（RED），
    其他最多 3 行（WARN；講法與寫法規格：一到兩個完整的句子，最多用到三行）。line_budget.py 給寫作單的上限用同一組數字。
  - table3：表格上的說明句、欄寬（col_w 或照字數分）、字級從 table 試到 table_min，每列的高＝最多那一格的行數×行高×TABLE_LINE_K＋列距。
  - big：照 L_big 的兩種排法（圖在上、句子在圖下的那一種要先放圖才知道高度，只報行數）。
  - 框架圖（diagram）、流程圖、國考題、封面、分隔張不在這裡量：gen_pptx 產檔時自己量，寫進 _layout.json，check_deck 會讀。
  「放不下」的判準和 check_deck 讀 _layout.json 時相同：表格估算超出就算（RED）；其他版型超出 15% 以上 RED、15% 以內 WARN
  （其他版型的估算本來就偏保守，例：BULLET_W_K）。這支和 gen_pptx 算的不一樣時，check_deck 會提醒（程式要同步）。
"""
import argparse
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_pptx as gp  # noqa: E402
from common import Course, _expand, bullet_level, build_deck, load_course, parse_pool, strip_markup  # noqa: E402

G = gp.G
# 圖上方說明句的行數上限。有標籤的示意圖頁最多 2 行（2026-12-03 腎臟二大修：說明句多一行，圖就小一號，24pt 的原生標籤
# 不跟著縮，就互壓或壓到圖）；其他 flash／pair／robbins 最多 3 行（講法與寫法規格 2026-12-03：一到兩個完整的句子，最多用到三行）。
LINE_CAPS = {"flash_labels": 2, "flash_plain": 3}
CAP_WHY = {"flash_labels": ("RED", "有標籤的示意圖頁，說明句最多 2 行（多一行圖就小一號，24pt 的標籤不跟著縮，會互壓或壓到圖）"),
           "flash_plain": ("WARN", "圖上方的說明句最多 3 行（一到兩個完整的句子；再多圖就太小，該拆張或改成有圖的條列張）")}
TOL = 1.15          # 表格以外的版型，估算超出 15% 以上才算 RED（同 check_deck 讀 _layout.json 的判準）


def setup(course, deck=None):
    """同 gen_pptx.build_pptx 開頭：課程的版面設定，加上 decks.<deck>.layout／design 的覆寫。"""
    gp.setup(course)
    dk = course.deck(deck) if (deck and deck in course.get("decks", {})) else {}
    if isinstance(dk.get("layout"), dict):
        G.L = {**G.L, **dk["layout"]}
        G.BL = float(G.L.get("body_line", 1.2))
        G.LL = float(G.L.get("lead_line", G.BL))
        G.TLP = G.L.get("table_lead_pt")
    if isinstance(dk.get("design"), dict):
        G.D = {**G.D, **dk["design"]}
    if dk.get("background"):
        G.BG = str(dk["background"])


def _src_h(s):
    srcs = s.get("src") or []
    return (gp.n_lines("資料來源：" + "；".join(srcs), G.S["credit"], G.SW - 2 * G.M) * 0.25 + 0.05) if srcs else 0.0


def title_info(s):
    """同 gen_pptx.content_title：標題幾行、用幾 pt、標題下面的起點 y0。"""
    t = s["title"]
    w = G.SW - 2 * G.M - 0.26
    size = G.S["title"]
    lines = gp.n_lines(t, size, w - gp.TITLE_MARGIN, bold=True)
    if lines > 2:
        size = G.S["title_small"]
        lines = gp.n_lines(t, size, w - gp.TITLE_MARGIN, bold=True)
    h = lines * gp.line_h(size, 1.1)
    y0 = 0.30 + h + (0.31 if G.D.get("title_rule") else 0.30)
    return {"lines": lines, "pt": size, "y0": y0}


def _part(what, items, pt, width, need, avail, gap, line_in, extra=None):
    """items：[(第幾句的名稱, 文字, 行數)]。cap＝照現在的條數，這個框最多約幾行。"""
    total = sum(n for _, _, n in items)
    cap = max(0, math.floor((avail + 0.05 - gap * len(items)) / line_in + 1e-9)) if (avail is not None and line_in) else None
    p = {"what": what, "items": items, "lines": total, "cap": cap, "pt": pt, "width_in": round(width, 2),
         "need_in": round(need, 2), "avail_in": (round(avail, 2) if avail is not None else None),
         "overflow": (avail is not None and need > avail + 0.05)}
    if extra:
        p.update(extra)
    return p


def _bullets(what, bullets, x_w, avail, size, label="條列"):
    """同 gen_pptx.render_bullets 的量法：每條 n_lines × 行高 ＋ 8pt 段距，欄寬扣縮排再乘 BULLET_W_K。"""
    items, need = [], 0.0
    lh = gp.line_h(size, G.BL)
    for k, b in enumerate(bullets, 1):
        lvl, text = bullet_level(b)
        n = gp.n_lines(text, size, (x_w - (0.32 + 0.38 * lvl)) * gp.BULLET_W_K)
        need += n * lh + 8 / 72.0
        items.append((f"{label}第 {k} 句", text, n))
    return _part(what, items, size, x_w, need, avail, 8 / 72.0, lh)


def left_text_w(s, avail):
    """同 gen_pptx.L_left（有圖、有條列）：文字欄寬（吋）。"""
    lo = float((G.course.get("layout") or {}).get("left_min_frac", 0.47))
    fracs = [f for f in (0.30, 0.35, 0.40, 0.45) if f >= lo and f < 0.47] + [0.47, 0.52, 0.57, 0.62, 0.65]
    if s.get("left_frac"):
        lo = min(0.65, max(0.30, float(s["left_frac"])))
        fracs = [lo] + [f for f in (0.52, 0.57, 0.62, 0.65) if f > lo]
    tw = (G.SW - 2 * G.M) * 0.47
    for frac in fracs:
        tw = (G.SW - 2 * G.M) * frac
        if frac < 0.47 and any(gp.n_lines("• " + bullet_level(b)[1], G.S["body"],
                                          (tw - (0.32 + 0.38 * bullet_level(b)[0]) - 0.35) * gp.BULLET_W_K) > 1
                               for b in s["bullets"]):
            continue
        if gp.bullets_need(s["bullets"], G.S["body"], tw) <= avail:
            break
    if (G.course.get("layout") or {}).get("left_fit_image"):
        col = G.SW - 2 * G.M - tw - 0.40
        dw = gp._fig_fit_w(s, col, avail - 0.15)
        if dw is not None and dw < col - 0.5:
            tw = max(tw, G.SW - 2 * G.M - 0.40 - max(dw + 0.30, 4.6))
    return tw


def _left(s, y0):
    avail = G.SH - y0 - 0.45 - _src_h(s)
    if not gp.has_fig(s):
        return [_bullets("條列", s["bullets"], G.SW - 2 * G.M - 0.2, avail, G.S["body_noimg"])] if s["bullets"] else []
    if not s["bullets"]:
        return []
    return [_bullets("條列", s["bullets"], left_text_w(s, avail), avail, G.S["body"])]


def _lead_items(s, size, w, line, gap, lines_max=None):
    items, need = [], 0.0
    for k, b in enumerate(s["bullets"] if lines_max is None else s["bullets"][:lines_max], 1):
        t = bullet_level(b)[1]
        n = gp.n_lines(t, size, w)
        need += n * gp.line_h(size, line) + gap
        items.append((f"說明句第 {k} 句", t, n))
    return items, need


def _lead_part(s, y0, avail_y, what="說明句"):
    """同 gen_pptx._lead：標題下的說明句；need＝圖區的起點 y、avail＝note_fit 用的界線（和 gen_pptx 一樣）。"""
    w = G.SW - 2 * G.M - 0.26
    items, need = _lead_items(s, G.S["lead"], w, G.LL, 4 / 72.0)
    y = y0 + need + (0.12 if need else 0)
    p = _part(what, items, G.S["lead"], w, y, avail_y, 4 / 72.0, gp.line_h(G.S["lead"], G.LL))
    # cap 以「說明句從 y0 起算、到界線為止」換算
    if avail_y is not None:
        p["cap"] = max(0, math.floor((avail_y - y0 - 0.12 + 0.05 - 4 / 72.0 * max(1, len(items)))
                                     / gp.line_h(G.S["lead"], G.LL) + 1e-9))
    return p


def _cap(p, kind):
    p["line_cap_kind"] = kind
    p["line_cap"] = LINE_CAPS[kind]
    p["line_cap_level"], p["line_cap_why"] = CAP_WHY[kind]
    return p


def _flash(s, y0):
    fig = gp.has_fig(s)
    p = _lead_part(s, y0, G.SH - 2.0 if fig else G.SH - 0.4)
    return [_cap(p, "flash_labels" if s.get("labels") else "flash_plain")] if p["items"] else []


def _pair(s, y0):
    p = _lead_part(s, y0, G.SH - 2.2)
    return [_cap(p, "flash_plain")] if p["items"] else []


def _robbins(s, y0):
    p = _lead_part(s, y0, None)      # gen_pptx 的 robbins 版型不量溢出，這裡只報行數
    return [_cap(p, "flash_plain")] if p["items"] else []


def _big(s):
    w = G.SW - 2 * G.M - 0.26
    imgs = gp.real_imgs(s)
    lh = gp.line_h(G.S["big"], 1.15)
    if not s["title"].strip() and s["bullets"] and (not imgs or s.get("order") == "img-first"):
        items, need = _lead_items(s, G.S["big"], w, 1.15, 10 / 72.0, lines_max=3)
        items = [(k.replace("說明句", "大字"), t, n) for k, t, n in items]
        if imgs:     # 圖在上、句子在圖下：要先放圖才知道句子從哪裡起，只報行數
            return [_part("圖下說明句", items, G.S["big"], w, need, None, 10 / 72.0, lh)]
        return [_part("大字", items, G.S["big"], w, need, G.SH - 0.6, 10 / 72.0, lh)]
    y0 = title_info(s)["y0"] if s["title"].strip() else 0.8
    items, need = _lead_items(s, G.S["big"], w, 1.15, 10 / 72.0, lines_max=3)
    items = [(k.replace("說明句", "大字"), t, n) for k, t, n in items]
    y = y0 + 0.1 + need + 0.15
    avail = G.SH - (2.0 if gp.has_fig(s) else 0.4)
    p = _part("大字", items, G.S["big"], w, y, avail, 10 / 72.0, lh)
    p["cap"] = max(0, math.floor((avail - y0 - 0.25 + 0.05 - 10 / 72.0 * max(1, len(items))) / lh + 1e-9))
    return [p] if items else []


def table_plan(s, y0):
    """同 gen_pptx.L_table3 的量法。回傳 (說明句的 part 或 None, 表格的 part)。"""
    tbl = s.get("table") or []
    opt = gp.tbl_opts(s)
    style = G.L.get("table_style") or opt.get("style", "band")
    lead = None
    if s["bullets"]:
        lw = G.SW - 2 * G.M - 0.26
        tlp = G.TLP or G.S["lead"]
        items, need = _lead_items(s, tlp, lw, G.LL, 4 / 72.0)
        lead = _part("表格上的說明句", items, tlp, lw, need, None, 4 / 72.0, gp.line_h(tlp, G.LL))
        y0 += need + 0.1
    ncol = len(tbl[0])
    rows = [(r + [""] * ncol)[:ncol] for r in tbl]
    fs = opt.get("first") or ("stack" if G.L.get("table_first_stack") else "")
    if fs == "stack":
        rows = [r if i == 0 else [gp._stack_first(r[0])] + r[1:] for i, r in enumerate(rows)]
    tw = G.SW - 2 * G.M
    wr = [max(gp.em(r[j]) for r in rows) for j in range(ncol)]
    tot = sum(max(4, x) for x in wr)
    widths = [max(1.3, tw * max(4, x) / tot) for x in wr]
    cw = [float(x) for x in re.split(r"[,，\s]+", opt.get("col_w", "")) if x]
    if len(cw) == ncol and all(x > 0 for x in cw):
        widths = cw
    scale = tw / sum(widths)
    widths = [x * scale for x in widths]
    avail = G.SH - y0 - 0.45 - _src_h(s)
    pad = 0.14 if (style == "band" or opt.get("pad") == "tight") else 0.22
    if style in ("medical", "slate"):
        pad = 0.13 if opt.get("pad") == "tight" else 0.18
    tl = float(opt.get("line", 1.1))
    for cand in (G.S["table"], G.S["table_min"]):
        size = cand
        row_lines = [[gp.n_lines(r[j], cand, widths[j] - 0.2, bold=(i == 0 or j == 0)) for j in range(ncol)]
                     for i, r in enumerate(rows)]
        row_h = [max(ls) * gp.line_h(cand, tl) * gp.TABLE_LINE_K + pad for ls in row_lines]
        need = sum(row_h)
        if need <= avail:
            break
    items = [(("表頭" if i == 0 else f"表格第 {i} 列"), "｜".join(strip_markup(c) for c in r), max(ls))
             for i, (r, ls) in enumerate(zip(rows, row_lines))]
    lh = gp.line_h(size, tl) * gp.TABLE_LINE_K
    part = _part("表格", items, size, tw, need, avail, pad, lh,
                 extra={"cols_in": [round(x, 2) for x in widths], "row_cells": row_lines, "line": tl, "pad": pad,
                        "tried": [G.S["table"], G.S["table_min"]] if size != G.S["table"] else [G.S["table"]]})
    return lead, part


def _table(s, y0):
    if not (s.get("table") or []):
        return _left(s, y0)
    lead, part = table_plan(s, y0)
    return ([lead] if lead else []) + [part]


def _stats(s, y0):
    tiles = [b.split("｜", 1) for b in s["bullets"] if "｜" in b]
    plain = [b for b in s["bullets"] if "｜" not in b]
    if tiles:
        n = len(tiles)
        cw = (G.SW - 2 * G.M - 0.2 - (n - 1) * 0.7) / n
        nh = G.S["stats_big"] * 1.2 / 72.0
        lab_h = max(gp.n_lines(lab.strip(), G.S["label"], cw) for _, lab in tiles) * gp.line_h(G.S["label"], 1.1)
        y0 = y0 + 0.2 + nh + 0.22 + lab_h + 0.35
    if plain:
        return [_bullets("條列", plain, G.SW - 2 * G.M - 0.2, G.SH - y0 - 0.45, G.S["body_noimg"])]
    return []


SKIP = {"title", "divider", "quiz", "diagram"}


def fit_slide(s):
    """一張投影片的量法結果：{"title": title_info, "parts": [part…]}；part 的欄位見 _part。
    框架圖、流程圖、國考題、封面、分隔張回傳 parts＝[]（gen_pptx 產檔時自己量）。呼叫前要先 setup(course, deck)。"""
    typ = s.get("type") or "left"
    if typ in SKIP:
        return {"title": None, "parts": []}
    if typ == "big":
        return {"title": title_info(s) if s["title"].strip() else None, "parts": _big(s)}
    ti = title_info(s)
    y0 = ti["y0"]
    fn = {"left": _left, "flash": _flash, "pair": _pair, "robbins": _robbins, "table3": _table, "stats": _stats}.get(typ, _left)
    return {"title": ti, "parts": fn(s, y0)}


def judge(part):
    """放不下的等級：'RED'、'WARN' 或 None（和 check_deck 讀 _layout.json 的判準相同），加上行數上限（LINE_CAPS）。
    回傳 [(等級, 種類, 說明)]；種類＝'overflow' 或 'line_cap'。"""
    out = []
    if part.get("overflow"):
        strict = part["what"] == "表格"
        lvl = "RED" if (strict or part["need_in"] > part["avail_in"] * TOL) else "WARN"
        out.append((lvl, "overflow", describe(part)))
    cap = part.get("line_cap")
    if cap and part["lines"] > cap:
        out.append((part.get("line_cap_level", "RED"), "line_cap",
                    f"{part['what']}共 {part['lines']} 行，上限 {cap} 行：{part['line_cap_why']}"))
    return out


def describe(part):
    """給人讀的一句話：幾條共幾行、這個框最多約幾行、要幾吋可用幾吋（退件可以直接貼）。"""
    each = "、".join(str(n) for _, _, n in part["items"])
    unit = "列" if part["what"] == "表格" else "句"
    cap = f"，這個版面最多約 {part['cap']} 行" if part.get("cap") is not None else ""
    if part.get("line_cap"):
        cap = (f"，有標籤的示意圖頁最多 {part['line_cap']} 行" if part.get("line_cap_kind") == "flash_labels"
               else f"，圖上方的說明句最多 {part['line_cap']} 行")
    size = f"{part['pt']}pt"
    if part["what"] == "表格" and len(part.get("tried") or []) > 1:
        size = f"{part['tried'][0]}pt 放不下、改 {part['pt']}pt 估"
    room = (f"；估算要 {part['need_in']} 吋，可用 {part['avail_in']} 吋" if part.get("avail_in") is not None else "")
    return f"{part['what']} {len(part['items'])} {unit}共 {part['lines']} 行（每{unit} {each} 行；{size}）{cap}{room}"


# ---------------- 讀素材池格式的批檔 ----------------
def pool_slides(course, paths, deck=None):
    """素材池格式的檔（「## 投影片 slug｜標題」＋<!-- type: -->、IMG、labels、條列、表格；例：_archive/written/w_*.md、
    另一個引擎交回的各節句子檔）→ 和 build_deck 一樣的投影片清單（照檔案與檔內的先後編號；表格超過 table_max_rows 列照樣拆張）。
    圖、標籤、流程圖規格的相對路徑以課程資料夾為準（和素材池相同）。deck 不給就照 guess_deck 猜（標題的 title:<deck> 覆寫照它套）。"""
    raw = []
    for p in paths:
        c2 = Course(course)
        c2["paths"] = dict(course["paths"], pool=os.path.abspath(p))
        raw += [dict(s, file=os.path.basename(p)) for s in parse_pool(c2).values()]
    deck = deck or guess_deck(course, raw)
    out, n = [], 0
    for s in raw:
        s["title"] = s["title_ov"].get(deck, s["title"])
        for e in _expand(s, course, deck, None):
            n += 1
            out.append(dict(e, num=n, deck=deck))
    return out


def guess_deck(course, slides):
    """批檔沒說是哪一講時：第一張的 aud 只有一講就用它，否則用 course.yaml 的 deck_order 第一個。"""
    for s in slides:
        if len(s.get("aud") or []) == 1:
            return s["aud"][0]
    return course["deck_order"][0]


def main():
    ap = argparse.ArgumentParser(description="照 gen_pptx 的量字公式估每一張的行數與放不放得下")
    ap.add_argument("--course", required=True)
    ap.add_argument("--deck", default=None)
    ap.add_argument("--pool", nargs="+", default=None, help="素材池格式的批檔（不給就量組裝好的這一講）")
    ap.add_argument("--slug", nargs="+", default=None, help="只印這幾張")
    a = ap.parse_args()
    course = load_course(a.course)
    if a.pool:
        slides = pool_slides(course, a.pool, a.deck)
        deck = a.deck or guess_deck(course, slides)
    else:
        deck = a.deck or course["deck_order"][0]
        slides = build_deck(course, deck)["slides"]
    setup(course, deck)
    print(f"量字字型：{gp.measure_font_info()}；deck {deck}；版面 {G.SW}×{G.SH} in")
    bad = 0
    for s in slides:
        if a.slug and s["id"].split("~")[0] not in a.slug and s["id"] not in a.slug:
            continue
        f = fit_slide(s)
        if not f["parts"] and not f["title"]:
            continue
        head = f"#{s['num']} {s['id']}（{s['type']}）"
        if f["title"]:
            head += f" 標題 {f['title']['lines']} 行（{f['title']['pt']}pt）"
        print(head)
        for p in f["parts"]:
            flags = judge(p)
            mark = "  ← " + "；".join(f"{lv} {msg if kind == 'line_cap' else '放不下'}" for lv, kind, msg in flags) if flags else ""
            bad += bool(flags)
            print(f"  {describe(p)}{mark}")
            for k, t, n in p["items"]:
                print(f"      {n} 行｜{k}｜{strip_markup(t)[:60]}")
    print(f"===== fit_lines：{bad} 處放不下或超過行數上限 =====")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

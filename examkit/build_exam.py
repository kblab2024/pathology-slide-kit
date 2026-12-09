#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""排卷與講義對照檔：題目檔（items/<講>.json，都通過 check_items.py）→ 考卷、答案與出處、講義對照檔。

  python build_exam.py [--config <exam_config.json>] list                      看設定檔裡有哪幾份卷
  python build_exam.py [--config <exam_config.json>] build <卷> [--suffix 草稿]  → <工作資料夾>/out/交件/<卷的 folder>/：
      考卷 docx 四種（有無出處 × 有無答案）、答案與出處 xlsx、講義對照檔 docx（一題一段、附講義那幾頁的縮圖）與 xlsx
  python build_exam.py build all

卷的設定寫在 exam_config.json 的 "papers"（範本 exam_config.template.json）：
  {"<卷>": {"title": "…", "folder": "…", "prefix": "<檔名前綴>", "subject": "病理學", "time": "50分鐘", "class": ["…"],
            "paper": "A", "sections": [["<講>", "<這一段在考卷上的標題>"], …],
            "head": "期末", "template_docx": "<考卷範本.docx>", "template_module": "<排列程式.py>"}}
  - paper：這一卷收題目檔裡 paper 是 A（或 B）的題；沒寫 paper 的題當 A。備選題（backup）不排。
  - 考卷的版式：三種筆試（整合考、後中、牙醫）的版式不一樣（教師 2026-12-03）。沒給 template_* 時用這支內建的素雅版式
    （抬頭、一題一列的表格：題號、題目與選項，有答案的版本多一欄答案，有出處的版本多一欄講義頁碼與考點）；
    要沿用系辦或以前的版式，給 template_docx（範本）與 template_module（提供 make_row(proto, num, item, with_answer, with_meta)、
    make_header_row(proto, title)、opt_text(option) 三個函式的 .py），這支就照它排。
對照檔是教師回申覆時拿出來用的（教師 2026-12-04：「給一個對照檔讓學生百口莫辨」）：題幹與每一個選項各自的講義頁碼與原句、
換詞的選項換了哪個字、每個選項是講義上的什麼（about）、為什麼只看講義就能作答（why），附講義那幾頁的縮圖（從設定檔的 pdf 算）。
別的老師給、要照抄的題不在這支裡（照原檔抄，一個字、一個標點都不改，不做對照檔；同事的姓名不寫進任何檔）。
2026-12-04 第一次出題時寫的；2026-12-09 收進 kit 的 examkit/：卷改讀設定檔、加內建的素雅版式、拿掉那一次照抄別的老師題目的部分。
"""
import copy
import importlib.util
import json
import os
import sys
from collections import Counter
from pathlib import Path

import docx
import fitz
import openpyxl
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from openpyxl.styles import Alignment, Font, PatternFill

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from exam_config import LECTURES, PAPERS, WORK  # noqa: E402
from check_items import Checker, LETTERS  # noqa: E402

W = Path(WORK)


def opt_text(o):
    """選項印在考卷上的樣子：名詞型「中文 (English)」；句子型（中文裡已經有括號英文，或英文是整句）只印中文。"""
    zh, en = (o.get("zh") or "").strip(), (o.get("en") or "").strip()
    if not en or en.lower() in zh.lower() or len(en.split()) > 6 or "(" in zh or "（" in zh:
        return zh
    return "%s (%s)" % (zh, en)


def load_template(cfg):
    if not (cfg.get("template_docx") and cfg.get("template_module")):
        return None
    mp = cfg["template_module"] if os.path.isabs(cfg["template_module"]) else str(W / cfg["template_module"])
    spec = importlib.util.spec_from_file_location("exam_template", mp)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------- 讀題 ----------
def load_items(key, paper):
    p = W / "items" / (key + ".json")
    d = json.loads(p.read_text(encoding="utf-8"))
    out = []
    for it in d["items"]:
        if it.get("backup") or it.get("paper", "A") != paper:
            continue
        it = dict(it)
        pages = []
        for q in [it.get("key")] + (it.get("stem_src") or []) + [q for o in it["options"] for q in (o.get("src") or [])]:
            if isinstance(q, dict) and q.get("page") and q["page"] not in pages:
                pages.append(q["page"])
        it["_lec"] = key
        it["_pages"] = pages
        it["source"] = "講義第 %s 頁" % "、".join(map(str, pages[:6]))
        it["source_quote"] = (it.get("key") or {}).get("quote", "")
        it["rationale"] = it.get("why", "")
        out.append(it)
    return out


def sections_of(pk):
    cfg = PAPERS[pk]
    return [(title, load_items(key, cfg.get("paper", "A"))) for key, title in cfg["sections"]]


# ---------- 字型 ----------
def _font(run, size=11, bold=False, color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "Microsoft JhengHei"
    rpr = run._r.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rf)
    rf.set(qn("w:eastAsia"), "微軟正黑體")
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def _para(d, parts, indent=0.0, space=2):
    p = d.add_paragraph()
    p.paragraph_format.left_indent = Inches(indent)
    p.paragraph_format.space_after = Pt(space)
    p.paragraph_format.space_before = Pt(0)
    for text, kw in parts:
        _font(p.add_run(text), **kw)
    return p


def _cell(cell, lines, size=11, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    for k, ln in enumerate(lines):
        if k:
            p = cell.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        _font(p.add_run(ln), size=size, bold=bold and k == 0)


# ---------- 考卷 docx ----------
def build_docx_plain(pk, sections, out, with_answer, with_source):
    """內建的素雅版式：抬頭三行、一題一列的表格。沒有框框式的卡片、字一樣大、顏色少（教師 2026-12-02：考試畫面要素雅防呆）。"""
    cfg = PAPERS[pk]
    d = docx.Document()
    for s in d.sections:
        s.left_margin = s.right_margin = Inches(0.7)
        s.top_margin = s.bottom_margin = Inches(0.6)
    head = cfg.get("title", pk).replace("_", " ")
    _para(d, [(head, dict(size=14, bold=True))], space=2)
    parts = ["科目：" + cfg.get("subject", ""), ("時間：" + cfg["time"]) if cfg.get("time") else "",
             "班級：" + "、".join(cfg.get("class") or [])]
    meta = "　".join(x for x in parts if x and not x.endswith("："))
    _para(d, [(meta, dict(size=11))], space=2)
    _para(d, [("單選題，每題只有一個最適當的答案。", dict(size=11))], space=6)
    cols = 2 + (1 if with_answer else 0) + (1 if with_source else 0)
    t = d.add_table(rows=0, cols=cols)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    num = 0
    for title, items in sections:
        if not items:
            continue
        if with_source and len(sections) > 1:
            r = t.add_row().cells
            m = r[0].merge(r[-1])
            _cell(m, ["【%s】" % title], bold=True)
        for it in items:
            num += 1
            r = t.add_row().cells
            k = 0
            _cell(r[k], [str(num)])
            k += 1
            if with_answer:
                _cell(r[k], [it["answer"]], bold=True)
                k += 1
            lines = [it["stem_zh"].replace("**", "")]
            if it.get("stem_en"):
                lines.append(it["stem_en"].replace("**", ""))
            lines += ["(%s) %s" % (c, opt_text(o)) for c, o in zip(LETTERS, it["options"])]
            _cell(r[k], lines)
            k += 1
            if with_source:
                _cell(r[k], [it["source"], it.get("topic", "")], size=9)
    widths = [0.45] + ([0.45] if with_answer else []) + [5.4 - (0.45 if with_answer else 0) - (1.3 if with_source else 0)] + ([1.3] if with_source else [])
    for row in t.rows:
        for c, w in zip(row.cells, widths):
            c.width = Inches(w)
    d.save(str(out))
    return num


def build_docx_template(pk, sections, out, with_answer, with_source, tpl):
    """照設定檔給的範本與排列程式排（沿用系辦或以前的版式）。"""
    cfg = PAPERS[pk]
    tp = cfg["template_docx"] if os.path.isabs(cfg["template_docx"]) else str(W / cfg["template_docx"])
    d = docx.Document(tp)
    tbl = d.tables[-1]._tbl
    rows = tbl.findall(qn("w:tr"))
    proto = copy.deepcopy(rows[0])
    for r in rows:
        tbl.remove(r)
    num = 0
    for title, items in sections:
        if not items:
            continue
        if with_source and len(sections) > 1:
            tbl.append(tpl.make_header_row(proto, title))
        for it in items:
            num += 1
            tbl.append(tpl.make_row(proto, num, it, with_answer, with_meta=with_source))
    d.save(str(out))
    return num


# ---------- 答案與出處 xlsx ----------
def build_xlsx(sections, out, ot):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "答案與出處"
    ws.append(["題號", "ID", "講次", "考點", "星星", "題型", "難度", "答案", "中文題幹", "English stem", "(A)", "(B)", "(C)", "(D)", "講義出處", "考點的講義原句", "為什麼只看講義就能作答"])
    n = 0
    for title, items in sections:
        for it in items:
            n += 1
            ws.append([n, it["id"], title, it.get("topic", ""), "★" if it.get("star") else "", it.get("type", ""), it.get("difficulty", ""), it["answer"],
                       it["stem_zh"].replace("**", ""), it.get("stem_en", ""), *[ot(o) for o in it["options"]], it["source"], it.get("source_quote", ""), it.get("rationale", "")])
    for k, w in enumerate([5, 10, 22, 16, 5, 8, 5, 5, 42, 42, 20, 20, 20, 20, 16, 42, 50]):
        ws.column_dimensions[openpyxl.utils.get_column_letter(k + 1)].width = w
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDEBF7")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "C2"
    wb.save(str(out))


# ---------- 對照檔 ----------
_thumb_cache = {}


def thumb(lec, page):
    """講義那一頁的縮圖（從學生拿到的那一份 PDF 算；設定檔的 pdf）。"""
    k = (lec, page)
    if k in _thumb_cache:
        return _thumb_cache[k]
    pdf = LECTURES[lec].get("pdf")
    out = W / "out" / "thumbs" / ("%s_p%03d.jpg" % (lec, page))
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            doc = fitz.open(pdf)
            pg = doc[page - 1]
            pix = pg.get_pixmap(matrix=fitz.Matrix(640 / pg.rect.width, 640 / pg.rect.width))
            pix.pil_save(str(out), format="JPEG", quality=70) if hasattr(pix, "pil_save") else pix.save(str(out))
        except Exception as e:  # 沒有 PDF 或頁數對不上：對照檔照樣出，只是沒有縮圖
            print("  （縮圖做不出來：%s 第 %s 頁：%s）" % (lec, page, e))
            out = None
    _thumb_cache[k] = out
    return out


def build_map_docx(pk, sections, out, suffix, ot):
    cfg = PAPERS[pk]
    d = docx.Document()
    for s in d.sections:
        s.left_margin = s.right_margin = Inches(0.8)
        s.top_margin = s.bottom_margin = Inches(0.7)
    _para(d, [("考題與講義對照：%s（%s）" % (cfg.get("title", pk).replace("_", " "), suffix), dict(size=16, bold=True))], space=6)
    _para(d, [("每一題的題幹與每一個選項，都列出講義（學生拿到的那一份）的頁碼與原句。原句是程式從講義的文字層逐字比對過的。", dict(size=10, color="555555"))], space=8)
    n = 0
    machine = set(cfg.get("machine_star_lectures") or [])
    for title, items in sections:
        _para(d, [("【%s】" % title, dict(size=13, bold=True))], space=4)
        for it in items:
            n += 1
            star = "　★ 上課打星星的考點" if it.get("star") else ("　★ 機器星星" if it["_lec"] in machine else "")
            _para(d, [("第 %d 題　" % n, dict(size=11, bold=True)), ("答案 (%s)%s　〔%s｜%s〕" % (it["answer"], star, it["id"], it.get("topic", "")), dict(size=10, color="555555"))], space=2)
            _para(d, [(it["stem_zh"].replace("**", ""), dict(size=11, bold=True))], space=1)
            for q in it.get("stem_src") or []:
                _para(d, [("題幹的字在講義第 %d 頁：" % q["page"], dict(size=9.5, color="1F4E79")), ("「%s」" % q["quote"], dict(size=9.5))], indent=0.25, space=0)
            for k, o in zip(LETTERS, it["options"]):
                mark = "　← 正確答案" if k == it["answer"] else ""
                _para(d, [("(%s) %s%s" % (k, ot(o), mark), dict(size=10.5, bold=(k == it["answer"])))], indent=0.1, space=0)
                for q in o.get("src") or []:
                    _para(d, [("講義第 %d 頁：" % q["page"], dict(size=9.5, color="1F4E79")), ("「%s」" % q["quote"], dict(size=9.5))], indent=0.45, space=0)
                sw = o.get("swap")
                if sw:
                    ts = sw.get("to_src") or {}
                    _para(d, [("講義原來寫「%s」，這個選項換成「%s」（「%s」在講義第 %s 頁：「%s」）" % (sw.get("from"), sw.get("to"), sw.get("to"), ts.get("page", "?"), ts.get("quote", "")), dict(size=9.5, color="9C0006"))], indent=0.45, space=0)
                if o.get("about"):
                    _para(d, [(o["about"], dict(size=9.5, color="555555"))], indent=0.45, space=1)
            _para(d, [("為什麼只看講義就能作答：", dict(size=9.5, bold=True)), (it.get("why", ""), dict(size=9.5))], indent=0.1, space=3)
            pics = [(t, pg) for t, pg in ((thumb(it["_lec"], pg), pg) for pg in it["_pages"][:3]) if t]
            if pics:
                p = d.add_paragraph()
                p.paragraph_format.space_after = Pt(10)
                for t, pg in pics:
                    p.add_run().add_picture(str(t), width=Inches(2.15))
                    _font(p.add_run(" 第 %d 頁　" % pg), size=8, color="555555")
    d.save(str(out))


def build_map_xlsx(sections, out, ot):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "對照"
    ws.append(["題號", "ID", "講次", "部位", "考卷上的字", "種類", "講義頁碼", "講義原句", "說明"])
    n = 0
    for title, items in sections:
        for it in items:
            n += 1
            ws.append([n, it["id"], title, "題幹", it["stem_zh"].replace("**", ""), "", "、".join(str(q["page"]) for q in it.get("stem_src") or []),
                       "／".join(q["quote"] for q in it.get("stem_src") or []), it.get("why", "")])
            for k, o in zip(LETTERS, it["options"]):
                sw = o.get("swap") or {}
                note = o.get("about", "") + ("（原句的「%s」換成「%s」）" % (sw.get("from"), sw.get("to")) if sw else "")
                ws.append([n, it["id"], title, "(%s)%s" % (k, " 答案" if k == it["answer"] else ""), ot(o), o.get("kind", ""),
                           "、".join(str(q["page"]) for q in o.get("src") or []), "／".join(q["quote"] for q in o.get("src") or []), note])
    for k, w in enumerate([5, 10, 22, 9, 44, 6, 9, 60, 50]):
        ws.column_dimensions[openpyxl.utils.get_column_letter(k + 1)].width = w
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDEBF7")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "E2"
    wb.save(str(out))


def build(pk, suffix):
    cfg = PAPERS[pk]
    for key, _ in cfg["sections"]:      # 這一卷用到的每一講都要過了程式核對
        c = Checker(key)
        c.lecture()
        if c.red:
            print("✗ %s 還有 %d 條 ✗，先修（python check_items.py %s）" % (key, len(c.red), key))
            return False
    secs = sections_of(pk)
    outdir = W / "out" / "交件" / cfg.get("folder", pk)
    outdir.mkdir(parents=True, exist_ok=True)
    pre = cfg.get("prefix", pk)
    tpl = load_template(cfg)
    ot = tpl.opt_text if tpl else opt_text
    n = 0
    for src_tag, ws in (("有出處", True), ("無出處", False)):
        for ans_tag, wa in (("有答案", True), ("無答案", False)):
            p = outdir / ("%s_%s%s_%s.docx" % (pre, src_tag, ans_tag, suffix))
            n = build_docx_template(pk, secs, p, wa, ws, tpl) if tpl else build_docx_plain(pk, secs, p, wa, ws)
    build_xlsx(secs, outdir / ("%s_答案與出處_%s.xlsx" % (pre, suffix)), ot)
    build_map_docx(pk, secs, outdir / ("%s_講義對照_%s.docx" % (pre, suffix)), suffix, ot)
    build_map_xlsx(secs, outdir / ("%s_講義對照_%s.xlsx" % (pre, suffix)), ot)
    dist = Counter(i["answer"] for _, its in secs for i in its)
    print("%s：%d 題（%s）；答案分布 %s → %s" % (pk, n, "、".join("%s %d" % (t.split("（")[0], len(its)) for t, its in secs),
                                          " ".join("%s%d" % (k, dist.get(k, 0)) for k in LETTERS), outdir))
    return True


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "list":
        for k, v in PAPERS.items():
            print(k, v.get("title", k), [s[0] for s in v["sections"]], "（版式：%s）" % ("範本" if v.get("template_docx") else "內建"))
        sys.exit(0)
    if a[0] != "build" or len(a) < 2:
        print(__doc__)
        sys.exit(2)
    sfx = a[a.index("--suffix") + 1] if "--suffix" in a else "草稿"
    keys = list(PAPERS) if a[1] == "all" else [a[1]]
    ok = all([build(k, sfx) for k in keys])
    sys.exit(0 if ok else 1)

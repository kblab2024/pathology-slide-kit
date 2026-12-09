# -*- coding: utf-8 -*-
"""「示意圖對照」頁：同一頁左邊示意圖、右邊真的截圖（都帶可以改的標籤與箭頭）；標題下面可以放一到兩行引言（lead）。

gen_lab_pptx.py／html_lab_deck.py 每頁只有一個圖框（另一邊是說明句）。這一支不改那兩支：把它們當模組載進來，
遇到有 "pair" 的頁，就在原本放說明句的那一邊改放第二張圖（用它們自己的 add_real_image／add_marks／image_html，
所以白邊、等比、註記的樣子都和其他頁一樣）。其他頁完全照原樣產；沒有任何 pair 頁時和直接跑那兩支相同。
（2026-12-02 一份實驗講義課程自寫，教師「實驗課應該需要畫不少示意圖」；12-03、12-06 加了引言、決策樹、三格頁；
2026-12-09 收進 kit，程式沒有改，只把找 kit 的路徑改成同一個資料夾。實驗講義的雙引擎做法見 workflows/lab-handout-outline.js。）

2026-12-03 加 lead（教師：「整體投影片編排是不通順的，我根本講不下去」；逐字稿：他先下定義再看片）：
對照頁原來不放任何說明句，他翻到那一頁沒有話可以講。現在對照頁可以寫 "lead"：一到兩句（這一頁要學生帶走的定義或看法），
畫在標題細線下面、兩張圖上面，字級同說明句（24pt）。有 lead 時兩張圖的圖框往下移、變矮（圖等比縮小）：
  標題一行＋引言一行：圖不縮；標題一行＋引言兩行：98%；標題兩行＋引言一行：約 95%；標題兩行＋引言兩行：約 88%。
  （12/03 第一版留的空隙比較大，分別是 100%、93%、90%、82%；圖上的標籤是 24pt 固定大小，圖縮到 93% 就有 4 頁標籤互相壓到，
    所以把細線到引言、引言到圖框的空隙收到 0.06、0.08 吋，行距 1.0，圖框下緣多往下 0.10 吋。）
引言超過兩行＝放不下（[overflow]）。text 仍然要是空的（那一邊放的是第二張圖）。

deck 裡這種頁的寫法（cases/<ID>.json）：
  {"id": "MC03-SC1", "kind": "sc", "title": "…", "lead": "…", "text": [],
   "img": {"slot": "left", "path": "../shots/SC/<示意圖名>.jpg"},      ← 示意圖（annotate_shot 的 out；merge_annot 會換成沒有字的母圖＋標籤）
   "pair": {"view": "MC03-3"}}                                         ← 並排的截圖：同一份講義裡 id 是 MC03-3 的截圖頁（圖與註記照它）
  pair 也可以直接給 {"path": "…", "credit": "…"}（沒有註記的圖）。

用法（deck 一律給 merge_annot.py 之後的 deck_native.json；後面的參數原樣交給 kit 的程式）：
  python lab_pair.py pptx <deck_native.json> --out <檔.pptx> [gen_lab_pptx.py 的其他參數…]
  python lab_pair.py html <deck_native.json> --out <檔.html> [html_lab_deck.py 的其他參數…]
  python lab_pair.py leads <deck.json 或 cases/<ID>.json …> [--style slate]     只量每一頁對照頁的標題與引言（不產檔）
會先寫 <deck_native>_pair.json（pair 解成 pair_img）再產檔；沒有任何 pair 頁時和直接跑 kit 的程式相同。

2026-12-03 再加兩件（教師要在實驗二最後加一節「上皮腫瘤怎麼分」的樹狀決策圖）：
- pair 頁不限示意圖：左右兩張都可以是截圖（kind 寫 gx；右邊的圖在 pair 直接給 path、credit、marks）。
- 文字頁（kind: bg）可以帶 "tree"：在條列下面畫一棵決策樹，全部是 PowerPoint 可以改的圖形（教師 11/12：流程圖要可編輯），網頁版畫同一棵。
  "tree": {"boxes": [{"id": "q1", "kind": "q｜leaf｜note", "x": 吋, "y": 吋, "w": 吋, "h": 吋, "lines": ["…"]}],
           "edges": [{"from": "q1", "to": "q2", "dir": "down｜right", "x": 直線的 x（down）, "label": "是", "label_side": "right｜left｜on"}]}
  座標是投影片上的吋（13.33×7.5）。字 24pt；框不編號（kit 硬規則 22）。

2026-12-06 加「三格頁」（教師：「不要苦瓜封歸苦瓜封 HE歸HE 還是要把苦瓜封跟HE示意圖 跟HE本身放在一起」）：
對照頁多一個 "food"，就排成一頁三格，由左到右：食物圖｜H&E 示意圖｜真的切片。
  {"id": "TR-PA", "kind": "sc", "title": "…", "lead": "…", "text": [],
   "food": {"path": "../../assets/images/生成圖/FD_papillary_M.png", "cap": "有頭的苦瓜封", "marks": […]},
   "img": {"slot": "mid", "path": "../../assets/images/生成圖/TR_papillary_M.png", "cap": "示意圖", "marks": […]},
   "pair": {"path": "../shots/TR/TR-f2.png", "credit": "圖：實驗課切片 MC09（RS-LU-09-HE）", "marks": […]}}
  - img 直接指沒有字的母圖、標籤寫在 img.marks（不經過 shots/SC/annot.json）：三格的圖比較小，標籤另外挑、另外擺。
  - 三格同寬（TRI_W 3.93 吋，間隔 0.25 吋，左右邊界同其他頁 0.52 吋）、同高（照截圖的長寬比 1600×1386，圖剛好填滿；
    正方形的示意圖等高、窄一點），上緣貼著引言（引言的量法同上面）；圖下一行圖說：食物那一格寫 food.cap、
    示意圖那一格寫 img.cap（24pt、置中、最多 10 個全形字），截圖那一格照舊是出處行（credit，16pt）。
  - 標籤與箭頭照 marks 的寫法（PowerPoint 可以改的圖形，24pt）；一格最多兩個標籤。產檔時另外查：
    標籤互相壓到、超出圖、箭頭尖被標籤蓋住、箭頭起點埋在標籤裡、一格超過兩個標籤 → [三格] 問題，結束碼 1。
  - 做法同 pair：kind_of 掛勾在那一頁把 kit 的 IMG_W／IMG_H／IMG_Y 改成三格的、IMG_X 加一個 "mid"（做完那一頁還原），
    kit 照常在 mid 放示意圖與它的標籤；add_side_text 掛勾在 left 放食物圖、right 放截圖，再補兩格的圖說。
    沒有 food 的頁產出和以前完全一樣。網頁版（html）畫同一個三格；leads 子命令量得到三格頁（標「三格」，並量圖說）。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # kit 的 gen_lab_pptx.py、html_lab_deck.py 在同一個資料夾

LEAD_MAX_LINES = 2
LEAD_GAP_TOP, LEAD_GAP_BOTTOM, LEAD_LINE = 0.06, 0.08, 1.0   # 細線到引言、引言到圖框（吋）；引言的行距倍數
LEAD_EXT = 0.10   # 圖框被引言往下推時，圖框下緣可以多往下這麼多吋（出處行仍在頁內）；這樣兩行引言的頁圖是 98%，不是 93%

TRI_W, TRI_GAP = 3.93, 0.25        # 三格頁：每一格的寬、格與格的間隔（吋）；左邊界同 kit 的 IMG_X["left"]
TRI_ASPECT = 1600 / 1386           # 截圖與示意圖的長寬比（shots 的規格）：圖框的高照這個比例，圖剛好填滿
TRI_CAP_PT, TRI_CAP_MAX = 24, 10   # 圖說（cap）的字級、最多幾個全形字（半形算半個）
TRI_CAP_GAP = 0.04                 # 圖下緣（白邊外）到圖說
TRI_MAX_LABELS = 2                 # 三格頁一格最多幾個標籤
TRI_SIDES = ("left", "mid", "right")


def lead_of(c):
    return str(c.get("lead") or "").strip()


def is_tri(c):
    """三格頁：對照頁多一個 food（各例檔寫 food；resolve 之後是 food_img）。"""
    return bool(c.get("food") or c.get("food_img"))


def tri_h(pad):
    return (TRI_W - 2 * pad) / TRI_ASPECT + 2 * pad


def tri_x():
    x0 = G_DEFAULT["IMG_X"]["left"]
    return {"left": x0, "mid": x0 + TRI_W + TRI_GAP, "right": x0 + 2 * (TRI_W + TRI_GAP)}


def cap_units(t):
    """圖說的長度：全形字算 1、半形算 0.5。"""
    return sum(0.5 if ord(ch) < 0x2E80 else 1.0 for ch in str(t))


def lead_geom(G, c):
    """有 lead 的對照頁：引言的位置與圖框的新位置（吋）。沒有 lead 回傳 None。G＝已經 use_style 過的 gen_lab_pptx。
    三格頁：圖框的上緣一樣貼著引言，高固定（tri_h），不縮；scale 寫 1。"""
    lead = lead_of(c)
    if not lead:
        return None
    y0, h0 = G_DEFAULT["IMG_Y"], G_DEFAULT["IMG_H"]
    w = G.SW - 2 * G.RD_TITLE_X
    tl = G.title_lines(c.get("title", ""))
    rule_y = G.RD_TITLE_Y + tl * G.line_h(G.SZ["title"], 1.1) + 0.12
    n = G.n_lines(lead, G.SZ["body"], w)
    lh = n * G.line_h(G.SZ["body"], LEAD_LINE)
    y = rule_y + LEAD_GAP_TOP
    img_y = max(y0, y + lh + LEAD_GAP_BOTTOM)
    img_h = min(h0, y0 + h0 + LEAD_EXT - img_y)
    scale = img_h / h0
    if is_tri(c):
        img_h, scale = tri_h(G.MAT_PAD if RD_ON(G) else 0.0), 1.0
    return {"lead": lead, "lines": n, "title_lines": tl, "x": G.RD_TITLE_X, "y": y, "w": w, "h": lh,
            "img_y": img_y, "img_h": img_h, "scale": scale, "tri": is_tri(c)}


def tri_geom(G, g):
    """三格頁的圖框（吋）：三個 x、上緣 y、寬、高、白邊、圖說列；g＝lead_geom 的結果（沒有引言時 None）。"""
    pad = G.MAT_PAD if RD_ON(G) else 0.0
    y = g["img_y"] if g else G_DEFAULT["IMG_Y"]
    h = tri_h(pad)
    cap_h = G.line_h(TRI_CAP_PT, 1.0) + 0.05
    bottom = y + h + TRI_CAP_GAP + cap_h
    return {"x": tri_x(), "y": y, "w": TRI_W, "h": h, "pad": pad, "cap_h": cap_h, "bottom": bottom}


def cap_probs(G, t, where):
    """圖說：要有、一行放得下（24pt、格寬減白邊）、最多 TRI_CAP_MAX 個全形字。"""
    t = str(t or "").strip()
    if not t:
        return [f"{where}沒有圖說（cap）"]
    out = []
    if cap_units(t) > TRI_CAP_MAX:
        out.append(f"{where}圖說「{t}」超過 {TRI_CAP_MAX} 個全形字")
    pad = G.MAT_PAD if RD_ON(G) else 0.0
    if G.text_w_in(t, TRI_CAP_PT) > TRI_W - 2 * pad:
        out.append(f"{where}圖說「{t}」一行放不下")
    return out


def credit_text(t):
    """出處行的字（同 kit add_real_image：不是「圖」「資料來源」「示意圖」開頭的加「圖：」）。"""
    t = str(t or "").strip()
    return (t if t.startswith(("圖", "資料來源", "示意圖")) else "圖：" + t) if t else ""


def credit_lines(G, t, w):
    """三格頁的出處行：一行放得下就一行；放不下就在第一個全形左括號「（」前面換行（例：「圖：實驗課切片 MC10」／
    「（RS-LU-10-HE）」），免得斷在檔名中間（2026-12-06 試排：kit 照字寬自動斷成「RS-LU-10-」／「HE）」）。"""
    if not t or G.n_lines(t, G.SZ["credit"], w) <= 1 or "（" not in t[1:]:
        return [t] if t else []
    k = t.index("（", 1)
    return [t[:k], t[k:]]


def tri_mark_probs(G, marks, box, label_pt):
    """三格頁一格的標籤：kit 的檢查（重疊、超出圖、字級）之外，再查標籤數、箭頭尖被標籤蓋住、箭頭起點埋在標籤裡。"""
    dx, dy, dw, dh = box
    shapes, probs = G.marks_layout(marks, dx, dy, dw, dh, label_pt)
    labels = [g for g in shapes if g["t"] == "label"]
    if len(labels) > TRI_MAX_LABELS:
        probs.append(f"一格最多 {TRI_MAX_LABELS} 個標籤（現在 {len(labels)} 個）")
    inside = lambda L, x, y, m: L["x"] + m < x < L["x"] + L["w"] - m and L["y"] + m < y < L["y"] + L["h"] - m
    for g in shapes:
        if g["t"] not in ("arrow", "span", "line"):
            continue
        for L in labels:
            if inside(L, g["x2"], g["y2"], 0.0):
                probs.append(f"箭頭尖被標籤「{L['name']}」蓋住")
            if inside(L, g["x1"], g["y1"], 0.10):
                probs.append(f"箭頭起點埋在標籤「{L['name']}」裡（起點寫在框邊）")
    return probs


G_DEFAULT = {}


def remember_defaults(G):
    if not G_DEFAULT:
        G_DEFAULT.update(IMG_Y=G.IMG_Y, IMG_H=G.IMG_H, IMG_W=G.IMG_W, IMG_X=dict(G.IMG_X))


def set_img_x(G, xs):
    """kit 的 IMG_X 是 gen_lab_pptx 與 html_lab_deck 共用的同一個 dict：原地改、原地還原。"""
    G.IMG_X.clear()
    G.IMG_X.update(xs)


def resolve(deck_path):
    """pair.view → pair_img（那一頁截圖的 img：path、marks、label_pt、credit）。回傳 (新 deck 路徑, 頁數, 問題)。"""
    deck = json.load(open(deck_path, encoding="utf-8"))
    by_id = {c.get("id"): c for sec in deck.get("sections", []) for c in sec.get("slides", [])}
    n, problems = 0, []
    for sec in deck.get("sections", []):
        for c in sec.get("slides", []):
            p = c.get("pair")
            if not p:
                if lead_of(c):
                    problems.append(f"{c.get('id')}：lead 只有示意圖對照頁（有 pair 的頁）會畫出來；這一頁的話寫進 text")
                if c.get("food"):
                    problems.append(f"{c.get('id')}：food（三格頁的食物圖）只能放在有 pair 的對照頁")
                continue
            f = c.get("food")
            if f:
                if not f.get("path"):
                    problems.append(f"{c.get('id')}：food 要有 path")
                else:
                    c["food_img"] = {k: f[k] for k in ("path", "marks", "label_pt", "cap") if f.get(k)}
                if (c.get("img") or {}).get("slot") != "mid":
                    problems.append(f"{c.get('id')}：三格頁的示意圖 img.slot 要寫 mid")
            if p.get("view"):
                src = by_id.get(p["view"])
                if not src or not (src.get("img") or {}).get("path"):
                    problems.append(f"{c.get('id')}：pair.view「{p['view']}」在這份講義裡找不到有圖的頁")
                    continue
                im = src["img"]
                c["pair_img"] = {k: im[k] for k in ("path", "marks", "label_pt", "credit") if im.get(k)}
            elif p.get("path"):
                c["pair_img"] = {k: p[k] for k in ("path", "marks", "label_pt", "credit") if p.get(k)}
            else:
                problems.append(f"{c.get('id')}：pair 要有 view 或 path")
                continue
            if [t for t in (c.get("text") or []) if str(t).strip()]:
                problems.append(f"{c.get('id')}：示意圖對照頁的 text 要是空的（那一邊放第二張圖）；要說的話寫進 lead（標題下面的引言）")
            n += 1
    out = os.path.splitext(deck_path)[0] + "_pair.json"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(deck, f, ensure_ascii=False, indent=1)
    return out, n, problems


def run_pptx(deck_path, rest):
    import gen_lab_pptx as G
    for name in ("side_text", "add_side_text", "add_real_image", "add_marks", "MARK_LABEL_PT", "main", "kind_of", "add_title",
                 "title_lines", "line_h", "n_lines", "textbox", "add_para", "IMG_Y", "IMG_H", "RD_TITLE_X", "RD_TITLE_Y"):
        assert hasattr(G, name), f"kit 的 gen_lab_pptx.py 沒有 {name}（kit 改版了，這一支要跟著改）"
    remember_defaults(G)
    base = os.path.dirname(os.path.abspath(deck_path))
    cur = {}
    leads = []
    tri_pages, tri_probs = [], []
    orig_side_text, orig_add, orig_kind, orig_title = G.side_text, G.add_side_text, G.kind_of, G.add_title

    def kind_of(c):
        # build() 每一頁最先呼叫 kind_of：在這裡記住這一頁，並把圖框的位置設成這一頁要的（沒有 lead 就是原來的）
        cur["c"] = c
        g = lead_geom(G, c) if (RD_ON(G) and c.get("pair_img")) else None
        cur["g"] = g
        t = tri_geom(G, g) if (c.get("pair_img") and c.get("food_img")) else None
        cur["t"] = t
        if t:      # 三格頁：三格同寬同高，IMG_X 多一個 mid（kit 照 img.slot 把示意圖放在 mid）
            G.IMG_Y, G.IMG_H, G.IMG_W = t["y"], t["h"], t["w"]
            set_img_x(G, t["x"])
        else:
            G.IMG_Y, G.IMG_H = (g["img_y"], g["img_h"]) if g else (G_DEFAULT["IMG_Y"], G_DEFAULT["IMG_H"])
            G.IMG_W = G_DEFAULT["IMG_W"]
            if G.IMG_X != G_DEFAULT["IMG_X"]:
                set_img_x(G, G_DEFAULT["IMG_X"])
        return orig_kind(c)

    def add_title(s, title):
        r = orig_title(s, title)
        g = cur.get("g")
        if g:
            c = cur["c"]
            tf = G.textbox(s, g["x"], g["y"], g["w"], g["h"] + 0.05)
            G.add_para(tf, g["lead"], G.SZ["body"], G.RDC["ink"], first=True, line=LEAD_LINE)
            s.shapes[-1].name = f"引言 {c.get('id', '')}"
            leads.append((c.get("id", ""), g))
        return r

    def side_text(c):
        cur["c"] = c
        return orig_side_text(c)

    def add_cap(s, pic, text, name):
        """圖說：圖的下面一行，24pt、置中（寬＝一格）；回傳框。"""
        emu = 914400.0
        cx = (pic.left + pic.width / 2) / emu
        y = (pic.top + pic.height) / emu + cur["t"]["pad"] + TRI_CAP_GAP
        tf = G.textbox(s, cx - TRI_W / 2, y, TRI_W, cur["t"]["cap_h"])
        from pptx.enum.text import PP_ALIGN
        G.add_para(tf, str(text), TRI_CAP_PT, G.RDC["grey"] if RD_ON(G) else G.GREYTXT, PP_ALIGN.CENTER, first=True)
        s.shapes[-1].name = name

    def add_credit(s, pic, text, name):
        """截圖那一格的出處行：字級、顏色、位置同 kit 的 add_real_image（16pt、灰、靠左、圖下 0.04 吋），
        只是放不下一行時在「（」前面換行（credit_lines）。回傳行數。"""
        emu = 914400.0
        t = cur["t"]
        x, w = t["x"]["right"] + t["pad"], t["w"] - 2 * t["pad"]
        lines = credit_lines(G, credit_text(text), w)
        if not lines:
            return 0
        clh = 0.28 if RD_ON(G) else 0.25
        k = sum(G.n_lines(ln, G.SZ["credit"], w) for ln in lines)
        tf = G.textbox(s, x, (pic.top + pic.height) / emu + t["pad"] + 0.04, w, clh * k)
        col = G.RDC["grey"] if RD_ON(G) else G.GREYTXT
        p = G.add_para(tf, lines[0], G.SZ["credit"], col, first=True)
        for ln in lines[1:]:
            p.add_line_break()
            r = p.add_run()
            r.text = ln
            G._font(r, G.SZ["credit"], col, False)
            from pptx.dml.color import RGBColor
            r.font.color.rgb = RGBColor.from_string(col)
        s.shapes[-1].name = name
        return k

    def add_tri(s, c):
        """三格頁：kit 已經在 mid 放好示意圖與它的標籤；這裡在 left 放食物圖、right 放截圖，補兩格的圖說，再查三格的標籤。"""
        cid = c.get("id", "")
        f, p, im = c["food_img"], c["pair_img"], c.get("img") or {}
        emu = 914400.0
        mid = next((sh for sh in reversed(list(s.shapes)) if sh.name == f"圖 {cid}"), None)
        probs = []
        parts = []
        if mid is None:
            probs.append("示意圖沒有放上去（圖檔不存在？）")
        else:
            parts.append(("示意圖", mid, im))
        for side, spec, tag in (("left", f, "食物"), ("right", p, "對照")):
            ap = os.path.normpath(os.path.join(base, spec["path"]))
            if not os.path.exists(ap):
                probs.append(f"{tag}圖不存在：{spec['path']}")
                continue
            pic = G.add_real_image(s, ap, side, "", f"{cid} {tag}")
            if spec.get("marks"):
                G.add_marks(s, f"{cid} {tag}", spec["marks"], pic, float(spec.get("label_pt", G.MARK_LABEL_PT)))
            if tag == "對照":
                k = add_credit(s, pic, spec.get("credit", ""), f"出處 {cid}")
                bottom = (pic.top + pic.height) / emu + cur["t"]["pad"] + 0.04 + (0.28 if RD_ON(G) else 0.25) * k
                if bottom > G.SH - 0.08:
                    probs.append(f"出處行超出頁面（下緣 {bottom:.2f} 吋）")
            parts.append(("食物圖" if tag == "食物" else "截圖", pic, spec))
        for nm, pic, spec in parts:
            box = (pic.left / emu, pic.top / emu, pic.width / emu, pic.height / emu)
            probs += [f"{nm}的標籤：{x}" for x in tri_mark_probs(G, spec.get("marks") or [], box,
                                                                 float(spec.get("label_pt", G.MARK_LABEL_PT)))]
            if nm != "截圖":
                probs += cap_probs(G, spec.get("cap"), f"{nm}的")
                add_cap(s, pic, spec.get("cap", ""), f"圖說 {cid} {nm}")
        t = cur["t"]
        if t["bottom"] > G.SH - 0.1:
            probs.append(f"三格與圖說超出頁面（下緣 {t['bottom']:.2f} 吋）")
        tri_pages.append((cid, t))
        tri_probs.extend(f"{cid}：{x}" for x in probs)

    def add_side_text(s, side, text):
        c = cur.get("c") or {}
        p = c.get("pair_img")
        if not p:
            return orig_add(s, side, text)
        if cur.get("t"):
            return add_tri(s, c)
        ap = os.path.normpath(os.path.join(base, p["path"]))
        other = "left" if side == "right" else "right"
        cid = f"{c.get('id', '')} 對照"
        pic = G.add_real_image(s, ap, other, p.get("credit", ""), cid)
        if p.get("marks"):
            _, probs = G.add_marks(s, cid, p["marks"], pic, float(p.get("label_pt", G.MARK_LABEL_PT)))
            for x in probs:
                print(f"  [pair] {cid} 截圖註記：{x}")

    orig_bg = G.add_bg_page
    tree_probs = []

    def add_bg_page(s, page, layout, size, area=None):
        r = orig_bg(s, page, layout, size, area)
        c = cur.get("c") or {}
        if c.get("tree") and not cur.get("tree_done") == c.get("id"):
            cur["tree_done"] = c.get("id")
            tree_probs.extend(f"{c.get('id')}：{x}" for x in draw_tree_pptx(G, s, c.get("id", ""), c["tree"]))
        return r

    G.add_bg_page = add_bg_page
    G.side_text, G.add_side_text, G.kind_of, G.add_title = side_text, add_side_text, kind_of, add_title
    sys.argv = ["gen_lab_pptx.py", deck_path] + rest
    try:
        rc = G.main()
    finally:
        G.IMG_Y, G.IMG_H, G.IMG_W = G_DEFAULT["IMG_Y"], G_DEFAULT["IMG_H"], G_DEFAULT["IMG_W"]
        set_img_x(G, G_DEFAULT["IMG_X"])
    bad = 0
    for cid, g in leads:
        flag = ""
        if g["lines"] > LEAD_MAX_LINES:
            flag = "  [overflow] 引言超過兩行"
            bad += 1
        size = "三格" if g.get("tri") else f"圖 {g['scale'] * 100:.0f}%"
        print(f"  [lead] {cid}：標題 {g['title_lines']} 行、引言 {g['lines']} 行、{size}{flag}")
    print(f"有引言的對照頁 {len(leads)} 頁；引言放不下 {bad}")
    for cid, t in tri_pages:
        xs = "、".join(f"{k} {t['x'][k]:.2f}" for k in TRI_SIDES)
        print(f"  [三格] {cid}：每格 {t['w']:.2f}×{t['h']:.2f} 吋，x＝{xs}，上緣 {t['y']:.2f}，圖說列下緣 {t['bottom']:.2f}")
    for x in tri_probs:
        print("  [三格] 問題：" + x)
    print(f"三格頁 {len(tri_pages)} 頁；三格的問題 {len(tri_probs)}")
    for x in tree_probs:
        print("  [overflow] " + x)
    return rc or (1 if (bad or tree_probs or tri_probs) else 0)


def RD_ON(G):
    return bool(G.RD.get("on"))


TREE_PT = 24
TREE_STYLE = {"q": ("FFFFFF", "94A3B8", "0F172A"), "leaf": ("0F172A", "0F172A", "FFFFFF"), "note": ("F1F5F9", "CBD5E1", "0F172A")}
TREE_LINE, TREE_PILL = "334155", ("DBEAFE", "1E3A8A")


def tree_edges(G, tree):
    """決策樹的線與線旁的小標：回傳 [(x1, y1, x2, y2, 小標或 None)]，小標＝(x, y, w, h, 字)。"""
    by = {b["id"]: b for b in tree.get("boxes", [])}
    out = []
    for e in tree.get("edges", []):
        a, b = by[e["from"]], by[e["to"]]
        lab = None
        if e.get("dir", "down") == "right":
            y = a["y"] + a["h"] / 2
            x1, y1, x2, y2 = a["x"] + a["w"], y, b["x"], y
        else:
            x = e.get("x", b["x"] + b["w"] / 2)
            x1, y1, x2, y2 = x, a["y"] + a["h"], x, b["y"]
        if e.get("label"):
            w = G._w(e["label"], False) * TREE_PT / 72.0 + 0.30
            h = G.line_h(TREE_PT, 1.0) + 0.06
            side = e.get("label_side", "right" if e.get("dir", "down") == "down" else "on")
            if e.get("dir", "down") == "right":
                lab = ((x1 + x2) / 2 - w / 2, y1 - h / 2, w, h, e["label"])
            elif side == "left":
                lab = (x1 - 0.12 - w, (y1 + y2) / 2 - h / 2, w, h, e["label"])
            else:
                lab = (x1 + 0.12, (y1 + y2) / 2 - h / 2, w, h, e["label"])
        out.append((x1, y1, x2, y2, lab))
    return out


def draw_tree_pptx(G, s, cid, tree):
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Inches, Pt

    def box(x, y, w, h, fill, line, ink, lines, name, radius=0.08):
        sp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        G._plain_shape(sp)
        sp.adjustments[0] = min(0.5, radius / min(w, h))
        sp.fill.solid()
        sp.fill.fore_color.rgb = RGBColor.from_string(fill)
        sp.line.color.rgb = RGBColor.from_string(line)
        sp.line.width = Pt(1.0)
        tf = sp.text_frame
        tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
            setattr(tf, m, Inches(0.06 if m in ("margin_left", "margin_right") else 0))
        for i, t in enumerate(lines):
            G.add_para(tf, t, TREE_PT, ink, PP_ALIGN.CENTER, first=(i == 0), line=1.0)
        sp.name = name
        return sp

    probs = []
    for k, (x1, y1, x2, y2, lab) in enumerate(tree_edges(G, tree), 1):
        ln = G._add_line(s, x1, y1, x2, y2)
        ln.line.color.rgb = RGBColor.from_string(TREE_LINE)
        ln.line.width = Pt(1.75)
        G._ln_end(ln.line._get_or_add_ln(), "tailEnd")
        ln.name = f"決策樹 {cid} 線{k}"
        if lab:
            box(lab[0], lab[1], lab[2], lab[3], TREE_PILL[0], TREE_PILL[0], TREE_PILL[1], [lab[4]], f"決策樹 {cid} 小標 {lab[4]}", radius=lab[3] / 2)
    for b in tree.get("boxes", []):
        fill, line, ink = TREE_STYLE[b.get("kind", "q")]
        lines = [str(t) for t in b["lines"]]
        need_w = max(G._w(t, False) for t in lines) * TREE_PT / 72.0 + 0.12
        need_h = len(lines) * G.line_h(TREE_PT, 1.0)
        if need_w > b["w"] + 0.01 or need_h > b["h"] + 0.01:
            probs.append(f"決策樹「{lines[0]}」放不下（要 {need_w:.2f}×{need_h:.2f} 吋，框 {b['w']}×{b['h']}）")
        if b["x"] < 0.3 or b["x"] + b["w"] > G.SW - 0.3 or b["y"] + b["h"] > G.SH - 0.12:
            probs.append(f"決策樹「{lines[0]}」超出頁面")
        box(b["x"], b["y"], b["w"], b["h"], fill, line, ink, lines, f"決策樹 {cid} {lines[0]}")
    return probs


def tree_html(HL, G, tree):
    PX, PT = HL.PX, HL.PT
    out = []
    lines_svg = []
    for x1, y1, x2, y2, lab in tree_edges(G, tree):
        lines_svg.append(f'<line x1="{x1 * PX:.1f}" y1="{y1 * PX:.1f}" x2="{x2 * PX:.1f}" y2="{y2 * PX:.1f}" stroke="#{TREE_LINE}" '
                         f'stroke-width="{1.75 * PT:.1f}" marker-end="url(#trarr)"/>')
        if lab:
            out.append(HL.box(lab[0], lab[1], lab[2], lab[3],
                              f'<p style="font-size:{TREE_PT * PT:.0f}px;line-height:1;text-align:center;white-space:nowrap">{HL.esc(lab[4])}</p>',
                              cls="bx mid", style=f"background:#{TREE_PILL[0]};color:#{TREE_PILL[1]};border-radius:{lab[3] * PX / 2:.0f}px"))
    svg = (f'<svg class="bx" style="left:0;top:0;width:{G.SW * PX:.0f}px;height:{G.SH * PX:.0f}px;pointer-events:none" '
           f'viewBox="0 0 {G.SW * PX:.0f} {G.SH * PX:.0f}"><defs><marker id="trarr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" '
           f'markerHeight="5" orient="auto" markerUnits="strokeWidth"><path d="M0,0 L10,5 L0,10 z" fill="#{TREE_LINE}"/></marker></defs>'
           + "".join(lines_svg) + "</svg>")
    for b in tree.get("boxes", []):
        fill, line, ink = TREE_STYLE[b.get("kind", "q")]
        inner = "".join(f'<p style="font-size:{TREE_PT * PT:.0f}px;line-height:1.12;text-align:center;white-space:nowrap">{HL.esc(t)}</p>' for t in b["lines"])
        out.append(HL.box(b["x"], b["y"], b["w"], b["h"], inner, cls="bx mid",
                          style=f"background:#{fill};color:#{ink};border:2px solid #{line};border-radius:12px"))
    return svg + "".join(out)


def run_html(deck_path, rest):
    import gen_lab_pptx as G
    import html_lab_deck as HL
    for name in ("side_html", "image_html", "build", "main", "title_html", "box", "ptxt", "IMG_Y", "IMG_H", "TITLE_Y", "TITLE_W",
                 "IMG_W", "kind_of", "panel_html", "PANEL"):
        assert hasattr(HL, name), f"kit 的 html_lab_deck.py 沒有 {name}（kit 改版了，這一支要跟著改）"
    assert HL.IMG_X is G.IMG_X, "kit 的 html_lab_deck.py 的 IMG_X 不再是 gen_lab_pptx 的同一個 dict（這一支要跟著改）"
    remember_defaults(G)
    env = {}
    cur = {}
    y0, h0, w0 = HL.IMG_Y, HL.IMG_H, HL.IMG_W
    x0 = dict(G.IMG_X)
    orig_build, orig_side, orig_image = HL.build, HL.side_html, HL.image_html
    orig_kind, orig_panel = HL.kind_of, HL.panel_html

    def geom(c):
        """網頁版是 classic 的幾何（標題置中、說明句 20.2pt）：引言放在標題下面，圖框跟著往下移。"""
        lead = lead_of(c) if c.get("pair_img") else ""
        if not lead:
            return None
        tl = sum(HL.n_lines(seg, HL.SZ["title"], HL.TITLE_W) for seg in str(c.get("title", "")).split("\n"))
        lh1 = HL.SZ["body"] * 1.12 / 72.0
        n = HL.n_lines(lead, HL.SZ["body"], HL.TITLE_W)
        y = HL.TITLE_Y + tl * HL.SZ["title"] * 1.12 / 72.0 + 0.08
        img_y = max(y0, y + n * lh1 + 0.12)
        return {"lead": lead, "y": y, "h": n * lh1, "img_y": img_y, "img_h": y0 + h0 - img_y}

    def build(deck, base, max_side, quality, bg_pt):
        env.update(base=base, max_side=max_side, quality=quality)
        return orig_build(deck, base, max_side, quality, bg_pt)

    def tri_g(c):
        """網頁版的三格：classic 的幾何沒有白邊，圖框高＝格寬÷長寬比；上緣貼著引言。"""
        g = geom(c)
        return {"x": tri_x(), "y": g["img_y"] if g else y0, "w": TRI_W, "h": tri_h(0.0)}

    def kind_of(c):
        # html_lab_deck.build() 每一頁最先呼叫 kind_of（在 slot_side 之前）：三格頁把共用的 IMG_X 加上 mid
        cur["c"] = c
        t = tri_g(c) if (c.get("pair_img") and c.get("food_img")) else None
        cur["t"] = t
        if t:
            set_img_x(G, t["x"])
            HL.IMG_W = t["w"]
        else:
            if G.IMG_X != x0:
                set_img_x(G, x0)
            HL.IMG_W = w0
        return orig_kind(c)

    def panel_html(side):
        t = cur.get("t")
        if not t:
            return orig_panel(side)
        return "".join(HL.box(t["x"][k], t["y"], t["w"], t["h"], style=f"background:#{HL.PANEL}") for k in TRI_SIDES)

    def img_bottom(spec, side, t):
        """網頁版一格裡的圖（等比、置中，同 html_lab_deck.image_html）的下緣（吋）；圖檔不存在回傳 None。"""
        ap = os.path.normpath(os.path.join(env["base"], spec.get("path", "")))
        if not os.path.exists(ap):
            return None
        from PIL import Image
        iw, ih = Image.open(ap).size
        w, h = t["w"], t["h"]
        dw, dh = (w, w * ih / iw) if iw / ih > w / h else (h * iw / ih, h)
        return t["y"] + (h - dh) / 2 + dh

    def cap_html(spec, side, t):
        b = img_bottom(spec, side, t)
        if b is None:
            return ""
        return HL.box(t["x"][side], b + TRI_CAP_GAP, t["w"], 0.5,
                      HL.ptxt(spec.get("cap", ""), TRI_CAP_PT, "text-align:center;color:#595959"))

    def credit_html(spec, t):
        b = img_bottom(spec, "right", t)
        lines = credit_lines(G, credit_text(spec.get("credit")), t["w"])
        if b is None or not lines:
            return ""
        return HL.box(t["x"]["right"], b + 0.04, t["w"], 0.6,
                      "".join(HL.ptxt(ln, HL.SZ["credit"], "color:#595959") for ln in lines))

    def image_html(c, base, side, max_side, quality):
        t = cur.get("t") if cur.get("c") is c else None
        if t:
            HL.IMG_Y, HL.IMG_H = t["y"], t["h"]
        else:
            g = geom(c)
            HL.IMG_Y, HL.IMG_H = (g["img_y"], g["img_h"]) if g else (y0, h0)
        return orig_image(c, base, side, max_side, quality)

    def side_html(c, side):
        p = c.get("pair_img")
        if not p:
            HL.IMG_Y, HL.IMG_H = y0, h0
            return orig_side(c, side)
        t = cur.get("t") if cur.get("c") is c else None
        if t:      # 三格頁：left 食物圖、right 截圖（mid 的示意圖 build 已經畫了），再補食物與示意圖的圖說
            g = geom(c)
            HL.IMG_Y, HL.IMG_H = t["y"], t["h"]
            out = orig_image({"img": c["food_img"]}, env["base"], "left", env["max_side"], env["quality"])
            out += orig_image({"img": {k: v for k, v in p.items() if k != "credit"}}, env["base"], "right",
                              env["max_side"], env["quality"])
            out += cap_html(c["food_img"], "left", t) + cap_html(c.get("img") or {}, "mid", t) + credit_html(p, t)
            if g:
                out += HL.box((HL.SW - HL.TITLE_W) / 2, g["y"], HL.TITLE_W, g["h"] + 0.05,
                              HL.ptxt(g["lead"], HL.SZ["body"], "text-align:center"))
            HL.IMG_Y, HL.IMG_H = y0, h0
            return out
        g = geom(c)
        HL.IMG_Y, HL.IMG_H = (g["img_y"], g["img_h"]) if g else (y0, h0)
        other = "left" if side == "right" else "right"
        out = orig_image({"img": p}, env["base"], other, env["max_side"], env["quality"])
        if g:
            out += HL.box((HL.SW - HL.TITLE_W) / 2, g["y"], HL.TITLE_W, g["h"] + 0.05,
                          HL.ptxt(g["lead"], HL.SZ["body"], "text-align:center"))
        HL.IMG_Y, HL.IMG_H = y0, h0
        return out

    orig_bg_html = HL.bg_html

    def bg_html(c, bg_pt):
        pages = orig_bg_html(c, bg_pt)
        if c.get("tree") and pages:
            pages[0] = pages[0] + tree_html(HL, G, c["tree"])
        return pages

    HL.bg_html = bg_html
    HL.build, HL.side_html, HL.image_html = build, side_html, image_html
    HL.kind_of, HL.panel_html = kind_of, panel_html
    sys.argv = ["html_lab_deck.py", deck_path] + rest
    try:
        return HL.main()
    finally:
        HL.IMG_Y, HL.IMG_H, HL.IMG_W = y0, h0, w0
        set_img_x(G, x0)


TRI_SEEN = []   # run_leads 量到的三格頁（id、圖框）：給 main 印「三格」


def run_leads(paths, style):
    """只量對照頁的標題與引言（給 check_cases_lab.py 與人看）。回傳 [(id, 標題行數, 引言行數, 圖的比例, 問題)]。
    三格頁的比例寫 1（三格不縮），另外量兩格的圖說與三格的下緣（問題寫成「三格：…」，接在引言的問題後面）；三格頁記在 TRI_SEEN。"""
    import gen_lab_pptx as G
    G.use_style(style)
    remember_defaults(G)
    rows = []
    for p in paths:
        obj = json.load(open(p, encoding="utf-8"))
        slides = [c for sec in obj["sections"] for c in sec.get("slides", [])] if "sections" in obj else obj.get("slides", [])
        for c in slides:
            if (c.get("kind") or "shot") != "sc" and not c.get("pair"):
                if lead_of(c):
                    rows.append((c.get("id", ""), 0, 0, 1.0, "lead 只有示意圖對照頁會畫出來"))
                continue
            g = lead_geom(G, c)
            tri = []
            if is_tri(c):
                t = tri_geom(G, g)
                TRI_SEEN.append((c.get("id", ""), t))
                f = c.get("food") or c.get("food_img") or {}
                tri = cap_probs(G, f.get("cap"), "食物圖的") + cap_probs(G, (c.get("img") or {}).get("cap"), "示意圖的")
                if t["bottom"] > G.SH - 0.1:
                    tri.append(f"三格與圖說超出頁面（下緣 {t['bottom']:.2f} 吋）")
            if not g:
                rows.append((c.get("id", ""), G.title_lines(c.get("title", "")), 0, 1.0, "對照頁沒有引言（lead）"))
                continue
            prob = "；".join((["引言超過兩行"] if g["lines"] > LEAD_MAX_LINES else []) + ["三格：" + x for x in tri])
            rows.append((c.get("id", ""), g["title_lines"], g["lines"], g["scale"], prob))
    return rows


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("pptx", "html", "leads"):
        print(__doc__)
        return 2
    mode, deck_path, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
    if mode == "leads":
        style = "slate"
        paths = [deck_path]
        it = iter(rest)
        for x in it:
            if x == "--style":
                style = next(it)
            else:
                paths.append(x)
        bad = 0
        rows = run_leads(paths, style)
        tri = dict(TRI_SEEN)
        for cid, tl, ll, sc, prob in rows:
            size = (f"三格（每格 {tri[cid]['w']:.2f}×{tri[cid]['h']:.2f} 吋）" if cid in tri else f"圖 {sc * 100:.0f}%")
            print(f"{cid}｜標題 {tl} 行｜引言 {ll} 行｜{size}" + (f"｜{prob}" if prob else ""))
            bad += 1 if (prob.startswith("引言超過") or "三格：" in prob) else 0
        return 1 if bad else 0
    out, n, problems = resolve(deck_path)
    print(f"示意圖對照頁 {n} 頁 -> {out}")
    for p in problems:
        print("  [pair] " + p)
    rc = run_pptx(out, rest) if mode == "pptx" else run_html(out, rest)
    return 1 if problems else rc


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

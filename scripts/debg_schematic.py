# -*- coding: utf-8 -*-
"""示意圖母圖外圍透明去背（RGBA）與 HTML 標籤圖底色同步工具。

緣由（2026-11-28）：slate 設計系統的內容張底色為淡冰藍灰（#F8FAFC），純白矩形底的示意圖放上去會有白框色塊。
本工具對無字素雅示意圖母圖（*_M.png）執行「邊界連通洪水演算法（border-connected flood fill）」：
  1. 先緊貼繪圖內容外框裁切（保留約 2% 乾淨邊距，避免自帶過大白邊壓縮投影片圖區）。
  2. 從四邊外框連通的純白／近白畫布像素設為 alpha = 0（完全透明），並對交界處 1px 反鋸齒像素做柔邊去白暈（un-matting）。
  3. 圖內被組織線條封閉的白色結構（如精原細胞透明肝醣胞質、空泡狀異型核周空暈、細精小管管腔、網狀微囊腔、軟骨陷窩）
     因不與四邊連通，100% 保留不透明純白，不會被誤挖空。
  4. 可選 `--spec <標籤.json>`：一併把 JSON 的 "halo" 設為 false、呼叫 label_image.py 產出圖版 `*_標籤.png`，
     並將 `*_標籤.png` 外圍白底染為投影片底色（預設 #F8FAFC），使 PPTX、PDF 與 HTML 三版皆無白框色塊。

用法：
  python debg_schematic.py <輸入圖.jpg|png> --out <母圖_M.png> [--no-crop] [--feather-y 0.08]
  python debg_schematic.py --spec <標籤規格.json> [--bg F8FAFC] [--check-box 12.13x4.68]
  python debg_schematic.py --batch-specs "<課程>/_archive/runway/labels_nb/*.json" [--bg F8FAFC]
"""
import argparse
import glob
import json
import os
import subprocess
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def crop_tight_white(im, pad_frac=0.02, white_thr=246):
    rgb = np.array(im.convert("RGB"), dtype=np.uint8)
    non_white = np.any(rgb < white_thr, axis=2)
    ys, xs = np.where(non_white)
    if len(xs) == 0:
        return im
    h, w, _ = rgb.shape
    px = max(6, int(round(w * pad_frac)))
    py = max(6, int(round(h * pad_frac)))
    x0, x1 = max(0, int(xs.min()) - px), min(w, int(xs.max()) + px + 1)
    y0, y1 = max(0, int(ys.min()) - py), min(h, int(ys.max()) + py + 1)
    return im.crop((x0, y0, x1, y1))


def border_flood_mask(rgb, min_val=242, max_chroma=14):
    h, w, _ = rgb.shape
    mn = rgb.min(axis=2)
    mx = rgb.max(axis=2)
    cand = (mn >= min_val) & ((mx - mn) <= max_chroma)
    vis = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if cand[0, x] and not vis[0, x]:
            vis[0, x] = True
            q.append((0, x))
        if cand[h - 1, x] and not vis[h - 1, x]:
            vis[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if cand[y, 0] and not vis[y, 0]:
            vis[y, 0] = True
            q.append((y, 0))
        if cand[y, w - 1] and not vis[y, w - 1]:
            vis[y, w - 1] = True
            q.append((y, w - 1))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not vis[ny, nx] and cand[ny, nx]:
                vis[ny, nx] = True
                q.append((ny, nx))
    return vis, mn, mx


def make_transparent_rgba(src_path, out_path, crop_first=True, feather_y=0.0):
    im = Image.open(src_path)
    if im.mode == "RGBA":
        arr0 = np.array(im, dtype=np.uint8)
        if np.any(arr0[:, :, 3] < 250):
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            im = Image.alpha_composite(bg, im)
    im_rgb = im.convert("RGB")
    if crop_first:
        im_rgb = crop_tight_white(im_rgb, pad_frac=0.02, white_thr=246)
    rgb = np.array(im_rgb, dtype=np.int16)
    h, w, _ = rgb.shape
    bg_mask, mn, mx = border_flood_mask(rgb, min_val=242, max_chroma=14)

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, :3] = rgb.astype(np.uint8)
    rgba[:, :, 3] = 255
    rgba[bg_mask, 3] = 0

    # 1px anti-aliased fringe un-matting around transparent boundary
    pad_bg = np.pad(bg_mask, 1, mode="constant", constant_values=True)
    nbr_bg = pad_bg[:-2, 1:-1] | pad_bg[2:, 1:-1] | pad_bg[1:-1, :-2] | pad_bg[1:-1, 2:]
    fringe = (~bg_mask) & nbr_bg & (mn >= 225) & ((mx - mn) <= 22)
    if np.any(fringe):
        alpha_f = np.clip((255.0 - mn[fringe].astype(np.float32)) / 30.0, 0.08, 1.0)
        for c in range(3):
            ch = rgba[:, :, c][fringe].astype(np.float32)
            unmatted = np.clip((ch - (1.0 - alpha_f) * 255.0) / alpha_f, 0.0, 255.0)
            rgba[:, :, c][fringe] = np.round(unmatted).astype(np.uint8)
        rgba[:, :, 3][fringe] = np.round(alpha_f * 255.0).astype(np.uint8)

    if feather_y > 0:
        y_ramp = np.ones((h, 1), dtype=np.float32)
        n = max(2, int(round(feather_y * h)))
        y_ramp[:n, 0] = np.linspace(0.0, 1.0, n)
        y_ramp[h - n :, 0] = np.linspace(1.0, 0.0, n)
        rgba[:, :, 3] = np.round(rgba[:, :, 3].astype(np.float32) * y_ramp).astype(np.uint8)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    Image.fromarray(rgba, mode="RGBA").save(out_path, optimize=True)
    pct = 100.0 * float(bg_mask.sum()) / float(h * w)
    print(f"[RGBA] {os.path.basename(out_path)} ({w}x{h}): {pct:.1f}% outer transparent")


def tint_labeled_png_bg(png_path, bg_hex="F8FAFC"):
    bg_hex = bg_hex.lstrip("#")
    target = (int(bg_hex[0:2], 16), int(bg_hex[2:4], 16), int(bg_hex[4:6], 16))
    im = Image.open(png_path).convert("RGB")
    rgb = np.array(im, dtype=np.int16)
    bg_mask, _, _ = border_flood_mask(rgb, min_val=248, max_chroma=8)
    out = rgb.astype(np.uint8)
    out[bg_mask, 0], out[bg_mask, 1], out[bg_mask, 2] = target
    Image.fromarray(out, mode="RGB").save(png_path, optimize=True)


def check_side_margin_clearance(spec_path, box_w=12.13, box_h=4.68):
    """檢查 label_shapes 在 PowerPoint 實排時左右標籤是否會壓到母圖邊緣。"""
    d = json.load(open(spec_path, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(spec_path))
    img_p = d["image"] if os.path.isabs(d["image"]) else os.path.normpath(os.path.join(base, d["image"]))
    iw, ih = Image.open(img_p).size
    m = d.get("margins") or {}
    ml, mr, mt, mb = float(m.get("left", 0)), float(m.get("right", 0)), float(m.get("top", 0)), float(m.get("bottom", 0))
    W, H = iw * (1 + ml + mr), ih * (1 + mt + mb)
    far, iar = box_w / box_h, W / H
    dw, _ = (box_w, box_w / iar) if iar > far else (box_h * iar, box_h)
    bw = iw * (dw / W)
    Lk, Rk = ml * bw, mr * bw

    fd = "/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts/MSJH.ttf"
    font_p = next((p for p in [fd, "/System/Library/Fonts/PingFang.ttc"] if os.path.exists(p)), None)
    if not font_p:
        return []
    pt = float(d.get("label_pt", 24.5))
    pad = 0.35 * pt / 72.0
    fnt = ImageFont.truetype(font_p, max(12, round(pt * 10)))
    dr = ImageDraw.Draw(Image.new("RGB", (64, 64)))
    warns = []
    for lb in d.get("labels", []):
        if "at" in lb or lb.get("side") not in ("left", "right", None):
            continue
        side = lb.get("side", "left")
        lines = [lb["zh"]] + ([f"({lb['en']})"] if lb.get("en") else [])
        tw = max(((dr.textbbox((0, 0), t, font=fnt)[2] - dr.textbbox((0, 0), t, font=fnt)[0]) / 10.0) / 72.0 * 1.04 + 0.05 for t in lines)
        avail = Lk if side == "left" else Rk
        if tw + 2.0 * pad > avail:
            warns.append(f"{os.path.basename(spec_path)} [{side}]「{lb['zh']}」寬 {tw:.2f}in > 白邊 {avail:.2f}in（建議加大 margins.{side}）")
    return warns


def process_spec(spec_path, bg_hex="F8FAFC", box_wh=(12.13, 4.68)):
    d = json.load(open(spec_path, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(spec_path))
    img_p = d["image"] if os.path.isabs(d["image"]) else os.path.normpath(os.path.join(base, d["image"]))
    out_p = d["out"] if os.path.isabs(d["out"]) else os.path.normpath(os.path.join(base, d["out"]))
    make_transparent_rgba(img_p, img_p, crop_first=False)
    if d.get("halo", False) is not False:
        d["halo"] = False
        json.dump(d, open(spec_path, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    label_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "label_image.py")
    r = subprocess.run([sys.executable, label_py, spec_path], capture_output=True, text=True, encoding="utf-8")
    print(r.stdout.strip())
    if r.returncode != 0:
        if r.stderr:
            print(r.stderr.strip(), file=sys.stderr)
        return False
    tint_labeled_png_bg(out_p, bg_hex=bg_hex)
    for w in check_side_margin_clearance(spec_path, box_wh[0], box_wh[1]):
        print("[WARN]", w)
    return True


def main():
    ap = argparse.ArgumentParser(description="示意圖母圖 RGBA 外圍透明去背與 HTML 標籤圖底色同步")
    ap.add_argument("src", nargs="?", help="原始影像路徑（JPG/PNG）")
    ap.add_argument("--out", help="輸出的透明 RGBA 母圖路徑")
    ap.add_argument("--no-crop", action="store_true", help="不裁切外圍多餘白邊")
    ap.add_argument("--feather-y", type=float, default=0.0, help="上下邊緣垂直漸層柔化比例（例 0.08 給軀幹解剖圖）")
    ap.add_argument("--spec", help="單一 label_image JSON 規格檔：母圖去背＋halo:false＋重產標籤圖並染底")
    ap.add_argument("--batch-specs", help="glob 萬用字元批次處理多份 JSON 規格檔")
    ap.add_argument("--bg", default="F8FAFC", help="HTML 標籤圖外圍底色六碼（預設 F8FAFC）")
    ap.add_argument("--check-box", default="12.13x4.68", help="flash 圖區寬x高吋（檢查標籤是否壓圖）")
    a = ap.parse_args()
    bw, bh = [float(x) for x in a.check_box.lower().split("x")]

    if a.src:
        out = a.out or a.src
        make_transparent_rgba(a.src, out, crop_first=not a.no_crop, feather_y=a.feather_y)
        return 0
    specs = []
    if a.spec:
        specs.append(a.spec)
    if a.batch_specs:
        specs.extend(sorted(glob.glob(a.batch_specs)))
    if not specs:
        ap.print_help()
        return 1
    ok = True
    for sp in specs:
        if not process_spec(sp, bg_hex=a.bg, box_wh=(bw, bh)):
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

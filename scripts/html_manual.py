# -*- coding: utf-8 -*-
"""產生 Mac 講台翻頁式「教師參考手冊 HTML」：不附原投影片截圖、提高原文比例（30%–40%）、重點頁內嵌向量 SVG 示意圖。

教師 2026-11-28 明令、2026-11-29 升級（AGENTS.md 硬規則 24）：
- 上課用 iPad（Notability）投影並畫記，講台旁放 Mac 看這份 1 對 1 對齊張號的單檔翻頁 HTML。
- 網頁「不附原投影片截圖」（原投影片已在 iPad 上），檔案維持 <600 KB 輕量單檔，Dropbox 與 OneDrive 皆秒傳。
- 西醫病理內容張、國考題張、中醫融合與辨證張「逐張全寫」：
  1. 原文比例約 30%–40%：每張附 Robbins 11e（及 WHO／指引文獻）關鍵英文原句摘錄（中醫張附典籍條文原文），
     且中文段落內的專有名詞、形態特徵、染色與分子機轉自然使用英文原文術語，避免生硬純中譯。
  2. 重點頁內嵌向量 SVG 結構／機轉／鑑別簡圖（每講約 15–25 張）：以 CSS 變數繪製深淺色自適應之乾淨向量簡圖，
     輔助講台快速掌握空間層次、致病軸線與鑑別分支。
- 嚴禁混入事實帳代號（如 S12-052）或管線改稿備註（如 refine 移下、revise:、fix:deck）。

輸入 JSON 格式（預設讀 <課程>/_archive/build/manual_<deck>.json）：
  {
    "<slide_id>": {
      "cat": "西醫病理｜機轉",
      "quotes": [
        {"src": "Robbins 11e p.816", "text": "The GBM is largely synthesized by podocytes..."}
      ],
      "svg": "<svg viewBox=\"0 0 860 210\" ...>...</svg>",
      "svg_caption": "圖解：過濾屏障三層結構與電荷／孔徑雙重篩選",
      "items": [
        {"tag": "段標", "text": "內容…（亦支援可選欄 quote / quote_src）"}
      ]
    }
  }
  課本（Robbins）自己前後不一的那一張（2026-12-09；AGENTS.md 硬規則 1、24）：items 裡加一段 {"tag": "課本前後不一", "text": "兩處各怎麼寫、各在哪一頁"}，
  照一般的段落畫（小標顯示成【課本前後不一】），不另加欄位；兩處的英文原句照事實編號填進 quotes。

用法：
  cd <kit>/scripts && SLIDEKIT_MATERIALS=<materials> PYTHONIOENCODING=utf-8 python html_manual.py \
      --course <課程> [--deck <deck>] [--data <manual.json>] [--out <檔案.html>] \
      [--min-chars 500] [--max-chars 980] [--min-orig-pct 28] [--min-svgs 12] [--strict]
"""
import argparse
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import build_deck, load_course  # noqa: E402

NOISE_PATTERNS = [
    (re.compile(r"\bS\d{2}-\d{3}\b"), "事實帳代號（Sxx-xxx）"),
    (re.compile(r"refine\s*移下|移下投影片", re.I), "管線改稿標記（refine 移下）"),
    (re.compile(r"\brevise\s*:|\bfix:deck\b", re.I), "管線修訂紀錄（revise/fix:deck）"),
    (re.compile(r"<!--|-->"), "HTML 註解殘留"),
]

MARKUP_COLOR = {
    "橘": "hl-orange",
    "藍": "hl-blue",
    "紅": "hl-red",
}

EN_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[./+-][A-Za-z0-9]+)*")
EN_OR_NUM_RE = re.compile(r"[A-Za-z0-9]+(?:[./+-][A-Za-z0-9]+)*")
CJK_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]")
BARE_AMP_RE = re.compile(r"&(?!(?:[a-zA-Z][a-zA-Z0-9]*|#\d+|#x[0-9a-fA-F]+);)")


def strip_slide_markup(text):
    if not text:
        return ""
    s = text.replace("⏎", " ")
    s = re.sub(r"\[\[(?:橘|藍|紅|灰|粗):([^\]]+)\]\]", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def _clean_for_count(text):
    if not text:
        return ""
    s = re.sub(r"\[\[(?:橘|藍|紅|灰|粗):([^\]]+)\]\]", r"\1", text)
    return s.replace("**", " ").replace("`", " ")


def visible_char_len(text):
    """標準中英混排字數（中文字數＋英文／數字詞數），避免雙語括號與學名字母虛增字數。"""
    s = _clean_for_count(text)
    if not s:
        return 0
    return len(CJK_RE.findall(s)) + len(EN_OR_NUM_RE.findall(s))


def orig_equiv_units(text, is_verbatim_quote=False):
    """計算視覺閱讀當量（1 中文字 = 1.0 單位；1 英文專業詞 = 2.0 單位）。
    回傳 (orig_units, total_units, cjk_count, en_word_count)。
    - 若為 quotes 原文引文塊（Robbins 英文原句或中醫典籍條文）：整段皆計入原文當量。
    - 若為一般解說段落：其中的英文專業術語／縮寫計入原文當量，中文解說計入非原文當量。
    """
    s = _clean_for_count(text)
    if not s:
        return 0.0, 0.0, 0, 0
    n_cjk = len(CJK_RE.findall(s))
    n_en = len(EN_WORD_RE.findall(s))
    tot = n_cjk * 1.0 + n_en * 2.0
    if is_verbatim_quote:
        return tot, tot, n_cjk, n_en
    return n_en * 2.0, tot, n_cjk, n_en


def format_inline(text):
    esc = html.escape(text or "")
    esc = re.sub(
        r"\[\[(橘|藍|紅):([^\]]+)\]\]",
        lambda m: f'<strong class="{MARKUP_COLOR[m.group(1)]}">{m.group(2)}</strong>',
        esc,
    )
    esc = re.sub(r"\[\[(?:粗|灰):([^\]]+)\]\]", r"<strong>\1</strong>", esc)
    esc = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", esc)
    esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
    esc = esc.replace("\n", "<br>")
    return esc


def sanitize_and_validate_svg(svg_raw):
    """清理 SVG 內部註解與裸 & 符號，並驗證 SVG 為合法的純向量 XML（禁內嵌點陣圖與外部連線）。回傳 (clean_svg, err_msg)。"""
    s = (svg_raw or "").strip()
    if not s:
        return "", None
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S).strip()
    s = BARE_AMP_RE.sub("&amp;", s)
    if not s.lower().startswith("<svg"):
        return s, "SVG 必須以 <svg 開頭"
    if re.search(r"<image\b|data:image/|https?://", s, re.I):
        return s, "SVG 禁止內嵌點陣圖 (<image>/data:image) 或外部網址"
    try:
        root = ET.fromstring(s)
    except ET.ParseError as exc:
        return s, f"SVG XML 語法錯誤：{exc}"
    vb = root.attrib.get("viewBox") or root.attrib.get("viewbox")
    if not vb:
        return s, "SVG 缺少 viewBox 屬性"
    return s, None


def classify_badge(slide, cat_text):
    st = slide.get("type") or ""
    sid = slide.get("id") or ""
    cat = cat_text or ""
    if st in ("title", "divider"):
        return "badge-div", cat or ("封面" if st == "title" else "分節導覽")
    if st == "quiz" or "-q-" in sid:
        return "badge-quiz", cat or "國考解析"
    if slide.get("fuse") or "-fuse-" in sid or "中醫" in cat or "辨證" in cat:
        return "badge-tcm", cat or "中醫對照"
    return "badge-west", cat or "西醫病理"


def load_manual_entries(path):
    raw = json.load(open(path, encoding="utf-8"))
    if isinstance(raw, dict) and "slides" in raw and isinstance(raw["slides"], (list, dict)):
        raw = raw["slides"]
    out = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            out[str(k)] = v
    elif isinstance(raw, list):
        for row in raw:
            sid = str(row.get("id") or row.get("slug") or "").strip()
            if sid:
                out[sid] = row
    else:
        raise ValueError("JSON 頂層須為 dict 或 list")
    return out


CSS = """
:root {
  --bg: #F1F5F9;
  --surface: #FFFFFF;
  --surface-alt: #F8FAFC;
  --ink: #0F172A;
  --ink-sec: #334155;
  --muted: #64748B;
  --border: #CBD5E1;
  --border-soft: #E2E8F0;
  --topbar: #0F172A;
  --topbar-ink: #F8FAFC;
  --accent: #1D4ED8;
  --accent-soft: #EFF6FF;
  --quote-bg: #F8FAFC;
  --quote-border: #2563EB;
  --orange: #C2410C;
  --red: #B91C1C;
  --tcm: #0F766E;
  --tcm-soft: #F0FDFA;
  --quiz: #B45309;
  --quiz-soft: #FFFBEB;
  --font-px: 19px;
  --svg-bg: #F8FAFC;
  --svg-card: #FFFFFF;
  --svg-card-alt: #EFF6FF;
  --svg-ink: #0F172A;
  --svg-sec: #334155;
  --svg-muted: #64748B;
  --svg-line: #64748B;
  --svg-border: #CBD5E1;
  --svg-blue: #1D4ED8;
  --svg-blue-fill: #DBEAFE;
  --svg-orange: #C2410C;
  --svg-orange-fill: #FFEDD5;
  --svg-red: #B91C1C;
  --svg-red-fill: #FEE2E2;
  --svg-teal: #0F766E;
  --svg-teal-fill: #CCFBF1;
  --svg-purple: #6D28D9;
  --svg-purple-fill: #EDE9FE;
  --svg-amber: #B45309;
  --svg-amber-fill: #FEF3C7;
}
body.dark {
  --bg: #0B1120;
  --surface: #131C31;
  --surface-alt: #192540;
  --ink: #F1F5F9;
  --ink-sec: #CBD5E1;
  --muted: #94A3B8;
  --border: #334155;
  --border-soft: #1E293B;
  --topbar: #060B16;
  --topbar-ink: #F8FAFC;
  --accent: #60A5FA;
  --accent-soft: #172554;
  --quote-bg: #16223B;
  --quote-border: #60A5FA;
  --orange: #FB923C;
  --red: #F87171;
  --tcm: #2DD4BF;
  --tcm-soft: #132F2E;
  --quiz: #FBBF24;
  --quiz-soft: #2E2111;
  --svg-bg: #0F172A;
  --svg-card: #1E293B;
  --svg-card-alt: #172554;
  --svg-ink: #F1F5F9;
  --svg-sec: #CBD5E1;
  --svg-muted: #94A3B8;
  --svg-line: #94A3B8;
  --svg-border: #475569;
  --svg-blue: #60A5FA;
  --svg-blue-fill: #1E3A8A;
  --svg-orange: #FB923C;
  --svg-orange-fill: #431407;
  --svg-red: #F87171;
  --svg-red-fill: #450A0A;
  --svg-teal: #2DD4BF;
  --svg-teal-fill: #115E59;
  --svg-purple: #C4B5FD;
  --svg-purple-fill: #2E1065;
  --svg-amber: #FBBF24;
  --svg-amber-fill: #451A03;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: 'PingFang TC', 'Microsoft JhengHei', '微軟正黑體', 'Noto Sans TC', -apple-system, sans-serif;
  -webkit-font-smoothing: antialiased;
}
.topbar {
  position: sticky;
  top: 0;
  z-index: 30;
  background: var(--topbar);
  color: var(--topbar-ink);
  padding: 8px 18px;
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  border-bottom: 1px solid rgba(255,255,255,0.12);
}
.brand {
  font-weight: 700;
  font-size: 15px;
  letter-spacing: 0.02em;
  margin-right: 4px;
  white-space: nowrap;
}
.sec-nav {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.sec-btn, .ctrl-btn {
  background: rgba(255,255,255,0.1);
  color: #E2E8F0;
  border: 1px solid rgba(255,255,255,0.18);
  border-radius: 6px;
  padding: 4px 10px;
  font-size: 13px;
  font-family: inherit;
  cursor: pointer;
  transition: background 0.12s;
}
.sec-btn:hover, .ctrl-btn:hover { background: rgba(255,255,255,0.2); }
.sec-btn.active {
  background: #2563EB;
  border-color: #60A5FA;
  color: #FFFFFF;
  font-weight: 700;
}
.spacer { flex: 1; min-width: 8px; }
.jump-sel {
  background: #1E293B;
  color: #F8FAFC;
  border: 1px solid rgba(255,255,255,0.24);
  border-radius: 6px;
  padding: 4px 8px;
  font-size: 13px;
  font-family: inherit;
  max-width: 270px;
}
.search-box {
  background: #1E293B;
  color: #F8FAFC;
  border: 1px solid rgba(255,255,255,0.24);
  border-radius: 6px;
  padding: 4px 9px;
  font-size: 13px;
  font-family: inherit;
  width: 155px;
}
.search-box::placeholder { color: #94A3B8; }
.font-readout {
  font-size: 12px;
  color: #CBD5E1;
  min-width: 34px;
  text-align: center;
}
.stage {
  max-width: 1160px;
  margin: 14px auto 72px;
  padding: 0 18px;
}
.card {
  display: none;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 18px 24px 22px;
  box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
}
.card.active { display: block; }
body.all-mode .card {
  display: block;
  margin-bottom: 18px;
}
.card-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
  padding-bottom: 11px;
  margin-bottom: 13px;
  border-bottom: 2px solid var(--border-soft);
}
.num-pill {
  background: var(--accent);
  color: #FFFFFF;
  font-weight: 800;
  font-size: 18px;
  padding: 3px 12px;
  border-radius: 7px;
  letter-spacing: 0.02em;
  white-space: nowrap;
}
body.dark .num-pill { color: #0B1120; }
.badge {
  font-size: 13px;
  font-weight: 700;
  padding: 3px 10px;
  border-radius: 6px;
  white-space: nowrap;
}
.badge-west { background: var(--accent-soft); color: var(--accent); border: 1px solid var(--accent); }
.badge-tcm { background: var(--tcm-soft); color: var(--tcm); border: 1px solid var(--tcm); }
.badge-quiz { background: var(--quiz-soft); color: var(--quiz); border: 1px solid var(--quiz); }
.badge-div { background: var(--surface-alt); color: var(--muted); border: 1px solid var(--border); }
.svg-pill {
  font-size: 12.5px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 6px;
  background: var(--svg-purple-fill);
  color: var(--svg-purple);
  border: 1px solid var(--svg-purple);
  white-space: nowrap;
}
.meta-chip {
  font-size: 13px;
  color: var(--muted);
  font-weight: 600;
}
.slide-title {
  width: 100%;
  margin: 4px 0 0;
  font-size: calc(var(--font-px) + 5px);
  font-weight: 800;
  line-height: 1.3;
  color: var(--ink);
}
.quote-panel {
  background: var(--quote-bg);
  border: 1px solid var(--border);
  border-left: 4px solid var(--quote-border);
  border-radius: 9px;
  padding: 10px 15px;
  margin-bottom: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.card[data-kind="badge-tcm"] .quote-panel { border-left-color: var(--tcm); }
.card[data-kind="badge-quiz"] .quote-panel { border-left-color: var(--quiz); }
.quote-row {
  font-size: calc(var(--font-px) - 0.5px);
  line-height: 1.56;
  color: var(--ink);
}
.quote-src {
  display: inline-block;
  font-family: ui-sans-serif, -apple-system, 'PingFang TC', sans-serif;
  font-size: calc(var(--font-px) - 4px);
  font-weight: 800;
  color: var(--accent);
  background: var(--accent-soft);
  border-radius: 5px;
  padding: 1px 7px;
  margin-right: 8px;
  vertical-align: baseline;
}
.card[data-kind="badge-tcm"] .quote-src { color: var(--tcm); background: var(--tcm-soft); }
.card[data-kind="badge-quiz"] .quote-src { color: var(--quiz); background: var(--quiz-soft); }
.quote-body {
  font-family: 'Charter', 'Georgia', 'Source Serif 4', 'PingFang TC', 'Kaiti TC', 'Microsoft JhengHei', serif;
  color: var(--ink);
}
.quote-body.classical {
  font-family: 'Kaiti TC', 'STKaiti', 'PingFang TC', 'Microsoft JhengHei', serif;
  font-size: var(--font-px);
}
.svg-panel {
  margin: 0 0 13px;
  background: var(--svg-bg);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px 14px 8px;
  cursor: zoom-in;
  transition: box-shadow 0.15s;
}
.svg-panel:hover {
  border-color: var(--accent);
}
.svg-panel.zoomed {
  cursor: zoom-out;
}
.svg-canvas {
  width: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
  overflow-x: auto;
}
.svg-canvas svg {
  width: 100%;
  max-width: 960px;
  max-height: 255px;
  height: auto;
  display: block;
  font-family: 'PingFang TC', 'Microsoft JhengHei', -apple-system, sans-serif;
}
.svg-panel.zoomed .svg-canvas svg {
  max-width: 100%;
  max-height: 520px;
}
.svg-cap {
  margin-top: 6px;
  font-size: calc(var(--font-px) - 4px);
  color: var(--muted);
  text-align: center;
  font-weight: 600;
}
.blocks {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
body.two-col .blocks {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 11px;
}
@media (max-width: 820px) {
  body.two-col .blocks { grid-template-columns: 1fr; }
}
.blk {
  background: var(--surface-alt);
  border: 1px solid var(--border-soft);
  border-left: 4px solid var(--accent);
  border-radius: 8px;
  padding: 10px 15px;
}
.card[data-kind="badge-tcm"] .blk { border-left-color: var(--tcm); }
.card[data-kind="badge-quiz"] .blk { border-left-color: var(--quiz); }
.blk-quote {
  margin: 0 0 7px;
  padding: 5px 10px;
  background: var(--surface);
  border-left: 3px solid var(--quote-border);
  border-radius: 5px;
  font-family: 'Charter', 'Georgia', 'PingFang TC', serif;
  font-size: calc(var(--font-px) - 1.5px);
  line-height: 1.5;
  color: var(--ink-sec);
}
.blk-tag {
  display: inline-block;
  font-size: calc(var(--font-px) - 3px);
  font-weight: 800;
  color: var(--accent);
  margin-right: 8px;
  letter-spacing: 0.02em;
}
.card[data-kind="badge-tcm"] .blk-tag { color: var(--tcm); }
.card[data-kind="badge-quiz"] .blk-tag { color: var(--quiz); }
.blk-text, .quote-body {
  font-size: var(--font-px);
  line-height: 1.64;
  color: var(--ink);
}
.quote-body {
  font-size: calc(var(--font-px) - 0.5px);
  line-height: 1.55;
}
.blk-text strong, .quote-body strong { font-weight: 800; color: var(--ink); }
.blk-text strong.hl-orange, .quote-body strong.hl-orange { color: var(--orange); }
.blk-text strong.hl-blue, .quote-body strong.hl-blue { color: var(--accent); }
.blk-text strong.hl-red, .quote-body strong.hl-red { color: var(--red); }
.blk-text code, .quote-body code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.9em;
  background: rgba(100, 116, 139, 0.14);
  padding: 1px 5px;
  border-radius: 4px;
}
.footbar {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 25;
  background: var(--surface);
  border-top: 1px solid var(--border);
  padding: 8px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  font-size: 14px;
}
body.all-mode .footbar { display: none; }
.nav-btn {
  background: var(--surface-alt);
  color: var(--ink);
  border: 1px solid var(--border);
  border-radius: 7px;
  padding: 6px 14px;
  font-size: 14px;
  font-family: inherit;
  font-weight: 600;
  cursor: pointer;
  max-width: 42vw;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.nav-btn:hover:not(:disabled) { border-color: var(--accent); color: var(--accent); }
.nav-btn:disabled { opacity: 0.4; cursor: default; }
.prog-info {
  font-size: 13px;
  color: var(--muted);
  white-space: nowrap;
}
.search-hits {
  display: none;
  background: var(--surface);
  border: 1px solid var(--accent);
  border-radius: 9px;
  padding: 10px 14px;
  margin-bottom: 12px;
  font-size: 14px;
}
.search-hits.show { display: block; }
.hit-chip {
  display: inline-block;
  margin: 3px 6px 3px 0;
  padding: 3px 9px;
  border-radius: 6px;
  background: var(--accent-soft);
  color: var(--accent);
  cursor: pointer;
  font-weight: 600;
  font-size: 13px;
}
@media print {
  .topbar, .footbar, .search-hits { display: none !important; }
  .card { display: block !important; break-inside: avoid; margin-bottom: 14px; box-shadow: none; }
}
"""

JS = """
(function() {
  var cards = Array.prototype.slice.call(document.querySelectorAll('.card'));
  var total = cards.length;
  var cur = 0;
  var sel = document.getElementById('jumpSel');
  var prevBtn = document.getElementById('prevBtn');
  var nextBtn = document.getElementById('nextBtn');
  var progInfo = document.getElementById('progInfo');
  var fontReadout = document.getElementById('fontReadout');
  var searchInput = document.getElementById('searchBox');
  var hitsBox = document.getElementById('searchHits');
  var secBtns = Array.prototype.slice.call(document.querySelectorAll('.sec-btn'));

  var fontPx = parseInt(localStorage.getItem('slidekit_manual_px') || '19', 10);
  if (isNaN(fontPx) || fontPx < 14 || fontPx > 30) fontPx = 19;
  function applyFont() {
    document.documentElement.style.setProperty('--font-px', fontPx + 'px');
    fontReadout.textContent = fontPx + 'px';
    localStorage.setItem('slidekit_manual_px', String(fontPx));
  }
  applyFont();

  if (localStorage.getItem('slidekit_manual_dark') === '1') {
    document.body.classList.add('dark');
  }
  if (localStorage.getItem('slidekit_manual_2col') === '1') {
    document.body.classList.add('two-col');
  }

  Array.prototype.slice.call(document.querySelectorAll('.svg-panel')).forEach(function(fig) {
    fig.addEventListener('click', function() {
      fig.classList.toggle('zoomed');
    });
  });

  function show(idx, pushHash) {
    if (idx < 0) idx = 0;
    if (idx >= total) idx = total - 1;
    cur = idx;
    for (var i = 0; i < total; i++) {
      cards[i].classList.toggle('active', i === cur);
    }
    sel.value = String(cur);
    var prevTitle = cur > 0 ? ('← #' + (cur) + ' ' + cards[cur - 1].getAttribute('data-title')) : '← 已是第一張';
    var nextTitle = cur < total - 1 ? ('#' + (cur + 2) + ' ' + cards[cur + 1].getAttribute('data-title') + ' →') : '已是最後一張 →';
    prevBtn.textContent = prevTitle;
    prevBtn.disabled = (cur === 0);
    nextBtn.textContent = nextTitle;
    nextBtn.disabled = (cur === total - 1);
    progInfo.textContent = '第 ' + (cur + 1) + ' / ' + total + ' 張（←/→ 翻頁 · A-/A+ 調字 · 點擊示意圖放大 · D 深色 · G 雙欄 · P 全覽）';

    var activeSec = 0;
    for (var s = 0; s < secBtns.length; s++) {
      var startIdx = parseInt(secBtns[s].getAttribute('data-idx'), 10);
      if (cur >= startIdx) activeSec = s;
    }
    for (var s2 = 0; s2 < secBtns.length; s2++) {
      secBtns[s2].classList.toggle('active', s2 === activeSec);
    }
    if (pushHash !== false) {
      history.replaceState(null, '', '#s' + (cur + 1));
    }
    if (!document.body.classList.contains('all-mode')) {
      window.scrollTo(0, 0);
    } else {
      cards[cur].scrollIntoView({behavior: 'smooth', block: 'start'});
    }
  }

  window.goSlide = function(idx) { show(idx, true); };

  prevBtn.addEventListener('click', function() { show(cur - 1, true); });
  nextBtn.addEventListener('click', function() { show(cur + 1, true); });
  sel.addEventListener('change', function() { show(parseInt(sel.value, 10), true); });

  document.getElementById('fontDec').addEventListener('click', function() {
    fontPx = Math.max(14, fontPx - 1); applyFont();
  });
  document.getElementById('fontInc').addEventListener('click', function() {
    fontPx = Math.min(30, fontPx + 1); applyFont();
  });
  document.getElementById('themeBtn').addEventListener('click', function() {
    document.body.classList.toggle('dark');
    localStorage.setItem('slidekit_manual_dark', document.body.classList.contains('dark') ? '1' : '0');
  });
  document.getElementById('colBtn').addEventListener('click', function() {
    document.body.classList.toggle('two-col');
    localStorage.setItem('slidekit_manual_2col', document.body.classList.contains('two-col') ? '1' : '0');
  });
  document.getElementById('allBtn').addEventListener('click', function() {
    document.body.classList.toggle('all-mode');
    show(cur, false);
  });

  searchInput.addEventListener('input', function() {
    var q = searchInput.value.trim().toLowerCase();
    if (!q) {
      hitsBox.classList.remove('show');
      hitsBox.innerHTML = '';
      return;
    }
    var matches = [];
    for (var i = 0; i < total; i++) {
      if (cards[i].textContent.toLowerCase().indexOf(q) !== -1) {
        matches.push(i);
      }
    }
    if (!matches.length) {
      hitsBox.innerHTML = '找不到「' + q.replace(/[<>&]/g, '') + '」';
    } else {
      hitsBox.innerHTML = '找到 ' + matches.length + ' 張：' + matches.slice(0, 30).map(function(idx) {
        var t = cards[idx].getAttribute('data-title').slice(0, 18);
        return '<span class="hit-chip" onclick="goSlide(' + idx + ')">#' + (idx + 1) + ' ' + t + '</span>';
      }).join('');
    }
    hitsBox.classList.add('show');
  });

  document.addEventListener('keydown', function(e) {
    if (e.target === searchInput || e.target === sel) {
      if (e.key === 'Escape') { e.target.blur(); }
      return;
    }
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ' || e.key === 'j' || e.key === 'J') {
      e.preventDefault(); show(cur + 1, true);
    } else if (e.key === 'ArrowLeft' || e.key === 'PageUp' || e.key === 'k' || e.key === 'K') {
      e.preventDefault(); show(cur - 1, true);
    } else if (e.key === 'Home') {
      e.preventDefault(); show(0, true);
    } else if (e.key === 'End') {
      e.preventDefault(); show(total - 1, true);
    } else if (e.key === '-' || e.key === '_') {
      e.preventDefault(); fontPx = Math.max(14, fontPx - 1); applyFont();
    } else if (e.key === '=' || e.key === '+') {
      e.preventDefault(); fontPx = Math.min(30, fontPx + 1); applyFont();
    } else if (e.key === 'd' || e.key === 'D') {
      e.preventDefault(); document.getElementById('themeBtn').click();
    } else if (e.key === 'g' || e.key === 'G') {
      e.preventDefault(); document.getElementById('colBtn').click();
    } else if (e.key === 'p' || e.key === 'P') {
      e.preventDefault(); document.getElementById('allBtn').click();
    } else if (e.key === '/') {
      e.preventDefault(); searchInput.focus(); searchInput.select();
    }
  });

  var m = (location.hash || '').match(/^#s(\\d+)$/);
  var start = m ? (parseInt(m[1], 10) - 1) : 0;
  show(start, false);
})();
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--course", required=True, help="課程名稱或 course.yaml 路徑")
    ap.add_argument("--deck", default=None, help="deck 代號（預設取 deck_order 第一個）")
    ap.add_argument("--data", default=None, help="逐張參考資料 JSON（預設 <課程>/_archive/build/manual_<deck>.json）")
    ap.add_argument("--out", default=None, help="輸出 HTML（預設 <課程>/成品/教師參考手冊_<deck>.html）")
    ap.add_argument("--title", default=None, help="網頁標題")
    ap.add_argument("--min-chars", type=int, default=500, help="非封面／分節張的最低字數門檻（預設 500）")
    ap.add_argument("--max-chars", type=int, default=980, help="非封面／分節張的最高字數門檻（預設 980）")
    ap.add_argument("--min-orig-pct", type=float, default=25.0, help="非封面／分節張的最低原文比例門檻 %%（預設 25，目標 30–40）")
    ap.add_argument("--min-svgs", type=int, default=0, help="全講最低內嵌 SVG 示意圖張數門檻（預設 0，建議設 15）")
    ap.add_argument("--strict", action="store_true", help="字數或原文比例未達門檻時亦視為 RED（結束碼 1）")
    a = ap.parse_args()

    c = load_course(a.course)
    deck = a.deck or c["deck_order"][0]
    built = build_deck(c, deck)
    slides = built["slides"]
    questions = built.get("questions") or {}
    is_tcm_course = str(c.get("course_code") or c.get("code") or "").upper().startswith("B")

    data_path = a.data
    if not data_path:
        cand1 = os.path.join(c["dir"], "_archive", "build", f"manual_{deck}.json")
        cand2 = os.path.join(c["dir"], "sources", f"manual_{deck}.json")
        data_path = cand1 if os.path.isfile(cand1) else cand2
    if not os.path.isfile(data_path):
        print(f"[RED] 找不到教師參考手冊資料檔：{data_path}", file=sys.stderr)
        return 1

    entries = load_manual_entries(data_path)
    reds, warns = [], []

    deck_ids = {s["id"] for s in slides}
    missing = [f'#{s["num"]} {s["id"]}' for s in slides if s["id"] not in entries]
    if missing:
        reds.append(f"缺少 {len(missing)} 張的參考資料：" + "、".join(missing[:10]) + ("…" if len(missing) > 10 else ""))
    extra = sorted(set(entries.keys()) - deck_ids)
    if extra:
        warns.append(f"JSON 內有 {len(extra)} 個不在本講選單的 slug：" + "、".join(extra[:8]))

    secs = []
    cur_sec = None
    cards_html = []
    opt_html = []
    content_stats = []
    svg_count = 0

    for idx, s in enumerate(slides):
        num = s["num"]
        sid = s["id"]
        stype = s.get("type") or ""
        stitle = strip_slide_markup(s.get("title") or "") or ("封面" if stype == "title" else "分節")

        if s.get("section_title") != cur_sec:
            cur_sec = s.get("section_title") or ""
            short_sec = cur_sec.split("｜", 1)[-1] if cur_sec else f"第 {len(secs) + 1} 節"
            secs.append((f"第 {len(secs) + 1} 節（#{num}）", short_sec, idx))

        entry = entries.get(sid) or {}
        cat_raw = str(entry.get("cat") or "").strip()
        items = entry.get("items") or entry.get("blocks") or []
        quotes = entry.get("quotes") or []
        svg_raw = str(entry.get("svg") or "").strip()
        svg_cap = str(entry.get("svg_caption") or "").strip()

        if not items and sid in entries:
            reds.append(f"#{num} {sid}：items 為空")

        badge_cls, badge_label = classify_badge(s, cat_raw)
        allow_classical_quote = (badge_cls == "badge-tcm") or (badge_cls == "badge-quiz" and is_tcm_course)

        meta_parts = []
        if stype == "quiz" and s.get("quiz_key"):
            qk = s["quiz_key"]
            qobj = questions.get(qk) or {}
            ans = qobj.get("answer") or ""
            meta_parts.append(f"國考 {qk}" + (f" · 正解 ({ans})" if ans else ""))
        if s.get("robbins"):
            meta_parts.append(f"Robbins {s['robbins']}")
        meta_str = " ｜ ".join(meta_parts)

        char_total = 0
        orig_u_total = 0.0
        all_u_total = 0.0

        # 1. 原文摘錄區塊（quotes）
        quote_rows_html = []
        for q_i, q in enumerate(quotes):
            if isinstance(q, str):
                q_src, q_txt = "", q.strip()
            else:
                q_src = str(q.get("src") or "").strip()
                q_txt = str(q.get("text") or "").strip()
            if not q_txt:
                continue
            for rx, label in NOISE_PATTERNS:
                if rx.search(q_src) or rx.search(q_txt):
                    reds.append(f"#{num} {sid} quotes[{q_i + 1}] 含禁用內部標記：{label}")
            _, _, q_cjk, q_en = orig_equiv_units(q_txt, is_verbatim_quote=True)
            is_classical = (q_cjk > q_en * 2)
            if is_classical and not allow_classical_quote:
                msg = f"#{num} {sid} quotes[{q_i + 1}] 西醫張引文應為英文原文（Robbins／WHO／指引），目前為中文"
                (reds if a.strict else warns).append(msg)
            ou, tu, _, _ = orig_equiv_units(q_txt, is_verbatim_quote=True)
            orig_u_total += ou
            all_u_total += tu
            char_total += visible_char_len(q_txt)
            src_html = f'<span class="quote-src">{html.escape(q_src)}</span>' if q_src else ""
            cls_extra = " classical" if is_classical else ""
            quote_rows_html.append(
                f'<div class="quote-row">{src_html}<span class="quote-body{cls_extra}">{format_inline(q_txt)}</span></div>'
            )

        quote_panel_html = (
            f'<section class="quote-panel" aria-label="原文摘錄">{"".join(quote_rows_html)}</section>'
            if quote_rows_html
            else ""
        )

        # 2. 內嵌向量 SVG 示意圖（svg）
        svg_panel_html = ""
        has_svg = False
        if svg_raw:
            clean_svg, svg_err = sanitize_and_validate_svg(svg_raw)
            if svg_err:
                reds.append(f"#{num} {sid}：{svg_err}")
            else:
                for rx, label in NOISE_PATTERNS:
                    if rx.search(clean_svg) or rx.search(svg_cap):
                        reds.append(f"#{num} {sid} SVG 含禁用內部標記：{label}")
                has_svg = True
                svg_count += 1
                cap_html = (
                    f'<figcaption class="svg-cap">{format_inline(svg_cap)}（點擊可放大／縮小）</figcaption>'
                    if svg_cap
                    else '<figcaption class="svg-cap">講台結構／機轉簡圖（點擊可放大／縮小）</figcaption>'
                )
                svg_panel_html = (
                    f'<figure class="svg-panel"><div class="svg-canvas">{clean_svg}</div>{cap_html}</figure>'
                )

        # 3. 段落卡片（items）
        blocks_rendered = []
        for b_i, it in enumerate(items):
            tag = str(it.get("tag") or "").strip()
            txt = str(it.get("text") or "").strip()
            it_q = str(it.get("quote") or "").strip()
            it_qsrc = str(it.get("quote_src") or "").strip()
            for rx, label in NOISE_PATTERNS:
                if rx.search(tag) or rx.search(txt) or rx.search(cat_raw) or rx.search(it_q):
                    reds.append(f"#{num} {sid} 第 {b_i + 1} 段含禁用內部標記：{label}")

            it_q_html = ""
            if it_q:
                ou_q, tu_q, _, _ = orig_equiv_units(it_q, is_verbatim_quote=True)
                orig_u_total += ou_q
                all_u_total += tu_q
                char_total += visible_char_len(it_q)
                qs_prefix = f"<strong>[{html.escape(it_qsrc)}]</strong> " if it_qsrc else ""
                it_q_html = f'<div class="blk-quote">{qs_prefix}{format_inline(it_q)}</div>'

            ou_t, tu_t, _, _ = orig_equiv_units(tag + " " + txt, is_verbatim_quote=False)
            orig_u_total += ou_t
            all_u_total += tu_t
            char_total += visible_char_len(tag) + visible_char_len(txt)

            tag_html = f'<span class="blk-tag">【{html.escape(tag)}】</span>' if tag else ""
            blocks_rendered.append(
                f'<div class="blk">{it_q_html}{tag_html}<span class="blk-text">{format_inline(txt)}</span></div>'
            )

        orig_pct = (orig_u_total / all_u_total * 100.0) if all_u_total > 0 else 0.0

        if stype not in ("title", "divider"):
            content_stats.append((num, sid, char_total, orig_pct))
            if char_total < a.min_chars:
                msg = f"#{num} {sid} 字數過少：{char_total} 字（門檻 >= {a.min_chars}）"
                (reds if a.strict else warns).append(msg)
            elif char_total > a.max_chars:
                msg = f"#{num} {sid} 字數過多：{char_total} 字（門檻 <= {a.max_chars}）"
                (reds if a.strict else warns).append(msg)
            if a.min_orig_pct > 0 and orig_pct < a.min_orig_pct:
                msg = f"#{num} {sid} 原文比例偏低：{orig_pct:.1f}%（門檻 >= {a.min_orig_pct:.0f}%，目標 30–40%）"
                (reds if a.strict else warns).append(msg)

        meta_html = f'<span class="meta-chip">{html.escape(meta_str)}</span>' if meta_str else ""
        svg_badge_html = '<span class="svg-pill">示意圖</span>' if has_svg else ""
        stat_str = f"{char_total} 字 · 原文 {orig_pct:.0f}%" if stype not in ("title", "divider") else f"{char_total} 字"
        opt_prefix = "◆ " if has_svg else ""
        opt_label = f"#{num:03d}｜{opt_prefix}{stitle[:26]}"
        opt_html.append(f'<option value="{idx}">{html.escape(opt_label)}</option>')

        cards_html.append(
            f'<article class="card" id="s{num}" data-kind="{badge_cls}" data-title="{html.escape(stitle)}">'
            f'<div class="card-head">'
            f'<span class="num-pill">#{num} / {len(slides)}</span>'
            f'<span class="badge {badge_cls}">{html.escape(badge_label)}</span>'
            f'{svg_badge_html}'
            f'{meta_html}'
            f'<span class="meta-chip" style="margin-left:auto">{stat_str}</span>'
            f'<h1 class="slide-title">{html.escape(stitle)}</h1>'
            f'</div>'
            f'{quote_panel_html}'
            f'{svg_panel_html}'
            f'<div class="blocks">{"".join(blocks_rendered)}</div>'
            f'</article>'
        )

    if a.min_svgs > 0 and svg_count < a.min_svgs:
        msg = f"全講內嵌 SVG 示意圖僅 {svg_count} 張（門檻 >= {a.min_svgs} 張）"
        (reds if a.strict else warns).append(msg)

    if reds:
        for r in reds:
            print(f"[RED] {r}", file=sys.stderr)
        return 1
    for w in warns:
        print(f"[WARN] {w}", file=sys.stderr)

    doc_title = a.title or f"教師參考手冊｜{c['topic']}（{built['name']}）"
    sec_btns = "".join(
        f'<button type="button" class="sec-btn" data-idx="{idx}" title="{html.escape(sub)}" onclick="goSlide({idx})">{html.escape(lbl)}</button>'
        for lbl, sub, idx in secs
    )

    out_path = a.out or os.path.join(c.path("out_dir"), f"教師參考手冊_{deck}.html")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)

    doc = (
        f'<!doctype html>\n<html lang="zh-Hant">\n<head>\n<meta charset="utf-8">\n'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        f'<title>{html.escape(doc_title)}</title>\n<style>{CSS}</style>\n</head>\n<body>\n'
        f'<header class="topbar">'
        f'<span class="brand">{html.escape(doc_title)}</span>'
        f'<div class="sec-nav">{sec_btns}</div>'
        f'<div class="spacer"></div>'
        f'<input id="searchBox" class="search-box" type="search" placeholder="搜尋關鍵字 (/)">'
        f'<select id="jumpSel" class="jump-sel" aria-label="跳至投影片">{"".join(opt_html)}</select>'
        f'<button id="fontDec" type="button" class="ctrl-btn" title="縮小字級 (-)">A-</button>'
        f'<span id="fontReadout" class="font-readout">19px</span>'
        f'<button id="fontInc" type="button" class="ctrl-btn" title="放大字級 (+)">A+</button>'
        f'<button id="colBtn" type="button" class="ctrl-btn" title="切換單欄／雙欄 (G)">單/雙欄</button>'
        f'<button id="allBtn" type="button" class="ctrl-btn" title="切換單張翻頁／全文總覽 (P)">全覽</button>'
        f'<button id="themeBtn" type="button" class="ctrl-btn" title="切換淺色／深色講台模式 (D)">深/淺色</button>'
        f'</header>\n'
        f'<main class="stage">'
        f'<div id="searchHits" class="search-hits"></div>'
        f'{"".join(cards_html)}'
        f'</main>\n'
        f'<footer class="footbar">'
        f'<button id="prevBtn" type="button" class="nav-btn">← 上一張</button>'
        f'<span id="progInfo" class="prog-info"></span>'
        f'<button id="nextBtn" type="button" class="nav-btn">下一張 →</button>'
        f'</footer>\n'
        f'<script>{JS}</script>\n</body>\n</html>\n'
    )
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(doc)

    if content_stats:
        vals = [x[2] for x in content_stats]
        opcts = [x[3] for x in content_stats]
        avg_c = sum(vals) / len(vals)
        avg_o = sum(opcts) / len(opcts)
        mn = min(content_stats, key=lambda x: x[2])
        mx = max(content_stats, key=lambda x: x[2])
        mno = min(content_stats, key=lambda x: x[3])
        mxo = max(content_stats, key=lambda x: x[3])
        stats_msg = (
            f"內容與國考張 {len(vals)} 張：平均 {avg_c:.0f} 字（{mn[2]}–{mx[2]} 字）、"
            f"原文平均 {avg_o:.1f}%（最低 #{mno[0]} {mno[3]:.0f}%、最高 #{mxo[0]} {mxo[3]:.0f}%）、"
            f"內嵌 SVG 示意圖 {svg_count} 張"
        )
    else:
        stats_msg = "無內容張"

    kb = os.path.getsize(out_path) / 1024.0
    print(f"OK：{len(slides)} 張（不附原投影片截圖）｜{stats_msg}｜WARN {len(warns)} -> {out_path}（{kb:.0f} KB）")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

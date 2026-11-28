# -*- coding: utf-8 -*-
"""產生 Mac 講台翻頁式「教師參考手冊 HTML」：不附原投影片圖、西醫與中醫／國考逐張全寫、每張約 600 字參考資料。

教師 2026-11-28 明令（AGENTS.md 硬規則 24）：
- 上課用 iPad（Notability）投影並畫記，講台旁放 Mac 看這份 1 對 1 對齊張號的單檔翻頁 HTML。
- 網頁「不附原投影片圖」（原投影片已在 iPad 上），把整個畫面寬度留給文字，檔案僅數百 KB，雲端秒傳。
- 西醫病理內容張、國考題張、中醫融合與辨證張「逐張全寫」，除封面與分節張外，每張約 600 字（目標 550–680 字）實質參考資料。
- 嚴禁混入事實帳代號（如 S12-052）或管線改稿備註（如 refine 移下、revise:、fix:deck）。

輸入 JSON 格式（預設讀 <課程>/_archive/build/manual_<deck>.json）：
  可為 { "<slide_id>": { "cat": "西醫病理｜機轉", "items": [ {"tag": "段標", "text": "內容…"}, ... ] }, ... }
  或 [ { "id": "<slide_id>", "cat": "...", "items": [ ... ] }, ... ]。
  text 內支援 **粗體**、`行內碼` 與素材池標記 [[橘:…]]／[[藍:…]]／[[紅:…]]。

用法：
  cd <kit>/scripts && SLIDEKIT_MATERIALS=<materials> PYTHONIOENCODING=utf-8 python html_manual.py \\
      --course <課程> [--deck <deck>] [--data <manual.json>] [--out <檔案.html>] \\
      [--min-chars 480] [--max-chars 820] [--strict]
"""
import argparse
import html
import json
import os
import re
import sys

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


def strip_slide_markup(text):
    if not text:
        return ""
    s = text.replace("⏎", " ")
    s = re.sub(r"\[\[(?:橘|藍|紅|灰|粗):([^\]]+)\]\]", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def visible_char_len(text):
    """標準中英混排字數（中文字數＋英文／數字詞數），避免雙語括號與學名字母虛增字數。"""
    if not text:
        return 0
    s = re.sub(r"\[\[(?:橘|藍|紅|灰|粗):([^\]]+)\]\]", r"\1", text)
    s = s.replace("**", " ").replace("`", " ")
    n_cjk = len(re.findall(r"[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]", s))
    n_en = len(re.findall(r"[A-Za-z0-9]+(?:[./+-][A-Za-z0-9]+)*", s))
    return n_cjk + n_en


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
  --orange: #C2410C;
  --red: #B91C1C;
  --tcm: #0F766E;
  --tcm-soft: #F0FDFA;
  --quiz: #B45309;
  --quiz-soft: #FFFBEB;
  --font-px: 19px;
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
  --orange: #FB923C;
  --red: #F87171;
  --tcm: #2DD4BF;
  --tcm-soft: #132F2E;
  --quiz: #FBBF24;
  --quiz-soft: #2E2111;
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
  max-width: 260px;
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
  max-width: 1120px;
  margin: 14px auto 72px;
  padding: 0 18px;
}
.card {
  display: none;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 20px 26px 22px;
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
  gap: 12px;
  flex-wrap: wrap;
  padding-bottom: 12px;
  margin-bottom: 14px;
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
.blocks {
  display: flex;
  flex-direction: column;
  gap: 11px;
}
body.two-col .blocks {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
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
.blk-text {
  font-size: var(--font-px);
  line-height: 1.66;
  color: var(--ink);
}
.blk-text strong { font-weight: 800; color: var(--ink); }
.blk-text strong.hl-orange { color: var(--orange); }
.blk-text strong.hl-blue { color: var(--accent); }
.blk-text strong.hl-red { color: var(--red); }
.blk-text code {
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
    progInfo.textContent = '第 ' + (cur + 1) + ' / ' + total + ' 張（←/→ 翻頁 · A-/A+ 調字 · D 深色 · G 雙欄 · P 全覽）';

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
    ap.add_argument("--min-chars", type=int, default=480, help="非封面／分節張的最低字數門檻（預設 480）")
    ap.add_argument("--max-chars", type=int, default=820, help="非封面／分節張的最高字數門檻（預設 820）")
    ap.add_argument("--strict", action="store_true", help="字數超出 min/max 時亦視為 RED（結束碼 1）")
    a = ap.parse_args()

    c = load_course(a.course)
    deck = a.deck or c["deck_order"][0]
    built = build_deck(c, deck)
    slides = built["slides"]
    questions = built.get("questions") or {}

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
    content_lengths = []

    for idx, s in enumerate(slides):
        num = s["num"]
        sid = s["id"]
        stype = s.get("type") or ""
        stitle = strip_slide_markup(s.get("title") or "") or ("封面" if stype == "title" else "分節")

        if s.get("section_title") != cur_sec:
            cur_sec = s.get("section_title") or ""
            short_sec = cur_sec.split("｜", 1)[-1] if cur_sec else f"第 {len(secs) + 1} 節"
            secs.append(( f"第 {len(secs) + 1} 節（#{num}）", short_sec, idx))

        entry = entries.get(sid) or {}
        cat_raw = str(entry.get("cat") or "").strip()
        items = entry.get("items") or entry.get("blocks") or []
        if not items and sid in entries:
            reds.append(f"#{num} {sid}：items 為空")

        badge_cls, badge_label = classify_badge(s, cat_raw)

        meta_parts = []
        if stype == "quiz" and s.get("quiz_key"):
            qk = s["quiz_key"]
            qobj = questions.get(qk) or {}
            ans = qobj.get("answer") or ""
            meta_parts.append(f"國考 {qk}" + (f" · 正解 ({ans})" if ans else ""))
        if s.get("robbins"):
            meta_parts.append(f"Robbins {s['robbins']}")
        meta_str = " ｜ ".join(meta_parts)

        blocks_rendered = []
        char_total = 0
        for b_i, it in enumerate(items):
            tag = str(it.get("tag") or "").strip()
            txt = str(it.get("text") or "").strip()
            for rx, label in NOISE_PATTERNS:
                if rx.search(tag) or rx.search(txt) or rx.search(cat_raw):
                    reds.append(f"#{num} {sid} 第 {b_i + 1} 段含禁用內部標記：{label}")
            char_total += visible_char_len(tag) + visible_char_len(txt)
            tag_html = f'<span class="blk-tag">【{html.escape(tag)}】</span>' if tag else ""
            blocks_rendered.append(
                f'<div class="blk">{tag_html}<span class="blk-text">{format_inline(txt)}</span></div>'
            )

        if stype not in ("title", "divider"):
            content_lengths.append((num, sid, char_total))
            if char_total < a.min_chars:
                msg = f"#{num} {sid} 字數過少：{char_total} 字（門檻 >= {a.min_chars}，目標約 600 字）"
                (reds if a.strict else warns).append(msg)
            elif char_total > a.max_chars:
                msg = f"#{num} {sid} 字數過多：{char_total} 字（門檻 <= {a.max_chars}，目標約 600 字）"
                (reds if a.strict else warns).append(msg)

        meta_html = f'<span class="meta-chip">{html.escape(meta_str)}</span>' if meta_str else ""
        opt_label = f"#{num:03d}｜{stitle[:28]}"
        opt_html.append(f'<option value="{idx}">{html.escape(opt_label)}</option>')

        cards_html.append(
            f'<article class="card" id="s{num}" data-kind="{badge_cls}" data-title="{html.escape(stitle)}">'
            f'<div class="card-head">'
            f'<span class="num-pill">#{num} / {len(slides)}</span>'
            f'<span class="badge {badge_cls}">{html.escape(badge_label)}</span>'
            f'{meta_html}'
            f'<span class="meta-chip" style="margin-left:auto">{char_total} 字</span>'
            f'<h1 class="slide-title">{html.escape(stitle)}</h1>'
            f'</div>'
            f'<div class="blocks">{"".join(blocks_rendered)}</div>'
            f'</article>'
        )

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

    if content_lengths:
        vals = [x[2] for x in content_lengths]
        avg_c = sum(vals) / len(vals)
        mn = min(content_lengths, key=lambda x: x[2])
        mx = max(content_lengths, key=lambda x: x[2])
        stats_msg = (
            f"內容與國考張 {len(vals)} 張：平均 {avg_c:.0f} 字"
            f"（最短 #{mn[0]} {mn[2]} 字、最長 #{mx[0]} {mx[2]} 字）"
        )
    else:
        stats_msg = "無內容張"

    kb = os.path.getsize(out_path) / 1024.0
    print(f"OK：{len(slides)} 張（不附原投影片圖）｜{stats_msg}｜WARN {len(warns)} -> {out_path}（{kb:.0f} KB）")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

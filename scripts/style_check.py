# -*- coding: utf-8 -*-
"""文字風格檢查：讀 style/rules.yaml（全課程共用規則）＋課程 glossary（逐張中英對照）。

用法：python style_check.py --course immune [--deck dent] [--rules ../style/rules.yaml] [--quiet] [--reject]
      python style_check.py --course immune [--deck dent] --pool <批檔.md> …   直接查素材池格式的批檔（例：_archive/written/w_*.md、
                                                                             另一個引擎交回的各節句子檔），不必先組裝；報告用退件的格式
  --reject：每一條寫成可以直接貼進退件的樣子（第幾張、slug、哪一句、對到的字、哪裡不對）；--pool 時預設就是這個格式。
  規則類型（rules.yaml 的 kind）：phrase 字面、regex 正則、count 全套計數上限；scope：slide／title／notes／all。
  中英對照（glossary.md 表格「| 中文 | English | 縮寫 | 首見頁 | 禁用變體 |」），範圍由 course.yaml 的 bilingual 決定：
    per_slide（該課有「每張中英」明令時，例 immune；指南 TERM-34）：
      - 一張投影片出現 glossary 的中文詞卻沒有它的英文（或縮寫）→ RED
      - 出現英文詞卻沒有中文 → RED（白名單：course.yaml 的 bilingual_whitelist，例如 H&E、CD4、IgE）
    first_per_deck（沒寫 bilingual 時的預設；指南 TERM-07）：
      - 術語在這一套第一次出現的那張要有英文；首見率 < 70% → WARN，並列出首見沒有英文的詞
    off：不檢查中英對照
    三種模式都檢查「禁用變體」→ RED。
    兩個相鄰的詞剛好拼出 glossary 的中文詞時不算出現（例：「長出血管」裡的「出血」；2026-12-03 腎臟二大修的誤報）：
    程式內建的遮罩在 ZH_SPLIT_MASK，課程另外要遮的寫在 course.yaml 的 bilingual_mask（regex 清單）。
  國考題張的題幹是官方原文，不檢查中英對照與用語。
  教師核可的例外（course.yaml 的 style_allow，選填）：教師看過某一張的某個寫法、說這一講就這樣留的時候，逐張逐字列在這裡，
  那一處就不算 RED／WARN，改列在「教師核可」。這不是通則：規則照舊，別的張、別的講照常檢查。每一項：
      - {slide: <slug>, text: <被擋的那幾個字>, why: "教師 YYYY-MM-DD：…", rule: <規則 id，選填>, n: <這一張放行幾處，預設 1>}
    沒有對到任何一處的項目會列 WARN（那個字已經不在那一張，該刪掉這一項）。只管 rules.yaml 的 phrase／regex 規則，
    不管中英對照、禁用變體與全套計數。
結束碼：有 RED 為 1。
"""
import argparse
import os
import re
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, build_deck, bullet_level, load_course, parse_script, strip_markup  # noqa: E402


def load_glossary(path):
    if not os.path.exists(path):
        return []
    out = []
    for ln in open(path, encoding="utf-8"):
        st = ln.strip()
        if not st.startswith("|") or re.match(r"^\|[\s\-:|]+\|?$", st):
            continue
        cells = [c.strip() for c in st.strip("|").split("|")]
        if len(cells) < 2 or cells[0] in ("中文", "") or cells[1] in ("English", ""):
            continue
        out.append({"zh": cells[0], "en": cells[1], "abbr": cells[2] if len(cells) > 2 else "",
                    "bad": [x.strip() for x in re.split(r"[、,，]", cells[4]) if x.strip()] if len(cells) > 4 else []})
    return out


def slide_text(s):
    parts = [s["title"]] + [bullet_level(b)[1] for b in s["bullets"]]
    for r in s.get("table") or []:
        parts += r
    parts += s.get("flow_text") or []      # 原生流程圖（<!-- flow: -->）框裡與箭頭旁的字也要查中英對照與用語
    parts += s.get("label_text") or []     # 示意圖的原生標籤（<!-- labels: -->）也要查
    return strip_markup("\n".join(parts))


def en_present(entry, text_lc):
    cands = [entry["en"]] + ([entry["abbr"]] if entry["abbr"] else [])
    for c in cands:
        for alt in c.split("/"):
            alt = alt.strip().lower()
            if alt and alt in text_lc:
                return True
    return False


# 跨詞誤報：兩個相鄰的詞剛好拼出 glossary 的中文詞時，先把那一處遮掉再比（2026-12-03 腎臟二大修：流程圖的「長出血管網」
# 被當成「出血」報沒有英文）。每一項是 regex，對到的字換成 □，只影響「這一張有沒有出現這個中文詞」的判斷，
# 不影響英文、縮寫、禁用變體與 rules.yaml 的檢查。課程另外要遮的寫在 course.yaml 的 bilingual_mask（regex 清單）。
ZH_SPLIT_MASK = [
    # 長出血管、流出血管、滲出血管外、穿出血管：「出」屬於前面的動詞，後面是「血管」，不是「出血」。
    # 前面不是這些動詞的「出血管…」（例：腦出血管理）照常算「出血」。
    r"(?<=[長流滲穿伸冒跑逸溢漏排擠鑽])出(?=血管)",
]


def mask_splits(text, extra=None):
    for pat in ZH_SPLIT_MASK + list(extra or []):
        text = re.sub(pat, lambda m: "□" * len(m.group(0)), text)
    return text


def check_bilingual(slides, gloss, whitelist, masks=None, detail=False):
    """detail=True：回傳 [{num, id, kind, term, want, msg}]（kind＝no_en｜banned｜no_zh｜abbr_no_zh），給退件格式用；
    預設回傳字串清單（和以前一樣）。"""
    reds = []
    # 長詞優先：避免「T 細胞」在「調節性 T 細胞」裡重複報
    gloss = sorted(gloss, key=lambda g: -len(g["zh"]))
    for s in slides:
        if s["type"] in ("quiz",):
            continue
        t = slide_text(s)
        lc = t.lower()
        masked = mask_splits(t, masks)
        hit = lambda kind, term, want, msg: reds.append(  # noqa: E731
            {"num": s["num"], "id": s["id"], "kind": kind, "term": term, "want": want, "msg": msg} if detail
            else f"#{s['num']} {s['id']}：{msg}")
        for g in gloss:
            if g["zh"] in masked:
                if not en_present(g, lc):
                    hit("no_en", g["zh"], g["en"], f"「{g['zh']}」沒有英文（{g['en']}）")
                masked = masked.replace(g["zh"], "□" * len(g["zh"]))
            for bad in g["bad"]:
                if bad and bad in t:
                    hit("banned", bad, g["zh"], f"禁用變體「{bad}」→ 用「{g['zh']}」")
        for g in gloss:
            en = g["en"].lower()
            if len(en) < 4 or en in whitelist:
                continue
            if re.search(r"(?<![a-z])" + re.escape(en) + r"(?![a-z])", lc) and g["zh"] not in t:
                hit("no_zh", g["en"], g["zh"], f"英文「{g['en']}」沒有中文（{g['zh']}）")
        for g in gloss:
            ab = g["abbr"]
            if not ab or ab.lower() in whitelist:
                continue
            if re.search(r"(?<![A-Za-z0-9])" + re.escape(ab) + r"(?![A-Za-z0-9])", t) and g["zh"] not in t:
                hit("abbr_no_zh", ab, g["zh"], f"縮寫「{ab}」沒有中文（{g['zh']}）")
    return reds


def load_allow(course):
    """course.yaml 的 style_allow → [{slide, text, rule, n, why, used}]；格式不對就報錯（少了 why 也算：要寫是誰、哪一天說的）。"""
    out = []
    for k, a in enumerate(course.get("style_allow") or [], 1):
        if not isinstance(a, dict) or not a.get("slide") or not a.get("text") or not a.get("why"):
            raise ValueError(f"course.yaml style_allow 第 {k} 項要有 slide、text、why：{a!r}")
        out.append({"slide": str(a["slide"]), "text": str(a["text"]), "rule": a.get("rule"), "n": int(a.get("n", 1)),
                    "why": str(a["why"]), "used": 0})
    return out


def split_allowed(allow, rule_id, slug, found):
    """found＝這條規則在這一張對到的字串（照出現順序）。回傳 (沒有放行的, 放行的 [(字串, 項目)])。
    同一項在同一張、同一條規則最多放行 n 處，多出來的照常報。"""
    slug = slug.split("~")[0]
    used, bad, okd = {}, [], []
    for t in found:
        e = next((a for a in allow if a["slide"] == slug and a["text"] == t and a["rule"] in (None, rule_id)
                  and used.get(id(a), 0) < a["n"]), None)
        if e is None:
            bad.append(t)
            continue
        used[id(e)] = used.get(id(e), 0) + 1
        e["used"] += 1
        okd.append((t, e))
    return bad, okd


BILINGUAL_MODES = ("per_slide", "first_per_deck", "off")
FIRST_RATE_WARN = 0.70   # TERM-07：首見率門檻


def bilingual_mode(course):
    """course.yaml 的 bilingual；沒寫就是 first_per_deck（程式的預設；2026-10-14 起課程一律寫 per_slide）。"""
    m = str(course.get("bilingual") or "first_per_deck").strip()
    if m not in BILINGUAL_MODES:
        raise ValueError(f"course.yaml bilingual 只能是 {'／'.join(BILINGUAL_MODES)}，現在是 {m!r}")
    return m


def banned_variants(slides, gloss):
    reds = []
    for s in slides:
        if s["type"] in ("quiz",):
            continue
        t = slide_text(s)
        for g in gloss:
            for bad in g["bad"]:
                if bad and bad in t:
                    reds.append(f"#{s['num']} {s['id']}：禁用變體「{bad}」→ 用「{g['zh']}」")
    return reds


def first_use_rate(slides, gloss, masks=None):
    """TERM-07 首見率：這一套出現過英文的 glossary 術語中，第一次出現（中文）那張就有英文的比例。
    回傳 (有標數, 分母, [(術語, 張號, slug)] 首見沒標的)。"""
    gloss = sorted(gloss, key=lambda g: -len(g["zh"]))
    first, seen_en = {}, set()
    for s in slides:
        if s["type"] in ("quiz",):
            continue
        t = slide_text(s)
        lc = t.lower()
        masked = mask_splits(t, masks)
        for g in gloss:
            if g["zh"] in masked:
                has = en_present(g, lc)
                if has:
                    seen_en.add(g["zh"])
                if g["zh"] not in first:
                    first[g["zh"]] = (has, s["num"], s["id"])
                masked = masked.replace(g["zh"], "□" * len(g["zh"]))
    den = [z for z in first if z in seen_en]
    ok = [z for z in den if first[z][0]]
    miss = [(z, first[z][1], first[z][2]) for z in den if not first[z][0]]
    return len(ok), len(den), miss


def check_bilingual_mode(slides, gloss, whitelist, mode, masks=None, detail=False):
    """依 course.yaml bilingual 檢查；回傳 (reds, warns)。masks＝course.yaml 的 bilingual_mask（ZH_SPLIT_MASK 以外再遮的）。"""
    if mode == "per_slide":
        return check_bilingual(slides, gloss, whitelist, masks, detail), []
    reds = banned_variants(slides, gloss)
    if detail:
        reds = [{"num": None, "id": None, "kind": "banned", "term": "", "want": "", "msg": m} for m in reds]
    warns = []
    if mode == "first_per_deck":
        ok, den, miss = first_use_rate(slides, gloss, masks)
        if den and ok / den < FIRST_RATE_WARN:
            eg = "、".join(f"{z}(#{n})" for z, n, _ in miss[:15])
            warns.append(f"TERM-07 首見率 {ok}/{den}＝{ok / den:.0%} < {FIRST_RATE_WARN:.0%}；首見沒有英文：{eg}"
                         + ("…" if len(miss) > 15 else ""))
    return reds, warns


# ---------------- 退件格式（style_check --reject／--pool 與 check_written 共用）----------------
LEAD_TYPES = ("flash", "pair", "robbins", "big", "table3")


def slide_fields(s):
    """一張投影片的每一段字：[(在哪裡, 文字)]。在哪裡＝標題、條列第 k 句（flash 等版型叫說明句）、表格第 i 列第 j 格、流程圖、圖上的標籤。"""
    out = [("標題", strip_markup(s.get("title") or ""))]
    lab = "說明句" if s.get("type") in LEAD_TYPES else "條列"
    for k, b in enumerate(s.get("bullets") or [], 1):
        out.append((f"{lab}第 {k} 句", strip_markup(bullet_level(b)[1])))
    for i, r in enumerate(s.get("table") or []):
        for j, c in enumerate(r, 1):
            out.append(((f"表頭第 {j} 格" if i == 0 else f"表格第 {i} 列第 {j} 格"), strip_markup(c)))
    out += [("流程圖的字", strip_markup(x)) for x in s.get("flow_text") or []]
    out += [("圖上的標籤", strip_markup(x)) for x in s.get("label_text") or []]
    return out


def excerpt(text, hit, width=32):
    """含 hit 的那一句：短的整句照印，長的只印 hit 前後各 width 字。"""
    text = text.replace("\n", " ")
    if len(text) <= 2 * width + 10:
        return text
    i = text.find(hit) if hit else -1
    if i < 0:
        return text[: 2 * width] + "…"
    a, b = max(0, i - width), min(len(text), i + len(hit) + width)
    return ("…" if a else "") + text[a:b] + ("…" if b < len(text) else "")


def locate(s, hit, fields=None, ci=False, pat=None):
    """hit 在這一張的哪一段：(在哪裡, 那一句的摘錄)；找不到回 ("投影片", "")。ci＝不分大小寫（英文詞）。
    pat＝對到 hit 的那條規則：先找規則真的在那一段對到 hit 的地方（同一個字可能也出現在別段，例：「表現」與「同現」），
    找不到再用字面找。"""
    fields = fields or slide_fields(s)
    if pat is not None:
        for where, txt in fields:
            if any(m.group(0) == hit for m in pat.finditer(txt)):
                return where, excerpt(txt, hit)
    for where, txt in fields:
        if (hit.lower() in txt.lower()) if ci else (hit in txt):
            if ci:
                k = txt.lower().find(hit.lower())
                hit = txt[k:k + len(hit)]
            return where, excerpt(txt, hit)
    return "投影片", ""


def reject_line(s, where, sentence, problem):
    """退件格式的一行：第幾張 slug（版型｜標題）在哪裡：「那一句」→ 哪裡不對、要怎麼改。"""
    title = strip_markup(s.get("title") or "")
    title = title if len(title) <= 24 else title[:24] + "…"
    head = f"第 {s['num']} 張 {s['id']}（{s.get('type', '')}｜{title}）"
    return f"{head}{where}：「{sentence}」→ {problem}" if sentence else f"{head}{where} → {problem}"


BILINGUAL_FIX = {
    "no_en": lambda h: (h["term"], False, f"「{h['term']}」沒有英文：寫成「{h['term']}({h['want'].split('/')[0].strip()})」"
                                          "（每一張、每一次出現都要中英對照"
                                          + (f"；glossary 也收：{h['want']}）" if "/" in h["want"] else "）")),
    "banned": lambda h: (h["term"], False, f"「{h['term']}」是不用的寫法：改成「{h['want']}」"),
    "no_zh": lambda h: (h["term"], True, f"英文「{h['term']}」沒有中文：寫成「{h['want']}({h['term']})」"),
    "abbr_no_zh": lambda h: (h["term"], False, f"縮寫「{h['term']}」沒有中文：寫成「{h['want']}({h['term']})」"),
}


def bilingual_reject(h, slide_by_num):
    s = slide_by_num.get(h["num"])
    if s is None:
        return h["msg"]
    term, ci, problem = BILINGUAL_FIX[h["kind"]](h)
    where, sent = locate(s, term, ci=ci)
    return reject_line(s, where, sent, problem)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--course", required=True)
    ap.add_argument("--deck", default=None)
    ap.add_argument("--rules", default=os.path.join(ROOT, "style", "rules.yaml"))
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--reject", action="store_true", help="每一條寫成退件的格式（哪一張、哪一句、哪裡不對）")
    ap.add_argument("--pool", nargs="+", default=None, help="直接查素材池格式的批檔，不必先組裝（報告用退件的格式）")
    a = ap.parse_args()
    course = load_course(a.course)
    if a.pool:
        from fit_lines import guess_deck, pool_slides   # 只有 --pool 才載入（會載入 gen_pptx）
        all_slides = pool_slides(course, a.pool, a.deck)
        deck = a.deck or guess_deck(course, all_slides)
        script = {}
        reject = True
    else:
        deck = a.deck or course["deck_order"][0]
        all_slides = build_deck(course, deck)["slides"]
        script = parse_script(course)
        reject = a.reject
    rules = yaml.safe_load(open(a.rules, encoding="utf-8"))["rules"]
    reds, warns = [], []
    allow, approved = load_allow(course), []
    slides = [s for s in all_slides if s["type"] != "quiz"]
    fields = {s["num"]: slide_fields(s) for s in slides} if reject else {}
    for r in rules:
        pat = re.compile(re.escape(r["pattern"]) if r["kind"] == "phrase" else r["pattern"]) \
            if r["kind"] in ("phrase", "regex") else None
        sink = reds if r["level"] == "RED" else warns
        if r["kind"] == "count":
            n = sum(slide_text(s).count(r["pattern"]) for s in slides)
            if n > r["max"]:
                sink.append(f"{r['id']} {r['message']}：{n} 次" + ("（這幾個批檔合計）" if a.pool else ""))
            continue
        for s in slides:
            texts = []
            if r["scope"] in ("slide", "all"):
                texts.append(("投影片", slide_text(s)))
            if r["scope"] == "title":
                texts.append(("標題", strip_markup(s["title"])))
            if r["scope"] in ("notes", "all"):
                e = script.get(s["id"].split("~")[0])
                if e:
                    texts.append(("備註", "\n".join(e["jiang"].values()) + "\n".join(e["bullets"])))
            for where, t in texts:
                found = [m.group(0) for m in pat.finditer(t)]
                if not found:
                    continue
                bad, okd = split_allowed(allow, r["id"], s["id"], found) if allow else (found, [])
                for txt, e in okd:
                    approved.append(f"{r['id']} #{s['num']} {s['id']}（{where}）「{txt}」：{e['why']}")
                if bad and not reject:
                    sink.append(f"{r['id']} #{s['num']} {s['id']}（{where}）「{bad[0]}」：{r['message']}")
                elif bad:
                    for hit in dict.fromkeys(bad):     # 每一個不同的字各報一次
                        if where == "備註":
                            loc, sent = "講稿", excerpt(t, hit)
                        elif where == "標題":
                            loc, sent = "標題", excerpt(t, hit)
                        else:
                            loc, sent = locate(s, hit, fields[s["num"]], pat=pat)
                        sink.append(reject_line(s, loc, sent, f"對到「{hit}」（{r['id']}）：{r['message']}"))
    gloss = load_glossary(course.path("glossary"))
    wl = {x.lower() for x in course.get("bilingual_whitelist", [])}
    mode = bilingual_mode(course)
    if gloss:
        r2, w2 = check_bilingual_mode(all_slides, gloss, wl, mode, course.get("bilingual_mask"), detail=reject)
        if reject:
            by_num = {s["num"]: s for s in all_slides}
            r2 = [bilingual_reject(h, by_num) for h in r2]
        reds += r2
        warns += w2
    elif mode != "off":
        warns.append(f"找不到 glossary：{course.path('glossary')}（中英對照未檢查）")
    present = {s["id"].split("~")[0] for s in all_slides}
    for e in allow:
        if not e["used"] and (not a.pool or e["slide"] in present):
            warns.append(f"style_allow 有沒用到的項目：{e['slide']}「{e['text']}」（那個字已經不在那一張；刪掉這一項）")
    if not a.quiet:
        for m in warns:
            print("[WARN]", m)
        for m in approved:
            print("[教師核可]", m)
    for m in reds:
        print("[RED]", m)
    tail = f"、教師核可的例外 {sum(1 for e in allow if e['used'])} 項" if allow else ""
    what = f"批檔 {len(a.pool)} 個、" if a.pool else ""
    print(f"===== style_check：RED {len(reds)}、WARN {len(warns)}{tail}（{what}{len(all_slides)} 張，glossary {len(gloss)} 詞，中英對照 {mode}）=====")
    return 1 if reds else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

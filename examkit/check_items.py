#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""考題的程式核對：題幹與每一個選項都要在講義的文字層上找得到（教師 2026-12-04）。

用法（工作資料夾放 exam_config.json，或用 --config 指；路徑都從工作資料夾算）：
  python check_items.py [--config <exam_config.json>] <講> [--items items/<講>.json] [--sources sources/<講>.json] [--report out/check_<講>.md] [--quiet]
  python check_items.py all            設定檔裡的每一講都查（items/<講>.json 存在的才查）
出題的規矩見同一個資料夾的 出題規格.md。2026-12-04 第一次出題時寫的；2026-12-09 收進 kit 的 examkit/（設定改讀 exam_config.json，規則沒有改）。
結束碼：有 ✗（RED）回 1；只有 ⚠（WARN）回 0。

查什麼（✗ 都要修到沒有；⚠ 要逐條看、能改就改，不改的在回報裡寫理由）：
 1. 結構：四個選項、一個答案、選項的種類（原句／別處／換詞）、沒有「以上皆是／皆非」與組合題。
 2. 引文：每一句引文都是那一頁某一段文字層的子字串（只統一全半形、空白、換行、引號與連字號），而且那一段可以當出處。
 3. 找得到：題幹與每個選項的每一個中文詞、英文詞、數字，都在它自己引的原句裡（疑問句的框架字另有一張表）。
 4. 不出的東西：不出的詞、中醫的詞（中乙後中）。
 5. 星星：每一個星星考點至少一題正式題；那一題引的原句裡要有星星那裡印的字。
 6. 整講：題數、答案的位置、易題的比例、臨床情境題與否定題的上限、題與題之間有沒有洩題、和講義上的國考題像不像。
 7. 句子：文言的單字、斜線、分號、生造語（⚠）。
"""
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from exam_config import LECTURES, ORDER, AUD, TCM_WORDS, WORK  # noqa: E402
from build_sources import norm, has_tcm  # noqa: E402

LETTERS = "ABCD"
KINDS = ("原句", "別處", "換詞")

# 疑問句、敘述句的框架字：不帶醫學內容，可以不在引文裡。越長的先比。
FRAME_COMMON = """的 是 為 會 可 能 而 且 並 與 和 或 及 在 於 由 被 把 將 讓 使 所 以 因 因為 所以 如果 就 則 但 但是 卻 也 都 還 又 再 才
 時 後 前 中 內 外 上 下 裡 間 起 到 從 向 對 比 跟 同 等 之 其 此 這 那 該 各 每 某 者 們 個 種 型 類 項 位 次 張 處 些 點
 有 沒有 無 不 不是 不會 未 非 並非 沒 常 常見 多 多半 大多 少 少數 較 比較 最 更 很 相當 主要 通常 往往 可能 可以 能夠 需要 必須 應該 一定
 出現 發生 形成 產生 造成 引起 導致 屬於 稱為 叫做 稱作 就是 也就是 代表 表示 指 指的是 包括 包含 具有 伴隨 合併 來自 源自 見於 好發於 發生於 位於
 一 二 兩 三 四 一種 一個 一項 這種 這個 這些 何種 這一 同時 之後 之前 以後 以前 開始 最後 持續 逐漸 進一步 直接 間接 容易 不易 明顯 典型 特別 一般
 病人 患者 病灶 疾病 情形 情況 狀況 現象 變化 表現 特徵 原因 成因 結果 作用 關係 相關 有關 無關 部分 全部 整個 所有 任何 其他 另外 另一 以及 或是 還是 而且 因此 由於 雖然 即使 只要 只有 只 僅 才會 就會 可見 看到 見到 看得到""".split()
FRAME_STEM = """下列 以下 何者 哪一 哪一種 哪一項 哪一個 哪個 哪些 哪裡 何處 何種 何時 什麼 為何 為什麼 如何 怎麼 請問 試問 關於 有關 敘述 說法 描述 正確 錯誤 不正確 不是 何者為非 何者正確
 最可能 最常見 最常 最典型 最有 最符合 最適當 最密切 最重要 最主要 最容易 首先 首要 診斷 機轉 治療 處置 檢查 位置 部位 構造 細胞 組織 器官 分類 名稱 名字 意思 定義 配對 對應 順序 次序
 哪 第 人 它 他 她 排在 排 哪一期 哪一型 哪一類 哪一層 哪一段 哪兩個 哪兩種 這組 這一組 一組 差別 不同 相同 區別 比較 相比
 歲 男性 女性 男童 女童 兒童 成人 老人 先生 女士 就醫 就診 求診 主訴 發現 顯示 呈現 之中 當中 其中 而言 來說 應該 考慮 懷疑 判斷 符合 選出 選擇 屬 是指 是因為 的是 的原因 的特徵""".split()
FRAME_OPT = FRAME_COMMON + ["為主", "為止", "之一", "而成", "而來", "所致", "之間", "以上", "以下", "左右", "之內", "之外"]
# 句子的毛病（⚠）：文言單字、削到剩兩個字的寫法、生造語（講法與寫法規格第 2、4 節）
BAD_WORDS = ["男多", "女多", "年輕女", "受累", "波及", "轉歸", "收束", "軸向", "核心機轉", "判讀重點", "臨床處置", "共同終點", "病程轉歸", "易感性", "互不演變", "並陳", "驅動",
             "遑論", "方能", "故而", "是以", "尤以", "罹患率", "切片證實為癌", "典型大體所見", "大體"]
BAD_RE = [(r"(?<![導以引招一大別興極遊景標誘筆雅精])致(?![病死命癌敏使力密畸殘])", "單字「致」"), (r"(?<![陪結夥])伴(?![隨有侶])", "單字「伴」"), (r"(?<![可都一全])皆(?!可)", "「皆」"),
          (r"逾", "「逾」"), (r"(?<!死)亡(?!率)", "單字「亡」"), (r"[一-鿿]/[一-鿿]", "斜線塞兩件事"), (r"[;；]", "分號")]
NO_ALL = re.compile(r"以上皆|以上都|皆是|皆非|以上任何|\(\s*[1-4]\s*\)\s*\(\s*[1-4]\s*\)|[①②③④]")

CJK = re.compile(r"[㐀-鿿]")
EN_TOKEN = re.compile(r"[a-zα-ωµ][a-z0-9α-ωµ'\-]+")
NUM_TOKEN = re.compile(r"[<>≥≤]?\d+(?:\.\d+)?(?:[-~]\d+(?:\.\d+)?)?(?:%|公克|公分|公斤|毫米|微米|g/dl|mg/dl|mmhg|歲|年|倍|週|天|小時|個月|分鐘|期|型|級)?")


def strip_mark(s):
    return (s or "").replace("**", "")


def soft(s):
    """切英文詞與數字用：和 norm 一樣，但是留著空白當分隔。"""
    from build_sources import _PUNCT
    s = unicodedata.normalize("NFKC", s or "").translate(_PUNCT)
    return re.sub(r"\s+", " ", s).lower()


def en_tokens(s):
    return EN_TOKEN.findall(soft(s))


def cover_left(text_n, corpus_n, frames):
    """把 text 的每一段中文字拆成「引文裡有的片段（至少兩個字）」與「框架字」；拆不掉的字回傳（附前後文）。"""
    left = []
    for m in re.finditer(r"[㐀-鿿]+", text_n):
        run = m.group(0)
        n = len(run)
        INF = 10 ** 6
        dp = [INF] * (n + 1)
        back = [None] * (n + 1)
        dp[0] = 0
        for i in range(n):
            if dp[i] >= INF:
                continue
            # 不蓋這個字
            if dp[i] + 1 < dp[i + 1]:
                dp[i + 1], back[i + 1] = dp[i] + 1, (i, "x")
            for L in range(n - i, 0, -1):
                piece = run[i:i + L]
                if (L >= 2 and piece in corpus_n) or piece in frames or (L == 1 and n == 1 and (piece + "(") in corpus_n):   # 單一個字的名詞：講義要寫成「字(English)」才算
                    if dp[i] < dp[i + L]:
                        dp[i + L], back[i + L] = dp[i], (i, "ok")
        j = n
        bad = [False] * n
        while j > 0:
            i, how = back[j]
            if how == "x":
                bad[i] = True
            j = i
        if any(bad):
            out, k = "", 0
            while k < n:
                if bad[k]:
                    e = k
                    while e < n and bad[e]:
                        e += 1
                    out += "〔%s〕" % run[k:e]
                    k = e
                else:
                    out += run[k]
                    k += 1
            left.append(out)
    return left


def tokens_missing(text, quotes):
    """text 的英文詞與數字，哪些不在 quotes（原句的清單）裡。"""
    corpus_n = "\x00".join(norm(q) for q in quotes)
    qtok = set()
    for q in quotes:
        qtok.update(en_tokens(q))
    miss = []
    for t in en_tokens(text):
        if t in qtok or (len(t) >= 5 and t in corpus_n):
            continue
        miss.append(t)
    for t in NUM_TOKEN.findall(norm(text)):
        if t and t not in corpus_n:
            # 單位寫法不同時退一步只比數字本身
            core = re.match(r"[<>≥≤]?(\d+(?:\.\d+)?(?:[-~]\d+(?:\.\d+)?)?)", t).group(1)
            if core not in corpus_n:
                miss.append(t)
    return miss


class Checker:
    def __init__(self, key, items_path=None, sources_path=None):
        self.key = key
        self.cfg = LECTURES[key]
        self.aud = AUD[self.cfg["aud"]]
        self.src = json.load(open(sources_path or os.path.join(WORK, "sources", key + ".json"), encoding="utf-8"))
        self.items_path = items_path or os.path.join(WORK, "items", key + ".json")
        self.doc = json.load(open(self.items_path, encoding="utf-8"))
        self.pages = {p["page"]: p for p in self.src["pages"]}
        self.unit_n = {p["page"]: [(u, norm(u["text"])) for u in p["units"]] for p in self.src["pages"]}
        self.corpus_ok = "\x00".join(un for p in self.src["pages"] for u, un in self.unit_n[p["page"]] if u["ok"])
        self.corpus_all = "\x00".join(un for p in self.src["pages"] for u, un in self.unit_n[p["page"]])
        self.exam_pages = {p["page"]: "".join(un for _, un in self.unit_n[p["page"]]) for p in self.src["pages"] if p["class"] == "exam"}
        self.red, self.warn = [], []
        self.table = []  # 給對照檔用：每題每個引文落在哪一段

    def R(self, iid, msg):
        self.red.append((iid, msg))

    def W(self, iid, msg):
        self.warn.append((iid, msg))

    # ---- 引文 ----
    def quote(self, iid, where, q):
        """回傳 (正規化的引文, 段)；不合格就記 ✗、回傳 ('', None)。"""
        if not isinstance(q, dict) or "page" not in q or not q.get("quote"):
            self.R(iid, "%s：引文要寫成 {\"page\": 頁碼, \"quote\": \"講義原句\"}" % where)
            return "", None
        pg, qt = q["page"], q["quote"]
        qn = norm(qt)
        if pg not in self.pages:
            self.R(iid, "%s：講義沒有第 %s 頁" % (where, pg))
            return "", None
        if len(qn) < 2:
            self.R(iid, "%s：引文太短（%s）" % (where, qt))
            return "", None
        hits = [u for u, un in self.unit_n[pg] if qn in un]
        if not hits:
            # 找找看是不是在別頁，或是跨了兩段
            other = [p for p in self.pages if any(qn in un for _, un in self.unit_n[p])]
            hint = "；這一串字在第 %s 頁" % "、".join(map(str, other[:5])) if other else "；整份講義都沒有這一串字（是不是改了字、或跨了兩段？一段一段引）"
            self.R(iid, "%s：第 %d 頁的文字層沒有「%s」%s" % (where, pg, qt, hint))
            return "", None
        ok = [u for u in hits if u["ok"]]
        if not ok:
            u = hits[0]
            self.R(iid, "%s：第 %d 頁的「%s」不可以當出處（%s）" % (where, pg, qt[:30], u.get("why") or self.pages[pg]["why"]))
            return "", None
        self.table.append({"id": iid, "where": where, "page": pg, "unit": ok[0]["u"], "kind": ok[0]["kind"], "quote": qt, "unit_text": ok[0]["text"]})
        return qn, ok[0]

    # ---- 一題 ----
    def item(self, it):
        iid = it.get("id", "?")
        for f in ("id", "topic", "type", "difficulty", "stem_zh", "stem_en", "stem_src", "options", "answer", "why", "key"):
            if f not in it or it[f] in ("", None, []):
                self.R(iid, "缺欄位 %s" % f)
        if it.get("type") not in ("直接", "臨床情境", "否定"):
            self.R(iid, "type 只能是 直接／臨床情境／否定")
        if it.get("difficulty") not in ("易", "中"):
            self.R(iid, "difficulty 只能是 易／中（不出難題）")
        opts = it.get("options") or []
        if len(opts) != 4:
            self.R(iid, "選項不是四個")
            return
        ans = it.get("answer")
        if ans not in LETTERS:
            self.R(iid, "answer 要是 A–D")
            return
        stem = strip_mark(it.get("stem_zh", ""))
        alltext = stem + " " + it.get("stem_en", "") + " " + " ".join((o.get("zh", "") + " " + o.get("en", "")) for o in opts)
        if NO_ALL.search(alltext):
            self.R(iid, "不可以用「以上皆是／皆非」或組合題")
        low = alltext.lower()
        for b in self.cfg.get("ban", []):
            if b.lower() in low:
                self.R(iid, "出現說好不出的內容：%s" % b)
        if self.aud["no_tcm"]:
            w = has_tcm(alltext)
            if w:
                self.R(iid, "中乙後中不出中醫題：出現「%s」" % w)
        # 種類
        kinds = [o.get("kind") for o in opts]
        for k, o in zip(LETTERS, opts):
            if o.get("kind") not in KINDS:
                self.R(iid, "(%s) kind 只能是 原句／別處／換詞" % k)
            if not o.get("zh"):
                self.R(iid, "(%s) 沒有中文" % k)
            if not o.get("about"):
                self.R(iid, "(%s) 缺 about（對照檔要用：講義上這句話講的是誰、是什麼）" % k)
        ai = LETTERS.index(ans)
        if it.get("type") == "否定":
            if kinds[ai] not in ("換詞", "別處"):
                self.R(iid, "否定題的答案（錯的那個敘述）要是 換詞 或 別處")
            for k, kd in zip(LETTERS, kinds):
                if k != ans and kd != "原句":
                    self.R(iid, "否定題的 (%s) 是對的敘述，kind 要是 原句" % k)
            if "**" not in it.get("stem_zh", ""):
                self.W(iid, "否定題的否定詞要用 ** 包起來（排版會加粗）")
        else:
            if kinds[ai] != "原句":
                self.R(iid, "正確答案的 kind 要是 原句")
            for k, kd in zip(LETTERS, kinds):
                if k != ans and kd == "原句":
                    self.R(iid, "(%s) 不是答案，kind 不可以是 原句（誘答是 別處 或 換詞）" % k)
        # key
        kq, ku = self.quote(iid, "key", it.get("key"))
        # 題幹
        sraw = [q["quote"] for q in (it.get("stem_src") or []) if isinstance(q, dict) and self.quote(iid, "題幹", q)[0]]
        if kq:
            sraw.append(it["key"]["quote"])
        stem_corpus = "\x00".join(norm(x) for x in sraw)
        stem_n = norm(stem)
        left = cover_left(stem_n, stem_corpus, set(FRAME_COMMON) | set(FRAME_STEM))
        if left:
            self.R(iid, "題幹有引文裡找不到的字：%s" % "、".join(left))
        miss = tokens_missing(stem, sraw)
        if miss:
            self.R(iid, "題幹的英文詞或數字不在引文裡：%s" % "、".join(sorted(set(miss))))
        # 選項
        for k, o in zip(LETTERS, opts):
            oraw = [q["quote"] for q in (o.get("src") or []) if isinstance(q, dict) and self.quote(iid, "(%s)" % k, q)[0]]
            if not (o.get("src") or []):
                self.R(iid, "(%s) 沒有引文" % k)
            corpus = "\x00".join(norm(x) for x in oraw)
            if o.get("kind") == "換詞":
                sw = o.get("swap") or {}
                if not (sw.get("from") and sw.get("to") and sw.get("to_src")):
                    self.R(iid, "(%s) 換詞要寫 swap：{from, to, to_src:{page, quote}}" % k)
                else:
                    tq, _ = self.quote(iid, "(%s) 換進來的詞" % k, sw["to_src"])
                    if norm(sw["from"]) not in corpus:
                        self.R(iid, "(%s) swap.from「%s」不在這個選項引的原句裡" % (k, sw["from"]))
                    if norm(sw["to"]) not in norm(o.get("zh", "") + o.get("en", "")):
                        self.R(iid, "(%s) swap.to「%s」不在選項裡" % (k, sw["to"]))
                    if tq and norm(sw["to"]) not in tq:
                        self.R(iid, "(%s) swap.to「%s」不在 to_src 的引文裡" % (k, sw["to"]))
                    if norm(sw["from"]) in norm(o.get("zh", "")):
                        self.W(iid, "(%s) 換詞以後選項裡還有原來的詞「%s」" % (k, sw["from"]))
                    if tq:
                        corpus = corpus + "\x00" + tq
                        oraw.append(sw["to_src"]["quote"])
            zh_n = norm(o.get("zh", ""))
            left = cover_left(zh_n, corpus, set(FRAME_OPT))
            if left:
                self.R(iid, "(%s) 有引文裡找不到的字：%s" % (k, "、".join(left)))
            miss = tokens_missing(o.get("zh", ""), oraw)
            if miss:
                self.R(iid, "(%s) 的英文詞或數字不在引文裡：%s" % (k, "、".join(sorted(set(miss)))))
            # 英文行（⚠）：醫學名詞要是講義上的英文
            en_miss = [t for t in en_tokens(o.get("en", "")) if len(t) >= 4 and t not in self.corpus_ok and t not in EN_FRAMES]
            if en_miss:
                self.W(iid, "(%s) 英文有講義上沒有的字：%s" % (k, "、".join(sorted(set(en_miss)))))
        en_miss = [t for t in en_tokens(it.get("stem_en", "")) if len(t) >= 4 and t not in self.corpus_ok and t not in EN_FRAMES]
        if en_miss:
            self.W(iid, "題幹英文有講義上沒有的字：%s" % "、".join(sorted(set(en_miss))))
        # 句子
        for where, s in [("題幹", stem)] + [("(%s)" % k, o.get("zh", "")) for k, o in zip(LETTERS, opts)]:
            for b in BAD_WORDS:
                if b in s:
                    self.W(iid, "%s 用了「%s」（講法與寫法規格第 4 節）" % (where, b))
            for rx, name in BAD_RE:
                if re.search(rx, s):
                    self.W(iid, "%s 有%s" % (where, name))
        # 題幹長度、正解最長
        zh = re.sub(r"\s*\([^()]*\)", "", stem)
        n = len(re.sub(r"\s", "", zh))
        lim = self.aud["stem_clin"] if it.get("type") == "臨床情境" else self.aud["stem_direct"]
        if n > lim:
            self.W(iid, "題幹 %d 字（不含括號英文；%s題盡量 %d 字以內）" % (n, it.get("type"), lim))
        lens = [len(re.sub(r"\s*\([^()]*\)", "", o.get("zh", ""))) for o in opts]
        if lens[ai] == max(lens) and lens.count(max(lens)) == 1 and max(lens) - sorted(lens)[-2] >= 4:
            self.W(iid, "正確選項明顯最長")
        # 和講義上的國考題像不像
        grams = {stem_n[i:i + 2] for i in range(len(stem_n) - 1) if CJK.match(stem_n[i]) and CJK.match(stem_n[i + 1])}
        ans_n = norm(re.sub(r"\([^()]*\)", "", opts[ai].get("zh", "")))
        for pg, txt in self.exam_pages.items():
            if grams and sum(1 for g in grams if g in txt) / len(grams) >= 0.8 and ans_n and ans_n in txt:
                self.W(iid, "題幹和講義第 %d 頁的國考題很像，而且答案也在那一頁：不可以是同題幹同答案的變形" % pg)

    # ---- 整講 ----
    def papers(self):
        d = {"A": self.cfg["n_main"]}
        if self.cfg.get("n_b"):
            d["B"] = self.cfg["n_b"]
        return d

    def lecture(self):
        items = self.doc.get("items", [])
        ids = [i.get("id") for i in items]
        if len(set(ids)) != len(ids):
            self.R("整講", "id 重複")
        papers = self.papers()
        for it in items:
            if it.get("paper", "A") not in papers:
                self.R(it.get("id"), "paper 只能是 %s" % "／".join(papers))
        back = [i for i in items if i.get("backup")]
        if len(back) < self.cfg["n_backup"]:
            self.R("整講", "備選題 %d 題，至少要 %d 題" % (len(back), self.cfg["n_backup"]))
        for it in items:
            self.item(it)
        by_id = {}
        for r in self.table:
            by_id.setdefault(r["id"], []).append(r)
        valid = {s["id"] for s in self.cfg.get("stars", [])}
        for it in items:
            for s in it.get("star") or []:
                if s not in valid:
                    self.R(it.get("id"), "star 寫了不存在的星星編號 %s" % s)
        for pk, need_n in papers.items():
            tag = "整講" if len(papers) == 1 else "%s 卷" % pk
            main = [i for i in items if not i.get("backup") and i.get("paper", "A") == pk]
            if len(main) != need_n:
                self.R(tag, "正式題 %d 題，要 %d 題" % (len(main), need_n))
            # 答案位置
            cnt = {k: sum(1 for i in main if i.get("answer") == k) for k in LETTERS}
            if main and max(cnt.values()) - min(cnt.values()) > 2:
                self.R(tag, "答案位置不平均：%s" % cnt)
            # 難度與題型
            if main:
                easy = sum(1 for i in main if i.get("difficulty") == "易")
                need = int(len(main) * self.aud["easy_min_ratio"] + 0.999)
                if easy < need:
                    self.R(tag, "易題 %d 題，至少要 %d 題" % (easy, need))
                cli = sum(1 for i in main if i.get("type") == "臨床情境")
                neg = sum(1 for i in main if i.get("type") == "否定")
                if cli > self.aud["clin_max"]:
                    self.R(tag, "臨床情境題 %d 題，最多 %d 題" % (cli, self.aud["clin_max"]))
                if neg > self.aud["neg_max"]:
                    self.R(tag, "否定題 %d 題，最多 %d 題" % (neg, self.aud["neg_max"]))
            # 星星：每一卷都要考到每一個星星考點
            for st in self.cfg.get("stars", []):
                got = []
                for it in main:
                    if st["id"] in (it.get("star") or []):
                        rows = by_id.get(it["id"], [])
                        onpage = [r for r in rows if r["page"] in st["pages"]]
                        hit = any(norm(q) in norm(r["quote"]) or norm(r["quote"]) in norm(q) for q in st["quotes"] for r in onpage)
                        if hit:
                            got.append(it["id"])
                        else:
                            self.R(it["id"], "標了星星 %s，但是引的原句裡沒有星星那裡印的字（第 %s 頁：%s）" % (st["id"], "、".join(map(str, st["pages"])), "／".join(st["quotes"])))
                if not got:
                    self.R(tag, "星星 %s 沒有正式題（%s）" % (st["id"], st["what"]))
            # 同一卷裡：重複的考點、洩題
            grp = [i for i in items if i.get("paper", "A") == pk]
            keys = {}
            for it in grp:
                rows = [r for r in by_id.get(it.get("id"), []) if r["where"] == "key"]
                if rows:
                    keys.setdefault(rows[0]["unit"], []).append(it["id"])
            for u, ids2 in keys.items():
                if len(ids2) > 1:
                    self.W(tag, "%s 的考點是同一段（%s）：一個考點一題" % ("、".join(ids2), u))
            for a in grp:
                if a.get("answer") not in LETTERS or len(a.get("options") or []) != 4:
                    continue
                an = norm(re.sub(r"\([^()]*\)", "", a["options"][LETTERS.index(a["answer"])].get("zh", "")))
                if len(an) < 3:
                    continue
                for b in grp:
                    if b is a:
                        continue
                    if an in norm(strip_mark(b.get("stem_zh", ""))):
                        self.W(tag, "%s 的答案「%s」出現在 %s 的題幹：看一下會不會洩題" % (a["id"], an[:20], b["id"]))
        # A、B 卷不可以是同一題
        if len(papers) > 1:
            def sig(it):
                if it.get("answer") not in LETTERS or len(it.get("options") or []) != 4:
                    return None, None
                return norm(strip_mark(it.get("stem_zh", ""))), norm(it["options"][LETTERS.index(it["answer"])].get("zh", ""))
            A = [i for i in items if i.get("paper", "A") == "A"]
            B = [i for i in items if i.get("paper", "A") == "B"]
            for a in A:
                sa, aa = sig(a)
                ka = [r["unit"] for r in by_id.get(a.get("id"), []) if r["where"] == "key"]
                for b in B:
                    sb, ab = sig(b)
                    kb = [r["unit"] for r in by_id.get(b.get("id"), []) if r["where"] == "key"]
                    if sa and sa == sb:
                        self.R(b.get("id"), "和 A 卷的 %s 題幹一樣：B 卷要是不同的題" % a.get("id"))
                    elif ka and ka == kb and aa == ab:
                        self.W(b.get("id"), "和 A 卷的 %s 考點同一段、答案也一樣：換一個方向問（例：反過來問、換成否定題）" % a.get("id"))

    def report(self, path=None, quiet=False):
        L = []
        items = self.doc.get("items", [])
        L.append("# 程式核對：%s（%s）" % (self.cfg["name"], self.key))
        for pk in self.papers():
            main = [i for i in items if not i.get("backup") and i.get("paper", "A") == pk]
            cnt = {k: sum(1 for i in main if i.get("answer") == k) for k in LETTERS}
            L.append("%s正式 %d 題；答案位置 %s；易 %d、臨床情境 %d、否定 %d" % (
                "" if len(self.papers()) == 1 else pk + " 卷：", len(main), cnt, sum(1 for i in main if i.get("difficulty") == "易"),
                sum(1 for i in main if i.get("type") == "臨床情境"), sum(1 for i in main if i.get("type") == "否定")))
        L.append("備選 %d 題" % sum(1 for i in items if i.get("backup")))
        L.append("✗ %d 條、⚠ %d 條" % (len(self.red), len(self.warn)))
        for iid, m in self.red:
            L.append("✗ [%s] %s" % (iid, m))
        for iid, m in self.warn:
            L.append("⚠ [%s] %s" % (iid, m))
        if not self.red:
            L.append("全部通過（沒有 ✗）。")
        txt = "\n".join(L)
        if path:
            open(path, "w", encoding="utf-8").write(txt + "\n")
            json.dump(self.table, open(os.path.splitext(path)[0] + "_引文.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if not quiet:
            print(txt)
        return not self.red


EN_FRAMES = set("""which following that this these those with from into onto most more less least likely common commonly associated association characteristic characteristics
 feature features finding findings cause causes caused causing patient patients year years shows show showed shown seen type types disease diseases statement statements
 regarding concerning correct incorrect true false about what when where than usually often mainly primarily typical typically occurs occur occurring develop develops
 developed result results resulting lead leads leading form forms formed called known also after before during because there their have been being does will would should
 could only each other another both either neither between within without under over high higher highest lower lowest large larger small smaller early late first second
 third main major minor rarely rare almost always never cannot diagnosis mechanism location site sign signs symptom symptoms presents presenting present examination
 reveals reveal best describes describe described following except not are was were can may might must the and for its his her has had who whom whose one two three four
 five several many some any all none such same different example examples include includes including term terms name named refers refer means mean indicates indicate
 represents represent explains explain underlying responsible related relation relationship closely strongly directly primarily secondary primary due they them then thus
 while whereas although however among across around toward usually generally frequently occasionally approximately nearly around year-old male female woman man boy girl
 child children adult adults elderly young younger older comes come visit visits clinic hospital history months weeks days hours recent recently suddenly gradually
 found noted observed appears appear appearance look looks looking like likely unlikely probable possible possibly suspected considered regarded classified divided
 lesion lesions change changes condition conditions case cases part parts side sides area areas region regions level levels stage stages group groups kind kinds
 option options answer answers question choose select identify identified consistent compatible expected corresponding matches match paired pair pairs order sequence
 usually much very well good poor better worse worst long short longer shorter time times once twice""".split())


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(2)
    quiet = "--quiet" in args
    args = [a for a in args if a != "--quiet"]

    def opt(name):
        if name in args:
            i = args.index(name)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return None
    items_p, src_p, rep_p = opt("--items"), opt("--sources"), opt("--report")
    W = lambda p: p if (p is None or os.path.isabs(p)) else os.path.join(WORK, p)
    items_p, src_p, rep_p = W(items_p), W(src_p), W(rep_p)
    keys = ORDER if args[0] == "all" else args
    allok = True
    for k in keys:
        ip = items_p or os.path.join(WORK, "items", k + ".json")
        if not os.path.exists(ip):
            if args[0] != "all":
                print("沒有 %s" % ip)
                allok = False
            continue
        c = Checker(k, ip, src_p)
        c.lecture()
        os.makedirs(os.path.join(WORK, "out"), exist_ok=True)
        ok = c.report(rep_p or os.path.join(WORK, "out", "check_%s.md" % k), quiet)
        if quiet:
            print("[%s] ✗ %d、⚠ %d" % (k, len(c.red), len(c.warn)))
        allok = allok and ok
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()

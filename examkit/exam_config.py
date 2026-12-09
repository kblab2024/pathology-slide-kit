# -*- coding: utf-8 -*-
"""出題的設定：這一次出題考哪幾講、每講幾題、星星、不出的頁與詞、各考卷的難度上限（examkit 的每一支程式都讀這一個檔）。

設定寫成 JSON（範本 exam_config.template.json），放在這一次出題的工作資料夾（repo 與雲端同步資料夾以外；題目考前保密）；
工作資料夾＝設定檔所在的資料夾，sources/、items/、out/ 都在它底下。
找設定檔的順序：命令列的 --config <檔>（任何一支程式都收；讀完會從參數拿掉）→ 環境變數 EXAMKIT_CONFIG → 目前資料夾的 exam_config.json。

讀出來的東西（和 2026-12-04 第一次出題時的 lectures.py 同名，程式照舊用）：
  LECTURES  {講的代號: {...}}；ORDER  講的先後；AUD  各考卷的難度與題型上限；TCM_WORDS、TCM_SUFFIX  中醫的詞；
  PAPERS  排卷的設定（build_exam.py）；WORK  工作資料夾；CONFIG_PATH  設定檔的路徑。
"""
import json
import os
import sys

DEFAULT_TCM_WORDS = ["辨證", "辯證", "證型", "方劑", "中醫", "湯", "飲", "丸", "散", "濕熱", "陽虛", "陰虛", "氣虛", "血虛", "脾虛", "腎虛",
                     "肝鬱", "痰濕", "瘀血", "血瘀", "氣滯", "淋證", "石淋", "血淋", "熱淋", "膏淋", "勞淋", "癃閉", "關格", "水腫病", "消渴",
                     "尿濁", "尿血", "腰痛病", "虛勞", "溺毒", "子癰", "子痰", "水疝", "舌苔", "舌質", "脈象", "舌脈", "三焦", "膀胱濕熱",
                     "脾不統血", "陰虛火旺", "風水", "陽水", "陰水", "本草", "內經", "傷寒論", "金匱", "景岳"]
# 「湯、飲、丸、散」單字太容易誤判（例：飲水、藥丸），只在前面接兩個以上中文字、後面不是中文字時才算
DEFAULT_TCM_SUFFIX = "湯飲丸散"
DEFAULT_AUD = {
    "B2": {"name": "中乙＋後中", "easy_min_ratio": 0.67, "clin_max": 2, "neg_max": 2, "stem_direct": 40, "stem_clin": 60, "no_tcm": True},
    "C": {"name": "牙醫", "easy_min_ratio": 0.70, "clin_max": 2, "neg_max": 2, "stem_direct": 40, "stem_clin": 60, "no_tcm": False},
    "A": {"name": "醫學", "easy_min_ratio": 0.60, "clin_max": 3, "neg_max": 2, "stem_direct": 45, "stem_clin": 70, "no_tcm": False},
}


def _find():
    if "--config" in sys.argv:
        i = sys.argv.index("--config")
        p = sys.argv[i + 1]
        del sys.argv[i:i + 2]
        return p
    if os.environ.get("EXAMKIT_CONFIG"):
        return os.environ["EXAMKIT_CONFIG"]
    return os.path.join(os.getcwd(), "exam_config.json")


CONFIG_PATH = os.path.abspath(_find())
if not os.path.exists(CONFIG_PATH):
    sys.stderr.write(f"找不到出題的設定檔：{CONFIG_PATH}\n（給 --config <檔>、設 EXAMKIT_CONFIG，或在工作資料夾放 exam_config.json；範本是 examkit/exam_config.template.json）\n")
    sys.exit(2)
_cfg = json.load(open(CONFIG_PATH, encoding="utf-8"))
WORK = os.path.abspath(os.path.join(os.path.dirname(CONFIG_PATH), _cfg.get("work") or "."))


def _fix_lecture(k, v):
    v = dict(v)
    v.setdefault("name", k)
    v.setdefault("stars", [])
    v.setdefault("ban", [])
    v.setdefault("notes", "")
    v.setdefault("memo_status", "")
    v.setdefault("no_quotes", [])
    v.setdefault("n_backup", 0)
    # JSON 的鍵只能是字串：不出的頁 {"34": "理由"} → {34: "理由"}
    v["no_pages"] = {int(p): why for p, why in (v.get("no_pages") or {}).items()}
    for st in v["stars"]:
        st["pages"] = [int(x) for x in st.get("pages", [])]
    return v


LECTURES = {k: _fix_lecture(k, v) for k, v in (_cfg.get("lectures") or {}).items()}
ORDER = list(_cfg.get("order") or LECTURES.keys())
AUD = _cfg.get("aud") or DEFAULT_AUD
TCM_WORDS = _cfg.get("tcm_words") or DEFAULT_TCM_WORDS
TCM_SUFFIX = _cfg.get("tcm_suffix") or DEFAULT_TCM_SUFFIX
PAPERS = _cfg.get("papers") or {}

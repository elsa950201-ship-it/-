"""Conservative clause comparison. Text difference is not a legal conflict."""
import re
import unicodedata
from difflib import SequenceMatcher

def compact(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(text or "")))

def compare_clauses(a, b):
    x, y = compact(a.get("條款內容")), compact(b.get("條款內容"))
    similarity = SequenceMatcher(None, x, y, autojunk=False).ratio() if x and y else None
    if not x or not y:
        result = "資訊不足"
    elif x == y:
        result = "文字一致"
    else:
        result = "文字有差異，需核對條件"
    return {"結果": result, "文字相似度": similarity}

def rank_candidates(a, rows):
    title = compact(a.get("標題"))
    return sorted(rows, key=lambda b: (a.get("條款分類") == b.get("條款分類"),
        SequenceMatcher(None, title, compact(b.get("標題"))).ratio()), reverse=True)

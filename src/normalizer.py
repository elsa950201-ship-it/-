"""
清洗條款並輸出 outputs/clauses.json
"""
import json
from pathlib import Path
import re


def normalize_clauses(clauses):
    normalized = []
    for row in clauses:
        item = dict(row)
        raw_amt = str(item.get("金額資訊") or "")
        std_amt = str(item.get("標準化金額") or "")

        item["amount_needs_review"] = bool(
            re.search(r"(^|[^0-9])0元|萬元", std_amt)
            or ("萬" in raw_amt and "0元" in std_amt)
        )
        category = item.get("條款分類") or "其他"
        item["category_is_other"] = category == "其他"
        item["rag_text"] = (
            f"[{item.get('契約ID', '')}] {item.get('條款ID', '')} "
            f"({category}) {item.get('標題', '')}\n{item.get('條款內容', '')}"
        ).strip()
        normalized.append(item)
    return normalized


def save_clauses_json(clauses, out_path="outputs/clauses.json"):
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps({"clauses": clauses}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return target


if __name__ == "__main__":
    src = Path("正式九份保單資料結構化_V15.json")
    raw_data = json.loads(src.read_text(encoding="utf-8"))
    cleaned = normalize_clauses(raw_data.get("條款資料", []))
    saved = save_clauses_json(cleaned)
    print("已存出：", saved.resolve(), "共", len(cleaned), "筆")
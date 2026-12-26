from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


STATUS_CONSISTENT = "一致"
STATUS_CONDITIONAL = "條件不同"
STATUS_CONFLICT = "可能衝突"
STATUS_INSUFFICIENT = "資訊不足"


def _normalize_text(text: str) -> str:
    text = re.sub(r"\s+", "", text or "")
    return text.strip()


def _extract_numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?%?", text or ""))


def _infer_product_type(record: dict[str, Any]) -> str:
    source = str(record.get("保單來源") or "")
    for tag in ("醫療", "利率變動", "投資型", "投資", "壽險"):
        if tag in source:
            return "投資型" if tag == "投資" else tag
    return str(record.get("契約類型") or "未分類")


def load_clause_records(json_path: str | Path) -> list[dict[str, Any]]:
    path = Path(json_path)
    with path.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    if isinstance(payload, dict):
        records = payload.get("條款資料", [])
    elif isinstance(payload, list):
        records = payload
    else:
        records = []

    return [r for r in records if isinstance(r, dict)]


def classify_clause_pair(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    text_a = (a.get("條款內容") or a.get("完整文字") or "").strip()
    text_b = (b.get("條款內容") or b.get("完整文字") or "").strip()

    if not text_a or not text_b:
        status = STATUS_INSUFFICIENT
        reason = "缺少條款內容或完整文字"
    else:
        norm_a = _normalize_text(text_a)
        norm_b = _normalize_text(text_b)
        nums_a = _extract_numbers(text_a)
        nums_b = _extract_numbers(text_b)

        neg_a = any(k in text_a for k in ("不予給付", "除外", "不得", "不負"))
        neg_b = any(k in text_b for k in ("不予給付", "除外", "不得", "不負"))

        if norm_a == norm_b:
            status = STATUS_CONSISTENT
            reason = "條款文字實質一致"
        elif neg_a != neg_b:
            status = STATUS_CONFLICT
            reason = "給付／除外方向相反，需人工確認"
        elif nums_a != nums_b and (nums_a or nums_b):
            status = STATUS_CONDITIONAL
            reason = f"數值或期間條件不同（A:{sorted(nums_a)[:4]} vs B:{sorted(nums_b)[:4]}）"
        else:
            status = STATUS_CONDITIONAL
            reason = "表述或適用條件有差異"

    return {
        "險種A": _infer_product_type(a),
        "險種B": _infer_product_type(b),
        "條款分類": a.get("條款分類") or b.get("條款分類") or "未分類",
        "條款編號": a.get("條款編號") or b.get("條款編號") or "",
        "來源A": a.get("保單來源", ""),
        "契約IDA": a.get("契約ID", ""),
        "頁碼A": f"{a.get('起始頁碼', '?')}-{a.get('結束頁碼', '?')}",
        "來源B": b.get("保單來源", ""),
        "契約IDB": b.get("契約ID", ""),
        "頁碼B": f"{b.get('起始頁碼', '?')}-{b.get('結束頁碼', '?')}",
        "判定結果": status,
        "說明": reason,
    }


def detect_conflicts(
    records: list[dict[str, Any]],
    group_by: str = "條款編號",
    max_pairs_per_group: int = 20,
    same_type_only: bool = True,
) -> list[dict[str, Any]]:
    buckets: dict[str, list[dict[str, Any]]] = {}
    for rec in records:
        key = str(rec.get(group_by) or rec.get("條款分類") or "").strip()
        if not key:
            continue
        buckets.setdefault(key, []).append(rec)

    results: list[dict[str, Any]] = []
    for _, items in buckets.items():
        if len(items) < 2:
            continue
        pair_count = 0
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                if a.get("保單來源") == b.get("保單來源"):
                    continue
                if same_type_only and _infer_product_type(a) != _infer_product_type(b):
                    continue
                results.append(classify_clause_pair(a, b))
                pair_count += 1
                if pair_count >= max_pairs_per_group:
                    break
            if pair_count >= max_pairs_per_group:
                break
    return results


if __name__ == "__main__":
    recs = load_clause_records("data/正式九份保單資料結構化_V15.json")
    findings = detect_conflicts(recs, same_type_only=True)
    summary: dict[str, int] = {}
    for row in findings:
        summary[row["判定結果"]] = summary.get(row["判定結果"], 0) + 1
    print("載入條款數:", len(recs))
    print("同險種比對配對數:", len(findings))
    print("分類統計:", summary)

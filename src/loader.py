"""
讀取組員 A 交付的保單結構化 JSON
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_policy_bundle(json_path: str | Path) -> dict[str, Any]:
    path = Path(json_path)
    if not path.exists():
        raise FileNotFoundError(f"找不到保單 JSON：{path}")

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    clauses = data.get("條款資料", [])
    contracts = data.get("契約資料", [])
    schedules_full = data.get("附表全文", [])

    # 檢查主鍵是否唯一，避免後面建圖或建索引撞鍵
    clause_ids = [c.get("條款ID", "") for c in clauses]
    if any(not cid for cid in clause_ids):
        raise ValueError("有條款缺少 條款ID")
    if len(clause_ids) != len(set(clause_ids)):
        raise ValueError("發現重複的 條款ID")

    return {
        "clauses": clauses,
        "contracts": contracts,
        "schedules_full": schedules_full,
        "meta": {
            "clause_count": len(clauses),
            "contract_count": len(contracts),
            "schedule_full_count": len(schedules_full),
        },
    }


if __name__ == "__main__":
    # 依你的實際相對路徑調整
    sample_path = Path("正式九份保單資料結構化_V15.json")
    bundle = load_policy_bundle(sample_path)
    print("載入完成：", bundle["meta"])
    print("第一筆條款ID：", bundle["clauses"][0]["條款ID"])

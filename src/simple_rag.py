"""
依條款分類檢索跨保單候選條款
"""
def retrieve_by_category(clauses, category, limit_per_contract=1):
    picked = []
    seen_contracts = {}

    for row in clauses:
        if row.get("條款分類") != category:
            continue
        cid = row.get("契約ID", "")
        count = seen_contracts.get(cid, 0)
        if count >= limit_per_contract:
            continue
        seen_contracts[cid] = count + 1
        picked.append(row)

    return picked
if __name__ == "__main__":
    import json
    from pathlib import Path
    from normalizer import normalize_clauses

    json_path = Path("正式九份保單資料結構化_V15.json")
    with json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    clauses = normalize_clauses(data.get("條款資料", []))
    hits = retrieve_by_category(clauses, "除外責任", limit_per_contract=1)

    print("撈到的條款數：", len(hits))
    for h in hits[:5]:
        print("-", h.get("契約ID"), "|", h.get("條款ID"), "|", h.get("標題"))
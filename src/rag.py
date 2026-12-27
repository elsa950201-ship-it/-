"""
組員 B ：RAG 原文檢索
目標：先檢索出相關原始條款段落，再交給 AI 。
固定同一批條款呼叫本機 Ollama，輸出 outputs/model_compare.json
"""
import json
import time
from pathlib import Path
import urllib.request
try:
    from .simple_rag import retrieve_by_category
except ImportError:
    from simple_rag import retrieve_by_category

CLAUSES_PATH = Path("outputs/clauses.json")
OUT_PATH = Path("outputs/model_compare.json")
OLLAMA_URL = "http://localhost:11434/api/chat"
MODELS = [
    "gemma3:1b",
    "jcai/breeze-7b-instruct-v1_0:q4_0",
]


def ask_ollama(model, prompt, timeout=180, output_format=None):
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是嚴謹的保單條款比對助手，只能用繁體中文。"
                    "只能依據提供的條款作答，沒寫到的填「未知」；"
                    "若遇到 amount_needs_review=True，必須提醒金額需複核。"
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "options": {"temperature": 0.1},
    }
    
    if output_format is not None:
        payload["format"] = output_format
     
    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    elapsed = round(time.perf_counter() - t0, 2)
    return data["message"]["content"], elapsed


def main():
    raw = json.loads(CLAUSES_PATH.read_text(encoding="utf-8"))
    clauses = raw.get("clauses", [])

    category = "除外責任"
    hits = retrieve_by_category(clauses, category, limit_per_contract=1)[:4]

    context_items = []
    for h in hits:
        context_items.append(
            f"- [{h.get('契約ID')}] {h.get('條款ID')} | {h.get('標題')} "
            f"(amount_needs_review={h.get('amount_needs_review')}): "
            f"{str(h.get('條款內容', ''))[:350]}"
        )
    context_text = "\n".join(context_items)

    prompt = (
        f"請針對以下「{category}」跨保單條款，整理：\n"
        "1. 共同重點\n2. 明顯差異或需複核項目\n3. 引用到的條款ID\n\n"
        f"{context_text}"
    )

    results = []
    for m in MODELS:
        print(f"跑模型：{m} ...")
        try:
            reply, sec = ask_ollama(m, prompt)
            results.append({"model": m, "elapsed_sec": sec, "status": "ok", "reply": reply})
        except Exception as e:
            results.append({"model": m, "elapsed_sec": None, "status": "error", "error": str(e)})

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "category": category,
        "clause_ids": [h.get("條款ID") for h in hits],
        "results": results,
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("已存出：", OUT_PATH.resolve())
    for r in results:
        print(f"\n=== {r['model']} ({r['status']}, {r['elapsed_sec']}s) ===")
        print(r.get("reply") or r.get("error"))

if __name__ == "__main__":
    main()

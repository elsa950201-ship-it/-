"""
以 NetworkX 建構契約／條款／分類關係圖並匯出
"""
import json
from pathlib import Path
import networkx as nx

def build_clause_graph(clauses, include_other_category=False):
    graph = nx.Graph()

    for row in clauses:
        contract_id = row.get("契約ID") or "UNKNOWN_CONTRACT"
        clause_id = row.get("條款ID")
        if not clause_id:
            continue

        category = row.get("條款分類") or "其他"
        source = row.get("保單來源") or ""
        title = row.get("標題") or ""
        needs_review = bool(row.get("amount_needs_review", False))

        # 1. 契約節點
        if not graph.has_node(contract_id):
            graph.add_node(
                contract_id,
                node_type="contract",
                source=source,
            )

        # 2. 條款節點
        graph.add_node(
            clause_id,
            node_type="clause",
            contract_id=contract_id,
            source=source,
            category=category,
            title=title,
            amount_needs_review=needs_review,
        )

        # 契約 <-> 條款 邊
        graph.add_edge(contract_id, clause_id, relation="HAS_CLAUSE")

        # 3. 分類節點（預設先跳過「其他」，避免跨保單亂連線）
        if category != "其他" or include_other_category:
            cat_node = f"CAT::{category}"
            if not graph.has_node(cat_node):
                graph.add_node(cat_node, node_type="category", label=category)
            graph.add_edge(clause_id, cat_node, relation="IN_CATEGORY")

    return graph

def save_graph_artifacts(graph, out_dir="outputs"):
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    # 1. NetworkX 標準圖檔（保留節點與邊結構）
    graphml_path = target_dir / "policy_graph.graphml"
    nx.write_graphml(graph, graphml_path)

    # 2. 給組員 C / 前端好讀的節點與邊 JSON
    payload = {
        "nodes": [{"id": n, **d} for n, d in graph.nodes(data=True)],
        "edges": [
            {"source": u, "target": v, **d}
            for u, v, d in graph.edges(data=True)
        ],
    }
    json_path = target_dir / "graph_nodes_edges.json"
    json_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return graphml_path, json_path


if __name__ == "__main__":
    clauses_path = Path("outputs/clauses.json")
    data = json.loads(clauses_path.read_text(encoding="utf-8"))
    clauses = data.get("clauses", [])

    G = build_clause_graph(clauses, include_other_category=False)
    gml_out, json_out = save_graph_artifacts(G)
    print("已匯出：", gml_out.resolve())
    print("已匯出：", json_out.resolve())
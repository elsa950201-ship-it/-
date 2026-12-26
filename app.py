from pathlib import Path
from difflib import SequenceMatcher
import fitz
import pandas as pd
import streamlit as st

st.set_page_config(page_title="多份保單比對", layout="wide")
st.title("多份保單比對介面")

uploaded_files = st.file_uploader(
    "上傳多份保單 PDF（可選 2 份以上）",
    type=["pdf"],
    accept_multiple_files=True,
)

def extract_pages(uploaded_file):
    uploaded_file.seek(0)
    doc = fitz.open(stream=uploaded_file.read(), filetype="pdf")
    return [page.get_text("text").strip() for page in doc]

if len(uploaded_files) >= 2:
    docs = {f.name: extract_pages(f) for f in uploaded_files}
    names = list(docs.keys())

    # 1. 檔案摘要
    summary_rows = [
        {
            "檔案名稱": name,
            "頁數": len(pages),
            "總字數": sum(len(p) for p in pages),
        }
        for name, pages in docs.items()
    ]
    st.subheader("檔案摘要")
    st.dataframe(pd.DataFrame(summary_rows), use_container_width=True)

    # 2. 兩兩文字相似度矩陣（取前 4000 字做快速對照，避免大檔卡住）
    sim_rows = []
    for a in names:
        row = {"基準檔 \\ 對照檔": a}
        text_a = "\n".join(docs[a])[:4000]
        for b in names:
            if a == b:
                row[b] = "-"
            else:
                text_b = "\n".join(docs[b])[:4000]
                ratio = SequenceMatcher(None, text_a, text_b).ratio() * 100
                row[b] = f"{ratio:.1f}%"
        sim_rows.append(row)

    st.subheader("多檔兩兩相似度總表")
    st.dataframe(pd.DataFrame(sim_rows), use_container_width=True)

    # 3. 保單關鍵字命中統計
    st.subheader("關鍵字命中統計")
    keywords_input = st.text_input(
        "輸入要找的條款關鍵字（用逗號分隔）",
        value="等待期, 除外責任, 續保, 宣告利率, 解約金, 費用",
    )
    keywords = [k.strip() for k in keywords_input.split(",") if k.strip()]
    if keywords:
        kw_rows = []
        for name, pages in docs.items():
            full_text = "\n".join(pages)
            entry = {"檔案名稱": name}
            for kw in keywords:
                entry[kw] = full_text.count(kw)
            kw_rows.append(entry)
        st.dataframe(pd.DataFrame(kw_rows), use_container_width=True)

    # 4. 任選兩份逐頁對照
    st.subheader("任選兩份逐頁對照")
    c_sel1, c_sel2 = st.columns(2)
    with c_sel1:
        name_a = st.selectbox("選擇檔案 A", names, index=0)
    with c_sel2:
        default_b = 1 if len(names) > 1 else 0
        name_b = st.selectbox("選擇檔案 B", names, index=default_b)

    pages_a, pages_b = docs[name_a], docs[name_b]
    max_len = max(len(pages_a), len(pages_b))
    selected_page = st.selectbox("選擇頁數", range(1, max_len + 1))

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"#### {name_a}（第 {selected_page} 頁）")
        text_a = pages_a[selected_page - 1] if selected_page <= len(pages_a) else ""
        st.text_area("A", text_a, height=320, label_visibility="collapsed")
    with c2:
        st.markdown(f"#### {name_b}（第 {selected_page} 頁）")
        text_b = pages_b[selected_page - 1] if selected_page <= len(pages_b) else ""
        st.text_area("B", text_b, height=320, label_visibility="collapsed")
elif len(uploaded_files) == 1:
    st.warning("目前只有 1 份 PDF，請再多上傳至少 1 份才能比對。")
else:
    st.info("請上傳 2 份以上的保單 PDF 開始比對。")


# === V15 Conflict Detection Section ===
st.divider()
st.subheader("結構化條款衝突比對（V15）")

json_path = Path("data/正式九份保單資料結構化_V15.json")
if not json_path.exists():
    st.warning("資訊不足：找不到 data/正式九份保單資料結構化_V15.json，請先確認資料檔位置。")
else:
    try:
        from src.conflict_detection import load_clause_records, detect_conflicts

        records = load_clause_records(json_path)
        same_type = st.checkbox("僅比對同險種保單（建議開啟，避免跨險種誤判）", value=True)
        findings = detect_conflicts(records, same_type_only=same_type)

        if not findings:
            st.info("資訊不足：目前沒有可比對的條款配對。")
        else:
            status_options = ["全部", "一致", "條件不同", "可能衝突", "資訊不足"]
            selected_status = st.selectbox("篩選判定結果", status_options, index=0)

            sources = sorted({
                s for r in findings for s in (r.get("來源A", ""), r.get("來源B", "")) if s
            })
            selected_source = st.selectbox("篩選保單來源", ["全部"] + sources, index=0)

            filtered = [
                r for r in findings
                if (selected_status == "全部" or r.get("判定結果") == selected_status)
                and (selected_source == "全部" or selected_source in (r.get("來源A"), r.get("來源B")))
            ]

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("一致", sum(1 for r in findings if r.get("判定結果") == "一致"))
            c2.metric("條件不同", sum(1 for r in findings if r.get("判定結果") == "條件不同"))
            c3.metric("可能衝突", sum(1 for r in findings if r.get("判定結果") == "可能衝突"))
            c4.metric("資訊不足", sum(1 for r in findings if r.get("判定結果") == "資訊不足"))

            st.dataframe(filtered, width="stretch")
    except Exception as exc:
        st.error(f"資訊不足：讀取或比對結構化資料時發生錯誤（{exc}）。")

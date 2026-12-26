import fitz
import pandas as pd
import streamlit as st

st.set_page_config(page_title="多份 PDF 比對", layout="wide")
st.title("多份 PDF 比對介面")

uploaded_files = st.file_uploader(
    "上傳多份 PDF（可選 2 份以上）",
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

    # 1. 各份檔案基本摘要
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

    # 2. 兩兩比對差異頁數矩陣
    matrix_rows = []
    for a in names:
        row = {"基準檔 \\ 對照檔": a}
        for b in names:
            if a == b:
                row[b] = "-"
            else:
                pages_a, pages_b = docs[a], docs[b]
                max_len = max(len(pages_a), len(pages_b))
                diff_pages = sum(
                    1
                    for i in range(max_len)
                    if (pages_a[i] if i < len(pages_a) else "")
                    != (pages_b[i] if i < len(pages_b) else "")
                )
                row[b] = f"差異 {diff_pages} 頁"
        matrix_rows.append(row)

    st.subheader("多檔兩兩比對總表")
    st.dataframe(pd.DataFrame(matrix_rows), use_container_width=True)

    # 3. 挑任兩份做逐頁對照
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
    st.info("請上傳 2 份以上的 PDF 開始比對。")

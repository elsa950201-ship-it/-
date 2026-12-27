# AI 金融契約智慧分析系統（三人協作版）

本專案建立一個網頁工具，讓使用者上傳兩份以上官方公開的真實金融契約 PDF，自動整理條款、比較差異，並標記可能需要注意的衝突與資訊不足。

## 三人分工與主要檔案
- 組員 A（PDF 解析、資料結構化與人工標註）：負責蒐集四家保險公司共 9 份保單 PDF、撰寫 `src/pdf_parser.py` 進行逐頁文字擷取與資料清洗，分離條款與附表並輸出 V15 Excel／JSON，同時提供 `parse_pdf()` 介面與人工標註作為基準。
- 組員 B（AI 前處理、知識圖譜與 RAG 比對）：負責 `loader.py`、`normalizer.py`、`graph_builder.py`、`simple_rag.py` 與 `run_compare.py`，讀取 A 交付的結構化 JSON，標記 `amount_needs_review` 與 `category_is_other`、建立 NetworkX 關係圖，並串接本機 Ollama 產出跨保單條款比對結果。
- 組員 C（衝突比對與 Streamlit 網頁）：負責 `src/conflict_detection.py` 與 `app.py`，比對同一保障項目並分類為「一致、條件不同、可能衝突、資訊不足」，於網頁呈現結果與原文頁碼。

## 模組交接欄位約定
- A 交給 B：文件編號、頁碼、原文。
- B 交給 C：條款編號、分類、條件、原文、頁碼。
- 欄位名稱由三人共同確認後固定，避免各自修改格式。

## Git 分支與協作規範
- `main`(主要支線)：保持可正常執行的穩定版本與共用設定檔(分支:自己取branch名稱)。
- `feat/a-pdf-parser`：組員 A 開發分支。
- `feat/b-ai-kg-rag`：組員 B 開發分支。
- `feat/c-conflict-ui`：組員 C 開發分支。
- `exp/evaluation`：三人共同進行四種方法與約 30 個案例實驗評估的分支。
- 每次開始工作前先更新 `main` 並同步(複製GitHub網址，clone到VsCode)到自己的分支，完成一小段進度就 commit 與 push；每週固定檢視一次程式執行、資料正確性與下一步分工。

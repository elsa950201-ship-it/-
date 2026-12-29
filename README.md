# AI 金融契約智慧分析系統 V3.4

本專案建立一個網頁工具，讓使用者上傳金融契約 PDF，自動整理條款、比較差異，並輔助辨識需要複核的條款與不足資訊。

## 一、原始三人分工與主要檔案

- 組員 A（PDF 解析、資料結構化與人工標註）：蒐集四家保險公司共 9 份保單 PDF，負責 PDF 文字擷取、資料清洗、條款及附表分離、V15 Excel／JSON 輸出。
- 組員 B（AI 前處理、知識圖譜與 RAG 比對）：負責 `loader.py`、`normalizer.py`、`graph_builder.py`、`simple_rag.py` 與 `run_compare.py`，建立 NetworkX 關係圖，串接本機 Ollama，並標記需複核資訊。
- 組員 C（條款比對與 Streamlit 網頁）：負責 `src/conflict_detection.py` 與 `app.py`，呈現跨保單比較結果、原文及頁碼。

## 二、模組交接欄位約定

- A 交給 B：文件編號、頁碼、原文。
- B 交給 C：條款編號、分類、條件、原文、頁碼。
- 欄位名稱統一，避免各模組資料格式不一致。

## 三、原始 Git 分支與協作規範

- `main`：主要穩定版本。
- `feat/a-pdf-parser`：組員 A 開發分支。
- `feat/b-ai-kg-rag`：組員 B 開發分支。
- `feat/c-conflict-ui`：組員 C 開發分支。
- `exp/evaluation`：實驗評估分支，原始規劃約 30 個案例。

開發前同步主要分支，完成階段性工作後進行 commit 與 push，並保留原始開發紀錄。

---

## 四、V3.4 最終整合版本

以上為專案初期分工與開發規劃，以下為實際完成的系統成果。

### 系統功能

- PDF 解析與 V15 資料結構化
- 保單資料庫及跨保單條款比較
- NetworkX 知識圖譜與條款檢索
- Ollama 本機 AI 分析
- JSON Schema 結構化輸出
- 原文證據、數字及重複文字核對
- 研究實驗紀錄與模型評估

### 系統啟動方式

安裝所需套件：

```bash
python -m pip install -r requirements.txt
```

下載 Ollama 模型：

```bash
ollama pull gemma3:1b
ollama pull jcai/breeze-7b-instruct-v1_0:q4_0
```

啟動 Streamlit：

```bash
python -m streamlit run app.py --server.address 127.0.0.1
```

本機網站：http://127.0.0.1:8501

資料檔案夾:https://drive.google.com/drive/folders/1VD-KoBLERvRMg6jLR8TIJjRIUYCldNrz

## 五、研究成果

本研究以九份保單、323 筆結構化條款為資料基礎，實際測試六組案例，取得 11 份成功的模型實驗紀錄。

由於 Breeze 在醫療除外責任案例執行逾時，因此正式比較以五組共同完成案例為基礎，每個模型共 70 個評分欄位。

| 研究指標 | Gemma3 | Breeze |
|---|---:|---:|
| 內容得分率 | 28.6% | 49.3% |
| 完整正確率 | 12.9% | 34.3% |
| 原文存在欄位比率 | 20.0% | 52.9% |
| 重複警示欄位比率 | 61.4% | 4.3% |
| 平均耗時 | 48.48秒 | 107.76秒 |
| JSON格式通過率 | 100% | 100% |

## 六、完整研究資料

- [研究結果與限制](research/研究結果與限制.md)

完整研究驗證 Excel、V15 結構化資料及模型實驗紀錄，另以課程繳交附件提供。

如需使用預設示範資料，請將 V15 JSON 檔案放入 data 資料夾，或透過系統介面上傳資料。

## 七、研究限制與免責聲明

本研究採用 AI 協助初評及複核流程，尚未完成獨立人工標註驗證。實驗案例數量有限，結果不代表模型整體準確率，JSON 格式通過亦不代表分析內容正確。

本專案僅供學術研究及系統展示使用，分析結果應以原始保單條款及附表為準，不作為投保或理賠判定依據。

# -*- coding: utf-8 -*-
"""
Created on Sat Dec 26 17:57:28 2026

@author: User
"""

# -*- coding: utf-8 -*-
import pymupdf
import pandas as pd
import re
import json
import unicodedata
from pathlib import Path
from openpyxl.styles import Alignment, Font, PatternFill


# 1. 中文數字轉換
def chinese_to_number(text):
    text = unicodedata.normalize("NFKC", str(text))
    text = re.sub(r"[\s,，]", "", text)

    if re.fullmatch(r"\d+(?:\.\d+)?", text):
        value = float(text)
        return int(value) if value.is_integer() else value

    match = re.fullmatch(r"(\d+(?:\.\d+)?)(萬|億)", text)

    if match:
        unit = 10000 if match.group(2) == "萬" else 100000000
        return float(match.group(1)) * unit

    digits = {
        "零": 0, "〇": 0, "一": 1,
        "二": 2, "兩": 2, "三": 3,
        "四": 4, "五": 5, "六": 6,
        "七": 7, "八": 8, "九": 9
    }

    units = {
        "十": 10, "百": 100, "千": 1000
    }

    if text and all(c in digits for c in text):
        return int("".join(str(digits[c]) for c in text))

    total = 0
    section = 0
    number = 0

    for char in text:
        if char in digits:
            number = digits[char]

        elif char in units:
            section += (number or 1) * units[char]
            number = 0

        elif char == "萬":
            total += (section + number) * 10000
            section = 0
            number = 0

        elif char == "億":
            total = (total + section + number) * 100000000
            section = 0
            number = 0

        else:
            return None

    return total + section + number


# 2. 條款分類
def classify_clause(content):

    title = content.strip().splitlines()[0] if content.strip() else ""

    rules = {
        "契約基本規定": ["訂立", "構成"],
        "名詞定義": ["名詞定義"],
        "除外責任": ["除外責任", "不保事項"],
        "告知義務": ["告知義務"],
        "權利時效": ["時效"],
        "受益人相關": ["受益人", "受益權"],
        "投保相關": ["投保年齡", "投保計畫"],
        "契約變更": ["批註", "變更住所"],
        "法律與爭議": ["管轄法院"],
        "保單回饋": ["外溢點數", "回饋"],
        "保單分紅": ["分紅"],
        "失蹤處理": ["失蹤"],
        "理賠申請": ["申領", "申請"],
        "保障範圍": [
            "給付", "保障範圍", "保險範圍",
            "保險金", "住院次數"
        ],
        "保費相關": ["保險費"],
        "契約效力": [
            "停效", "復效", "終止",
            "恢復", "撤銷", "解除",
            "保險期間", "保證續保"
        ]
    }

    for category, keywords in rules.items():
        if any(keyword in title for keyword in keywords):
            return category

    return "其他"


# 3. 時間資訊擷取
def extract_time(content):

    pattern = (
        r"[0-9０-９一二三四五六七八九十百千零〇兩]+"
        r"[ \t]*(?:個月|年|月|日|天|小時)"
    )

    results = re.findall(pattern, content)

    return "、".join(dict.fromkeys(results))


# 4. 金額資訊擷取
def extract_money(content):

    pattern = (
        r"(?:新臺幣|新台幣)?"
        r"[0-9０-９一二三四五六七八九十百千萬億零〇兩,，.]+"
        r"[ \t]*元"
    )

    results = re.findall(pattern, content)

    return "、".join(dict.fromkeys(results))


# 5. 時間及金額標準化
def normalize_info(content):

    pattern = r"[0-9０-９零〇一二兩三四五六七八九十百千萬億,，.]+"

    def replace_number(match):

        number = chinese_to_number(match.group())

        if number is None:
            return match.group()

        return str(number)

    return re.sub(pattern, replace_number, content)


# 6. 附表類型分類
def classify_table(table_df):

    header = " ".join(map(str, table_df.columns))
    content = table_df.to_string()

    list_keywords = [
        "特定處置項目",
        "手術名稱",
        "治療名稱",
        "手術項目"
    ]

    if any(x in header for x in list_keywords):
        return "清單型"

    elif "比例" in header:
        return "比例型"

    elif any(x in header + content for x in [
        "限額", "計畫別", "保險金", "自負額"
    ]):
        return "金額型"

    return "待確認"


# 7. 附表儲存格標準化
def normalize_cell(value, table_type):

    if pd.isna(value):
        return None

    text = str(value).strip()

    if not text:
        return None

    if table_type == "金額型":

        number = chinese_to_number(
            re.sub(r"元$", "", text)
        )

        if number is not None:
            return number

    elif table_type == "比例型":

        if text.startswith("百分之"):

            number = chinese_to_number(text[3:])

            if number is not None:
                return str(number) + "%"

    return text


# 8. 附表資料整理
def clean_table_data(table_df, table_type):

    result = table_df.copy().astype(object)

    for r in range(result.shape[0]):
        for c in range(result.shape[1]):

            result.iat[r, c] = normalize_cell(
                result.iat[r, c], table_type
            )

    # 針對已測試的六欄住院金額表
    # 不將此規則直接套用到其他表格
    if table_type == "金額型" and result.shape[1] == 6:

        group = None
        method = None

        for r in range(len(result)):

            first = result.iat[r, 0]
            second = result.iat[r, 1]
            third = result.iat[r, 2]

            if pd.notna(first):
                group = first
                method = None

            elif group is not None and "住院保險金" in str(group):
                result.iat[r, 0] = group

            if pd.notna(second):
                method = second

            elif (
                pd.notna(third)
                and group is not None
                and "住院保險金" in str(group)
                and method is not None
            ):
                result.iat[r, 1] = method

            if pd.isna(third) and pd.notna(first):
                result.iat[r, 2] = first

    return result


# 9. 將表格轉成可儲存的文字
def row_to_json(row):

    values = [
        None if pd.isna(x) else x
        for x in row
    ]

    return json.dumps(
        values,
        ensure_ascii=False,
        default=str
    )


# 10. 主程式
def build_clean_list(table_df):

    records = []

    for _, row in table_df.iterrows():

        if row["表格類型"] != "清單型":
            continue

        headers = json.loads(row["原始欄位"])
        values = json.loads(row["標準化資料"])

        for i, header in enumerate(headers):

            if "編號" not in str(header):
                continue

            if i + 1 >= len(values):
                continue

            if not any(k in str(headers[i + 1]) for k in
                       ["項目", "名稱"]):
                continue

            number = values[i]
            name = values[i + 1]

            if number is None and name is None:
                continue

            numbers = str(number).splitlines()
            names = str(name).splitlines()

            numbers = [x.strip() for x in numbers if x.strip()]
            names = [x.strip() for x in names if x.strip()]

            valid = (
                number is not None
                and name is not None
                and all(re.fullmatch(
                    r"[0-9一二三四五六七八九十百]+", n
                ) for n in numbers)
            )

            if valid and len(numbers) == 1:

                pairs = [(numbers[0], "".join(names))]
                status = "單一項目"

            elif valid and len(numbers) == len(names):

                pairs = list(zip(numbers, names))
                status = "自動拆分－待原文核對"

            else:

                pairs = [(number, name)]
                status = "需人工確認"

            for num, title in pairs:

                records.append({
                    "保單來源": row["保單來源"],
                    "頁碼": row["頁碼"],
                    "表格編號": row["表格編號"],
                    "原始列編號": row["列編號"],
                    "欄位位置": i + 1,
                    "項目編號": num,
                    "項目名稱": title,
                    "清洗狀態": status,
                    "原始資料": row["原始資料"]
                })

    return pd.DataFrame(records, columns=[
        "保單來源", "頁碼", "表格編號",
        "原始列編號", "欄位位置",
        "項目編號", "項目名稱",
        "清洗狀態", "原始資料"
    ])



# V15: 保留 V14 的分類與表格處理，新增文件分段與完整輸出。
from bisect import bisect_right
from collections import Counter
import argparse
import hashlib

NUMBER = r"第[ \t]*(?:[一二三四五六七八九十百零〇兩0-9][ \t]*)+條"
BRACKET = re.compile(r"(?m)^[ \t]*【([^】\n]+)】[ \t]*\n[ \t]*("+NUMBER+r")(?=[ \t\n]|$)")
INLINE = re.compile(r"(?m)^[ \t]*("+NUMBER+r")(?=[ \t]+\S)")
APPENDIX = re.compile(r"(?m)^[ \t]*(?:(?:附表|附件)[ \t]*[一二三四五六七八九十百0-9]+[ \t]*(?:\([^ )\n]*[^)\n]*\))?[ \t]*[:：]|【[ \t]*(?:附表|附件)[ \t]*[一二三四五六七八九十百0-9]+[ \t]*】)")
BOUNDARY = re.compile(r"(?m)^[ \t]*國泰人壽月月泰富投資標的批註條款[ \t]*$")
LAYOUT = {"一般頁碼":r"第\s*\d+\s*頁\s*[,，]\s*共\s*\d+\s*頁", "富邦版本及頁碼":r"[A-Z]+[A-Z0-9]*\d{7}\s+\d+\s*/\s*\d+", "商品代號":r"商品代號\s*[:：]\s*[A-Z0-9]+", "南山固定頁首":r"南山人壽樂享百歲美元利率變動型還本終身保險\(定期給付型\)_ARUE3"}
EXPECTED = dict(zip(["南山人壽利率變動","台灣人壽利率變動","台灣人壽投資","台灣人壽醫療","國泰人壽利率變動","國泰人壽投資","國泰人壽醫療","富邦人壽投資","富邦人壽醫療"],[(43,5,52),(24,3,7),(35,4,12),(30,3,30),(23,2,5),(35,4,14),(44,2,15),(36,3,22),(53,3,72)]))

def clean_layout(raw):
    lines, removed = [], []
    for i, original in enumerate(raw.splitlines(),1):
        line = unicodedata.normalize('NFKC', original)
        kind = next((k for k,p in LAYOUT.items() if re.fullmatch(p,line.strip())),None)
        if kind:
            removed.append({'資訊類型':kind,'原始文字':original,'原始行號':i})
        else:
            lines.append(line)
    return '\n'.join(lines), removed

def segment_document(source, pages):
    offsets=[]; pos=0
    for page in pages:
        offsets.append(pos); pos+=len(page)+1
    text='\n'.join(pages)
    def page_at(p): return bisect_right(offsets,p)
    boundary=BOUNDARY.search(text) if source=='國泰人壽投資.pdf' else None
    if source=='國泰人壽投資.pdf' and boundary is None:
        raise ValueError('未找到已知批註條款分界')
    spans=[('主契約',0,boundary.start() if boundary else len(text))]
    if boundary: spans.append(('批註條款',boundary.start(),len(text)))
    clauses=[]; appendices=[]; contracts=[]
    for kind,start,end in spans:
        content=text[start:end]; cid=Path(source).stem+'|'+kind
        bracket=list(BRACKET.finditer(content))
        matches=bracket if bracket else list(INLINE.finditer(content))
        events=[(m.start(),'條款',m) for m in matches]+[(m.start(),'附表',m) for m in APPENDIX.finditer(content)]
        events.sort(key=lambda e:e[0])
        prefix=content[:events[0][0]] if events else content
        contracts.append({'保單來源':source,'契約類型':kind,'契約ID':cid,'起始頁碼':page_at(start),'結束頁碼':page_at(max(start,end-1)),'契約前置文字':prefix})
        ai=0
        for i,(a,typ,m) in enumerate(events):
            b=events[i+1][0] if i+1<len(events) else len(content)
            raw=content[a:b]; block=raw.strip()
            last=start+a+len(raw.rstrip())-1
            common={'保單來源':source,'契約類型':kind,'契約ID':cid,'起始頁碼':page_at(start+a),'結束頁碼':page_at(max(start+a,last)),'字元數':len(block)}
            if typ=='條款':
                number=re.sub(r'\s+','',m.group(2 if bracket else 1))
                title=m.group(1).strip() if bracket else content[m.end():b].split('\n',1)[0].strip()
                # 與 V14 相容：條款內容不含條款編號，另保留完整切割文字。
                body=(title+'\n'+content[m.end():b].strip()) if bracket else content[m.end():b].strip()
                clauses.append(dict(common,條款編號=number,條款ID=cid+'|'+number,標題=title,條款內容=body,完整文字=block,條款分類=classify_clause(title),時間資訊=extract_time(body),金額資訊=extract_money(body),標準化時間=normalize_info(extract_time(body)),標準化金額=normalize_info(extract_money(body))))
            else:
                ai+=1
                appendices.append(dict(common,附表ID=cid+'|附表'+str(ai),標題=block.splitlines()[0],內容=block))
    return clauses,appendices,contracts

def parse_pdf(file_path):
    """逐頁解析 PDF，回傳文件編號、頁碼、原文及文字層狀態。

    文件編號暫用檔名（含副檔名）；不同文件須使用不同檔名。
    無文字層不等於已確認掃描件；需人工確認或 OCR。
    """
    path = Path(file_path)
    records = []
    with pymupdf.open(str(path)) as doc:
        for page in doc:
            raw = page.get_text()
            records.append({
                '文件編號': path.name,
                '頁碼': page.number + 1,
                '原文': raw,
                '文字層狀態': '有文字層' if raw.strip() else '無文字層，疑似掃描或空白頁，待確認',
            })
    return records


def process(file_paths):
    data={k:[] for k in ['條款資料','附表資料','處理紀錄','清單結構化資料','附表全文','版面資訊','契約資料','原始頁面','品質檢查']}
    seen=set()
    for path in map(Path,file_paths):
        source=path.name
        if source in seen: raise ValueError('重複檔名：'+source)
        seen.add(source); pages=[]; local_layout=[]; local_tables=[]
        print('\n正在處理：',source)
        def error(page,msg): data['處理紀錄'].append({'保單來源':source,'頁碼':page,'錯誤內容':str(msg)})
        try:
            with pymupdf.open(str(path)) as doc:
                for page in doc:
                    n=page.number+1; raw=page.get_text(); cleaned,removed=clean_layout(raw); pages.append(cleaned)
                    data['原始頁面'].append({'保單來源':source,'頁碼':n,'原始文字':raw,'清洗文字':cleaned})
                    local_layout.extend(dict(r,保單來源=source,頁碼=n) for r in removed)
                    if not raw.strip(): error(n,'無文字層，需人工確認')
                    try:
                        for i,table in enumerate(page.find_tables().tables,1):
                            df=table.to_pandas(); typ=classify_table(df); clean=clean_table_data(df,typ)
                            for r in range(len(df)):
                                local_tables.append({'保單來源':source,'頁碼':n,'表格編號':i,'表格類型':typ,'列編號':r+1,'原始欄位':row_to_json(df.columns.tolist()),'原始資料':row_to_json(df.iloc[r].tolist()),'標準化資料':row_to_json(clean.iloc[r].tolist())})
                    except Exception as e: error(n,e)
            clauses,appendices,contracts=segment_document(source,pages)
        except Exception as e:
            error('',e); continue
        data['條款資料'].extend(clauses); data['附表全文'].extend(appendices); data['契約資料'].extend(contracts); data['版面資訊'].extend(local_layout); data['附表資料'].extend(local_tables)
        actual=(len(clauses),len(appendices),len(local_layout)); expected=EXPECTED.get(path.stem)
        print('條款、附表標題、版面資訊：',actual)
        data['品質檢查'].append({'保單來源':source,'檢查項目':'辨識數量','實際':str(actual),'預期':str(expected) if expected else '未設定','結果':'通過' if expected==actual else '待確認'})
        if not clauses: error('','未辨識出條款')
        for c in contracts:
            nums=[chinese_to_number(r['條款編號'][1:-1]) for r in clauses if r['契約ID']==c['契約ID']]
            if nums!=list(range(1,len(nums)+1)): error('',c['契約ID']+' 條款編號不連續')
    cols=['保單來源','頁碼','表格編號','表格類型','列編號','原始欄位','原始資料','標準化資料']
    data['清單結構化資料']=build_clean_list(pd.DataFrame(data['附表資料'],columns=cols)).to_dict('records')
    ids=[r['條款ID'] for r in data['條款資料']]
    for label,value in [('重複條款ID',len(ids)-len(set(ids))),('空白條款內容',sum(not r['條款內容'].strip() for r in data['條款資料'])),('待確認表格列',sum(r['表格類型']=='待確認' for r in data['附表資料']))]:
        data['品質檢查'].append({'保單來源':'全部','檢查項目':label,'實際':value,'預期':0,'結果':'通過' if value==0 else '待確認'})
    return data

def export(data, save_path):
    from openpyxl import Workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    from openpyxl.utils import get_column_letter
    path=Path(save_path); jp=path.with_suffix('.json')
    
    import math

    def clean_json_value(value):
        if isinstance(value, dict):
            return {
                k: clean_json_value(v)
                for k, v in value.items()
            }

        if isinstance(value, (list, tuple)):
            return [clean_json_value(v) for v in value]

        if isinstance(value, float):
            if not math.isfinite(value):
                return None

        if value is pd.NA or value is pd.NaT:
            return None

        return value

    data = clean_json_value(data)

    jp.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            default=str,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    wb=Workbook(); wb.remove(wb.active); overflow=[]
    for name,rows in data.items():
        # 原始頁面完整保留於 JSON，避免 Excel 重複大量文字。
        if name=='原始頁面': continue
        ws=wb.create_sheet(name)
        headers=list(dict.fromkeys(k for r in rows for k in r)) or {'處理紀錄':['保單來源','頁碼','錯誤內容']}.get(name,['無資料'])
        ws.append(headers)
        for i,r in enumerate(rows,2):
            for j,k in enumerate(headers,1):
                v=r.get(k)
                if isinstance(v,str):
                    if len(v.encode('utf-16-le'))//2>32767 or ILLEGAL_CHARACTERS_RE.search(v):
                        key=f'{name}|{i}|{k}'
                        # 分段以 15000 個 Unicode 字元為限，完整原文在 JSON。
                        for n,a in enumerate(range(0,len(v),15000),1):
                            overflow.append([key,n,ILLEGAL_CHARACTERS_RE.sub(lambda m:repr(m.group())[1:-1],v[a:a+15000])])
                        v='完整文字見長文分段及JSON：'+key
                    cell=ws.cell(i,j,v); cell.data_type='s'
                else: ws.cell(i,j,v)
        ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
        for j,k in enumerate(headers,1): ws.column_dimensions[get_column_letter(j)].width=75 if any(x in k for x in ['內容','文字','資料']) else 24
    ws=wb.create_sheet('長文分段'); ws.append(['來源索引','分段順序','文字']);
    for row in overflow:
        ws.append(row); ws.cell(ws.max_row,3).data_type='s'
    ws.column_dimensions['A'].width=45; ws.column_dimensions['C'].width=100; ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
    for ws in wb:
        for cell in ws[1]: cell.font=Font(bold=True,color='FFFFFF'); cell.fill=PatternFill('solid',fgColor='203864')
        for row in ws.iter_rows(min_row=2):
            for cell in row: cell.alignment=Alignment(wrap_text=True,vertical='top')
    wb.save(path)
    print('\n輸出完成：',path,jp)
    for k,v in data.items(): print(k,len(v))
    print('長文分段：',len(overflow))

def main():
    # Spyder 直接執行使用視窗；命令列可指定 PDF 與輸出位置。
    import sys
    if '--pdf' in sys.argv:
        parser=argparse.ArgumentParser(); parser.add_argument('--pdf',nargs='+',required=True); parser.add_argument('--output',required=True); args=parser.parse_args(); paths=args.pdf; output=args.output
    else:
        from tkinter import Tk, filedialog
        root=Tk(); root.withdraw()
        try:
            paths=filedialog.askopenfilenames(title='請選擇九份保單PDF',filetypes=[('PDF files','*.pdf')],parent=root)
            if not paths: return
            output=filedialog.asksaveasfilename(title='儲存V15 Excel及JSON',defaultextension='.xlsx',initialfile='正式九份保單資料結構化_V15.xlsx',filetypes=[('Excel files','*.xlsx')],parent=root)
        finally: root.destroy()
        if not output: return
    export(process(paths),output)

if __name__=='__main__':
    main()

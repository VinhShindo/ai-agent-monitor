import pandas as pd
import json

file = '/hdd3/speech_project/vietlv/datn/FullDATN/NCKH2026/data/CNTT. K16.xlsx'
df = pd.read_excel(file, header=None, nrows=6)

res = {}
for i in range(6):
    row_data = {}
    for col, val in df.iloc[i].items():
        if pd.notna(val) and str(val).strip() != "":
            row_data[col] = str(val)
    res[i] = row_data

with open('debug_excel.json', 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

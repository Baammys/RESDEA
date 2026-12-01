import openpyxl, os, sys
sys.path.append(r'C:\Users\Gbagada YFC\.gemini\antigravity\scratch\DIRA_SUB')

test_files = [
    r'C:\Users\Gbagada YFC\Desktop\analyzer\hts summary.xlsx',
    r'C:\Users\Gbagada YFC\Desktop\analyzer\INDEX DPT.xlsx',
    r'C:\Users\Gbagada YFC\Desktop\HY\PMTCT_HTS_20260930.xlsx',
    r'C:\Users\Gbagada YFC\Desktop\HY\CHILD_FOLLOW_UP_20260930.xlsx',
    r'C:\Users\Gbagada YFC\Desktop\HY\FAMILY_INDEX_20260930.xlsx',
    r'C:\Users\Gbagada YFC\Desktop\HY\AHD_20260930.xlsx',
    r'C:\Users\Gbagada YFC\Desktop\HY\PATIENT_LIST_202609.xlsx'
]

for fpath in test_files:
    fname = os.path.basename(fpath)
    wb = openpyxl.load_workbook(fpath, read_only=True)
    best_sheet = None
    best_cols = 0
    for sname in wb.sheetnames:
        if any(x in sname.upper() for x in ["START", "COVER", "HOME"]):
            continue
        ws = wb[sname]
        try: ws.reset_dimensions()
        except: pass
        row1 = next(ws.iter_rows(max_row=1, values_only=True), None)
        if row1:
            cols = len([c for c in row1 if c is not None])
            if cols > best_cols:
                best_cols = cols
                best_sheet = sname
    if not best_sheet and wb.sheetnames:
        best_sheet = wb.sheetnames[0]
    
    print(f"{fname:35s} -> Sheet '{best_sheet}' ({best_cols} columns)")
    wb.close()

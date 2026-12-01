import openpyxl

def dump_sheet_structure(path, sheet_name):
    print(f"\n=======================================================")
    print(f"FILE: {path} | SHEET: {sheet_name}")
    print(f"=======================================================")
    wb = openpyxl.load_workbook(path, data_only=False)
    ws = wb[sheet_name]
    
    for r in range(1, min(ws.max_row + 1, 40)):
        row_vals = []
        for c in range(1, min(ws.max_column + 1, 25)):
            val = ws.cell(r, c).value
            if val is not None:
                row_vals.append((c, str(val)))
        if row_vals:
            print(f"Row {r:2d}:")
            for col_idx, v in row_vals:
                col_letter = openpyxl.utils.get_column_letter(col_idx)
                # truncate formula if long
                disp = v if len(v) < 60 else v[:57] + '...'
                print(f"   [{col_letter}{r}] = {disp}")

dump_sheet_structure(r'C:\Users\Gbagada YFC\Desktop\analyzer\hts summary.xlsx', 'dpt')
dump_sheet_structure(r'C:\Users\Gbagada YFC\Desktop\analyzer\hts summary.xlsx', 'Summary')
dump_sheet_structure(r'C:\Users\Gbagada YFC\Desktop\analyzer\INDEX DPT.xlsx', 'HTS Index Summary')

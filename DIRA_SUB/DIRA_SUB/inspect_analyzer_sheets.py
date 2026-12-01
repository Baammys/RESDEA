import openpyxl

def inspect_wb(path, name):
    print(f"\n==========================================")
    print(f"FILE: {name}")
    print(f"==========================================")
    wb = openpyxl.load_workbook(path, data_only=False)
    for sname in wb.sheetnames:
        ws = wb[sname]
        print(f"\n--- Sheet: {sname} (max_row={ws.max_row}, max_col={ws.max_column}) ---")
        # Print non-empty header/summary area (rows 1-30, cols 1-20)
        for r in range(1, min(ws.max_row + 1, 35)):
            row_vals = [ws.cell(r, c).value for c in range(1, min(ws.max_column + 1, 20))]
            if any(v is not None for v in row_vals):
                row_str = [str(v) if v is not None else "" for v in row_vals]
                # filter trailing blanks
                while row_str and row_str[-1] == "":
                    row_str.pop()
                if row_str:
                    print(f"Row {r:2d}: {row_str[:12]}")

inspect_wb(r'C:\Users\Gbagada YFC\Desktop\analyzer\hts summary.xlsx', 'hts summary.xlsx')
inspect_wb(r'C:\Users\Gbagada YFC\Desktop\analyzer\INDEX DPT.xlsx', 'INDEX DPT.xlsx')

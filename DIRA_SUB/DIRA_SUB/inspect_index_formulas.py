import openpyxl

wb = openpyxl.load_workbook(r'C:\Users\Gbagada YFC\Desktop\analyzer\INDEX DPT.xlsx', data_only=False)
ws = wb['HTS Index Summary']
print("--- INDEX DPT.xlsx rows and formulas ---")
for r in range(1, 25):
    ind_name = ws.cell(r, 1).value
    f_male_20_24 = ws.cell(r, 7).value
    f_fem_20_24 = ws.cell(r, 19).value
    print(f"Row {r:2d}: {ind_name}")
    if f_male_20_24:
        print(f"     M 20-24: {str(f_male_20_24)[:100]}")

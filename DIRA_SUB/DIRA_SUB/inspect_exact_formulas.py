import openpyxl

wb = openpyxl.load_workbook(r'C:\Users\Gbagada YFC\Desktop\analyzer\hts summary.xlsx', data_only=False)
ws_dpt = wb['dpt']
print("--- dpt formulas sample ---")
for r in [3, 4, 16, 17]:
    name = ws_dpt.cell(r, 1).value
    f_male_20_24 = ws_dpt.cell(r, 7).value # Col G is 20-24
    f_fem_20_24 = ws_dpt.cell(r, 19).value # Col S is 20-24
    print(f"Row {r} [{name}]:")
    print(f"   Male 20-24: {f_male_20_24}")
    print(f"   Fem 20-24: {f_fem_20_24}")

ws_sum = wb['Summary']
print("\n--- Summary formulas sample ---")
for r in [2, 3, 4]:
    age = ws_sum.cell(r, 2).value
    f_inp_m = ws_sum.cell(r, 3).value
    f_outp_m = ws_sum.cell(r, 7).value
    print(f"Row {r} [Age {age}]:")
    print(f"   Inpatient M: {f_inp_m}")
    print(f"   Outpatient M: {f_outp_m}")

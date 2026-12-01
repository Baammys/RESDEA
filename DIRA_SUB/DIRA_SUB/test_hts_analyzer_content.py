import openpyxl, os, sys
sys.path.append(r'C:\Users\Gbagada YFC\.gemini\antigravity\scratch\DIRA_SUB')
from smart_matcher import SmartColumnMatcher

wb = openpyxl.load_workbook(r'C:\Users\Gbagada YFC\Desktop\analyzer\hts summary.xlsx', read_only=True)
ws = wb['hts']
ws.reset_dimensions()
headers = [str(c).strip() if c is not None else '' for c in next(ws.iter_rows(values_only=True))]
print(f"Total headers in 'hts': {len(headers)}")
col_map = SmartColumnMatcher.map_columns(headers)
print(f"Mapped fields: {len(col_map)}")

rows = list(ws.iter_rows(max_row=100, values_only=True))
facs = set()
dates = []
for r in rows[1:]:
    fac_idx = col_map.get("facility", {}).get("index")
    date_idx = col_map.get("hts_date", {}).get("index")
    if fac_idx is not None and fac_idx < len(r):
        facs.add(r[fac_idx])
    if date_idx is not None and date_idx < len(r):
        dates.append(str(r[date_idx]))

print("Facilities found:", facs)
print("Sample dates:", dates[:10])

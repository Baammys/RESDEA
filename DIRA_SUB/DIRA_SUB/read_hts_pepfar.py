import zlib
import re

fname = r"C:\Users\Gbagada YFC\Desktop\HY\HTS_PEPFAR_20261002.xlsx"
with open(fname, 'rb') as f:
    data = f.read()

# 1. Parse sharedStrings
pos_ss = data.find(b'xl/sharedStrings.xml')
ss_h = pos_ss - 30
ss_nlen = int.from_bytes(data[ss_h+26:ss_h+28], 'little')
ss_xlen = int.from_bytes(data[ss_h+28:ss_h+30], 'little')
ss_start = ss_h + 30 + ss_nlen + ss_xlen

ss_decomp = zlib.decompressobj(-15)
ss_xml = ss_decomp.decompress(data[ss_start:])
strings = [s.decode('utf-8', 'replace') for s in re.findall(rb'<t[^>]*>(.*?)</t>', ss_xml)]
print(f"Total shared strings: {len(strings)}")

# 2. Parse sheet1 head to get columns
pos = data.find(b'xl/worksheets/sheet1.xml')
header_start = pos - 30
nlen = int.from_bytes(data[header_start+26:header_start+28], 'little')
xlen = int.from_bytes(data[header_start+28:header_start+30], 'little')
data_start = header_start + 30 + nlen + xlen

decomp = zlib.decompressobj(-15)
sheet_xml = decomp.decompress(data[data_start:data_start+2000000])

row_pattern = re.compile(rb'<row[^>]*>(.*?)</row>')
cell_pattern = re.compile(rb'<c\s+r="([A-Z0-9]+)"(?:\s+t="([^"]+)")?[^>]*>(?:<v>([^<]*)</v>|<is><t>([^<]*)</t></is>)?')

rows = row_pattern.findall(sheet_xml)
print(f"Rows in chunk: {len(rows)}")
for r_idx in range(min(5, len(rows))):
    cells = cell_pattern.findall(rows[r_idx])
    row_vals = []
    for c in cells:
        ref, t, v, is_t = c
        t = t.decode('latin1') if t else ''
        val = ''
        if is_t:
            val = is_t.decode('utf-8', 'replace')
        elif v:
            v_str = v.decode('utf-8', 'replace')
            if t == 's':
                idx = int(v_str)
                val = strings[idx] if idx < len(strings) else v_str
            else:
                val = v_str
        row_vals.append(val)
    print(f"\nRow {r_idx+1} ({len(row_vals)} cols):")
    for c_i, c_val in enumerate(row_vals):
        print(f"  [{c_i}] {c_val}")
    if r_idx >= 1: # only print row 1 and row 2 details
        break

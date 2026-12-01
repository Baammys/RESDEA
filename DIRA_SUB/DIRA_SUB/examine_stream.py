import zlib
import re
import os

def examine_stream(fname):
    path = os.path.join(r"C:\Users\Gbagada YFC\Desktop\HY", fname)
    with open(path, 'rb') as f:
        data = f.read()

    pos = data.find(b'xl/worksheets/sheet1.xml')
    header_start = pos - 30
    name_len = int.from_bytes(data[header_start+26:header_start+28], 'little')
    extra_len = int.from_bytes(data[header_start+28:header_start+30], 'little')
    data_start = header_start + 30 + name_len + extra_len

    decomp = zlib.decompressobj(-15)
    xml_head = decomp.decompress(data[data_start:data_start+2000000])

    print(f"\n==========================================")
    print(f"FILE: {fname} (sheet1 chunk size: {len(xml_head)})")
    
    # Check if there is sharedStrings.xml
    pos_ss = data.find(b'xl/sharedStrings.xml')
    ss_map = {}
    if pos_ss != -1:
        ss_h = pos_ss - 30
        ss_nlen = int.from_bytes(data[ss_h+26:ss_h+28], 'little')
        ss_xlen = int.from_bytes(data[ss_h+28:ss_h+30], 'little')
        ss_start = ss_h + 30 + ss_nlen + ss_xlen
        try:
            ss_decomp = zlib.decompressobj(-15)
            ss_xml = ss_decomp.decompress(data[ss_start:ss_start+5000000])
            # extract string items <si><t>...</t></si>
            strings = re.findall(rb'<t[^>]*>(.*?)</t>', ss_xml)
            ss_map = {str(i): s.decode('utf-8', 'replace') for i, s in enumerate(strings)}
            print(f"  Shared strings found: {len(ss_map)}")
        except Exception as e:
            print(f"  Shared strings decomp error: {e}")

    # Extract first 5 rows
    row_pattern = re.compile(rb'<row[^>]*>(.*?)</row>')
    cell_pattern = re.compile(rb'<c\s+r="([A-Z0-9]+)"(?:\s+t="([^"]+)")?[^>]*>(?:<v>([^<]*)</v>|<is><t>([^<]*)</t></is>)?')
    
    rows = row_pattern.findall(xml_head)
    print(f"  Extracted {len(rows)} rows from decompressed head")
    for r_idx, r in enumerate(rows[:5]):
        cells = cell_pattern.findall(r)
        row_vals = []
        for c in cells:
            ref, t, v, is_t = c
            t = t.decode('latin1') if t else ''
            val = ''
            if is_t:
                val = is_t.decode('utf-8', 'replace')
            elif v:
                v_str = v.decode('utf-8', 'replace')
                if t == 's' and v_str in ss_map:
                    val = ss_map[v_str]
                else:
                    val = v_str
            row_vals.append(val)
        print(f"  Row {r_idx+1} ({len(row_vals)} cols): {row_vals[:12]}")

examine_stream('RADET_20261002.xlsx')
examine_stream('HTS_PEPFAR_20261002.xlsx')

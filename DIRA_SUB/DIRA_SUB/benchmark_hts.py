import os
import zlib
import re
import time

def benchmark_hts_pepfar():
    t0 = time.time()
    path = r"C:\Users\Gbagada YFC\Desktop\HY\HTS_PEPFAR_20261002.xlsx"
    with open(path, 'rb') as f:
        data = f.read()

    # 1. shared strings
    pos_ss = data.find(b'xl/sharedStrings.xml')
    ss_h = pos_ss - 30
    ss_nlen = int.from_bytes(data[ss_h+26:ss_h+28], 'little')
    ss_xlen = int.from_bytes(data[ss_h+28:ss_h+30], 'little')
    ss_start = ss_h + 30 + ss_nlen + ss_xlen

    ss_decomp = zlib.decompressobj(-15)
    ss_xml = ss_decomp.decompress(data[ss_start:])
    strings = [s.decode('utf-8', 'replace') for s in re.findall(rb'<t[^>]*>(.*?)</t>', ss_xml)]
    print(f"Loaded {len(strings)} shared strings in {time.time()-t0:.2f}s")

    # 2. sheet1
    t1 = time.time()
    pos = data.find(b'xl/worksheets/sheet1.xml')
    header_start = pos - 30
    nlen = int.from_bytes(data[header_start+26:header_start+28], 'little')
    xlen = int.from_bytes(data[header_start+28:header_start+30], 'little')
    data_start = header_start + 30 + nlen + xlen

    decomp = zlib.decompressobj(-15)
    # decompress in chunks and count rows
    chunk_size = 1024 * 1024 * 4
    total_decomp = 0
    row_count = 0
    cur_pos = data_start
    buf = b""
    
    # Let's count rows
    while cur_pos < pos_ss:
        read_len = min(chunk_size, pos_ss - cur_pos)
        if read_len <= 0: break
        raw = data[cur_pos:cur_pos+read_len]
        cur_pos += read_len
        try:
            chunk = decomp.decompress(raw)
            buf += chunk
            # count <row
            rows_in_buf = buf.count(b'</row>')
            row_count += rows_in_buf
            # keep remaining after last </row>
            last_r = buf.rfind(b'</row>')
            if last_r != -1:
                buf = buf[last_r+6:]
        except Exception as e:
            print("Decompress done or error:", e)
            break
            
    print(f"Total rows in HTS_PEPFAR: {row_count} in {time.time()-t1:.2f}s")

benchmark_hts_pepfar()

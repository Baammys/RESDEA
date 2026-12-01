import struct, os, zipfile

src = r"C:\Users\Gbagada YFC\Desktop\analyzer\RADET_analyzer.xlsx"
dst = r"C:\Users\Gbagada YFC\.gemini\antigravity\scratch\DIRA_SUB\repaired_RADET_analyzer.xlsx"

with open(src, "rb") as f:
    data = f.read()

entries = []
pos = 0
while True:
    idx = data.find(b"PK\x03\x04", pos)
    if idx == -1:
        break
    
    version = data[idx+4:idx+6]
    flags = int.from_bytes(data[idx+6:idx+8], "little")
    method = int.from_bytes(data[idx+8:idx+10], "little")
    mtime = data[idx+10:idx+12]
    mdate = data[idx+12:idx+14]
    crc = int.from_bytes(data[idx+14:idx+18], "little")
    csize = int.from_bytes(data[idx+18:idx+22], "little")
    usize = int.from_bytes(data[idx+22:idx+26], "little")
    nlen = int.from_bytes(data[idx+26:idx+28], "little")
    xlen = int.from_bytes(data[idx+28:idx+30], "little")
    
    fname = data[idx+30:idx+30+nlen]
    data_start = idx + 30 + nlen + xlen
    
    next_idx = data.find(b"PK\x03\x04", data_start)
    if next_idx == -1:
        data_end = len(data)
    else:
        data_end = next_idx
    
    # Check if there is a data descriptor (PK\x07\x08)
    dd_idx = data.rfind(b"PK\x07\x08", data_start, data_end)
    if dd_idx != -1:
        crc = int.from_bytes(data[dd_idx+4:dd_idx+8], "little")
        csize = int.from_bytes(data[dd_idx+8:dd_idx+12], "little")
        usize = int.from_bytes(data[dd_idx+12:dd_idx+16], "little")
        cdata_len = dd_idx - data_start
    elif flags & 8:
        cdata_len = data_end - data_start
    else:
        cdata_len = csize
    
    entries.append({
        "offset": idx,
        "name": fname,
        "crc": crc,
        "csize": cdata_len,
        "usize": usize or cdata_len,
        "method": method,
        "mtime": mtime,
        "mdate": mdate,
        "flags": flags
    })
    pos = data_start + cdata_len

print(f"Recovered {len(entries)} entries from RADET_analyzer.")

# Build central directory
cd_buf = bytearray()
for e in entries:
    cd_record = struct.pack(
        "<4sHHHHHHIIIHHHHHII",
        b"PK\x01\x02",
        20, # version made by
        20, # version needed
        e["flags"],
        e["method"],
        int.from_bytes(e["mtime"], "little"),
        int.from_bytes(e["mdate"], "little"),
        e["crc"],
        e["csize"],
        e["usize"],
        len(e["name"]),
        0, # extra len
        0, # comment len
        0, # disk start
        0, # internal attr
        0, # external attr
        e["offset"]
    )
    cd_buf.extend(cd_record)
    cd_buf.extend(e["name"])

eocd = struct.pack(
    "<4sHHHHIIH",
    b"PK\x05\x06",
    0, # disk num
    0, # disk with cd
    len(entries),
    len(entries),
    len(cd_buf),
    len(data),
    0
)

repaired_data = data + cd_buf + eocd
with open(dst, "wb") as f:
    f.write(repaired_data)

print(f"Wrote repaired file ({len(repaired_data)} bytes). Verifying...")
try:
    with zipfile.ZipFile(dst, 'r') as zf:
        print("Zip contents:", zf.namelist())
except Exception as ex:
    print("Verification failed:", ex)

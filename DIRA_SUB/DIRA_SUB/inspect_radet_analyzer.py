import re, zipfile, io

path = r'C:\Users\Gbagada YFC\Desktop\analyzer\RADET_analyzer.xlsx'
with open(path, 'rb') as f:
    data = f.read()

print(f"File size: {len(data)} bytes")
# Search for sheet names
for m in re.finditer(rb'<sheet\s+name="([^"]+)"', data):
    print("Found sheet name:", m.group(1).decode('utf-8', 'ignore'))

# Check if zip central directory can be reconstructed
# Find all local file headers PK\x03\x04
headers = []
pos = 0
while True:
    idx = data.find(b'PK\x03\x04', pos)
    if idx == -1:
        break
    # header is 30 bytes
    if idx + 30 <= len(data):
        nlen = int.from_bytes(data[idx+26:idx+28], 'little')
        xlen = int.from_bytes(data[idx+28:idx+30], 'little')
        fname = data[idx+30:idx+30+nlen].decode('latin1', 'ignore')
        headers.append((idx, fname, nlen, xlen))
    pos = idx + 4

print(f"Total zip files inside: {len(headers)}")
for h in headers[:15]:
    print(" ", h[1])

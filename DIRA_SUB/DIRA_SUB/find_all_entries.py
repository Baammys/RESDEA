import os
import re

for fname in ['RADET_20261002.xlsx', 'HTS_PEPFAR_20261002.xlsx']:
    path = os.path.join(r"C:\Users\Gbagada YFC\Desktop\HY", fname)
    with open(path, 'rb') as f:
        data = f.read()
    print(f"\nSearching zip entries in {fname} (total size: {len(data)}):")
    for m in re.finditer(rb'PK\x03\x04', data):
        p = m.start()
        nlen = int.from_bytes(data[p+26:p+28], 'little')
        name = data[p+30:p+30+nlen].decode('latin1', 'replace')
        print(f"  Offset {p}: {name}")

import requests
import os
import openpyxl
import json

print("=== 1. TESTING DHIS2 CONNECTION ===")
base_url = "https://dhis-ace5.ecews.org"
auth = ("ACE5_Lagos", "Pass@word1")

session = requests.Session()
session.auth = auth

try:
    # Try basic auth against /api/me
    r = session.get(f"{base_url}/api/me", timeout=15)
    print(f"/api/me status: {r.status_code}")
    if r.status_code == 200:
        me = r.json()
        print(f"Logged in user: {me.get('displayName')} ({me.get('username')})")
    else:
        print(f"/api/me response: {r.text[:200]}")
        
    # Try getting dataSets
    r_ds = session.get(f"{base_url}/api/dataSets?paging=false&fields=id,displayName,periodType", timeout=15)
    print(f"/api/dataSets status: {r_ds.status_code}")
    if r_ds.status_code == 200:
        data_sets = r_ds.json().get('dataSets', [])
        print(f"Total dataSets found: {len(data_sets)}")
        for ds in data_sets:
            print(f" - [{ds.get('id')}] {ds.get('displayName')} ({ds.get('periodType')})")
    
    # Try getting organisation units assigned to user
    r_ou = session.get(f"{base_url}/api/me?fields=organisationUnits[id,displayName,level]", timeout=15)
    if r_ou.status_code == 200:
        ous = r_ou.json().get('organisationUnits', [])
        print(f"Assigned OrgUnits count: {len(ous)}")
        for ou in ous[:10]:
            print(f" - [{ou.get('id')}] {ou.get('displayName')}")
except Exception as e:
    print(f"DHIS2 error: {e}")

print("\n=== 2. INSPECTING EXCEL FILES IN HY ===")
hy_dir = r"C:\Users\Gbagada YFC\Desktop\HY"
files = [f for f in os.listdir(hy_dir) if f.endswith('.xlsx')]

for f in files:
    full_path = os.path.join(hy_dir, f)
    print(f"\nFile: {f} (Size: {os.path.getsize(full_path)} bytes)")
    try:
        wb = openpyxl.load_workbook(full_path, read_only=True, data_only=True)
        print(f" Sheet names: {wb.sheetnames}")
        sheet = wb[wb.sheetnames[0]]
        first_rows = []
        for i, row in enumerate(sheet.iter_rows(values_only=True)):
            if i >= 5:
                break
            first_rows.append([str(c) if c is not None else "" for c in row[:20]])
        for idx, row in enumerate(first_rows):
            # Print non-empty columns
            non_empty = [c for c in row if c]
            if non_empty:
                print(f"  Row {idx+1} ({len(non_empty)} cols): {non_empty[:8]}")
        wb.close()
    except Exception as e:
        print(f"  Error reading {f}: {e}")

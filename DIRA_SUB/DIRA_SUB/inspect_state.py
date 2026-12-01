import sqlite3
import json
import os
import requests

db_path = r"C:\Users\Admin\OneDrive - THINK POSITIVE LIVE POSITIVE SUPPORT INITIATIVE\Desktop\RESDEA\resdea_registry.db"
con = sqlite3.connect(db_path)
cur = con.cursor()
tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
print("Tables in Desktop/RESDEA/resdea_registry.db:", tables)

for t in tables:
    count = cur.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    print(f"  {t}: {count} rows")

print("\n--- Recent dhis2_sync_logs ---")
logs = cur.execute("SELECT * FROM dhis2_sync_logs ORDER BY id DESC LIMIT 5").fetchall()
col_names = [d[0] for d in cur.description]
for l in logs:
    row = dict(zip(col_names, l))
    print(f"Log #{row['id']}: facility={row.get('facility_name')}, period={row.get('period')}, summary_type={row.get('summary_type')}, status={row.get('status')}")
    print(f"   Details: {str(row.get('details_json'))[:300]}")

con.close()

# Also test local server /api/dhis2/compare or reports
try:
    resp = requests.get("http://127.0.0.1:8765/api/uploaded-files", timeout=3)
    print("\nLocal server /api/uploaded-files:", resp.status_code, resp.json() if resp.status_code == 200 else resp.text[:200])
except Exception as e:
    print("\nCould not query /api/uploaded-files:", e)

try:
    resp = requests.get("http://127.0.0.1:8765/api/facilities", timeout=3)
    print("Local server /api/facilities:", resp.status_code, resp.json() if resp.status_code == 200 else resp.text[:200])
except Exception as e:
    print("Could not query /api/facilities:", e)

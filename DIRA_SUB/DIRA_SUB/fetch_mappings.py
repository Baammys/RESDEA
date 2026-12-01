import requests, json

auth = ('ACE5_Lagos', 'Pass@word1')

# 1. catch categoryCombo for Gender_x_Age (n7Vmt1zcxr3)
url = 'https://dhis-ace5.ecews.org/api/categoryCombos/n7Vmt1zcxr3.json?fields=id,name,categoryOptionCombos[id,name]'
r = requests.get(url, auth=auth, timeout=15)
coc_map = {}
if r.status_code == 200:
    cocs = r.json().get('categoryOptionCombos', [])
    for c in cocs:
        coc_map[c['name']] = c['id']
    print(f"Fetched {len(coc_map)} COCs for Gender_x_Age")
else:
    print("Failed to fetch COCs:", r.status_code)

# 2. catch HTS and Index element UIDs from xoIhfPc5GIB
ds_url = 'https://dhis-ace5.ecews.org/api/dataSets/xoIhfPc5GIB.json?fields=sections[id,name,dataElements[id,name]]'
r2 = requests.get(ds_url, auth=auth, timeout=15)
elements_by_section = {}
if r2.status_code == 200:
    for s in r2.json().get('sections', []):
        elements_by_section[s['name']] = {de['name']: de['id'] for de in s.get('dataElements', [])}
    print(f"Fetched elements for sections: {list(elements_by_section.keys())}")

with open("dhis_meta_dump.json", "w") as f:
    json.dump({
        "coc_map": coc_map,
        "sections": elements_by_section
    }, f, indent=2)

print("Saved dhis_meta_dump.json successfully")

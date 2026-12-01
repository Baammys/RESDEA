import json

with open("dhis_meta_dump.json", "r") as f:
    meta = json.load(f)

coc_map = meta["coc_map"]
sections = meta["sections"]

out = f'''# DHIS2 Metadata Mappings for RESDEA

DHIS_BASE_URL = "https://dhis-ace5.ecews.org"
DHIS_AUTH = ("ACE5_Lagos", "Pass@word1")

# Category Option Combos for Gender x Age:
# Gender_x_(<1.1-4.5-9.10-14.15-19.20-24.25-29.30-34.35-39.40-44.45-49.50+)
GENDER_AGE_COCS = {json.dumps(coc_map, indent=4)}

# Data Elements for Weekly Performance Tracker / DPT (xoIhfPc5GIB)
DPT_ELEMENTS = {json.dumps(sections, indent=4)}

# Dataset UIDs
DATASET_MAP = {{
    "DPT": "xoIhfPc5GIB",             # ECEWS Weekly Performance Tracker / DPT
    "WEEKLY": "xoIhfPc5GIB",          # Weekly Performance Tracker
    "ART_MSF": "MXCXcyumgcY",         # National ART MSF v25
    "TB_MSF": "zf31tUguxN1",          # ECEWS TB MSF New
    "PMTCT_MSF": "A7PWc1d17jv",       # National PMTCT MSF v25
    "INDEX_MSF": "LacLt5fo2WD",       # ECEWS Index Testing MSF
    "HTS_MSF": "dwbgVttOIR4",         # National HTS MSF v25
    "PREP_PEP": "ZmimC9tHIBZ"         # PrEP & PEP Monthly Summary Form v25
}}

# Standard Age Categories for DPT
DPT_AGE_COLUMNS = [
    "<1.year", "1-4.years", "5-9.years", "10-14.years", "15-19.years",
    "20-24.years", "25-29.years", "30-34.years", "35-39.years",
    "40-44.years", "45-49.years", "50+.years"
]

# Standard Age Categories for MSF
MSF_AGE_ROWS = [
    "<1", "1-4", "5-9", "10-14", "15-19",
    "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50+"
]
'''

with open("dhis_mappings.py", "w", encoding="utf-8") as f:
    f.write(out)

print("Created dhis_mappings.py successfully")

import os, sys
base_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(base_dir)
from engine import DiraEngine
from dhis_mappings import GENDER_AGE_COCS, DPT_AGE_COLUMNS

uploads_dir = os.path.join(base_dir, 'uploads')
eng = DiraEngine(uploads_dir=uploads_dir)
eng.load_all()

fac = "Gbagada General Hospital"
start_date = "2026-09-21"
end_date = "2026-09-27"

# Let's inspect records in date range
recs = eng.datasets.get("HTS", [])
matching = []
for r in recs:
    if r.get("facility") == fac:
        # Check date
        d = r.get("hts_date") or r.get("date_of_birth")
        if d:
            ds = str(d)[:10]
            if start_date <= ds <= end_date:
                matching.append(r)

print(f"Total matching HTS records for {fac} ({start_date} to {end_date}): {len(matching)}")

# Breakdown by Modality x Sex x Age
age_cols = DPT_AGE_COLUMNS

def get_age_col(age_val):
    try:
        a = float(age_val)
        if a < 1: return "<1.year"
        if a <= 4: return "1-4.years"
        if a <= 9: return "5-9.years"
        if a <= 14: return "10-14.years"
        if a <= 19: return "15-19.years"
        if a <= 24: return "20-24.years"
        if a <= 29: return "25-29.years"
        if a <= 34: return "30-34.years"
        if a <= 39: return "35-39.years"
        if a <= 44: return "40-44.years"
        if a <= 49: return "45-49.years"
        return "50+.years"
    except:
        return "25-29.years"

counts = {}
for r in matching:
    sex = "Male" if str(r.get("sex", "")).upper().startswith("M") else "Female"
    age_col = get_age_col(r.get("age", 25))
    res = str(r.get("hts_result", "")).lower()
    is_pos = "pos" in res
    
    # Modality
    mod_str = (str(r.get("hts_modality", "")) + " " + str(r.get("hts_setting", ""))).lower()
    if "emergency" in mod_str: mod = "Emergency"
    elif "inpatient" in mod_str or "ward" in mod_str: mod = "Inpatient_v22"
    elif "pediatric" in mod_str: mod = "Pediatrics Clinic"
    elif "sti" in mod_str: mod = "STI Clinic"
    elif "vct" in mod_str: mod = "VCT"
    elif "standalone" in mod_str or "opd" in mod_str: mod = "OPD Testing (Standalone)"
    elif "blood" in mod_str: mod = "Blood bank"
    elif "fp" in mod_str or "family" in mod_str: mod = "FP site"
    elif "ovc" in mod_str: mod = "OVC"
    elif "mobile" in mod_str: mod = "Mobile"
    elif "community" in mod_str: mod = "Other Community"
    else: mod = "Other PITC"

    # Row keys
    tst_row = f"DR HTS_TST. {mod}"
    pos_row = f"DR HTS_TST_POS. {mod}"

    counts.setdefault(tst_row, {}).setdefault(sex, {}).setdefault(age_col, 0)
    counts[tst_row][sex][age_col] += 1

    if is_pos:
        counts.setdefault(pos_row, {}).setdefault(sex, {}).setdefault(age_col, 0)
        counts[pos_row][sex][age_col] += 1

print("\nComputed DPT HTS Rows:")
for row_name, sex_data in counts.items():
    m_tot = sum(sex_data.get("Male", {}).values())
    f_tot = sum(sex_data.get("Female", {}).values())
    print(f"  {row_name} -> Male: {m_tot}, Female: {f_tot}, Total: {m_tot + f_tot}")
    # Print non-zero cells
    for s, ages in sex_data.items():
        for a, val in ages.items():
            if val > 0:
                print(f"     {s} {a}: {val}")

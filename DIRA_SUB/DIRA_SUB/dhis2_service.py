import os
import sys
import sqlite3
import json
import base64
import urllib.request
import urllib.parse
import ssl
import datetime
import re
from dhis_mappings import (
    DATASET_MAP, GENDER_AGE_COCS, ART_MSF_COCS,
    DPT_HTS_ELEMENTS, DPT_INDEX_ELEMENTS, FACILITY_ORGUNIT_MAP,
    HTS_MSF_ELEMENTS, HTS_MSF_COCS,
    TB_MSF_ELEMENTS, TB_MSF_COCS,
    PMTCT_MSF_ELEMENTS, PMTCT_MSF_COCS,
    INDEX_MSF_ELEMENTS, INDEX_MSF_COCS,
    ART_REAL_MSF_ELEMENTS, ART_REAL_MSF_COCS
)

def get_db_path():
    if getattr(sys, 'frozen', False):
        exe_dir = os.path.dirname(sys.executable)
        exe_db = os.path.join(exe_dir, "resdea_registry.db")
        if os.path.exists(exe_db):
            return exe_db
        meipass = getattr(sys, '_MEIPASS', exe_dir)
        p = os.path.join(meipass, "resdea_registry.db")
        if os.path.exists(p):
            return p
        return exe_db
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, "resdea_registry.db")

def get_db_connection():
    con = sqlite3.connect(get_db_path())
    con.row_factory = sqlite3.Row
    return con

def get_dhis2_config():
    con = get_db_connection()
    cur = con.cursor()
    cur.execute("SELECT base_url, username, password, updated_at FROM dhis2_config WHERE id = 1")
    row = cur.fetchone()
    con.close()
    if row:
        return {
            "base_url": row["base_url"] or "https://dhis-ace5.ecews.org",
            "username": row["username"] or "ACE5_Lagos",
            "password": row["password"] or "",
            "updated_at": row["updated_at"]
        }
    return {
        "base_url": "https://dhis-ace5.ecews.org",
        "username": "ACE5_Lagos",
        "password": "",
        "updated_at": None
    }

def save_dhis2_config(base_url, username, password):
    con = get_db_connection()
    cur = con.cursor()
    cur.execute("""
        INSERT INTO dhis2_config (id, base_url, username, password, updated_at)
        VALUES (1, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(id) DO UPDATE SET
            base_url = excluded.base_url,
            username = excluded.username,
            password = excluded.password,
            updated_at = CURRENT_TIMESTAMP
    """, (base_url.strip().rstrip('/'), username.strip(), password.strip()))
    con.commit()
    con.close()
    return True

def get_facility_config():
    con = get_db_connection()
    cur = con.cursor()
    cur.execute("SELECT state_name, state_code, lga_name, facility_name, org_unit_id, state_prefix, updated_at FROM facility_config WHERE id = 1")
    row = cur.fetchone()
    con.close()
    if row:
        return {
            "state_name": row["state_name"] or "Lagos State",
            "state_code": row["state_code"] or "la",
            "lga_name": row["lga_name"] or "All LGAs",
            "facility_name": row["facility_name"] or "All Facilities",
            "org_unit_id": row["org_unit_id"] or "",
            "state_prefix": row["state_prefix"] or "la",
            "updated_at": row["updated_at"]
        }
    return {
        "state_name": "Lagos State",
        "state_code": "la",
        "lga_name": "All LGAs",
        "facility_name": "All Facilities",
        "org_unit_id": "",
        "state_prefix": "la",
        "updated_at": None
    }

def save_facility_config(state_name, state_code, lga_name, facility_name, org_unit_id, state_prefix):
    con = get_db_connection()
    cur = con.cursor()
    cur.execute("""
        INSERT INTO facility_config (id, state_name, state_code, lga_name, facility_name, org_unit_id, state_prefix, updated_at)
        VALUES (1, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(id) DO UPDATE SET
            state_name = excluded.state_name,
            state_code = excluded.state_code,
            lga_name = excluded.lga_name,
            facility_name = excluded.facility_name,
            org_unit_id = excluded.org_unit_id,
            state_prefix = excluded.state_prefix,
            updated_at = CURRENT_TIMESTAMP
    """, (state_name.strip(), state_code.strip(), lga_name.strip(), facility_name.strip(), org_unit_id.strip(), state_prefix.strip()))
    con.commit()
    con.close()
    return True

def test_dhis2_connection(base_url=None, username=None, password=None):
    if not base_url or not username:
        cfg = get_dhis2_config()
        base_url = base_url or cfg["base_url"]
        username = username or cfg["username"]
        password = password if password is not None else cfg["password"]

    base_url = base_url.strip().rstrip('/')
    url = f"{base_url}/api/me"

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    req = urllib.request.Request(url)
    auth_bytes = f"{username}:{password}".encode('utf-8')
    auth_str = base64.b64encode(auth_bytes).decode('ascii')
    req.add_header('Authorization', f'Basic {auth_str}')

    try:
        with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
            if resp.status == 200:
                body = json.loads(resp.read().decode('utf-8'))
                return {
                    "success": True,
                    "status": 200,
                    "displayName": body.get("displayName", "User"),
                    "username": body.get("username", username),
                    "message": f"Successfully connected to DHIS2 as {body.get('displayName', username)}"
                }
            return {
                "success": False,
                "status": resp.status,
                "message": f"HTTP status {resp.status} from DHIS2"
            }
    except urllib.error.HTTPError as e:
        msg = "Authentication failed (invalid credentials)" if e.code in [401, 403] else f"HTTP {e.code}: {e.reason}"
        return {"success": False, "status": e.code, "message": msg}
    except Exception as e:
        return {"success": False, "status": 0, "message": f"Connection error: {str(e)}"}

PRIORITY_STATES = [
    "Akwa-Ibom State", "Bayelsa State", "Cross River State", "Edo State", "Lagos State"
]

def get_states(priority_only=True):
    con = get_db_connection()
    cur = con.cursor()
    cur.execute("SELECT DISTINCT state_name, state_code FROM dhis2_org_units ORDER BY state_name")
    rows = cur.fetchall()
    con.close()

    all_states = [{"state_name": r["state_name"], "state_code": r["state_code"]} for r in rows]
    if priority_only:
        filtered = [s for s in all_states if any(ps.lower() in s["state_name"].lower() for ps in PRIORITY_STATES)]
        return filtered if filtered else all_states
    return all_states

def get_lgas(state_name):
    con = get_db_connection()
    cur = con.cursor()
    cur.execute("""
        SELECT DISTINCT lga_name FROM dhis2_org_units
        WHERE state_name = ? OR raw_state LIKE ?
        ORDER BY lga_name
    """, (state_name, f"%{state_name}%"))
    rows = cur.fetchall()
    con.close()
    return [r["lga_name"] for r in rows if r["lga_name"]]

def get_facilities(state_name=None, lga_name=None):
    con = get_db_connection()
    cur = con.cursor()
    query = "SELECT facility_name, org_unit_id, lga_name, state_name, raw_facility FROM dhis2_org_units WHERE 1=1"
    params = []
    if state_name and state_name != "ALL":
        query += " AND (state_name = ? OR raw_state LIKE ?)"
        params.extend([state_name, f"%{state_name}%"])
    if lga_name and lga_name != "ALL" and lga_name != "All LGAs":
        query += " AND lga_name = ?"
        params.append(lga_name)
    query += " ORDER BY facility_name"
    cur.execute(query, params)
    rows = cur.fetchall()
    con.close()
    return [{
        "facility_name": r["facility_name"],
        "org_unit_id": r["org_unit_id"],
        "lga_name": r["lga_name"],
        "raw_facility": r["raw_facility"]
    } for r in rows]

def resolve_org_unit_id(facility_name, state_prefix="la"):
    # 1. Check in hardcoded MAP (with or without state prefix)
    clean_name = str(facility_name or "").strip()
    if state_prefix and clean_name.lower().startswith(state_prefix.lower() + " "):
        stripped_name = clean_name[len(state_prefix) + 1:].strip()
    else:
        stripped_name = clean_name
    for cand in [clean_name, stripped_name]:
        if cand in FACILITY_ORGUNIT_MAP:
            return FACILITY_ORGUNIT_MAP[cand]
        for k, v in FACILITY_ORGUNIT_MAP.items():
            if k.lower() == cand.lower():
                return v

    # 2. Query in database
    con = get_db_connection()
    cur = con.cursor()
    # Direct match on clean facility_name
    cur.execute("SELECT org_unit_id FROM dhis2_org_units WHERE facility_name = ? LIMIT 1", (facility_name,))
    row = cur.fetchone()
    if row:
        con.close()
        return row["org_unit_id"]

    # Match with prefix appended e.g. 'la Lagos State Mainland Hospital'
    prefixed = f"{state_prefix} {facility_name}".strip()
    cur.execute("SELECT org_unit_id FROM dhis2_org_units WHERE raw_facility = ? OR facility_name = ? LIMIT 1", (prefixed, prefixed))
    row = cur.fetchone()
    if row:
        con.close()
        return row["org_unit_id"]

    # Case-insensitive substring match
    cur.execute("SELECT org_unit_id FROM dhis2_org_units WHERE facility_name LIKE ? LIMIT 1", (f"%{facility_name}%",))
    row = cur.fetchone()
    con.close()
    if row:
        return row["org_unit_id"]

    return None

def _has_facility_records(engine, ds_keys, facility_name=None):
    """Returns True if at least one of ds_keys has records loaded (matching facility_name when provided)."""
    if engine is None:
        return True
    fac_lower = str(facility_name or "").strip().lower()
    filter_fac = bool(fac_lower and fac_lower not in ["all", "all facilities", "all sites", ""])
    for dk in ds_keys:
        recs = engine.datasets.get(dk, [])
        if not recs:
            continue
        if not filter_fac:
            return True
        for r in recs:
            rf = str(r.get("facility") or "").strip().lower()
            if not rf or rf == fac_lower or fac_lower in rf or rf in fac_lower:
                return True
    return False

def _get_active_msf_keys(engine, facility_name, reports=None):
    """Determines which MSF sub-datasets have backing source spreadsheets loaded for this facility."""
    if engine is None:
        return ["HTS_MSF", "PMTCT_MSF", "TB_MSF", "ART_MSF", "INDEX_MSF"]
    keys = []
    if _has_facility_records(engine, ["HTS"], facility_name):
        keys.append("HTS_MSF")
        # Include TB_MSF in combined batch only when TB rows actually have non-zero values
        if reports:
            tb_vals = build_tb_msf_values(reports, "000000", "OU")
            if any(str(v.get("value", "0")) != "0" for v in tb_vals):
                keys.append("TB_MSF")
    if _has_facility_records(engine, ["PMTCT", "HEI"], facility_name):
        keys.append("PMTCT_MSF")
    if _has_facility_records(engine, ["ART"], facility_name):
        keys.append("ART_MSF")
    if _has_facility_records(engine, ["INDEX"], facility_name):
        keys.append("INDEX_MSF")
    return keys

def build_data_values(reports, summary_type, facility_name, period, org_unit_id, engine=None):
    """
    Builds dataValues payload array for DHIS2 submission or comparison.
    Supports WPT (Weekly Performance Tracker / DPT) and Monthly Summary Forms (MSF).
    Only builds cells for forms whose source spreadsheets are actually loaded when engine is provided.
    """
    data_values = []
    st = str(summary_type or "").upper().strip()
    
    if st in ["WPT", "WEEKLY", "DPT"]:
        dpt_data = reports.get("dpt", {})
        
        # 1. HTS Weekly Matrix (26 indicators) — only when HTS spreadsheet is loaded
        if _has_facility_records(engine, ["HTS"], facility_name):
            hts_rows = dpt_data.get("hts_matrix", [])
            for r in hts_rows:
                indicator_name = r.get("indicator", "")
                de_id = r.get("dataElement") or DPT_HTS_ELEMENTS.get(indicator_name)
                if not de_id:
                    for k, v in DPT_HTS_ELEMENTS.items():
                        if indicator_name.lower() in k.lower() or k.lower() in indicator_name.lower():
                            de_id = v
                            break
                if not de_id:
                    continue

                male_cols = r.get("male", {})
                for age_col, val in male_cols.items():
                    if val is not None:
                        coc_key = f"Male, {age_col}"
                        coc_id = GENDER_AGE_COCS.get(coc_key)
                        if coc_id:
                            data_values.append({
                                "dataElement": de_id,
                                "dataElementName": indicator_name,
                                "categoryOptionCombo": coc_id,
                                "categoryOptionComboName": coc_key,
                                "period": period,
                                "orgUnit": org_unit_id,
                                "value": str(val)
                            })

                female_cols = r.get("female", {})
                for age_col, val in female_cols.items():
                    if val is not None:
                        coc_key = f"Female, {age_col}"
                        coc_id = GENDER_AGE_COCS.get(coc_key)
                        if coc_id:
                            data_values.append({
                                "dataElement": de_id,
                                "dataElementName": indicator_name,
                                "categoryOptionCombo": coc_id,
                                "categoryOptionComboName": coc_key,
                                "period": period,
                                "orgUnit": org_unit_id,
                                "value": str(val)
                            })

        # 2. Index Weekly Matrix (28 indicators) — only when INDEX spreadsheet is loaded
        if _has_facility_records(engine, ["INDEX"], facility_name):
            idx_rows = dpt_data.get("index_matrix", [])
            for r in idx_rows:
                indicator_name = r.get("indicator", "")
                de_id = r.get("dataElement") or DPT_INDEX_ELEMENTS.get(indicator_name)
                if not de_id:
                    for k, v in DPT_INDEX_ELEMENTS.items():
                        if indicator_name.lower() in k.lower() or k.lower() in indicator_name.lower():
                            de_id = v
                            break
                if not de_id:
                    continue

                male_cols = r.get("male", {})
                for age_col, val in male_cols.items():
                    if val is not None:
                        coc_key = f"Male, {age_col}"
                        coc_id = GENDER_AGE_COCS.get(coc_key)
                        if coc_id:
                            data_values.append({
                                "dataElement": de_id,
                                "dataElementName": indicator_name,
                                "categoryOptionCombo": coc_id,
                                "categoryOptionComboName": coc_key,
                                "period": period,
                                "orgUnit": org_unit_id,
                                "value": str(val)
                            })

                female_cols = r.get("female", {})
                for age_col, val in female_cols.items():
                    if val is not None:
                        coc_key = f"Female, {age_col}"
                        coc_id = GENDER_AGE_COCS.get(coc_key)
                        if coc_id:
                            data_values.append({
                                "dataElement": de_id,
                                "dataElementName": indicator_name,
                                "categoryOptionCombo": coc_id,
                                "categoryOptionComboName": coc_key,
                                "period": period,
                                "orgUnit": org_unit_id,
                                "value": str(val)
                            })

    elif st in ["HTS_MSF"]:
        if _has_facility_records(engine, ["HTS"], facility_name):
            data_values.extend(build_hts_msf_values(reports, period, org_unit_id))

    elif st in ["TB_MSF"]:
        if _has_facility_records(engine, ["HTS", "ART"], facility_name):
            data_values.extend(build_tb_msf_values(reports, period, org_unit_id))

    elif st in ["PMTCT_MSF"]:
        if _has_facility_records(engine, ["PMTCT", "HEI", "HTS"], facility_name):
            data_values.extend(build_pmtct_msf_values(reports, period, org_unit_id))

    elif st in ["ART_MSF"]:
        if _has_facility_records(engine, ["ART"], facility_name):
            data_values.extend(build_art_msf_values(reports, period, org_unit_id))

    elif st in ["INDEX_MSF"]:
        if _has_facility_records(engine, ["INDEX"], facility_name):
            data_values.extend(build_index_msf_values(reports, period, org_unit_id))

    elif st in ["MSF", "MONTHLY", "MSF_ALL"]:
        # Combined Monthly Automation: ONLY include forms whose backing source spreadsheets are loaded
        active_keys = _get_active_msf_keys(engine, facility_name, reports)
        if "HTS_MSF" in active_keys:
            data_values.extend(build_hts_msf_values(reports, period, org_unit_id))
        if "PMTCT_MSF" in active_keys:
            data_values.extend(build_pmtct_msf_values(reports, period, org_unit_id))
        if "TB_MSF" in active_keys:
            data_values.extend(build_tb_msf_values(reports, period, org_unit_id))
        if "ART_MSF" in active_keys:
            data_values.extend(build_art_msf_values(reports, period, org_unit_id))
        if "INDEX_MSF" in active_keys:
            data_values.extend(build_index_msf_values(reports, period, org_unit_id))

    return data_values

def build_hts_msf_values(reports, period, org_unit_id):
    """
    Builds dataValues for National HTS MSF v25 (dwbgVttOIR4)
    Generates exact DHIS2 custom form COC values for National HTS, PEPFAR Part 1, PEPFAR Part 2, and Addendum summaries.
    """
    msf_data = reports.get("msf", {})
    hts_data = msf_data.get("hts_msf", {})
    values = []

    nat_age_map = {
        "<1": "1-4yrs", "1-4": "1-4yrs", "5-9": "5-9 years", "10-14": "10-14 years",
        "15-19": "15-19 years", "20-24": "20-24 years", "25-49": "25-49 years", "50+": "50+ years"
    }
    p1_age_map = {
        "<1": "1-4yrs", "1-4": "1-4yrs", "5-9": "5-9 years", "10-14": "10-14 years",
        "15-19": "15-19 years", "20-24": "20-24 years", "25-29": "25-29 years",
        "30-34": "30-34 years", "35-39": "35-39 years", "40-44": "40-44 years",
        "45-49": "45-49 years", "50+": "50+"
    }
    p2_age_map = {
        "<1": "1-4yrs", "1-4": "1-4yrs", "5-9": "5-9 years", "10-14": "10-14 years",
        "15-19": "15-19 years", "20-24": "20-24 years", "25-29": "25-29 years",
        "30-34": "30-34 years", "35-39": "35-39 years", "40-44": "40-44 years",
        "45-49": "45-49 years", "50-64": "50-64 years", "65+": "65+ years"
    }

    # 1. PEPFAR Part 1 (rfVp64IeSzs=Neg, jxqXQYhdMGE=Pos) — matches QZo4tJkVN0d
    p1_cols = {
        "In-Patient M": ("Male", "In-patients"),
        "In-Patient F": ("Female", "In-patients"),
        "CT- Site M": ("Male", "CT Site"),
        "CT- Site F": ("Female", "CT Site"),
        "TB Site M": ("Male", "TB Site"),
        "TB Site F": ("Female", "TB Site"),
        "FP Site M": ("Male", "FP Site"),
        "FP Site F": ("Female", "FP Site"),
        "STI Site M": ("Male", "STI"),
        "STI Site F": ("Female", "STI"),
        "Stand alone M": ("Male", "Standalone"),
        "Stand alone F": ("Female", "Standalone"),
        "Other Community M": ("Male", "Community - Others"),
        "Other Community F": ("Female", "Community - Others"),
        "Outreach M": ("Male", "Community - Outreach"),
        "Outreach F": ("Female", "Community - Outreach")
    }
    p1 = hts_data.get("pepfar_part1", {})
    for section_key, de_id in [("negative_section", "rfVp64IeSzs"), ("positive_section", "jxqXQYhdMGE")]:
        cocs = HTS_MSF_COCS.get(de_id, {})
        for row in p1.get(section_key, {}).get("rows", []):
            age = row.get("age_group", "")
            if age not in p1_age_map: continue
            age_str = p1_age_map[age]
            for col_name, val in row.get("values", {}).items():
                if val is not None and col_name in p1_cols:
                    gender, sdp = p1_cols[col_name]
                    coc_name = f"{gender}, {age_str}, {sdp}"
                    coc_id = cocs.get(coc_name)
                    if coc_id:
                        values.append({
                            "dataElement": de_id,
                            "dataElementName": f"HTS Addendum Part 1 ({'Neg' if 'neg' in section_key else 'Pos'}) - {sdp}",
                            "categoryOptionCombo": coc_id,
                            "categoryOptionComboName": coc_name,
                            "period": period,
                            "orgUnit": org_unit_id,
                            "value": str(val)
                        })

    # 2. PEPFAR Part 2 (n01O1JZo7On=Neg, f01OYLmbinK=Pos) — matches dTyWUKuhIvh
    p2_cols = {
        "Pediatric M": ("Male", "Paediatric Clinic"),
        "Pediatric F": ("Female", "Paediatric Clinic"),
        "Malnutrition M": ("Male", "Malnutrition"),
        "Malnutrition F": ("Female", "Malnutrition"),
        "Blood bank M": ("Male", "Blood bank"),
        "Blood bank F": ("Female", "Blood bank"),
        "Emergency M": ("Male", "Emergency"),
        "Emergency F": ("Female", "Emergency"),
        "Facility Index M": ("Male", "Facility Index"),
        "Facility Index F": ("Female", "Facility Index"),
        "Community Index M": ("Male", "Community Index"),
        "Community Index F": ("Female", "Community Index"),
        "OVC M": ("Male", "OVC"),
        "OVC F": ("Female", "OVC"),
    }
    p2 = hts_data.get("pepfar_part2", {})
    for section_key, de_id in [("negative_section", "n01O1JZo7On"), ("positive_section", "f01OYLmbinK")]:
        cocs = HTS_MSF_COCS.get(de_id, {})
        for row in p2.get(section_key, {}).get("rows", []):
            age = row.get("age_group", "")
            if age not in p2_age_map: continue
            age_str = p2_age_map[age]
            for col_name, val in row.get("values", {}).items():
                if val is not None and col_name in p2_cols:
                    gender, sdp = p2_cols[col_name]
                    coc_name = f"{gender}, {age_str}, {sdp}"
                    coc_id = cocs.get(coc_name)
                    if coc_id:
                        values.append({
                            "dataElement": de_id,
                            "dataElementName": f"HTS Addendum Part 2 ({'Neg' if 'neg' in section_key else 'Pos'}) - {sdp}",
                            "categoryOptionCombo": coc_id,
                            "categoryOptionComboName": coc_name,
                            "period": period,
                            "orgUnit": org_unit_id,
                            "value": str(val)
                        })

    # 3. National HTS MSF (hNwRJA4WhPk=Neg, YFvm4GPxya8=Pos)
    nat_cols = {
        "Inpatient M": ("Male", "In-patients"),
        "Inpatient F": ("Female", "In-patients"),
        "CT M": ("Male", "CT Site"),
        "CT F": ("Female", "CT Site"),
        "Outpatient M": ("Male", "Outpatient"),
        "Outpatient F": ("Female", "Outpatient"),
        "Others M": ("Male", "Other"),
        "Others F": ("Female", "Other"),
        "Pregnant Woman": ("Female", "Pregnant"),
        "Others M (Comm)": ("Male", "Community - Others"),
        "Others F (Comm)": ("Female", "Community - Others"),
    }
    nat = hts_data.get("national_hts", {})
    for section_key, de_id in [("negative_section", "hNwRJA4WhPk"), ("positive_section", "YFvm4GPxya8")]:
        cocs = HTS_MSF_COCS.get(de_id, {})
        for row in nat.get(section_key, {}).get("rows", []):
            age = row.get("age_group", "")
            if age not in nat_age_map: continue
            age_str = nat_age_map[age]
            for col_name, val in row.get("values", {}).items():
                if val is not None and col_name in nat_cols:
                    gender, sdp = nat_cols[col_name]
                    coc_name = f"{gender}, {age_str}, {sdp}"
                    coc_id = cocs.get(coc_name)
                    if coc_id:
                        values.append({
                            "dataElement": de_id,
                            "dataElementName": f"National HTS ({'Neg' if 'neg' in section_key else 'Pos'}) - {sdp}",
                            "categoryOptionCombo": coc_id,
                            "categoryOptionComboName": coc_name,
                            "period": period,
                            "orgUnit": org_unit_id,
                            "value": str(val)
                        })

    # 4. National HTS Summary Add-ons (lj7Yo9aH94f Offered/Accepted Index, BeOxXoW5K6Q Elicited contacts tested)
    hts_sum = hts_data.get("summary", {})
    idx_off_cocs = HTS_MSF_COCS.get("lj7Yo9aH94f", {})
    for sex_lbl, sum_k in [("Male", "index_offered_male"), ("Female", "index_offered_female")]:
        cid = idx_off_cocs.get(sex_lbl)
        if cid:
            values.append({
                "dataElement": "lj7Yo9aH94f",
                "dataElementName": "HTS - HIV+ clients offered & accepted index testing",
                "categoryOptionCombo": cid,
                "categoryOptionComboName": sex_lbl,
                "period": period,
                "orgUnit": org_unit_id,
                "value": str(hts_sum.get(sum_k, 0))
            })

    con_cocs = HTS_MSF_COCS.get("BeOxXoW5K6Q", {})
    for res_lbl, dict_key in [("Negative", "contacts_negative"), ("Positive", "contacts_positive")]:
        cdict = hts_sum.get(dict_key, {})
        for c_type, c_val in cdict.items():
            # e.g. 'Biological M' -> 'Biological, Male, Negative'
            parts = c_type.split()
            if len(parts) == 2:
                rel_name = parts[0]
                sex_name = "Male" if parts[1] == "M" else "Female"
                coc_name = f"{rel_name}, {sex_name}, {res_lbl}"
                cid = con_cocs.get(coc_name)
                if cid:
                    values.append({
                        "dataElement": "BeOxXoW5K6Q",
                        "dataElementName": "HTS - Elicited contacts received HTS & results",
                        "categoryOptionCombo": cid,
                        "categoryOptionComboName": coc_name,
                        "period": period,
                        "orgUnit": org_unit_id,
                        "value": str(c_val)
                    })

    return values

def build_index_msf_values(reports, period, org_unit_id):
    """
    Builds dataValues for ECEWS Index Testing Monthly Summary Form (LacLt5fo2WD).
    """
    msf_data = reports.get("msf", {})
    idx_data = msf_data.get("index_msf", {})
    tables = idx_data.get("tables", [])
    values = []

    age_map = {
        "<1": "<1yr", "1-4": "1-4yrs", "5-9": "5-9 years", "10-14": "10-14 years",
        "15-19": "15-19 years", "20-24": "20-24 years", "25-29": "25-29 years",
        "30-34": "30-34 years", "35-39": "35-39 years", "40-44": "40-44 years",
        "45-49": "45-49 years", "50+": "50+"
    }

    table_de_map = {
        "offered": {"client": "ndBkOak4wgM"},
        "accepted": {"client": "K2JgVz9DaIe"},
        "elicited": {"children": "B93JTOaMRYl", "partners": "tXVzLdP8qll"},
        "known_pos": {"children": "hh6ElyDqfvu", "partners": "QWUkmv0lIsH"},
        "documented_neg": {"children": "sP9xkVe3Edz"},
        "tested_pos": {"children": "rMJphslNXJa", "partners": "nNIkWvI0Zg0"},
        "tested_neg": {"children": "Bnt1qT1TChI", "partners": "x6qg8r6TW0y"},
    }

    for tbl in tables:
        tid = tbl.get("id")
        de_cfg = table_de_map.get(tid)
        if not de_cfg:
            continue

        for row in tbl.get("rows", []):
            age_key = row.get("age")
            if age_key not in age_map:
                continue
            dhis_age = age_map[age_key]
            row_vals = row.get("values", {})

            for col_name, val in row_vals.items():
                if val is None or col_name == "Total":
                    continue
                parts = col_name.split()
                if tbl.get("type") == "clients" and len(parts) == 2:
                    setting, sex = parts[0], parts[1]
                    de_id = de_cfg.get("client")
                elif tbl.get("type") == "contacts" and len(parts) == 3:
                    grp, setting, sex = parts[0], parts[1], parts[2]
                    de_id = de_cfg.get("children") if grp == "Children" else de_cfg.get("partners")
                else:
                    continue

                if not de_id:
                    continue
                cocs = INDEX_MSF_COCS.get(de_id, {})
                coc_name = f"{setting}, {sex}, {dhis_age}"
                coc_id = cocs.get(coc_name)
                if coc_id:
                    values.append({
                        "dataElement": de_id,
                        "dataElementName": INDEX_MSF_ELEMENTS.get(de_id, tbl.get("title", tid)),
                        "categoryOptionCombo": coc_id,
                        "categoryOptionComboName": coc_name,
                        "period": period,
                        "orgUnit": org_unit_id,
                        "value": str(val)
                    })

    return values

def build_pmtct_msf_values(reports, period, org_unit_id):
    """
    Builds dataValues for National PMTCT MSF v25 (A7PWc1d17jv) using exact custom form COCs
    across both National PMTCT MSF (Pages 1-2) and PEPFAR PMTCT Addendum (Pages 3-4).
    """
    msf_data = reports.get("msf", {})
    pmtct = msf_data.get("pmtct_msf", {})
    nat = pmtct.get("national_msf", {})
    pepfar = pmtct.get("pepfar_addendum", {})
    values = []

    def add_val(de_id, desc, coc_name, val):
        cocs = PMTCT_MSF_COCS.get(de_id, {})
        cid = cocs.get(coc_name)
        if cid and val is not None:
            values.append({
                "dataElement": de_id,
                "dataElementName": desc,
                "categoryOptionCombo": cid,
                "categoryOptionComboName": coc_name,
                "period": period,
                "orgUnit": org_unit_id,
                "value": str(val)
            })

    age_map = {
        "<10": "<10 years", "10-14": "10-14 years", "15-19": "15-19 years",
        "20-24": "20-24 years", "25-29": "25-29 years", "30-34": "30-34 years",
        "35-39": "35-39 years", "40-44": "40-44 years", "45-49": "45-49 years",
        "50+": "50+ years"
    }
    ep_map = {
        "ANC": "ANC",
        "L&D": "Labour/Delivery",
        "<72hrs Postpartum": "<72hrs Postpartum",
        ">72hrs Postpartum": ">72hrs Postpartum"
    }

    # --- A. PEPFAR PMTCT Addendum ---
    # 1. New ANC Clients (UsdalFefLNT)
    new_anc = pepfar.get("new_anc", {})
    for age_k, dhis_age in age_map.items():
        add_val("UsdalFefLNT", "PMTCT (Add) - New ANC Clients", dhis_age, new_anc.get(age_k, 0))

    # 2. HIV Tested / Tested Pos / Known Pos (bXvIjlzFbvV, VhPEkfoFn7F, fJ0w9Ufbido)
    hts_sum = pepfar.get("hts_summary", {})
    for metric_k, de_id, desc in [
        ("tested", "bXvIjlzFbvV", "PMTCT (Add) - Pregnant Women HIV Tested"),
        ("tested_pos", "VhPEkfoFn7F", "PMTCT (Add) - Pregnant Women Tested HIV+"),
        ("known_pos", "fJ0w9Ufbido", "PMTCT (Add) - Previously Known HIV+")
    ]:
        metric_grid = hts_sum.get(metric_k, {})
        for ep_src, ep_dhis in ep_map.items():
            ep_row = metric_grid.get(ep_src, {})
            for age_k, dhis_age in age_map.items():
                if age_k == "<10": continue
                add_val(de_id, f"{desc} ({ep_dhis})", f"{ep_dhis}, {dhis_age}", ep_row.get(age_k, 0))

    # 3. Maternal Cohort ART (wZoI892u1Qz, ks8xu1Xy1p3, lPTQY9asEGq)
    cohort = pepfar.get("maternal_cohort", {})
    for c_key, de_id, desc in [
        ("already_on_art", "wZoI892u1Qz", "PMTCT (Add) - Already on ART prior to pregnancy"),
        ("started_le_36w", "ks8xu1Xy1p3", "PMTCT (Add) - Started ART <= 36 weeks"),
        ("started_gt_36w", "lPTQY9asEGq", "PMTCT (Add) - Started ART > 36 weeks")
    ]:
        c_row = cohort.get(c_key, {})
        for age_k, dhis_age in age_map.items():
            if age_k == "<10": continue
            add_val(de_id, desc, dhis_age, c_row.get(age_k, 0))

    # --- B. National PMTCT MSF ---
    # 4. National New ANC Clients (gqpMeS0xp8C)
    nat_anc = nat.get("new_anc", {})
    for age_k, dhis_age in [("<15", "<15 years"), (">=15", ">=15 years")]:
        add_val("gqpMeS0xp8C", "PMTCT National - New ANC Clients", dhis_age, nat_anc.get(age_k, 0))

    # 5. Services Summary: HIV, SYPHILIS, HEPATITIS B (Qgzl4GAaGRF)
    svc = nat.get("services_summary", {})
    svc_status_map = {
        "Known Positive at entry": "Known Positives",
        "Newly tested Positive": "Newly Tested Positives",
        "Newly tested Negative": "Newly Tested Negative"
    }
    for cond in ["HIV", "SYPHILIS", "HEPATITIS B"]:
        cond_dict = svc.get(cond, {})
        for st_src, st_dhis in svc_status_map.items():
            st_dict = cond_dict.get(st_src, {})
            for ep in ["ANC", "L&D", "Breastfeeding"]:
                ep_dict = st_dict.get(ep, {})
                for age_k, dhis_age in [("<15", "<15 years"), (">=15", ">=15 years")]:
                    add_val("Qgzl4GAaGRF", f"PMTCT National - {cond} ({st_dhis}, {ep})", f"{cond}, {ep}, {st_dhis}, {dhis_age}", ep_dict.get(age_k, 0))

    # 6. Maternal ART Timing (fpnmtpuPDRR)
    m_art = nat.get("maternal_art", {})
    art_timing_map = {
        "Prior on ART": "Prior on ART",
        "Initiated <36 weeks GA": "Initiated <36 weeks GA",
        "Initiated >=36 weeks GA": "Initiated ≥36 weeks GA",
        "Initiated at L&D": "Initiated at L&D",
        "Initiated during Breastfeeding": "Initiated during Breastfeeding"
    }
    for t_src, t_dhis in art_timing_map.items():
        t_dict = m_art.get(t_src, {})
        for age_k, dhis_age in [("<15", "<15 years"), (">=15", ">=15 years")]:
            add_val("fpnmtpuPDRR", f"PMTCT National - Maternal ART ({t_dhis})", f"{dhis_age}, {t_dhis}", t_dict.get(age_k, 0))

    # 7. Syphilis Positive Treated (UTzVnC4PpnS)
    syp_tx = nat.get("syphilis_treated", {})
    for age_k, dhis_age in [("<15", "<15 years"), (">=15", ">=15 years")]:
        add_val("UTzVnC4PpnS", "PMTCT - Syphilis positive women treated", dhis_age, syp_tx.get(age_k, 0))

    # 8. Delivery Summary (mCfl1q6Vnff)
    deliv = nat.get("delivery_summary", {})
    for book_k in ["Booked", "Unbooked"]:
        b_dict = deliv.get(book_k, {})
        add_val("mCfl1q6Vnff", "PMTCT - Deliveries", f"{book_k}, Livebirth", b_dict.get("Livebirth", 0))
        add_val("mCfl1q6Vnff", "PMTCT - Deliveries", f"{book_k}, Stilbirth", b_dict.get("Stillbirth", 0))

    # 9. Child ARV Prophylaxis (WOpsshqg2XT)
    c_proph = nat.get("child_prophylaxis", {})
    for time_src, time_dhis in [("<=72 hours", "<=72hours"), (">72 hours", ">72 hours")]:
        t_dict = c_proph.get(time_src, {})
        for reg in ["Single Regimen", "Dual Regimen", "Triple Regimen"]:
            add_val("WOpsshqg2XT", "PMTCT - HEI ARV Prophylaxis", f"{reg}, {time_dhis}", t_dict.get(reg, 0))

    # 10. 1st DNA PCR Samples & Results (fXKNaKFNAUu, TTiR47aIWbP)
    pcr = nat.get("first_pcr", {})
    pcr_win_map = [
        ("<2months", ">72hours - <2Months"),
        ("2-12 months", "2-12 Months"),
        (">12months", ">12months")
    ]
    samples_taken = pcr.get("samples_taken", {})
    for src_w, dhis_w in pcr_win_map:
        add_val("fXKNaKFNAUu", "PMTCT - 1st DNA PCR Samples Taken", dhis_w, samples_taken.get(src_w, 0))
    res_rec = pcr.get("results_received", {})
    for res_lbl in ["Positive", "Negative"]:
        r_dict = res_rec.get(res_lbl, {})
        for src_w, dhis_w in pcr_win_map:
            add_val("TTiR47aIWbP", f"PMTCT - 1st DNA PCR Result ({res_lbl})", f"{res_lbl}, {dhis_w}", r_dict.get(src_w, 0))

    return values

def build_tb_msf_values(reports, period, org_unit_id):
    """
    Builds dataValues for ECEWS TB MSF New (zf31tUguxN1) using exact custom form COCs.
    """
    msf_data = reports.get("msf", {})
    tb_data = msf_data.get("tb_msf", {})
    values = []
    
    age_map = {
        "<1": "<1yr", "1-4": "1-4yrs", "5-9": "5-9 years", "10-14": "10-14 years",
        "15-19": "15-19 years", "20-24": "20-24 years", "25-29": "25-29 years",
        "30-34": "30-34 years", "35-39": "35-39 years", "40-44": "40-44 years",
        "45-49": "45-49 years", "50+": "50+"
    }

    rows = tb_data.get("rows", [])
    for r in rows:
        ind = r.get("indicator", "")
        il = ind.lower()
        de_id = None
        if "total" in il:
            de_id = "pFNVTK9xkTR"
        elif any(k in il for k in ["positive", "negative"]):
            de_id = "xumKvhi8Pav"
        elif "art" in il:
            de_id = "rDk4lp2nAFs"

        if not de_id: continue
        cocs = TB_MSF_COCS.get(de_id, {})

        for sex, gender_str in [("male", "Male"), ("female", "Female")]:
            cols = r.get(sex, {})
            for age_grp, val in cols.items():
                if val is not None:
                    age_str = age_map.get(age_grp, age_grp)
                    if de_id == "pFNVTK9xkTR":
                        coc_name = f"{gender_str}, {age_str}"
                    elif de_id == "rDk4lp2nAFs":
                        art_prefix = "Already on ART" if "already" in il else "Newly Initiated on ART"
                        coc_name = f"{art_prefix}, {gender_str}, {age_str}"
                    else:
                        if "known" in il:
                            status_str = "Known Positives"
                        elif "recently" in il:
                            status_str = "Recently Tested Negative"
                        elif "pos" in il:
                            status_str = "Newly Tested Positives"
                        else:
                            status_str = "New Negative"
                        coc_name = f"{age_str}, {gender_str}, {status_str}"
                    coc_id = cocs.get(coc_name)
                    if coc_id:
                        values.append({
                            "dataElement": de_id,
                            "dataElementName": f"TB - {ind} ({gender_str})",
                            "categoryOptionCombo": coc_id,
                            "categoryOptionComboName": coc_name,
                            "period": period,
                            "orgUnit": org_unit_id,
                            "value": str(val)
                        })
    return values

def build_art_msf_values(reports, period, org_unit_id):
    """
    Builds dataValues for National ART MSF v25 (MXCXcyumgcY) using exact custom form DEs & COCs.
    """
    msf_data = reports.get("msf", {})
    art = msf_data.get("national_art_msf_v25", {})
    values = []

    age_map = {
        "<1": "<1yr", "1-4": "1-4yrs", "5-9": "5-9 years", "10-14": "10-14 years",
        "15-19": "15-19 years", "20-24": "20-24 years", "25-49": "25-49 years", "50+": "50+ years"
    }
    tb_age_map = {"<5": "<5 years", "5-14": "5-14 years", "15+": "15+ years"}
    cerv_age_map = {a: f"{a} years" for a in ["15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50+"]}

    def add_art_val(de_id, desc, coc_name, val):
        cocs = ART_REAL_MSF_COCS.get(de_id, {})
        cid = cocs.get(coc_name)
        if cid and val is not None:
            values.append({
                "dataElement": de_id,
                "dataElementName": desc,
                "categoryOptionCombo": cid,
                "categoryOptionComboName": coc_name,
                "period": period,
                "orgUnit": org_unit_id,
                "value": str(val)
            })

    def emit_age_sex_block(de_id, desc, block, prefix=""):
        if not isinstance(block, dict):
            return
        for sex_key, gender in [("male", "Male"), ("female", "Female")]:
            sex_dict = block.get(sex_key, {})
            for a_src, a_dhis in age_map.items():
                coc_name = f"{prefix}{gender}, {a_dhis}" if prefix else f"{gender}, {a_dhis}"
                add_art_val(de_id, desc, coc_name, sex_dict.get(a_src, 0))

    # 1. ART 1: Newly started on ART (ZUOVdCMKcJW) + Newly enrolled by <5/5-14/15+ (e6ClDVXiFqr)
    art1 = art.get("art1_newly_started", {})
    emit_age_sex_block("ZUOVdCMKcJW", "ART 1 - Newly started on ART (TX_NEW)", art1)
    for sex_key, gender in [("male", "Male"), ("female", "Female")]:
        sd = art1.get(sex_key, {})
        lt5 = sd.get("<1", 0) + sd.get("1-4", 0)
        a5_14 = sd.get("5-9", 0) + sd.get("10-14", 0)
        a15p = sum(sd.get(a, 0) for a in ["15-19", "20-24", "25-49", "50+"])
        add_art_val("e6ClDVXiFqr", "ART - Newly enrolled during month", f"{gender}, <5 years", lt5)
        add_art_val("e6ClDVXiFqr", "ART - Newly enrolled during month", f"{gender}, 5-14 years", a5_14)
        add_art_val("e6ClDVXiFqr", "ART - Newly enrolled during month", f"{gender}, 15+ years", a15p)

    # 2. ART 2: Currently on ART by Regimen Line (vh9yaHgCqc8) + MMD (HooT2fVkftx)
    art2 = art.get("art2_currently_on_art", {})
    for line_key, reg_prefix in [
        ("first_line", "1st line Regimen, "),
        ("second_line", "2nd line Regimen, "),
        ("third_line", "3rd line Regimen, ")
    ]:
        emit_age_sex_block("vh9yaHgCqc8", f"ART 2 - Currently on ART ({reg_prefix.strip(', ')})", art2.get(line_key, {}), prefix=reg_prefix)

    mmd = art2.get("mmd", {})
    for mmd_src, mmd_dhis in [("<3 months", "<3 Months"), ("3-5 months", "3-5 Months"), ("6+ Months", "6+ Months")]:
        add_art_val("HooT2fVkftx", "ART 2 - Currently on ART (MMD)", mmd_dhis, mmd.get(mmd_src, {}).get("Total", 0))

    # 3. ART 3: Viral Load Result Documented (pxczYwwZV1z)
    emit_age_sex_block("pxczYwwZV1z", "ART 3 - Viral Load Result within 12 months", art.get("art3_viral_load", {}))

    # 4. ART 4: Virologic Suppression <=1000 (bfwsXlA0FOH)
    supp_1000 = art.get("art4_suppression", {}).get("suppressed_1000", {})
    emit_age_sex_block("bfwsXlA0FOH", "ART 4 - Virologic Suppression (<=1000 c/ml)", supp_1000)

    # 5. Treatment Interruption & Continuity (ART 5-9)
    cont = art.get("treatment_interruption_continuity", {})
    for c_key, coc_lbl in [("stopped", "Stopped treatment"), ("iit", "Lost to follow up "), ("died", "Dead")]:
        add_art_val("YsDOUKWTAtN", "ART - Treatment Interruption", coc_lbl, cont.get(c_key, {}).get("Total", 0))
    add_art_val("wOkhtIR8Gmm", "ART - Restarted ART during month", "default", cont.get("restarted", {}).get("Total", 0))
    add_art_val("XINNvKC3oUJ", "ART - Transferred out during month", "default", cont.get("transferred_out", {}).get("Total", 0))
    add_art_val("Z5zUZGHhLGh", "ART - Transferred in during month", "default", cont.get("transferred_in", {}).get("Total", 0))
    add_art_val("tm6hPnqKfne", "ART - Current Health Insurance Cover", "default", cont.get("health_insurance", {}).get("Total", 0))

    # 6. HIV/TB Co-Infection (ART 10-17)
    tb_rows = art.get("art_tb_coinfection", {}).get("rows", [])
    tb_simple_map = {
        "art10_screened": ("NqkuiZbprCQ", "ART 10 - Clinically screened for TB"),
        "art11_presumptive": ("wQ2nazKuU0H", "ART 11 - Presumptive TB"),
        "art12_evaluated": ("SuqihvcSLq6", "ART 12 - Presumptive TB evaluated"),
        "art13_diagnosed": ("E3vlvx2rxQx", "ART 13 - Active TB disease"),
        "art14_rx_started": ("vs0F0OYijoe", "ART 14 - Active TB initiated on treatment")
    }
    tpt_map = {
        "art15a_tpt_6h": ("GvZN37HRIog", "6H", "ART 15 - Initiated TPT"),
        "art15b_tpt_3hp": ("GvZN37HRIog", "3HP", "ART 15 - Initiated TPT"),
        "art15c_tpt_3rh": ("GvZN37HRIog", "3RH", "ART 15 - Initiated TPT"),
        "art16a_comp_6h": ("YorVratZyjx", "6H", "ART 16 - Completed TPT"),
        "art16b_comp_3hp": ("YorVratZyjx", "3HP", "ART 16 - Completed TPT"),
        "art16c_comp_3rh": ("YorVratZyjx", "3RH", "ART 16 - Completed TPT"),
        "art17_ever_tpt": ("g4aV1GWmcYe", "6H", "ART 17 - Ever received TPT")
    }
    for row in tb_rows:
        rk = row.get("key")
        if rk in tb_simple_map:
            de_id, desc = tb_simple_map[rk]
            for sex_k, gender in [("male", "Male"), ("female", "Female")]:
                sd = row.get(sex_k, {})
                for a_src, a_dhis in tb_age_map.items():
                    add_art_val(de_id, desc, f"{gender}, {a_dhis}", sd.get(a_src, 0))
        elif rk in tpt_map:
            de_id, reg_lbl, desc = tpt_map[rk]
            for sex_k, gender in [("male", "Male"), ("female", "Female")]:
                sd = row.get(sex_k, {})
                for a_src, a_dhis in tb_age_map.items():
                    add_art_val(de_id, f"{desc} ({reg_lbl})", f"{gender}, {a_dhis}, {reg_lbl}", sd.get(a_src, 0))

    # 7. Cervical Cancer Screening (wR6FFAfMhnV, cBOMypwu5KL)
    cerv = art.get("cervical_cancer", {})
    for row in cerv.get("screening_type", []):
        lbl = row.get("label", "")
        tot = row.get("total", 0)
        if "First Time" in lbl:
            add_art_val("cBOMypwu5KL", "ART 23 - Cervical Screening (Time)", "First time", tot)
        elif "Routine" in lbl:
            add_art_val("cBOMypwu5KL", "ART 23 - Cervical Screening (Time)", "Re-screening after previous negative", tot)
        elif "Post-Treatment" in lbl:
            add_art_val("cBOMypwu5KL", "ART 23 - Cervical Screening (Time)", "Post treatment follow up", tot)

    for row in cerv.get("screening_result", []):
        lbl = row.get("label", "")
        vals = row.get("values", {})
        if "Negative" in lbl: res_pfx = "Negative"
        elif "Precancerous" in lbl: res_pfx = "Pre-cancerous lesions"
        elif "Suspected" in lbl: res_pfx = "Suspected Cancer"
        else: continue
        for a_src, a_dhis in cerv_age_map.items():
            add_art_val("wR6FFAfMhnV", f"ART 23 - Cervical Result ({res_pfx})", f"{res_pfx}, {a_dhis}", vals.get(a_src, 0))

    return values

def resolve_element_name(de_id):
    """Resolves DHIS2 Data Element UID to readable indicator title."""
    for mapping in [HTS_MSF_ELEMENTS, PMTCT_MSF_ELEMENTS, TB_MSF_ELEMENTS, INDEX_MSF_ELEMENTS, ART_REAL_MSF_ELEMENTS]:
        if de_id in mapping:
            return mapping[de_id]
    for name, uid in list(DPT_HTS_ELEMENTS.items()) + list(DPT_INDEX_ELEMENTS.items()):
        if uid == de_id:
            return name
    return de_id

def resolve_coc_name(coc_id):
    """Resolves DHIS2 CategoryOptionCombo UID to readable disaggregation name."""
    for name, uid in GENDER_AGE_COCS.items():
        if uid == coc_id:
            return name
    for name, uid in ART_MSF_COCS.items():
        if uid == coc_id:
            return name
    for map_dict in [HTS_MSF_COCS, PMTCT_MSF_COCS, TB_MSF_COCS, INDEX_MSF_COCS, ART_REAL_MSF_COCS]:
        for de, cocs in map_dict.items():
            for name, uid in cocs.items():
                if uid == coc_id:
                    return name
    return coc_id

def resolve_dhis_period(summary_type, period, start_date=None, end_date=None):
    """
    Resolves the exact period format expected by DHIS2 for the given dataset.
    - ECEWS Weekly Performance Tracker (xoIhfPc5GIB) has periodType='Daily' and openFuturePeriods=0.
      CRITICAL: In DHIS2 ECEWS, the weekly tracker records data on EVERY FRIDAY OF THE WEEK!
      (e.g., Week 44 -> Friday 20261030; Week 48 -> Friday 20261127).
      If the calculated Friday is in the future relative to today, it is clamped to today's date.
      If a user passes a 6-digit month like '202609', it gracefully maps to the Friday of that date.
    - Monthly Summary Forms (ART, HTS, PMTCT, TB, PrEP) have periodType='Monthly',
      so they expect YYYYMM (e.g. 202609 for September, 202610 for October).
    """
    st = str(summary_type or "").upper().strip()
    today_dt = datetime.date.today()
    today_str = today_dt.strftime("%Y%m%d")

    if st in ["WPT", "WEEKLY", "DPT"]:
        # If period is ALREADY an 8-digit daily string e.g. '20261127'
        p_str = str(period or "").strip()
        if len(p_str) == 8 and p_str.isdigit():
            if p_str > today_str:
                return today_str
            return p_str

        friday_dt = None
        if start_date:
            try:
                s = datetime.date.fromisoformat(str(start_date).strip())
                # Week starts Monday (weekday 0). Friday is Monday + 4 days
                friday_dt = s + datetime.timedelta(days=(4 - s.weekday()))
            except Exception:
                pass

        if not friday_dt and end_date:
            try:
                e = datetime.date.fromisoformat(str(end_date).strip())
                # Week ends Sunday (weekday 6). Friday is Sunday - 2 days
                friday_dt = e - datetime.timedelta(days=(e.weekday() - 4))
            except Exception:
                pass

        if not friday_dt:
            m = re.match(r'(\d{4})W(\d{1,2})', str(period).strip(), re.IGNORECASE)
            if m:
                yr = int(m.group(1))
                wk = int(m.group(2))
                jan4 = datetime.date(yr, 1, 4)
                start_of_w1 = jan4 - datetime.timedelta(days=jan4.isoweekday() - 1)
                target_monday = start_of_w1 + datetime.timedelta(weeks=wk-1)
                friday_dt = target_monday + datetime.timedelta(days=4)

        # Fallback if a 6-digit month was passed for weekly
        if not friday_dt and len(p_str) == 6 and p_str.isdigit():
            yr = int(p_str[:4])
            m = int(p_str[4:6])
            d1 = datetime.date(yr, m, 1)
            friday_dt = d1 + datetime.timedelta(days=(4 - d1.weekday()) % 7)

        if friday_dt:
            friday_str = friday_dt.strftime("%Y%m%d")
            # If target Friday is in the future relative to today, clamp to today's date
            if friday_str > today_str:
                return today_str
            return friday_str

    elif st in ["MSF", "MONTHLY", "MSF_ALL", "ART_MSF", "TB_MSF", "PMTCT_MSF", "INDEX_MSF", "HTS_MSF", "PREP_PEP"]:
        p_str = str(period or "").strip()
        if len(p_str) == 6 and p_str.isdigit():
            return p_str
        if len(p_str) == 8 and p_str.isdigit():
            return p_str[:6]
        if start_date:
            clean_month = str(start_date)[:7].replace("-", "").strip()
            if len(clean_month) == 6 and clean_month.isdigit():
                return clean_month
        m = re.match(r'(\d{4})(\d{2})', str(period).strip())
        if m:
            return f"{m.group(1)}{m.group(2)}"
            
    return str(period).strip()

def fetch_existing_dhis2_data(base_url, username, password, dataset_id, period, org_unit_id):
    """
    Fetches existing dataValues from DHIS2 /api/dataValueSets
    """
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    url = f"{base_url}/api/dataValueSets?dataSet={dataset_id}&period={period}&orgUnit={org_unit_id}"
    req = urllib.request.Request(url)
    auth_str = base64.b64encode(f"{username}:{password}".encode('utf-8')).decode('ascii')
    req.add_header('Authorization', f'Basic {auth_str}')

    try:
        with urllib.request.urlopen(req, context=ctx, timeout=12) as resp:
            if resp.status == 200:
                body = json.loads(resp.read().decode('utf-8'))
                existing_map = {}
                for dv in body.get("dataValues", []):
                    key = f"{dv.get('dataElement')}_{dv.get('categoryOptionCombo')}"
                    existing_map[key] = str(dv.get("value", ""))
                return {"success": True, "data": existing_map}
            return {"success": False, "error": f"HTTP {resp.status}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def _fetch_existing_for_summary(base_url, username, password, summary_type, dataset_id, dhis_period, org_unit_id, active_msf_keys=None):
    """Fetches existing DHIS2 dataValues for single or batch MSF summary types."""
    if str(summary_type or "").upper().strip() in ["MSF", "MONTHLY", "MSF_ALL"]:
        existing_map = {}
        dhis_online = False
        target_keys = active_msf_keys if active_msf_keys is not None else ["HTS_MSF", "PMTCT_MSF", "TB_MSF", "ART_MSF", "INDEX_MSF"]
        for ds_k in target_keys:
            sub_ds_id = DATASET_MAP.get(ds_k)
            if sub_ds_id:
                ef = fetch_existing_dhis2_data(base_url, username, password, sub_ds_id, dhis_period, org_unit_id)
                if ef.get("success"):
                    dhis_online = True
                    existing_map.update(ef.get("data", {}))
        return existing_map, dhis_online
    existing_fetch = fetch_existing_dhis2_data(base_url, username, password, dataset_id, dhis_period, org_unit_id)
    return (existing_fetch.get("data", {}) if existing_fetch.get("success") else {}), existing_fetch.get("success", False)

def compare_dhis2_dataset(engine, summary_type, facility_names, period, start_date, end_date):
    """
    Compares calculated RESDEA data against DHIS2 cells.
    Returns summary stats and detailed cell comparisons.
    """
    cfg = get_dhis2_config()
    base_url = cfg["base_url"]
    username = cfg["username"]
    password = cfg["password"]
    fac_cfg = get_facility_config()
    state_prefix = fac_cfg["state_prefix"]

    dataset_id = DATASET_MAP.get(summary_type, DATASET_MAP.get("DPT"))
    dhis_period = resolve_dhis_period(summary_type, period, start_date, end_date)
    
    comparisons = []
    total_data_points = 0
    total_dhis_non_zero = 0
    total_resdea_non_zero = 0
    dhis_online = False
    new_count = 0
    update_count = 0
    identical_count = 0
    zero_count = 0

    for fac_name in facility_names:
        org_unit_id = resolve_org_unit_id(fac_name, state_prefix) or fac_cfg.get("org_unit_id") or "UNKNOWN_OU"
        
        # Calculate reports from RESDEA engine
        reports = engine.get_all_reports(fac_name, start_date, end_date)
        resdea_values = build_data_values(reports, summary_type, fac_name, dhis_period, org_unit_id, engine=engine)
        total_resdea_non_zero += len([v for v in resdea_values if v.get("value") and v.get("value") != "0"])
        
        # Fetch existing data from DHIS2 using resolved DHIS2 period (only for active datasets)
        active_keys = _get_active_msf_keys(engine, fac_name, reports) if str(summary_type or "").upper().strip() in ["MSF", "MONTHLY", "MSF_ALL"] else None
        existing_map, fac_online = _fetch_existing_for_summary(
            base_url, username, password, summary_type, dataset_id, dhis_period, org_unit_id, active_msf_keys=active_keys
        )
        if fac_online:
            dhis_online = True

        seen_keys = set()
        for item in resdea_values:
            total_data_points += 1
            key = f"{item['dataElement']}_{item['categoryOptionCombo']}"
            seen_keys.add(key)
            dhis_val = existing_map.get(key)
            resdea_val = item["value"]

            # Classify diff status
            dhis_str = str(dhis_val).strip() if dhis_val is not None else ""
            resdea_str = str(resdea_val).strip() if resdea_val is not None else "0"
            
            dhis_num = int(dhis_str) if dhis_str.isdigit() else (0 if dhis_str in ["0", ""] else None)
            resdea_num = int(resdea_str) if resdea_str.isdigit() else 0

            numeric_diff = 0
            if dhis_val is None or dhis_str == "":
                if resdea_num > 0:
                    status = "NEW"
                    new_count += 1
                    diff_display = f"+{resdea_num}"
                    numeric_diff = resdea_num
                else:
                    status = "ZERO_UNSET"
                    zero_count += 1
                    diff_display = "-"
            elif dhis_num is not None and dhis_num == resdea_num:
                if resdea_num > 0:
                    status = "IDENTICAL"
                    identical_count += 1
                    diff_display = "Matches"
                else:
                    status = "ZERO_UNSET"
                    zero_count += 1
                    diff_display = "-"
            else:
                status = "UPDATE"
                update_count += 1
                if dhis_num is not None:
                    numeric_diff = resdea_num - dhis_num
                    diff_display = f"{'+' if numeric_diff > 0 else ''}{numeric_diff}"
                else:
                    diff_display = f"{dhis_str} \u2192 {resdea_str}"

            comparisons.append({
                "facility": fac_name,
                "orgUnitId": org_unit_id,
                "dataElement": item["dataElement"],
                "dataElementName": item["dataElementName"],
                "categoryOptionCombo": item["categoryOptionCombo"],
                "categoryOptionComboName": item["categoryOptionComboName"],
                "dhisValue": dhis_val if dhis_val is not None and str(dhis_val).strip() != "" else "-",
                "resdeaValue": resdea_val,
                "difference": diff_display,
                "numericDiff": numeric_diff,
                "status": status,
                "isActionable": status in ["NEW", "UPDATE"]
            })

        total_dhis_non_zero += len([v for k, v in existing_map.items() if k in seen_keys and v is not None and str(v).strip() not in ["", "0"]])

    # Sort comparisons: Actionable UPDATEs first, then NEW, then IDENTICAL (active data), then ZERO_UNSET
    status_priority = {"UPDATE": 0, "NEW": 1, "IDENTICAL": 2, "ZERO_UNSET": 3}
    comparisons.sort(key=lambda x: (status_priority.get(x["status"], 4), x["facility"], x["dataElementName"]))

    return {
        "success": True,
        "dhisOnline": dhis_online,
        "summaryType": summary_type,
        "period": period,
        "dhisPeriod": dhis_period,
        "facilities": facility_names,
        "totalDataPoints": total_data_points,
        "dhisValuesCount": total_dhis_non_zero,
        "resdeaValuesCount": total_resdea_non_zero,
        "newCount": new_count,
        "updateCount": update_count,
        "identicalCount": identical_count,
        "zeroCount": zero_count,
        "actionableCount": new_count + update_count,
        "comparisons": comparisons
    }

def push_dhis2_dataset(engine, summary_type, facility_names, period, start_date, end_date):
    """
    Submits payload to DHIS2 /api/dataValueSets, overwriting existing values including deleting stale non-zero cells that dropped to 0.
    """
    cfg = get_dhis2_config()
    base_url = cfg["base_url"]
    username = cfg["username"]
    password = cfg["password"]
    fac_cfg = get_facility_config()
    state_prefix = fac_cfg["state_prefix"]
    dataset_id = DATASET_MAP.get(summary_type, DATASET_MAP.get("DPT"))
    dhis_period = resolve_dhis_period(summary_type, period, start_date, end_date)

    if not facility_names:
        facility_names = sorted(list(engine.facilities))

    payload_values = []
    facilities_pushed = []

    for fac_name in facility_names:
        org_unit_id = resolve_org_unit_id(fac_name, state_prefix) or fac_cfg.get("org_unit_id")
        if not org_unit_id:
            continue
            
        reports = engine.get_all_reports(fac_name, start_date, end_date)
        resdea_values = build_data_values(reports, summary_type, fac_name, dhis_period, org_unit_id, engine=engine)
        if not resdea_values:
            continue
        active_keys = _get_active_msf_keys(engine, fac_name, reports) if str(summary_type or "").upper().strip() in ["MSF", "MONTHLY", "MSF_ALL"] else None
        existing_map, _ = _fetch_existing_for_summary(
            base_url, username, password, summary_type, dataset_id, dhis_period, org_unit_id, active_msf_keys=active_keys
        )
        
        for val in resdea_values:
            val_str = str(val.get("value", "0")).strip()
            key = f"{val['dataElement']}_{val['categoryOptionCombo']}"
            existing_val = existing_map.get(key)

            if val_str and val_str != "0":
                payload_values.append({
                    "dataElement": val["dataElement"],
                    "period": dhis_period,
                    "orgUnit": val["orgUnit"],
                    "categoryOptionCombo": val["categoryOptionCombo"],
                    "value": val_str
                })
            elif existing_val is not None and str(existing_val).strip() not in ["", "0"]:
                # Overwrite/clear stale DHIS2 value that dropped to 0
                payload_values.append({
                    "dataElement": val["dataElement"],
                    "period": dhis_period,
                    "orgUnit": val["orgUnit"],
                    "categoryOptionCombo": val["categoryOptionCombo"],
                    "value": "0",
                    "deleted": True
                })
        facilities_pushed.append({"facility": fac_name, "orgUnitId": org_unit_id})

    if not payload_values:
        return {
            "success": False,
            "message": f"No non-zero data values or stale cells to update for {summary_type} (Period: {dhis_period}). Please verify that required EMR spreadsheets are uploaded in Data Transformation and that client records exist within the selected dates.",
            "importCount": {"imported": 0, "updated": 0, "ignored": 0, "deleted": 0},
            "totalValuesPushed": 0,
            "dhisPeriod": dhis_period,
            "facilities": facilities_pushed
        }

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    url = f"{base_url}/api/dataValueSets?importStrategy=CREATE_AND_UPDATE&mergeMode=REPLACE"
    body_data = json.dumps({"dataValues": payload_values}).encode('utf-8')

    req = urllib.request.Request(url, data=body_data, method="POST")
    auth_str = base64.b64encode(f"{username}:{password}".encode('utf-8')).decode('ascii')
    req.add_header('Authorization', f'Basic {auth_str}')
    req.add_header('Content-Type', 'application/json')

    try:
        with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
            resp_body = json.loads(resp.read().decode('utf-8'))
            import_count = resp_body.get("importCount", {})
            
            # Log sync
            log_sync(summary_type, period, len(facilities_pushed), len(payload_values), "SUCCESS", json.dumps(resp_body))
            
            return {
                "success": True,
                "status": resp.status,
                "description": resp_body.get("description", "Import summary"),
                "importCount": import_count,
                "conflicts": resp_body.get("conflicts", []),
                "totalValuesPushed": len(payload_values),
                "dhisPeriod": dhis_period,
                "facilities": facilities_pushed
            }
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode('utf-8', 'ignore')
        log_sync(summary_type, period, len(facilities_pushed), len(payload_values), f"HTTP {e.code}", err_msg)
        return {
            "success": False,
            "status": e.code,
            "message": f"DHIS2 API Error {e.code}: {e.reason}",
            "details": err_msg
        }
    except Exception as e:
        log_sync(summary_type, period, len(facilities_pushed), len(payload_values), "ERROR", str(e))
        return {
            "success": False,
            "status": 0,
            "message": f"Connection error: {str(e)}"
        }

def log_sync(summary_type, period, facilities_count, data_points_count, status, details_json):
    try:
        con = get_db_connection()
        cur = con.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS dhis2_sync_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                summary_type TEXT,
                period TEXT,
                facilities_count INTEGER,
                data_points_count INTEGER,
                status TEXT,
                details_json TEXT
            )
        """)
        cur.execute("""
            INSERT INTO dhis2_sync_logs (summary_type, period, facilities_count, data_points_count, status, details_json)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (summary_type, period, facilities_count, data_points_count, status, details_json))
        con.commit()
        con.close()
    except Exception:
        pass

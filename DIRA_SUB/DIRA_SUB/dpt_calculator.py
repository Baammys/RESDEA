import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message=".*Workbook contains no default style.*")
import re
from datetime import datetime, date
from dhis_mappings import (
    GENDER_AGE_COCS, DPT_AGE_COLUMNS, MSF_AGE_ROWS,
    DPT_HTS_ELEMENTS, DPT_INDEX_ELEMENTS, DATASET_MAP
)


def should_filter_facility(facility):
    if not facility:
        return False
    f = str(facility).strip().upper()
    return f not in ["ALL", "ALL FACILITIES", "ALL SITES", ""]

def is_excluded_contact_name(name, has_name_field=True):
    """Returns True if contact name is empty, zero-only, or placeholder ('none', 'nil', 'non')."""
    if not has_name_field:
        return False
    if name is None:
        return True
    s = str(name).strip().lower()
    if not s:
        return True
    tokens = re.findall(r'[a-z0-9]+', s)
    if not tokens:
        return True
    invalid_words = {"none", "nil", "non", "na", "n"}
    return all(t in invalid_words or set(t) == {"0"} for t in tokens)

def is_invalid_client_verification(record):
    """Returns True if Client Verification Outcome indicates 'invalid', irrespective of ART status."""
    val = record.get("art_verification_outcome")
    if val is None:
        return False
    tokens = re.findall(r'[a-z0-9]+', str(val).strip().lower())
    return "invalid" in tokens

def parse_date(val):
    if not val:
        return None
    s = str(val).strip()
    if len(s) >= 10:
        ds = s[:10]
        if re.match(r'^\d{4}-\d{2}-\d{2}$', ds):
            return ds
        m = re.match(r'^(\d{1,2})[-/](\d{1,2})[-/](\d{4})$', ds)
        if m:
            d, mth, y = m.groups()
            return f"{y}-{int(mth):02d}-{int(d):02d}"
    return None

def get_dpt_age_column(age_val):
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
    except Exception:
        return "25-29.years"

def check_hts_previously_tested(r):
    """
    Evaluates whether an HTS client was previously tested / tested within this year.
    Returns: (is_previously_tested, prev_status)
      is_previously_tested: bool
      prev_status: 'Positive', 'Negative', or None
    """
    ty = str(
        r.get("hts_tested_this_year")
        or r.get("Have You Been Tested for HIV Before Within This Year?")
        or r.get("have_you_been_tested_for_hiv_before_within_this_year")
        or ""
    ).strip().upper()
    
    pt = str(
        r.get("hts_previously_tested")
        or r.get("previously_tested")
        or r.get("Previously Tested")
        or ""
    ).strip().upper()
    
    pr = str(
        r.get("hts_previous_result")
        or r.get("previous_hts_test_result")
        or r.get("Previous HTS Test Result")
        or ""
    ).strip().upper()

    res = str(r.get("hts_result") or "").strip().upper()

    is_prev = False
    status = None

    if ty:
        if "NOT PREVIOUSLY TESTED" in ty or ty in ["NO", "0", "FALSE"]:
            is_prev = False
        elif (
            "PREVIOUSLY TESTED" in ty
            or "YES" in ty
            or "TRUE" in ty
            or "1" in ty
            or "POSITIVE" in ty
            or "NEGATIVE" in ty
        ):
            is_prev = True
            if "POS" in ty:
                status = "Positive"
            elif "NEG" in ty:
                status = "Negative"

    if pt in ["YES", "1", "TRUE"]:
        is_prev = True

    if pr:
        if "POS" in pr:
            is_prev = True
            status = "Positive"
        elif "NEG" in pr:
            is_prev = True
            status = "Negative"

    if is_prev and not status:
        if "POS" in res:
            status = "Positive"
        else:
            status = "Negative"

    return is_prev, status

def get_msf_age_bracket(age_val):
    try:
        a = float(age_val)
        if a < 1: return "1-4"  # MSF National starts 1-4
        if a <= 4: return "1-4"
        if a <= 9: return "5-9"
        if a <= 14: return "10-14"
        if a <= 19: return "15-19"
        if a <= 24: return "20-24"
        if a <= 49: return "25-49"
        return "50+"
    except Exception:
        return "25-49"

def get_pepfar_part1_age_bracket(age_val):
    try:
        a = float(age_val)
        if a < 1: return "1-4"
        if a <= 4: return "1-4"
        if a <= 9: return "5-9"
        if a <= 14: return "10-14"
        if a <= 19: return "15-19"
        if a <= 24: return "20-24"
        if a <= 29: return "25-29"
        if a <= 34: return "30-34"
        if a <= 39: return "35-39"
        if a <= 44: return "40-44"
        if a <= 49: return "45-49"
        return "50+"
    except Exception:
        return "25-29"

def get_pepfar_part2_age_bracket(age_val):
    try:
        a = float(age_val)
        if a < 1: return "1-4"
        if a <= 4: return "1-4"
        if a <= 9: return "5-9"
        if a <= 14: return "10-14"
        if a <= 19: return "15-19"
        if a <= 24: return "20-24"
        if a <= 29: return "25-29"
        if a <= 34: return "30-34"
        if a <= 39: return "35-39"
        if a <= 44: return "40-44"
        if a <= 49: return "45-49"
        if a <= 64: return "50-64"
        return "65+"
    except Exception:
        return "25-29"

def get_art_age_bracket(age_val):
    try:
        a = float(age_val)
        if a < 1: return "<1"
        if a <= 4: return "1-4"
        if a <= 9: return "5-9"
        if a <= 14: return "10-14"
        if a <= 19: return "15-19"
        if a <= 24: return "20-24"
        if a <= 49: return "25-49"
        return "50+"
    except Exception:
        return "25-49"

def get_tb_age_bracket(age_val):
    try:
        a = float(age_val)
        if a < 1: return "<1"
        if a <= 4: return "1-4"
        if a <= 9: return "5-9"
        if a <= 14: return "10-14"
        if a <= 19: return "15-19"
        if a <= 24: return "20-24"
        if a <= 29: return "25-29"
        if a <= 34: return "30-34"
        if a <= 39: return "35-39"
        if a <= 44: return "40-44"
        if a <= 49: return "45-49"
        return "50+"
    except Exception:
        return "25-29"

class DptCalculator:
    @classmethod
    def calculate_hts_dpt(cls, records, facility=None, start_date=None, end_date=None):
        """Calculates the 26 HTS indicators across the 24 Gender x Age brackets (DPT Weekly Tracker)."""
        matrix = {ind: {"Male": {a: 0 for a in DPT_AGE_COLUMNS}, "Female": {a: 0 for a in DPT_AGE_COLUMNS}} for ind in DPT_HTS_ELEMENTS}

        for r in records:
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower():
                    continue

            d_str = parse_date(r.get("hts_date") or r.get("date_of_birth"))
            if start_date and d_str and d_str < start_date: continue
            if end_date and d_str and d_str > end_date: continue

            # Exclude PMTCT and Index tested: PMTCT is strictly for PMTCT; Index is strictly for Index weekly
            ts_check = str(r.get("hts_testing_setting", "")).strip().upper()
            mod_check = str(r.get("hts_modality", "")).strip().upper()
            if (
                "PMTCT" in mod_check
                or "ANC" in ts_check
                or "PMTCT" in ts_check
                or "L&D" in ts_check
                or "POST NATAL" in ts_check
                or "RETESTING" in ts_check
                or "BREAST" in ts_check
                or "INDEX" in mod_check
                or "INDEX" in ts_check
            ):
                continue

            # Exclude previously tested clients from new positive and negative (reported under previously tested/known)
            is_prev, _ = check_hts_previously_tested(r)
            if is_prev:
                continue

            s_raw = str(r.get("sex", "")).upper()
            sex = "Male" if s_raw.startswith("M") else "Female"
            age_col = get_dpt_age_column(r.get("age"))

            m_raw = (str(r.get("hts_testing_setting", "")) + " " + str(r.get("hts_modality", "")) + " " + str(r.get("hts_setting", ""))).lower()
            if "emergency" in m_raw: mod = "Emergency"
            elif "inpatient" in m_raw or "ward" in m_raw: mod = "Inpatient_v22"
            elif "pediatric" in m_raw or "peds" in m_raw: mod = "Pediatrics Clinic"
            elif "sti" in m_raw: mod = "STI Clinic"
            elif "vct" in m_raw: mod = "VCT"
            elif "standalone" in m_raw or "opd" in m_raw: mod = "OPD Testing (Standalone)"
            elif "blood" in m_raw: mod = "Blood bank"
            elif "fp" in m_raw or "family" in m_raw: mod = "FP site"
            elif "ovc" in m_raw: mod = "OVC"
            elif "mobile" in m_raw: mod = "Mobile"
            elif "malnutrition" in m_raw: mod = "Malnutrition_v22"
            elif "community" in m_raw: mod = "Other Community"
            else: mod = "Other PITC"

            res = str(r.get("hts_result", "")).lower()
            is_pos = res.startswith("pos") or "positive" in res

            tst_key = f"DR HTS_TST. {mod}"
            if mod == "STI Clinic": pos_key = "DR HTS_TST_POS. STI Clinic_v22"
            elif mod == "VCT": pos_key = "DR HTS_TST_POS. VCT_v23"
            else: pos_key = f"DR HTS_TST_POS. {mod}"

            if tst_key in matrix: matrix[tst_key][sex][age_col] += 1
            if is_pos and pos_key in matrix: matrix[pos_key][sex][age_col] += 1

        result_rows = []
        for ind_name, data_elem in DPT_HTS_ELEMENTS.items():
            row_data = matrix[ind_name]
            m_counts = row_data["Male"]
            f_counts = row_data["Female"]
            m_total = sum(m_counts.values())
            f_total = sum(f_counts.values())
            result_rows.append({
                "indicator": ind_name,
                "dataElement": data_elem,
                "male": m_counts,
                "male_total": m_total,
                "female": f_counts,
                "female_total": f_total,
                "grand_total": m_total + f_total
            })
        return result_rows

    @classmethod
    def calculate_index_dpt(cls, records, facility=None, start_date=None, end_date=None, radet_records=None, hts_records=None, registry_lookup=None, registry_hts_pos=None):
        """Calculates the 28 Index Testing indicators across 24 Age x Sex brackets (DPT Weekly Tracker)."""
        matrix = {ind: {"Male": {a: 0 for a in DPT_AGE_COLUMNS}, "Female": {a: 0 for a in DPT_AGE_COLUMNS}} for ind in DPT_INDEX_ELEMENTS}

        # Demographics lookup: combine active radet/hts records with persistent registry_lookup
        lookup = dict(registry_lookup or {})
        if radet_records:
            for r in radet_records:
                pid = str(r.get("patient_id") or "").strip()
                code = str(r.get("client_code") or r.get("unique_id") or r.get("hospital_number") or "").strip()
                sex = str(r.get("sex") or "").strip()
                age = r.get("age")
                lp = parse_date(r.get("art_refill_date"))
                info = {"sex": sex, "age": age, "last_pickup": lp}
                if pid: lookup[pid] = info
                if code: lookup[code] = info

        if hts_records:
            for r in hts_records:
                pid = str(r.get("patient_id") or "").strip()
                code = str(r.get("client_code") or "").strip()
                sex = str(r.get("sex") or "").strip()
                age = r.get("age")
                dt = parse_date(r.get("hts_date"))
                res = str(r.get("hts_result") or "").strip().upper()
                if pid and pid not in lookup: lookup[pid] = {"sex": sex, "age": age, "hts_date": dt, "is_pos": "POS" in res}
                if code and code not in lookup: lookup[code] = {"sex": sex, "age": age, "hts_date": dt, "is_pos": "POS" in res}

        # Master index lookup from index report records
        idx_by_pid = {}
        idx_by_code = {}
        for r in (records or []):
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            pid = str(r.get("patient_id") or "").strip()
            code = str(r.get("client_code") or r.get("index_client_code") or "").strip()
            offered = str(r.get("index_offered") or "").strip().upper() in ["YES", "1", "TRUE"]
            accepted = str(r.get("index_accepted") or "").strip().upper() in ["YES", "1", "TRUE"]
            entry = str(r.get("index_entry_point") or r.get("hts_setting") or "").strip()
            dto = parse_date(r.get("index_date_offered") or r.get("index_date_elicited") or r.get("hts_date"))

            info = {"pid": pid, "code": code, "offered": offered, "accepted": accepted, "entry": entry, "dto": dto}
            if pid and pid not in ["nan", "None", ""]:
                if pid not in idx_by_pid: idx_by_pid[pid] = info
                else:
                    if offered: idx_by_pid[pid]["offered"] = True
                    if accepted: idx_by_pid[pid]["accepted"] = True
            if code and code not in ["nan", "None", ""]:
                if code not in idx_by_code: idx_by_code[code] = info
                else:
                    if offered: idx_by_code[code]["offered"] = True
                    if accepted: idx_by_code[code]["accepted"] = True

        combined_clients = {}

        # Stream 1: All Index Report clients active in this reporting period
        for r in (records or []):
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            pid = str(r.get("patient_id") or "").strip()
            code = str(r.get("client_code") or r.get("index_client_code") or "").strip()
            client_key = pid or code
            if not client_key or client_key in ["nan", "None"]: continue

            dto = parse_date(r.get("index_date_offered"))
            dte = parse_date(r.get("index_date_elicited"))
            dtt = parse_date(r.get("index_date_tested") or r.get("hts_date"))

            reg = lookup.get(pid) or lookup.get(code) or {}
            lp = parse_date(reg.get("last_pickup"))

            in_period = False
            if dto and (not start_date or dto >= start_date) and (not end_date or dto <= end_date):
                in_period = True
            elif dte and (not start_date or dte >= start_date) and (not end_date or dte <= end_date):
                in_period = True
            elif dtt and (not start_date or dtt >= start_date) and (not end_date or dtt <= end_date):
                in_period = True
            elif lp and (not start_date or lp >= start_date) and (not end_date or lp <= end_date):
                in_period = True
            elif not start_date and not end_date:
                in_period = True

            if in_period:
                offered = str(r.get("index_offered") or "").strip().upper() in ["YES", "1", "TRUE"]
                accepted = str(r.get("index_accepted") or "").strip().upper() in ["YES", "1", "TRUE"]
                entry = str(r.get("index_entry_point") or r.get("hts_setting") or "").strip()
                is_comm = "COMMUNITY" in entry.upper() or "OUTREACH" in entry.upper() or "MOBILE" in entry.upper()
                setting = "Community" if is_comm else "Facility"

                sex_raw = str(reg.get("sex") or "").strip().upper()
                sex = "Male" if sex_raw.startswith("M") else "Female"
                age = reg.get("age") or 30

                if client_key not in combined_clients:
                    combined_clients[client_key] = {
                        "pid": pid, "code": code, "sex": sex, "age": age,
                        "setting": setting, "offered": offered, "accepted": accepted
                    }
                else:
                    if offered: combined_clients[client_key]["offered"] = True
                    if accepted: combined_clients[client_key]["accepted"] = True

        # Stream 2: HTS Positives in period
        hts_source = hts_records if hts_records else (registry_hts_pos or [])
        for r in hts_source:
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            res = str(r.get("hts_result") or "POS").strip().upper()
            dt = parse_date(r.get("hts_date") or r.get("date"))
            if "POS" in res:
                in_window = True
                if dt:
                    if start_date and dt < start_date: in_window = False
                    if end_date and dt > end_date: in_window = False
                elif start_date or end_date:
                    in_window = False

                if in_window:
                    pid = str(r.get("patient_id") or r.get("pid") or "").strip()
                    code = str(r.get("client_code") or r.get("code") or "").strip()
                    client_key = pid or code
                    if client_key and client_key not in combined_clients and client_key not in ["nan", "None"]:
                        sex_raw = str(r.get("sex") or "").strip().upper()
                        sex = "Male" if sex_raw.startswith("M") else "Female"
                        age = r.get("age") or 30
                        setting = str(r.get("hts_setting") or "")
                        is_comm = "COMMUNITY" in setting.upper() or "OUTREACH" in setting.upper()
                        combined_clients[client_key] = {
                            "pid": pid, "code": code, "sex": sex, "age": age,
                            "setting": "Community" if is_comm else "Facility", "offered": True, "accepted": True
                        }

        # Stream 3: RADET Pickups in period
        if radet_records:
            for r in radet_records:
                if should_filter_facility(facility):
                    fac = r.get("facility")
                    if fac and facility.lower() not in str(fac).lower(): continue

                lp = parse_date(r.get("art_refill_date"))
                if lp and (not start_date or lp >= start_date) and (not end_date or lp <= end_date):
                    pid = str(r.get("patient_id") or "").strip()
                    code = str(r.get("client_code") or r.get("unique_id") or r.get("hospital_number") or "").strip()
                    client_key = pid or code
                    if (client_key in idx_by_pid or client_key in idx_by_code) and client_key not in combined_clients:
                        sex_raw = str(r.get("sex") or "").strip().upper()
                        sex = "Male" if sex_raw.startswith("M") else "Female"
                        age = r.get("age") or 30
                        idx_info = idx_by_pid.get(pid) or idx_by_code.get(code) or {}
                        combined_clients[client_key] = {
                            "pid": pid, "code": code, "sex": sex, "age": age,
                            "setting": "Facility", "offered": idx_info.get("offered", True),
                            "accepted": idx_info.get("accepted", True)
                        }

        # 1. Populate Offered & Accepted in matrix
        for c in combined_clients.values():
            pfx = f"DR {c['setting']} Index"
            sex = c["sex"]
            age_col = get_dpt_age_column(c["age"])

            if c["offered"]:
                k_off = f"{pfx} - Index cases offered Index Counselling & Testing (ICT)_v22"
                if k_off in matrix: matrix[k_off][sex][age_col] += 1

            if c["accepted"]:
                k_acc = f"{pfx} - Index cases accepted Index Counselling & Testing (ICT)_v22"
                if k_acc in matrix: matrix[k_acc][sex][age_col] += 1

        # 2. Populate Contacts in matrix (from index records)
        for r in (records or []):
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            cid = str(r.get("index_contact_id") or "").strip()
            if not cid or cid in ["nan", "None"]:
                continue

            c_sex_str = str(r.get("contact_sex") or r.get("sex") or "").strip().upper()
            contact_sex = "Male" if c_sex_str.startswith("M") else "Female"
            contact_age = r.get("contact_age") or r.get("age") or 0
            age_col = get_dpt_age_column(contact_age)

            try: ca_num = float(contact_age)
            except: ca_num = 25.0

            is_child = ca_num < 15
            target_group = "Biological children" if is_child else "partner"
            target_group_title = "Biological children" if is_child else "Partners"

            entry_raw = (str(r.get("index_entry_point") or "") + " " + str(r.get("hts_setting") or "")).strip().upper()
            setting = "Community" if ("COMMUNITY" in entry_raw or "OUTREACH" in entry_raw) else "Facility"
            pfx = f"DR {setting} Index"

            # Elicited
            dte = parse_date(r.get("index_date_elicited") or r.get("index_date_offered") or r.get("hts_date"))
            in_elicit = False
            if dte and (not start_date or dte >= start_date) and (not end_date or dte <= end_date):
                in_elicit = True
            elif not start_date and not end_date:
                in_elicit = True

            if in_elicit and not is_excluded_contact_name(r.get("index_contact_name"), "index_contact_name" in r):
                if is_child:
                    k_el = f"{pfx} - Number of contacts (Biological children) enumerated_v22"
                else:
                    k_el = f"{pfx} - Number of contacts (Partners) elicited_v22"
                if k_el in matrix: matrix[k_el][contact_sex][age_col] += 1

                kp = str(r.get("index_known_pos") or "").strip().upper()
                if kp in ["YES", "1", "POS", "POSITIVE"]:
                    k_kp = f"{pfx} - Contacts identified as known positive ({target_group})"
                    if k_kp in matrix: matrix[k_kp][contact_sex][age_col] += 1

            # Tested
            dth = parse_date(r.get("index_date_tested") or r.get("hts_date") or r.get("index_date_elicited"))
            in_hts = False
            if dth and (not start_date or dth >= start_date) and (not end_date or dth <= end_date):
                in_hts = True
            elif not start_date and not end_date:
                in_hts = True

            if in_hts:
                res = str(r.get("index_result") or r.get("hts_result") or "").strip().upper()
                link_val = r.get("index_linked")
                linked = bool(link_val and str(link_val).strip() and str(link_val) not in ["nan", "None"])

                if "POS" in res:
                    k_pos = f"{pfx} - Contacts tested: New positive ({target_group})"
                    if k_pos in matrix: matrix[k_pos][contact_sex][age_col] += 1
                    if linked:
                        k_link = f"{pfx} - Number of HIV-positive {target_group_title.lower()} who were successfully enrolled in HIV care and treatment_v22"
                        if k_link in matrix: matrix[k_link][contact_sex][age_col] += 1
                elif "NEG" in res:
                    k_neg = f"{pfx} - Contacts tested: New negative ({target_group})"
                    if k_neg in matrix: matrix[k_neg][contact_sex][age_col] += 1
                elif "DOC" in res or "PREV" in res:
                    k_dn = f"{pfx} - Contacts identified as known negative ({target_group})"
                    if k_dn in matrix: matrix[k_dn][contact_sex][age_col] += 1

        result_rows = []
        for ind_name, data_elem in DPT_INDEX_ELEMENTS.items():
            row_data = matrix[ind_name]
            m_counts = row_data["Male"]
            f_counts = row_data["Female"]
            m_total = sum(m_counts.values())
            f_total = sum(f_counts.values())
            result_rows.append({
                "indicator": ind_name,
                "dataElement": data_elem,
                "male": m_counts,
                "male_total": m_total,
                "female": f_counts,
                "female_total": f_total,
                "grand_total": m_total + f_total
            })
        return result_rows

    @classmethod
    def calculate_hts_msf(cls, records, facility=None, start_date=None, end_date=None):
        """
        Calculates the National Monthly Summary Form (MSF) HTS tables matching Desktop/GOLDER (HTS.pdf & hts mapping.png).
        Generates all 3 tables: National HTS MSF, PEPFAR Addendum Part 1, and PEPFAR Addendum Part 2.
        """
        # Table 1: National HTS MSF
        nat_cols = ["Inpatient M", "Inpatient F", "CT M", "CT F", "Outpatient M", "Outpatient F", "Others M", "Others F", "Pregnant Woman", "Others M (Comm)", "Others F (Comm)"]
        nat_neg = {age: {c: 0 for c in nat_cols} for age in MSF_AGE_ROWS}
        nat_pos = {age: {c: 0 for c in nat_cols} for age in MSF_AGE_ROWS}

        # Table 2: PEPFAR Part 1 (11 finer age bands matching DHIS2 QZo4tJkVN0d)
        p1_age_rows = ["1-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50+"]
        p1_cols = [
            "In-Patient M", "In-Patient F", "CT- Site M", "CT- Site F", "TB Site M", "TB Site F",
            "FP Site M", "FP Site F", "STI Site M", "STI Site F", "Stand alone M", "Stand alone F",
            "Other Community M", "Other Community F", "Outreach M", "Outreach F"
        ]
        p1_neg = {age: {c: 0 for c in p1_cols} for age in p1_age_rows}
        p1_pos = {age: {c: 0 for c in p1_cols} for age in p1_age_rows}

        # Table 3: PEPFAR Part 2 (12 finer age bands matching DHIS2 dTyWUKuhIvh)
        p2_age_rows = ["1-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-64", "65+"]
        p2_cols = [
            "Pediatric M", "Pediatric F", "Malnutrition M", "Malnutrition F", "Blood bank M", "Blood bank F",
            "Emergency M", "Emergency F", "Facility Index M", "Facility Index F", "Community Index M", "Community Index F",
            "OVC M", "OVC F"
        ]
        p2_neg = {age: {c: 0 for c in p2_cols} for age in p2_age_rows}
        p2_pos = {age: {c: 0 for c in p2_cols} for age in p2_age_rows}

        early_detection_kit = 0
        acute_hiv = 0
        recency_recent = 0
        recency_longterm = 0
        index_offered_m = 0
        index_offered_f = 0
        prev_tested_pos_count = 0
        prev_tested_neg_count = 0

        high_risk_neg = {"MSM": 0, "PWID M": 0, "PWID F": 0, "Sex Worker M": 0, "Sex Worker F": 0, "PPOCS M": 0, "PPOCS F": 0, "AGYW": 0}
        high_risk_pos = {"MSM": 0, "PWID M": 0, "PWID F": 0, "Sex Worker M": 0, "Sex Worker F": 0, "PPOCS M": 0, "PPOCS F": 0, "AGYW": 0}

        contacts_neg = {"Biological M": 0, "Biological F": 0, "Partner M": 0, "Partner F": 0, "Social M": 0, "Social F": 0}
        contacts_pos = {"Biological M": 0, "Biological F": 0, "Partner M": 0, "Partner F": 0, "Social M": 0, "Social F": 0}

        hivst_dist = {
            "Facility": {"Self": 0, "Partner": 0, "Caregiver": 0, "Social Network": 0, "Total": 0},
            "Community": {"Self": 0, "Partner": 0, "Caregiver": 0, "Social Network": 0, "Total": 0},
            "Private Sector": {"Self": 0, "Partner": 0, "Caregiver": 0, "Social Network": 0, "Total": 0}
        }
        hivst_reactive = {"lt15": 0, "ge15": 0, "total": 0}
        hivst_linked = {
            "Negative": {"lt15": 0, "ge15": 0, "total": 0},
            "Positive": {"lt15": 0, "ge15": 0, "total": 0}
        }

        for r in records:
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            d_str = parse_date(r.get("hts_date") or r.get("date_of_birth"))
            if start_date and d_str and d_str < start_date: continue
            if end_date and d_str and d_str > end_date: continue

            res = str(r.get("hts_result", "")).lower()
            is_pos = res.startswith("pos") or "positive" in res
            is_neg = "neg" in res or res.startswith("neg")
            if not is_pos and not is_neg: continue

            s_raw = str(r.get("sex", "")).upper()
            is_male = s_raw.startswith("M")
            sex_suffix = "M" if is_male else "F"

            age_val = r.get("age")
            age_nat = get_msf_age_bracket(age_val)
            age_p1 = get_pepfar_part1_age_bracket(age_val)
            age_p2 = get_pepfar_part2_age_bracket(age_val)

            setting = str(r.get("hts_setting", "")).strip().upper()
            ts = str(r.get("hts_testing_setting", "")).strip().upper()
            mod = str(r.get("hts_modality", "")).strip().upper()
            preg = str(r.get("pmtct_pregnancy_status", "")).strip().upper()

            # Exclude PMTCT tested: PMTCT tested is strictly for PMTCT, leave PMTCT tested out of HTS
            if (
                "ANC" in ts
                or "PMTCT" in mod
                or "PMTCT" in ts
                or "L&D" in ts
                or "POST NATAL" in ts
                or "RETESTING" in ts
                or "BREAST" in ts
            ):
                continue

            # Exclude previously tested clients from new positive and negative
            is_prev, prev_st = check_hts_previously_tested(r)
            if is_prev:
                if prev_st == "Positive" or is_pos:
                    prev_tested_pos_count += 1
                else:
                    prev_tested_neg_count += 1
                continue

            target_nat = nat_pos if is_pos else nat_neg
            target_p1 = p1_pos if is_pos else p1_neg
            target_p2 = p2_pos if is_pos else p2_neg

            # --- 1. National HTS MSF Mapping (matching Desktop/GOLDER/hts mapping.png) ---
            if setting == "COMMUNITY" or "OUTREACH" in ts or "OVC" in ts or "MOBILE" in mod or "COMMUNITY" in ts:
                if not is_male and ("PREGNANT" in preg or "BREAST" in preg):
                    target_nat[age_nat]["Pregnant Woman"] += 1
                else:
                    target_nat[age_nat][f"Others {sex_suffix} (Comm)"] += 1
            elif "WARD" in ts or "INPATIENT" in ts:
                target_nat[age_nat][f"Inpatient {sex_suffix}"] += 1
            elif ts == "CT" or "VCT" in mod or "VCT" in ts:
                target_nat[age_nat][f"CT {sex_suffix}"] += 1
            elif "STANDALONE" in ts or "OPD" in ts:
                target_nat[age_nat][f"Outpatient {sex_suffix}"] += 1
            else:
                # Facility Others: STI, FP, Pediatric, Malnutrition, Blood bank, Facility Index, Emergency, TB, Others facility
                target_nat[age_nat][f"Others {sex_suffix}"] += 1

            # --- 2. PEPFAR Part 1 vs Part 2 Mapping (strictly partitioned per hts mapping.png) ---
            is_part2 = False
            if "PEDIATRIC" in ts or "PEDIATRIC" in mod:
                target_p2[age_p2][f"Pediatric {sex_suffix}"] += 1
                is_part2 = True
            elif "MALNUTRITION" in ts:
                target_p2[age_p2][f"Malnutrition {sex_suffix}"] += 1
                is_part2 = True
            elif "BLOOD" in ts:
                target_p2[age_p2][f"Blood bank {sex_suffix}"] += 1
                is_part2 = True
            elif "EMERGENCY" in ts:
                target_p2[age_p2][f"Emergency {sex_suffix}"] += 1
                is_part2 = True
            elif "INDEX" in ts or "INDEX" in mod:
                if setting == "COMMUNITY" or "COMMUNITY" in ts:
                    target_p2[age_p2][f"Community Index {sex_suffix}"] += 1
                else:
                    target_p2[age_p2][f"Facility Index {sex_suffix}"] += 1
                is_part2 = True
            elif "OVC" in ts:
                target_p2[age_p2][f"OVC {sex_suffix}"] += 1
                is_part2 = True

            if not is_part2:
                # Belongs to Part 1
                if "WARD" in ts or "INPATIENT" in ts:
                    target_p1[age_p1][f"In-Patient {sex_suffix}"] += 1
                elif ts == "CT" or "VCT" in mod or "VCT" in ts:
                    target_p1[age_p1][f"CT- Site {sex_suffix}"] += 1
                elif "TB" in ts:
                    target_p1[age_p1][f"TB Site {sex_suffix}"] += 1
                elif "FP" in ts:
                    target_p1[age_p1][f"FP Site {sex_suffix}"] += 1
                elif "STI" in ts:
                    target_p1[age_p1][f"STI Site {sex_suffix}"] += 1
                elif "OUTREACH" in ts or "MOBILE" in mod:
                    target_p1[age_p1][f"Outreach {sex_suffix}"] += 1
                elif setting == "COMMUNITY" or "COMMUNITY" in ts:
                    target_p1[age_p1][f"Other Community {sex_suffix}"] += 1
                else:
                    # Stand alone (Standalone HTS, and general facility Others)
                    target_p1[age_p1][f"Stand alone {sex_suffix}"] += 1

            if is_pos:
                rec_val = str(r.get("recency_result") or "").lower()
                if "recent" in rec_val: recency_recent += 1
                elif "long" in rec_val: recency_longterm += 1
                if is_male: index_offered_m += 1
                else: index_offered_f += 1

                rel = str(r.get("index_relationship", "")).lower()
                c_dict = contacts_pos
                if "bio" in rel or "child" in rel or "parent" in rel:
                    c_dict[f"Biological {sex_suffix}"] += 1
                elif "partner" in rel or "spouse" in rel or "sexual" in rel:
                    c_dict[f"Partner {sex_suffix}"] += 1
                elif rel:
                    c_dict[f"Social {sex_suffix}"] += 1
            else:
                rel = str(r.get("index_relationship", "")).lower()
                c_dict = contacts_neg
                if "bio" in rel or "child" in rel or "parent" in rel:
                    c_dict[f"Biological {sex_suffix}"] += 1
                elif "partner" in rel or "spouse" in rel or "sexual" in rel:
                    c_dict[f"Partner {sex_suffix}"] += 1
                elif rel:
                    c_dict[f"Social {sex_suffix}"] += 1

        def format_grid(data_dict, cols_list, row_labels, title):
            rows = []
            col_totals = {c: 0 for c in cols_list}
            for age in row_labels:
                vals = data_dict[age]
                row_tot = sum(vals.values())
                for c in cols_list: col_totals[c] += vals[c]
                rows.append({"age_group": age, "values": vals, "total": row_tot})
            rows.append({"age_group": "Total", "values": col_totals, "total": sum(col_totals.values())})
            return {"title": title, "rows": rows}

        nat_res = {
            "columns": nat_cols,
            "negative_section": format_grid(nat_neg, nat_cols, MSF_AGE_ROWS, "Number of People who tested HIV negative and received results"),
            "positive_section": format_grid(nat_pos, nat_cols, MSF_AGE_ROWS, "Number of people who tested HIV positive and received their results")
        }
        p1_res = {
            "columns": p1_cols,
            "negative_section": format_grid(p1_neg, p1_cols, p1_age_rows, "HTS MSF Addendum (PEPFAR Part 1) - Negative Results"),
            "positive_section": format_grid(p1_pos, p1_cols, p1_age_rows, "HTS MSF Addendum (PEPFAR Part 1) - Positive Results")
        }
        p2_res = {
            "columns": p2_cols,
            "negative_section": format_grid(p2_neg, p2_cols, p2_age_rows, "HTS MSF Addendum (PEPFAR Part 2) - Negative Results"),
            "positive_section": format_grid(p2_pos, p2_cols, p2_age_rows, "HTS MSF Addendum (PEPFAR Part 2) - Positive Results")
        }

        return {
            "columns": nat_cols,
            "negative_section": nat_res["negative_section"],
            "positive_section": nat_res["positive_section"],
            "national_hts": nat_res,
            "pepfar_part1": p1_res,
            "pepfar_part2": p2_res,
            "summary": {
                "previously_tested_positive": prev_tested_pos_count,
                "previously_tested_negative": prev_tested_neg_count,
                "previously_tested_total": prev_tested_pos_count + prev_tested_neg_count,
                "early_detection_kit": early_detection_kit,
                "acute_hiv": acute_hiv,
                "recency_recent": recency_recent,
                "recency_longterm": recency_longterm,
                "index_offered_male": index_offered_m,
                "index_offered_female": index_offered_f,
                "index_offered_total": index_offered_m + index_offered_f,
                "high_risk_negative": high_risk_neg,
                "high_risk_positive": high_risk_pos,
                "contacts_negative": contacts_neg,
                "contacts_positive": contacts_pos,
                "hivst_distribution": hivst_dist,
                "hivst_reactive": hivst_reactive,
                "hivst_linked": hivst_linked
            }
        }

    @classmethod
    def calculate_pmtct_weekly(cls, records, facility=None, start_date=None, end_date=None):
        """Calculates PMTCT Weekly Tracker tables matching PMTCT WEEKLY.pdf."""
        t1_cols = ["10-14.years", "15-19.years", "20-24.years", "25-29.years", "30-34.years", "35-39.years", "40-44.years", "45-49.years", "50+.years"]
        t2_cols = ["10-14.years", "15-19.years", "20-24.years", "25-29.years", "30-34.years", "35-39.years", "40-44.years", "45-49.years", "50-54.years", "55-59.years", "60-64.years", "65+.years"]

        t1_indicators = [
            "DR PMTCT_STAT_D. ANC 1 only",
            "DR PMTCT_STAT_N. ANC 1 only_New Negative",
            "DR PMTCT_STAT_N. ANC 1 only_New Positive",
            "DR PMTCT_STAT_N. ANC 1 only_Known Positive",
            "DR PMTCT_Post ANC1 (L&D)_New Negative",
            "DR PMTCT_Post ANC1 (L&D)_New Positive",
            "DR PMTCT_Post ANC1 (L&D)_Known Positive",
            "DR PMTCT_Post ANC1 (Breastfeeding)_New Negative",
            "DR PMTCT_Post ANC1 (Breastfeeding)_New Positive",
            "DR PMTCT_Post ANC1 (Breastfeeding)_Known Positive",
            "DR Number of pregnant women retested after initial HIV negative test",
            "DR Retested who seroconverted to HIV positive after initial HIV negative test",
            "DR Number of Pregnant women referred to a Hub facility for treatment"
        ]

        t2_indicators = [
            "DR Number of HIV positive pregnant women newly started on ART during ANC <36wks of pregnancy",
            "DR Number of HIV positive pregnant women newly started on ART during ANC >36wks of pregnancy",
            "DR No. of HIV+ pregnant women already on ART prior to this pregnancy",
            "DR Number of positive pregnant women receiving ANC in another facility"
        ]

        grid_t1 = {ind: {c: 0 for c in t1_cols} for ind in t1_indicators}
        grid_t2 = {ind: {c: 0 for c in t2_cols} for ind in t2_indicators}

        def get_t1_age(age_val):
            try:
                a = float(age_val)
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

        def get_t2_age(age_val):
            try:
                a = float(age_val)
                if a <= 14: return "10-14.years"
                if a <= 19: return "15-19.years"
                if a <= 24: return "20-24.years"
                if a <= 29: return "25-29.years"
                if a <= 34: return "30-34.years"
                if a <= 39: return "35-39.years"
                if a <= 44: return "40-44.years"
                if a <= 49: return "45-49.years"
                if a <= 54: return "50-54.years"
                if a <= 59: return "55-59.years"
                if a <= 64: return "60-64.years"
                return "65+.years"
            except:
                return "25-29.years"

        for r in records:
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            dt = parse_date(r.get("pmtct_date"))
            if dt and start_date and dt < start_date: continue
            if dt and end_date and dt > end_date: continue

            age_t1 = get_t1_age(r.get("age"))
            age_t2 = get_t2_age(r.get("age"))

            entry = str(r.get("pmtct_entry", "")).upper()
            mod = str(r.get("pmtct_modality", "")).upper()
            res = str(r.get("pmtct_result", "")).upper()
            prev = str(r.get("pmtct_prev_pos", "")).upper()
            is_prev_pos = "POS" in prev or prev in ["YES", "1"]
            is_new_pos = "POS" in res and not is_prev_pos
            is_new_neg = "NEG" in res and not is_prev_pos

            # ANC 1
            if "ANC1" in mod or "ANC" in entry or mod == "":
                grid_t1["DR PMTCT_STAT_D. ANC 1 only"][age_t1] += 1
                if is_new_neg: grid_t1["DR PMTCT_STAT_N. ANC 1 only_New Negative"][age_t1] += 1
                elif is_new_pos: grid_t1["DR PMTCT_STAT_N. ANC 1 only_New Positive"][age_t1] += 1
                elif is_prev_pos: grid_t1["DR PMTCT_STAT_N. ANC 1 only_Known Positive"][age_t1] += 1
            elif "L&D" in mod or "DELIVERY" in mod or "LABOUR" in entry:
                if is_new_neg: grid_t1["DR PMTCT_Post ANC1 (L&D)_New Negative"][age_t1] += 1
                elif is_new_pos: grid_t1["DR PMTCT_Post ANC1 (L&D)_New Positive"][age_t1] += 1
                elif is_prev_pos: grid_t1["DR PMTCT_Post ANC1 (L&D)_Known Positive"][age_t1] += 1
            elif "BREAST" in mod or "PNC" in entry or "POSTNATAL" in entry:
                if is_new_neg: grid_t1["DR PMTCT_Post ANC1 (Breastfeeding)_New Negative"][age_t1] += 1
                elif is_new_pos: grid_t1["DR PMTCT_Post ANC1 (Breastfeeding)_New Positive"][age_t1] += 1
                elif is_prev_pos: grid_t1["DR PMTCT_Post ANC1 (Breastfeeding)_Known Positive"][age_t1] += 1

            # Maternal ART (Table 2)
            art_status = str(r.get("pmtct_maternal_art", "")).upper()
            if is_new_pos or is_prev_pos:
                if "<36" in art_status or "NEW" in art_status:
                    grid_t2["DR Number of HIV positive pregnant women newly started on ART during ANC <36wks of pregnancy"][age_t2] += 1
                elif ">36" in art_status:
                    grid_t2["DR Number of HIV positive pregnant women newly started on ART during ANC >36wks of pregnancy"][age_t2] += 1
                elif is_prev_pos or "ALREADY" in art_status:
                    grid_t2["DR No. of HIV+ pregnant women already on ART prior to this pregnancy"][age_t2] += 1

        rows_t1 = [{"indicator": ind, "values": grid_t1[ind], "total": sum(grid_t1[ind].values())} for ind in t1_indicators]
        rows_t2 = [{"indicator": ind, "values": grid_t2[ind], "total": sum(grid_t2[ind].values())} for ind in t2_indicators]

        return {
            "table1": {"columns": t1_cols, "rows": rows_t1},
            "table2": {"columns": t2_cols, "rows": rows_t2}
        }

    @classmethod
    def calculate_hei_weekly(cls, records, facility=None, start_date=None, end_date=None):
        """Calculates Child HEI Weekly Tracker tables matching HEI WEEKLY.pdf."""
        counts = {
            "DR Number of HIV Exposed Infants (HEI) born to HIV+ Women (Live births)": 0,
            "DR Number of Infants born to HIV+ women whose blood samples were taken for DNA PCR test_<=72hours": 0,
            "DR Number of Infants born to HIV+ women whose blood samples were taken for DNA PCR test_>72hrs - <2months": 0,
            "DR Number of Infants born to HIV+ women whose blood samples were taken for DNA PCR test_2 - 12months": 0,
            "DR No. of HIV PCR results received for babies DNA PCR_Positive_<=72hours": 0,
            "DR No. of HIV PCR results received for babies DNA PCR_Positive_>72hrs - <2months": 0,
            "DR No. of HIV PCR results received for babies DNA PCR_Positive_2 - 12months": 0,
            "DR Number of HIV PCR results received for babies whose samples were taken for DNA PCR_Negative_<=72 hrs": 0,
            "DR Number of HIV PCR results received for babies whose samples were taken for DNA PCR_Negative_>72 hrs - <2 Months": 0,
            "DR Number of HIV PCR results received for babies whose samples were taken for DNA PCR_Negative_2 -12 Months": 0,
            "DR No. of HIV exposed infants with 2nd or more virologic test sample sent_<=72 hrs": 0,
            "DR No. of HIV exposed infants with 2nd or more virologic test sample sent_>72 hrs-<2 Months": 0,
            "DR No. of HIV exposed infants with 2nd or more virologic test sample sent 2-12Months": 0,
            "DR No. of HEI positive infants linked to care_v22_<=72hours": 0,
            "DR No. of HEI positive infants linked to care_v22_>72hrs - <2months": 0,
            "DR No. of HEI positive infants linked to care_v22_2 - 12months": 0,
        }

        arv_disag = {
            "DR Number of HIV-exposed infants born to HIV+ women who received ARV prophylaxis within 72 hrs of delivery": {"Male": 0, "Female": 0, "Total": 0},
            "DR Number of HIV-exposed infants born to HIV+ women who received ARV prophylaxis >72 hrs of delivery": {"Male": 0, "Female": 0, "Total": 0}
        }

        for r in records:
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            dt = parse_date(r.get("hei_delivery_date")) or parse_date(r.get("hei_pcr_date"))
            if dt and start_date and dt < start_date: continue
            if dt and end_date and dt > end_date: continue

            counts["DR Number of HIV Exposed Infants (HEI) born to HIV+ Women (Live births)"] += 1
            sex = "Male" if str(r.get("sex", "")).upper().startswith("M") else "Female"

            arv = str(r.get("hei_arv_proph", "")).upper()
            if "72" in arv or "WITHIN" in arv or arv in ["YES", "1"]:
                k = "DR Number of HIV-exposed infants born to HIV+ women who received ARV prophylaxis within 72 hrs of delivery"
                arv_disag[k][sex] += 1
                arv_disag[k]["Total"] += 1
            elif ">72" in arv or "AFTER" in arv:
                k = "DR Number of HIV-exposed infants born to HIV+ women who received ARV prophylaxis >72 hrs of delivery"
                arv_disag[k][sex] += 1
                arv_disag[k]["Total"] += 1

            pcr_res = str(r.get("hei_pcr_result", "")).upper()
            pcr_date = parse_date(r.get("hei_pcr_date"))
            deliv_date = parse_date(r.get("hei_delivery_date"))

            # Calculate infant age at PCR
            days = 30
            if pcr_date and deliv_date:
                try:
                    d1 = datetime.strptime(deliv_date, "%Y-%m-%d")
                    d2 = datetime.strptime(pcr_date, "%Y-%m-%d")
                    days = max(0, (d2 - d1).days)
                except Exception:
                    pass

            if days <= 3:
                counts["DR Number of Infants born to HIV+ women whose blood samples were taken for DNA PCR test_<=72hours"] += 1
                if "POS" in pcr_res:
                    counts["DR No. of HIV PCR results received for babies DNA PCR_Positive_<=72hours"] += 1
                    counts["DR No. of HEI positive infants linked to care_v22_<=72hours"] += 1
                elif "NEG" in pcr_res:
                    counts["DR Number of HIV PCR results received for babies whose samples were taken for DNA PCR_Negative_<=72 hrs"] += 1
            elif days <= 60:
                counts["DR Number of Infants born to HIV+ women whose blood samples were taken for DNA PCR test_>72hrs - <2months"] += 1
                if "POS" in pcr_res:
                    counts["DR No. of HIV PCR results received for babies DNA PCR_Positive_>72hrs - <2months"] += 1
                    counts["DR No. of HEI positive infants linked to care_v22_>72hrs - <2months"] += 1
                elif "NEG" in pcr_res:
                    counts["DR Number of HIV PCR results received for babies whose samples were taken for DNA PCR_Negative_>72 hrs - <2 Months"] += 1
            else:
                counts["DR Number of Infants born to HIV+ women whose blood samples were taken for DNA PCR test_2 - 12months"] += 1
                if "POS" in pcr_res:
                    counts["DR No. of HIV PCR results received for babies DNA PCR_Positive_2 - 12months"] += 1
                    counts["DR No. of HEI positive infants linked to care_v22_2 - 12months"] += 1
                elif "NEG" in pcr_res:
                    counts["DR Number of HIV PCR results received for babies whose samples were taken for DNA PCR_Negative_2 -12 Months"] += 1

        single_list = [{"label": k, "value": v} for k, v in counts.items()]
        disag_list = [{"label": k, "male": v["Male"], "female": v["Female"], "total": v["Total"]} for k, v in arv_disag.items()]
        return {"single_values": single_list, "disaggregated": disag_list}

    @classmethod
    def calculate_pmtct_msf(cls, records, facility=None, start_date=None, end_date=None, hei_records=None, radet_records=None):
        """
        Calculates the complete National PMTCT Monthly Summary Form v25
        and PEPFAR PMTCT Addendum matching pmtct.pdf (pages 1-4) and DHIS schema A7PWc1d17jv.
        """
        def parse_date(val):
            if not val:
                return None
            if isinstance(val, (datetime, date)):
                return val.strftime("%Y-%m-%d")
            s = str(val).strip()
            m = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})", s)
            if m:
                return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
            m2 = re.match(r"^(\d{1,2})[-/](\d{1,2})[-/](\d{4})", s)
            if m2:
                return f"{int(m2.group(3)):04d}-{int(m2.group(2)):02d}-{int(m2.group(1)):02d}"
            return None

        def facility_matches(rec_fac):
            if not facility or facility == "All Facilities":
                return True
            if not rec_fac:
                return False
            f1 = str(rec_fac).lower().strip()
            f2 = str(facility).lower().strip()
            return f1 == f2 or f2 in f1 or f1 in f2

        def get_age_nat(age_val):
            try:
                a = float(age_val)
                return "<15" if a < 15 else ">=15"
            except:
                return ">=15"

        pepfar_age_cols = ["<10", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50+"]
        def get_age_pepfar(age_val):
            try:
                a = float(age_val)
                if a < 10: return "<10"
                elif a <= 14: return "10-14"
                elif a <= 19: return "15-19"
                elif a <= 24: return "20-24"
                elif a <= 29: return "25-29"
                elif a <= 34: return "30-34"
                elif a <= 39: return "35-39"
                elif a <= 44: return "40-44"
                elif a <= 49: return "45-49"
                else: return "50+"
            except:
                return "25-29"

        # ---------------- NATIONAL PMTCT MSF (Pages 1 & 2) ----------------
        nat_anc = {"<15": 0, ">=15": 0, "Total": 0}

        entry_points_nat = ["ANC", "L&D", "Breastfeeding"]
        nat_services = {
            "HIV": {
                "Known Positive at entry": {ep: {"<15": 0, ">=15": 0, "Total": 0} for ep in entry_points_nat},
                "Newly tested Positive": {ep: {"<15": 0, ">=15": 0, "Total": 0} for ep in entry_points_nat},
                "Newly tested Negative": {ep: {"<15": 0, ">=15": 0, "Total": 0} for ep in entry_points_nat},
            },
            "SYPHILIS": {
                "Newly tested Positive": {ep: {"<15": 0, ">=15": 0, "Total": 0} for ep in entry_points_nat},
                "Newly tested Negative": {ep: {"<15": 0, ">=15": 0, "Total": 0} for ep in entry_points_nat},
            },
            "HEPATITIS B": {
                "Known Positive at entry": {ep: {"<15": 0, ">=15": 0, "Total": 0} for ep in entry_points_nat},
                "Newly tested Positive": {ep: {"<15": 0, ">=15": 0, "Total": 0} for ep in entry_points_nat},
                "Newly tested Negative": {ep: {"<15": 0, ">=15": 0, "Total": 0} for ep in entry_points_nat},
            }
        }

        nat_early = {
            "tested_early": {"<15": 0, ">=15": 0, "Total": 0},
            "acute_infection": {"<15": 0, ">=15": 0, "Total": 0},
            "spoke_confirmed_pos": 0
        }

        nat_retesting = {
            "Seroconverted": {ep: {"<15": 0, ">=15": 0, "Total": 0} for ep in entry_points_nat},
            "Remained Negative": {ep: {"<15": 0, ">=15": 0, "Total": 0} for ep in entry_points_nat}
        }

        nat_prep = {"Pregnant": 0, "Breastfeeding": 0, "Total": 0}

        maternal_art_timings = [
            "Prior on ART",
            "Initiated <36 weeks GA",
            "Initiated >=36 weeks GA",
            "Initiated at L&D",
            "Initiated during Breastfeeding"
        ]
        nat_maternal_art = {t: {"<15": 0, ">=15": 0, "Total": 0} for t in maternal_art_timings}

        nat_syphilis_treated = {"<15": 0, ">=15": 0, "Total": 0}

        nat_hbv_prophylaxis = {
            "Prior on HBV Prophylaxis/Treatment": {"<15": 0, ">=15": 0, "Total": 0},
            "New on Prophylaxis": {"<15": 0, ">=15": 0, "Total": 0}
        }

        nat_virologic = {
            "Pregnancy <32 weeks": {"Suppressed": 0, "Unsuppressed": 0, "Total": 0},
            "Pregnancy (32-36 weeks)": {"Suppressed": 0, "Unsuppressed": 0, "Total": 0},
            "Breastfeeding": {"Suppressed": 0, "Unsuppressed": 0, "Total": 0}
        }

        nat_delivery = {
            "Booked": {"Livebirth": 0, "Stillbirth": 0, "Total": 0},
            "Unbooked": {"Livebirth": 0, "Stillbirth": 0, "Total": 0},
            "Total": {"Livebirth": 0, "Stillbirth": 0, "Total": 0}
        }

        nat_child_prophylaxis = {
            "<=72 hours": {"Single Regimen": 0, "Dual Regimen": 0, "Triple Regimen": 0, "Total": 0},
            ">72 hours": {"Single Regimen": 0, "Dual Regimen": 0, "Triple Regimen": 0, "Total": 0},
            "Total": {"Single Regimen": 0, "Dual Regimen": 0, "Triple Regimen": 0, "Total": 0}
        }

        nat_first_pcr = {
            "samples_taken": {"<2months": 0, "2-12 months": 0, ">12months": 0, "Total": 0},
            "results_received": {
                "Positive": {"<2months": 0, "2-12 months": 0, ">12months": 0, "Total": 0},
                "Negative": {"<2months": 0, "2-12 months": 0, ">12months": 0, "Total": 0},
                "Total": {"<2months": 0, "2-12 months": 0, ">12months": 0, "Total": 0}
            }
        }

        nat_outcome_18m = {"Positive": 0, "Negative": 0, "Total": 0}

        # ---------------- PEPFAR PMTCT ADDENDUM (Pages 3 & 4) ----------------
        pepfar_ep_cols = ["ANC", "L&D", "<72hrs Postpartum", ">72hrs Postpartum", "Total"]
        pepfar_new_anc = {a: 0 for a in pepfar_age_cols + ["Total"]}

        pepfar_hts_metrics = ["known_pos", "tested", "tested_pos"]
        pepfar_hts = {
            m: {ep: {a: 0 for a in pepfar_age_cols + ["Total"]} for ep in pepfar_ep_cols}
            for m in pepfar_hts_metrics
        }

        pepfar_retest_metrics = ["retested", "seroconverted"]
        pepfar_retest = {
            m: {ep: {a: 0 for a in pepfar_age_cols + ["Total"]} for ep in pepfar_ep_cols}
            for m in pepfar_retest_metrics
        }

        pepfar_cohort_rows = ["already_on_art", "started_le_36w", "started_gt_36w"]
        pepfar_cohort = {
            r: {a: 0 for a in pepfar_age_cols + ["Total"]}
            for r in pepfar_cohort_rows
        }

        pepfar_hei = {
            "samples_sent": {"<=72hours": 0, ">72hours - <2Months": 0, "2-12 Months": 0, "Total": 0},
            "results": {
                "Positive": {"<=72hours": 0, ">72hours - <2Months": 0, "2-12 Months": 0, "Total": 0},
                "Negative": {"<=72hours": 0, ">72hours - <2Months": 0, "2-12 Months": 0, "Total": 0},
                "Total": {"<=72hours": 0, ">72hours - <2Months": 0, "2-12 Months": 0, "Total": 0}
            },
            "linked_to_care": {"<2 Months": 0, "2-12 Months": 0, "Total": 0}
        }

        hei_mothers = {}
        for hr in hei_records or []:
            if not facility_matches(hr.get("facility")):
                continue
            pid = str(hr.get("patient_id") or "").strip()
            if pid:
                hei_mothers[pid] = hr

        processed_pmtct_pids = set()

        for r in records or []:
            if not facility_matches(r.get("facility")):
                continue

            pid = str(r.get("patient_id") or "").strip()
            hr = hei_mothers.get(pid)

            reg_dt = parse_date(r.get("pmtct_reg_date"))
            if not reg_dt and hr:
                reg_dt = parse_date(hr.get("pmtct_reg_date"))
            test_dt = parse_date(r.get("pmtct_test_date"))
            retest_dt = parse_date(r.get("pmtct_retest_date"))
            fallback_dt = parse_date(r.get("pmtct_date"))

            # Primary date of presentation in this pregnancy
            preg_dt = reg_dt or fallback_dt or test_dt

            in_period_preg = bool(preg_dt and (not start_date or preg_dt >= start_date) and (not end_date or preg_dt <= end_date))
            in_period_test = bool(test_dt and (not start_date or test_dt >= start_date) and (not end_date or test_dt <= end_date))
            in_period_retest = bool(retest_dt and (not start_date or retest_dt >= start_date) and (not end_date or retest_dt <= end_date))

            if not (in_period_preg or in_period_test or in_period_retest):
                continue

            age_val = r.get("age")
            age_nat = get_age_nat(age_val)
            age_pep = get_age_pepfar(age_val)

            raw_entry = str(r.get("pmtct_entry") or "").strip().upper()
            mod = str(r.get("pmtct_modality") or "").strip().upper()

            if pid:
                processed_pmtct_pids.add(pid)

            if "L&D" in raw_entry or "DELIVERY" in raw_entry or "LABOUR" in raw_entry or "L&D" in mod:
                ep_nat = "L&D"
                ep_pep = "L&D"
            elif "<72" in raw_entry or "<72" in mod:
                ep_nat = "L&D"
                ep_pep = "<72hrs Postpartum"
            elif "POST" in raw_entry or "BREAST" in raw_entry or "BREASTFEEDING" in mod or "WARD" in raw_entry or ">72" in raw_entry:
                ep_nat = "Breastfeeding"
                ep_pep = ">72hrs Postpartum"
            else:
                ep_nat = "ANC"
                ep_pep = "ANC"

            # Check HEI timing of ART initiation in mother
            hei_timing = ""
            if hr:
                hei_timing = str(hr.get("hei_mother_art_timing") or "").strip().lower()

            prev_pos = str(r.get("pmtct_prev_pos") or "").strip().upper()
            hiv_res = str(r.get("pmtct_result") or "").strip().upper()
            syp_res = str(r.get("pmtct_syphilis") or "").strip().upper()
            hbv_res = str(r.get("pmtct_hbv") or "").strip().upper()

            is_hiv_pos = "POS" in hiv_res and "NON" not in hiv_res and "NEG" not in hiv_res
            is_hiv_neg = "NEG" in hiv_res or "NON" in hiv_res

            # Known Positive vs Newly Tested Positive
            is_known_pos = False
            if prev_pos in ["YES", "POSITIVE", "POS", "KNOWN POSITIVE"]:
                is_known_pos = True
            elif "prior" in hei_timing or "already" in hei_timing:
                is_known_pos = True
            elif is_hiv_pos and test_dt and reg_dt and test_dt < reg_dt:
                # Tested and diagnosed before this pregnancy registration!
                is_known_pos = True
            elif is_hiv_pos and test_dt and start_date and test_dt < start_date and in_period_preg:
                # Diagnosed before current reporting period, but registered/presented in this period!
                is_known_pos = True

            is_new_pos = is_hiv_pos and in_period_test and not is_known_pos
            is_new_neg = is_hiv_neg and in_period_test
            is_tested = (is_new_pos or is_new_neg) and in_period_test

            # HIV Services Summary
            if is_known_pos and in_period_preg:
                nat_services["HIV"]["Known Positive at entry"][ep_nat][age_nat] += 1
                nat_services["HIV"]["Known Positive at entry"][ep_nat]["Total"] += 1
                pepfar_hts["known_pos"][ep_pep][age_pep] += 1
                pepfar_hts["known_pos"][ep_pep]["Total"] += 1
                pepfar_hts["known_pos"]["Total"][age_pep] += 1
                pepfar_hts["known_pos"]["Total"]["Total"] += 1
            elif is_new_pos:
                nat_services["HIV"]["Newly tested Positive"][ep_nat][age_nat] += 1
                nat_services["HIV"]["Newly tested Positive"][ep_nat]["Total"] += 1
                pepfar_hts["tested_pos"][ep_pep][age_pep] += 1
                pepfar_hts["tested_pos"][ep_pep]["Total"] += 1
                pepfar_hts["tested_pos"]["Total"][age_pep] += 1
                pepfar_hts["tested_pos"]["Total"]["Total"] += 1
            elif is_new_neg:
                nat_services["HIV"]["Newly tested Negative"][ep_nat][age_nat] += 1
                nat_services["HIV"]["Newly tested Negative"][ep_nat]["Total"] += 1

            if is_tested:
                pepfar_hts["tested"][ep_pep][age_pep] += 1
                pepfar_hts["tested"][ep_pep]["Total"] += 1
                pepfar_hts["tested"]["Total"][age_pep] += 1
                pepfar_hts["tested"]["Total"]["Total"] += 1

            # Syphilis
            if "POS" in syp_res or ("REACT" in syp_res and "NON" not in syp_res):
                nat_services["SYPHILIS"]["Newly tested Positive"][ep_nat][age_nat] += 1
                nat_services["SYPHILIS"]["Newly tested Positive"][ep_nat]["Total"] += 1
            elif "NEG" in syp_res or "NON" in syp_res:
                nat_services["SYPHILIS"]["Newly tested Negative"][ep_nat][age_nat] += 1
                nat_services["SYPHILIS"]["Newly tested Negative"][ep_nat]["Total"] += 1

            # Hepatitis B
            hbv_prev = str(r.get("pmtct_hbv_known") or "").strip().upper()
            if hbv_prev in ["YES", "POS", "POSITIVE"]:
                nat_services["HEPATITIS B"]["Known Positive at entry"][ep_nat][age_nat] += 1
                nat_services["HEPATITIS B"]["Known Positive at entry"][ep_nat]["Total"] += 1
            elif "POS" in hbv_res and "NON" not in hbv_res and "NEG" not in hbv_res:
                nat_services["HEPATITIS B"]["Newly tested Positive"][ep_nat][age_nat] += 1
                nat_services["HEPATITIS B"]["Newly tested Positive"][ep_nat]["Total"] += 1
            elif "NEG" in hbv_res or "NON" in hbv_res:
                nat_services["HEPATITIS B"]["Newly tested Negative"][ep_nat][age_nat] += 1
                nat_services["HEPATITIS B"]["Newly tested Negative"][ep_nat]["Total"] += 1

            # Early Detection
            early_val = str(r.get("pmtct_early_detect") or "").strip().upper()
            if early_val and early_val not in ["NONE", ""]:
                nat_early["tested_early"][age_nat] += 1
                nat_early["tested_early"]["Total"] += 1
                if "POS" in early_val:
                    nat_early["acute_infection"][age_nat] += 1
                    nat_early["acute_infection"]["Total"] += 1
            acute_val = str(r.get("pmtct_acute_suspect") or "").strip().upper()
            if "YES" in acute_val or "POS" in acute_val:
                nat_early["acute_infection"][age_nat] += 1
                nat_early["acute_infection"]["Total"] += 1
            spoke_val = str(r.get("pmtct_spoke_referral") or "").strip().upper()
            if "YES" in spoke_val:
                nat_early["spoke_confirmed_pos"] += 1

            # Retesting
            retest_res = str(r.get("pmtct_retest_result") or "").strip().upper()
            if retest_res and retest_res not in ["NONE", ""]:
                if "POS" in retest_res and "NON" not in retest_res and "NEG" not in retest_res:
                    nat_retesting["Seroconverted"][ep_nat][age_nat] += 1
                    nat_retesting["Seroconverted"][ep_nat]["Total"] += 1
                    pepfar_retest["retested"][ep_pep][age_pep] += 1
                    pepfar_retest["retested"][ep_pep]["Total"] += 1
                    pepfar_retest["retested"]["Total"][age_pep] += 1
                    pepfar_retest["retested"]["Total"]["Total"] += 1
                    pepfar_retest["seroconverted"][ep_pep][age_pep] += 1
                    pepfar_retest["seroconverted"][ep_pep]["Total"] += 1
                    pepfar_retest["seroconverted"]["Total"][age_pep] += 1
                    pepfar_retest["seroconverted"]["Total"]["Total"] += 1
                elif "NEG" in retest_res or "NON" in retest_res:
                    nat_retesting["Remained Negative"][ep_nat][age_nat] += 1
                    nat_retesting["Remained Negative"][ep_nat]["Total"] += 1
                    pepfar_retest["retested"][ep_pep][age_pep] += 1
                    pepfar_retest["retested"][ep_pep]["Total"] += 1
                    pepfar_retest["retested"]["Total"][age_pep] += 1
                    pepfar_retest["retested"]["Total"]["Total"] += 1

            # Syphilis Treated
            syp_tx = str(r.get("pmtct_syphilis_treatment") or "").strip().upper()
            if "TREATED" in syp_tx or "YES" in syp_tx:
                nat_syphilis_treated[age_nat] += 1
                nat_syphilis_treated["Total"] += 1

            # HBV Prophylaxis
            hbv_tx = str(r.get("pmtct_hbv_treatment") or "").strip().upper()
            if "PRIOR" in hbv_tx:
                nat_hbv_prophylaxis["Prior on HBV Prophylaxis/Treatment"][age_nat] += 1
                nat_hbv_prophylaxis["Prior on HBV Prophylaxis/Treatment"]["Total"] += 1
            elif "NEW" in hbv_tx or "YES" in hbv_tx or "INITIATED" in hbv_tx:
                nat_hbv_prophylaxis["New on Prophylaxis"][age_nat] += 1
                nat_hbv_prophylaxis["New on Prophylaxis"]["Total"] += 1

            # Maternal ART Timing
            m_art = str(r.get("pmtct_maternal_art") or "").strip().upper()
            if is_known_pos or "PRIOR" in m_art or "ALREADY" in m_art:
                nat_maternal_art["Prior on ART"][age_nat] += 1
                nat_maternal_art["Prior on ART"]["Total"] += 1
                pepfar_cohort["already_on_art"][age_pep] += 1
                pepfar_cohort["already_on_art"]["Total"] += 1
            elif "<36" in m_art:
                nat_maternal_art["Initiated <36 weeks GA"][age_nat] += 1
                nat_maternal_art["Initiated <36 weeks GA"]["Total"] += 1
                pepfar_cohort["started_le_36w"][age_pep] += 1
                pepfar_cohort["started_le_36w"]["Total"] += 1
            elif ">=36" in m_art or ">36" in m_art or "36" in m_art:
                nat_maternal_art["Initiated >=36 weeks GA"][age_nat] += 1
                nat_maternal_art["Initiated >=36 weeks GA"]["Total"] += 1
                pepfar_cohort["started_gt_36w"][age_pep] += 1
                pepfar_cohort["started_gt_36w"]["Total"] += 1
            elif "L&D" in m_art or "DELIVERY" in m_art:
                nat_maternal_art["Initiated at L&D"][age_nat] += 1
                nat_maternal_art["Initiated at L&D"]["Total"] += 1
            elif "BREAST" in m_art:
                nat_maternal_art["Initiated during Breastfeeding"][age_nat] += 1
                nat_maternal_art["Initiated during Breastfeeding"]["Total"] += 1
            elif is_hiv_pos:
                nat_maternal_art["Initiated <36 weeks GA"][age_nat] += 1
                nat_maternal_art["Initiated <36 weeks GA"]["Total"] += 1
                pepfar_cohort["started_le_36w"][age_pep] += 1
                pepfar_cohort["started_le_36w"]["Total"] += 1

            # Viral Load Status
            vl_val = r.get("pmtct_viral_load")
            if vl_val is not None and str(vl_val).strip() != "":
                try:
                    vl_num = float(re.sub(r'[^0-9.]', '', str(vl_val)))
                    stg = "Breastfeeding" if ep_nat == "Breastfeeding" else "Pregnancy <32 weeks"
                    if vl_num < 1000:
                        nat_virologic[stg]["Suppressed"] += 1
                    else:
                        nat_virologic[stg]["Unsuppressed"] += 1
                    nat_virologic[stg]["Total"] += 1
                except:
                    pass

        # Process mothers in hei_records registered during period who were not in PMTCT_HTS
        for hr in hei_records or []:
            if not facility_matches(hr.get("facility")):
                continue
            pid = str(hr.get("patient_id") or "").strip()
            if pid and pid in processed_pmtct_pids:
                continue

            anc_reg_dt = parse_date(hr.get("pmtct_reg_date"))
            if not (anc_reg_dt and (not start_date or anc_reg_dt >= start_date) and (not end_date or anc_reg_dt <= end_date)):
                continue

            if pid:
                processed_pmtct_pids.add(pid)

            age_val = hr.get("age")
            age_nat = get_age_nat(age_val)
            age_pep = get_age_pepfar(age_val)
            hei_timing = str(hr.get("hei_mother_art_timing") or "").strip().lower()

            is_kp = True
            if "pregnancy" in hei_timing and ("<" in hei_timing or ">" in hei_timing):
                is_kp = False

            ep_nat = "ANC"
            ep_pep = "ANC"

            if is_kp:
                nat_services["HIV"]["Known Positive at entry"][ep_nat][age_nat] += 1
                nat_services["HIV"]["Known Positive at entry"][ep_nat]["Total"] += 1
                pepfar_hts["known_pos"][ep_pep][age_pep] += 1
                pepfar_hts["known_pos"][ep_pep]["Total"] += 1
                pepfar_hts["known_pos"]["Total"][age_pep] += 1
                pepfar_hts["known_pos"]["Total"]["Total"] += 1
                nat_maternal_art["Prior on ART"][age_nat] += 1
                nat_maternal_art["Prior on ART"]["Total"] += 1
                pepfar_cohort["already_on_art"][age_pep] += 1
                pepfar_cohort["already_on_art"]["Total"] += 1
            else:
                nat_services["HIV"]["Newly tested Positive"][ep_nat][age_nat] += 1
                nat_services["HIV"]["Newly tested Positive"][ep_nat]["Total"] += 1
                pepfar_hts["tested_pos"][ep_pep][age_pep] += 1
                pepfar_hts["tested_pos"][ep_pep]["Total"] += 1
                pepfar_hts["tested_pos"]["Total"][age_pep] += 1
                pepfar_hts["tested_pos"]["Total"]["Total"] += 1
                pepfar_hts["tested"][ep_pep][age_pep] += 1
                pepfar_hts["tested"][ep_pep]["Total"] += 1
                pepfar_hts["tested"]["Total"][age_pep] += 1
                pepfar_hts["tested"]["Total"]["Total"] += 1
                nat_maternal_art["Initiated <36 weeks GA"][age_nat] += 1
                nat_maternal_art["Initiated <36 weeks GA"]["Total"] += 1
                pepfar_cohort["started_le_36w"][age_pep] += 1
                pepfar_cohort["started_le_36w"]["Total"] += 1

        # Incorporate child / HEI records with respective event dates
        for hr in hei_records or []:
            if not facility_matches(hr.get("facility")):
                continue

            deliv_date = parse_date(hr.get("hei_delivery_date"))
            pcr_date = parse_date(hr.get("hei_pcr_date"))
            pcr_res_date = parse_date(hr.get("hei_pcr_result_date")) or pcr_date
            pcr2_date = parse_date(hr.get("hei_pcr2_date"))
            pcr2_res_date = parse_date(hr.get("hei_pcr2_result_date")) or pcr2_date
            art_date = parse_date(hr.get("hei_child_art_date"))
            final_date = parse_date(hr.get("hei_final_date"))

            # 1. Delivery Summary & ARV Prophylaxis (filtered by delivery date)
            if deliv_date and (not start_date or deliv_date >= start_date) and (not end_date or deliv_date <= end_date):
                outcome = str(hr.get("hei_outcome") or "").strip().upper()
                is_dead = outcome == "DEAD" or "STILL" in outcome
                status_col = "Stillbirth" if is_dead else "Livebirth"

                place = str(hr.get("hei_delivery_place") or "").strip().upper()
                is_unbooked = "SPOKE" in place or "COMMUNITY" in place or "HOME" in place or "UNBOOKED" in place
                row_key = "Unbooked" if is_unbooked else "Booked"

                nat_delivery[row_key][status_col] += 1
                nat_delivery[row_key]["Total"] += 1
                nat_delivery["Total"][status_col] += 1
                nat_delivery["Total"]["Total"] += 1

                # ARV Prophylaxis
                timing_val = str(hr.get("hei_arv_proph") or "").strip().upper()
                proph_type = str(hr.get("hei_arv_proph_type") or "").strip().upper()

                timing = ">72 hours" if ("AFTER" in timing_val or ">72" in timing_val) else "<=72 hours"
                regimen = "Single Regimen"
                if "TRIPLE" in proph_type or ("AZT" in proph_type and "3TC" in proph_type):
                    regimen = "Triple Regimen"
                elif "DUAL" in proph_type or ("AZT" in proph_type and "NVP" in proph_type):
                    regimen = "Dual Regimen"

                nat_child_prophylaxis[timing][regimen] += 1
                nat_child_prophylaxis[timing]["Total"] += 1
                nat_child_prophylaxis["Total"][regimen] += 1
                nat_child_prophylaxis["Total"]["Total"] += 1

            # 2. First DNA PCR Samples Taken (filtered by pcr_date)
            if pcr_date and (not start_date or pcr_date >= start_date) and (not end_date or pcr_date <= end_date):
                days = 0
                if deliv_date:
                    try:
                        d1 = datetime.strptime(deliv_date, "%Y-%m-%d")
                        d2 = datetime.strptime(pcr_date, "%Y-%m-%d")
                        days = max(0, (d2 - d1).days)
                    except:
                        pass
                pcr_stg = "<2months" if days <= 60 else ("2-12 months" if days <= 365 else ">12months")
                nat_first_pcr["samples_taken"][pcr_stg] += 1
                nat_first_pcr["samples_taken"]["Total"] += 1

            # 3. First DNA PCR Results Received (filtered by pcr_res_date)
            if pcr_res_date and (not start_date or pcr_res_date >= start_date) and (not end_date or pcr_res_date <= end_date):
                days = 0
                if deliv_date:
                    try:
                        d1 = datetime.strptime(deliv_date, "%Y-%m-%d")
                        d2 = datetime.strptime(pcr_res_date, "%Y-%m-%d")
                        days = max(0, (d2 - d1).days)
                    except:
                        pass
                pcr_stg = "<2months" if days <= 60 else ("2-12 months" if days <= 365 else ">12months")
                pcr_res = str(hr.get("hei_pcr_result") or "").strip().upper()
                if "POS" in pcr_res and "NEG" not in pcr_res:
                    nat_first_pcr["results_received"]["Positive"][pcr_stg] += 1
                    nat_first_pcr["results_received"]["Positive"]["Total"] += 1
                    nat_first_pcr["results_received"]["Total"][pcr_stg] += 1
                    nat_first_pcr["results_received"]["Total"]["Total"] += 1
                elif "NEG" in pcr_res:
                    nat_first_pcr["results_received"]["Negative"][pcr_stg] += 1
                    nat_first_pcr["results_received"]["Negative"]["Total"] += 1
                    nat_first_pcr["results_received"]["Total"][pcr_stg] += 1
                    nat_first_pcr["results_received"]["Total"]["Total"] += 1

            # 4. PEPFAR 2nd or More Virologic Test Samples Sent (filtered by pcr2_date)
            if pcr2_date and (not start_date or pcr2_date >= start_date) and (not end_date or pcr2_date <= end_date):
                days2 = 0
                if deliv_date:
                    try:
                        d1 = datetime.strptime(deliv_date, "%Y-%m-%d")
                        d2 = datetime.strptime(pcr2_date, "%Y-%m-%d")
                        days2 = max(0, (d2 - d1).days)
                    except:
                        pass
                pep_stg = "<=72hours" if days2 <= 3 else (">72hours - <2Months" if days2 <= 60 else "2-12 Months")
                pepfar_hei["samples_sent"][pep_stg] += 1
                pepfar_hei["samples_sent"]["Total"] += 1

            # 5. PEPFAR 2nd or More Virologic Test Results (filtered by pcr2_res_date)
            if pcr2_res_date and (not start_date or pcr2_res_date >= start_date) and (not end_date or pcr2_res_date <= end_date):
                days2 = 0
                if deliv_date:
                    try:
                        d1 = datetime.strptime(deliv_date, "%Y-%m-%d")
                        d2 = datetime.strptime(pcr2_res_date, "%Y-%m-%d")
                        days2 = max(0, (d2 - d1).days)
                    except:
                        pass
                pep_stg = "<=72hours" if days2 <= 3 else (">72hours - <2Months" if days2 <= 60 else "2-12 Months")
                p2_res = str(hr.get("hei_pcr2_result") or "").strip().upper()
                if "POS" in p2_res and "NEG" not in p2_res:
                    pepfar_hei["results"]["Positive"][pep_stg] += 1
                    pepfar_hei["results"]["Positive"]["Total"] += 1
                    pepfar_hei["results"]["Total"][pep_stg] += 1
                    pepfar_hei["results"]["Total"]["Total"] += 1
                elif "NEG" in p2_res:
                    pepfar_hei["results"]["Negative"][pep_stg] += 1
                    pepfar_hei["results"]["Negative"]["Total"] += 1
                    pepfar_hei["results"]["Total"][pep_stg] += 1
                    pepfar_hei["results"]["Total"]["Total"] += 1

            # 6. PEPFAR Linkage to Care / ART (filtered by art_date)
            if art_date and (not start_date or art_date >= start_date) and (not end_date or art_date <= end_date):
                days_art = 0
                if deliv_date:
                    try:
                        d1 = datetime.strptime(deliv_date, "%Y-%m-%d")
                        d2 = datetime.strptime(art_date, "%Y-%m-%d")
                        days_art = max(0, (d2 - d1).days)
                    except:
                        pass
                col = "<2 Months" if days_art <= 60 else "2-12 Months"
                pepfar_hei["linked_to_care"][col] += 1
                pepfar_hei["linked_to_care"]["Total"] += 1

            # 7. Documented Final Outcome Status at 18 Months (filtered by final_date)
            if final_date and (not start_date or final_date >= start_date) and (not end_date or final_date <= end_date):
                f_res = str(hr.get("hei_final_result") or "").strip().upper()
                if "POS" in f_res and "NEG" not in f_res:
                    nat_outcome_18m["Positive"] += 1
                    nat_outcome_18m["Total"] += 1
                elif "NEG" in f_res:
                    nat_outcome_18m["Negative"] += 1
                    nat_outcome_18m["Total"] += 1

        total_hiv_pos = (
            nat_services["HIV"]["Known Positive at entry"]["ANC"]["Total"] +
            nat_services["HIV"]["Known Positive at entry"]["L&D"]["Total"] +
            nat_services["HIV"]["Known Positive at entry"]["Breastfeeding"]["Total"] +
            nat_services["HIV"]["Newly tested Positive"]["ANC"]["Total"] +
            nat_services["HIV"]["Newly tested Positive"]["L&D"]["Total"] +
            nat_services["HIV"]["Newly tested Positive"]["Breastfeeding"]["Total"]
        )
        total_maternal_art = sum(nat_maternal_art[t]["Total"] for t in maternal_art_timings)
        maternal_art_cov = f"{round(total_maternal_art / total_hiv_pos * 100, 1)}%" if total_hiv_pos > 0 else "0%"

        # Reconcile Total New ANC Clients: Total ANC = Known Positive (ANC) + Newly Tested Positive (ANC) + Newly Tested Negative (ANC)
        for ag in ["<15", ">=15"]:
            nat_anc[ag] = (
                nat_services["HIV"]["Known Positive at entry"]["ANC"][ag] +
                nat_services["HIV"]["Newly tested Positive"]["ANC"][ag] +
                nat_services["HIV"]["Newly tested Negative"]["ANC"][ag]
            )
        nat_anc["Total"] = nat_anc["<15"] + nat_anc[">=15"]

        for a in pepfar_age_cols:
            kp_a = pepfar_hts["known_pos"]["ANC"].get(a, 0)
            tested_a = pepfar_hts["tested"]["ANC"].get(a, 0)
            pepfar_new_anc[a] = kp_a + tested_a
        pepfar_new_anc["Total"] = sum(pepfar_new_anc[a] for a in pepfar_age_cols)

        known_pos_all = (
            nat_services["HIV"]["Known Positive at entry"]["ANC"]["Total"] +
            nat_services["HIV"]["Known Positive at entry"]["L&D"]["Total"] +
            nat_services["HIV"]["Known Positive at entry"]["Breastfeeding"]["Total"]
        )
        new_pos_all = (
            nat_services["HIV"]["Newly tested Positive"]["ANC"]["Total"] +
            nat_services["HIV"]["Newly tested Positive"]["L&D"]["Total"] +
            nat_services["HIV"]["Newly tested Positive"]["Breastfeeding"]["Total"]
        )
        new_neg_all = (
            nat_services["HIV"]["Newly tested Negative"]["ANC"]["Total"] +
            nat_services["HIV"]["Newly tested Negative"]["L&D"]["Total"] +
            nat_services["HIV"]["Newly tested Negative"]["Breastfeeding"]["Total"]
        )

        summary = {
            "PMTCT_STAT_D": nat_anc["Total"],
            "KNOWN_POS": known_pos_all,
            "TESTED_IN_ANC": (
                nat_services["HIV"]["Newly tested Positive"]["ANC"]["Total"] +
                nat_services["HIV"]["Newly tested Negative"]["ANC"]["Total"]
            ),
            "TESTED_POS": new_pos_all,
            "TESTED_NEG": new_neg_all,
            "TOTAL_HIV_POS": total_hiv_pos,
            "MATERNAL_ART": total_maternal_art,
            "MATERNAL_ART_COVERAGE": maternal_art_cov,
            "SYPHILIS_TESTED": (
                nat_services["SYPHILIS"]["Newly tested Positive"]["ANC"]["Total"] +
                nat_services["SYPHILIS"]["Newly tested Negative"]["ANC"]["Total"]
            ),
            "SYPHILIS_POS": nat_services["SYPHILIS"]["Newly tested Positive"]["ANC"]["Total"],
            "HBV_TESTED": (
                nat_services["HEPATITIS B"]["Newly tested Positive"]["ANC"]["Total"] +
                nat_services["HEPATITIS B"]["Newly tested Negative"]["ANC"]["Total"]
            ),
            "HBV_POS": nat_services["HEPATITIS B"]["Newly tested Positive"]["ANC"]["Total"],
        }

        return {
            "national_msf": {
                "new_anc": nat_anc,
                "services_summary": nat_services,
                "early_detection": nat_early,
                "retesting": nat_retesting,
                "prep": nat_prep,
                "maternal_art": nat_maternal_art,
                "syphilis_treated": nat_syphilis_treated,
                "hbv_prophylaxis": nat_hbv_prophylaxis,
                "virologic_status": nat_virologic,
                "delivery_summary": nat_delivery,
                "child_prophylaxis": nat_child_prophylaxis,
                "first_pcr": nat_first_pcr,
                "outcome_18m": nat_outcome_18m
            },
            "pepfar_addendum": {
                "age_groups": pepfar_age_cols,
                "new_anc": pepfar_new_anc,
                "hts_summary": pepfar_hts,
                "retesting_summary": pepfar_retest,
                "maternal_cohort": pepfar_cohort,
                "child_follow_up": pepfar_hei
            },
            "summary": summary
        }

    @classmethod
    def calculate_art_msf_full(cls, records, facility=None, start_date=None, end_date=None):
        """
        Calculates the complete National ART Monthly Summary Form v25
        matching all 4 pages of art.pdf with full fidelity.
        """
        age_cols = ["<1", "1-4", "5-9", "10-14", "15-19", "20-24", "25-49", "50+"]
        kp_types = ["FSW", "MSM", "PWID", "TG", "People in Prison"]
        cervical_cols = ["15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50+"]
        tb_cols = ["<5", "5-14", "15+"]

        def get_cervical_age_grp(age_val):
            try:
                a = float(age_val)
                if a <= 19: return "15-19"
                if a <= 24: return "20-24"
                if a <= 29: return "25-29"
                if a <= 34: return "30-34"
                if a <= 39: return "35-39"
                if a <= 44: return "40-44"
                if a <= 49: return "45-49"
                return "50+"
            except Exception:
                return "25-29"

        def make_age_row():
            return {a: 0 for a in age_cols}

        def make_cervical_row():
            return {a: 0 for a in cervical_cols}

        def make_tb_gender_row():
            return {a: 0 for a in tb_cols}

        # 1. ART 1: Newly Started
        art1_m = make_age_row()
        art1_f = make_age_row()
        art1_kp = {k: {"Male": 0, "Female": 0, "Total": 0} for k in kp_types}
        art1_setting = {"Facility": {"Male": 0, "Female": 0, "Total": 0}, "Community": {"Male": 0, "Female": 0, "Total": 0}}

        # 2. ART 2: Currently on ART (TX_CURR)
        art2_line1_m = make_age_row()
        art2_line1_f = make_age_row()
        art2_line2_m = make_age_row()
        art2_line2_f = make_age_row()
        art2_line3_m = make_age_row()
        art2_line3_f = make_age_row()
        art2_kp = {k: {"Male": 0, "Female": 0, "Total": 0} for k in kp_types}
        art2_dsd = {
            "Facility Fast Track": {"Male": 0, "Female": 0, "Total": 0},
            "Community ART Groups (CAG)": {"Male": 0, "Female": 0, "Total": 0},
            "Community Pharmacy Refill": {"Male": 0, "Female": 0, "Total": 0},
            "Adolescent & Youth Friendly": {"Male": 0, "Female": 0, "Total": 0},
            "Home Delivery / Other": {"Male": 0, "Female": 0, "Total": 0}
        }
        mmd_breakdown = {
            "<3 months": {"Male": 0, "Female": 0, "Total": 0},
            "3-5 months": {"Male": 0, "Female": 0, "Total": 0},
            "6+ Months": {"Male": 0, "Female": 0, "Total": 0}
        }

        # 3. ART 3: Viral Load Result Documented within 12 Months
        art3_vl_m = make_age_row()
        art3_vl_f = make_age_row()
        art3_kp = {k: {"Male": 0, "Female": 0, "Total": 0} for k in kp_types}

        # 4. ART 4: Virologic Suppression (<1000 copies/ml)
        art4_supp_m = make_age_row()
        art4_supp_f = make_age_row()
        art4_undetect_m = make_age_row()
        art4_undetect_f = make_age_row()
        art4_kp = {k: {"Male": 0, "Female": 0, "Total": 0} for k in kp_types}

        # 5. Treatment Interruption & Client Continuity (ART 5 - 9)
        continuity = {
            "stopped": {"Male": 0, "Female": 0, "Total": 0},
            "iit": {"Male": 0, "Female": 0, "Total": 0},
            "died": {"Male": 0, "Female": 0, "Total": 0},
            "restarted": {"Male": 0, "Female": 0, "Total": 0},
            "transferred_out": {"Male": 0, "Female": 0, "Total": 0},
            "transferred_in": {"Male": 0, "Female": 0, "Total": 0},
            "health_insurance": {"Male": 0, "Female": 0, "Total": 0}
        }

        # 6. HIV/TB Co-Infection (ART 10 - 17)
        tb_rows = {
            "art10_screened": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art11_presumptive": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art12_evaluated": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art13_diagnosed": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art14_rx_started": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art15a_tpt_6h": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art15b_tpt_3hp": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art15c_tpt_3rh": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art15_tpt_total": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art16a_comp_6h": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art16b_comp_3hp": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art16c_comp_3rh": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art16_comp_total": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()},
            "art17_ever_tpt": {"Male": make_tb_gender_row(), "Female": make_tb_gender_row()}
        }

        # 7. Advanced HIV Disease (ART 18 - 22)
        ahd = {
            "art18_assessed": {"Male": 0, "Female": 0, "Total": 0},
            "art19_presenting": {
                "newly_enrolled": {"Male": 0, "Female": 0, "Total": 0},
                "experienced_unsuppressed": {"Male": 0, "Female": 0, "Total": 0},
                "restarted": {"Male": 0, "Female": 0, "Total": 0},
                "total": {"Male": 0, "Female": 0, "Total": 0}
            },
            "art20_crag": {
                "age_10_14": {"Negative": 0, "Positive": 0, "Total": 0},
                "age_15_plus": {"Negative": 0, "Positive": 0, "Total": 0}
            },
            "art21_lp": {"Male": 0, "Female": 0, "Total": 0},
            "art22_cm_rx": {"Male": 0, "Female": 0, "Total": 0}
        }

        # 8. Cervical Cancer Screening & Treatment (ART 23 & 24)
        cervical = {
            "art23_screening_type": {
                "First Time Screening": make_cervical_row(),
                "Routine Rescreening": make_cervical_row(),
                "Post-Treatment Follow-up": make_cervical_row(),
                "Total Screened": make_cervical_row()
            },
            "art23_screening_method": {
                "VIA": make_cervical_row(),
                "HPV-DNA Test": make_cervical_row(),
                "Cytology (Pap Smear)": make_cervical_row()
            },
            "art23_screening_result": {
                "Negative": make_cervical_row(),
                "Positive (Precancerous lesions)": make_cervical_row(),
                "Suspected Invasive Cancer": make_cervical_row()
            },
            "art24_treatment": {
                "Thermal Ablation": make_cervical_row(),
                "Cryotherapy": make_cervical_row(),
                "LEEP": make_cervical_row(),
                "Referred for Invasive Care": make_cervical_row(),
                "Total Treated": make_cervical_row()
            }
        }

        # Helper to categorize KP
        def get_kp_key(val):
            if not val: return None
            s = str(val).upper()
            if "FSW" in s or "SEX WORKER" in s: return "FSW"
            if "MSM" in s: return "MSM"
            if "PWID" in s or "DRUG" in s: return "PWID"
            if "TG" in s or "TRANS" in s: return "TG"
            if "PRISON" in s: return "People in Prison"
            return None

        for r in records:
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower():
                    continue

            s_raw = str(r.get("sex", "")).upper()
            is_male = s_raw.startswith("M")
            gender = "Male" if is_male else "Female"
            age_grp = get_art_age_bracket(r.get("age"))

            # Safe numeric age
            age_flt = 25.0
            try: age_flt = float(r.get("age"))
            except: pass
            tb_grp = "<5" if age_flt < 5 else ("5-14" if age_flt <= 14 else "15+")

            # KP Category
            kp_cat = get_kp_key(r.get("kp_type") or r.get("hts_modality") or r.get("art_care_entry"))

            # Statuses
            st = str(r.get("art_current_status", "")).upper()
            prev_st = str(r.get("art_previous_status", "")).upper()
            entry = str(r.get("art_care_entry", "")).upper()
            art_start = parse_date(r.get("art_start_date"))
            is_new_start = False

            # --- ART 1: Newly Started ---
            if art_start and "TRANSFER" not in entry:
                if (not start_date or art_start >= start_date) and (not end_date or art_start <= end_date):
                    is_new_start = True
                    if is_male: art1_m[age_grp] += 1
                    else: art1_f[age_grp] += 1

                    if kp_cat:
                        art1_kp[kp_cat][gender] += 1
                        art1_kp[kp_cat]["Total"] += 1

                    setting = "Community" if "COMMUNITY" in str(r.get("art_enrollment_setting", "")).upper() else "Facility"
                    art1_setting[setting][gender] += 1
                    art1_setting[setting]["Total"] += 1

            # --- ART 2: Currently on ART (TX_CURR) ---
            # Discount clients whose Client Verification Outcome is 'invalid' (irrespective of active status)
            # from TX_CURR, MMD, and Viral Load (all nested under `if is_active:`).
            is_invalid_verif = is_invalid_client_verification(r)
            if is_invalid_verif or (art_start and end_date and art_start > end_date):
                is_active = False
            else:
                is_active = "ACTIVE" in st or (st == "" and art_start is not None and "DIED" not in prev_st and "IIT" not in prev_st)
            if is_active:
                reg_line = str(r.get("art_regimen_line") or r.get("art_regimen") or "").upper()
                if "2ND" in reg_line or "SECOND" in reg_line or "LINE 2" in reg_line:
                    if is_male: art2_line2_m[age_grp] += 1
                    else: art2_line2_f[age_grp] += 1
                elif "3RD" in reg_line or "THIRD" in reg_line or "LINE 3" in reg_line:
                    if is_male: art2_line3_m[age_grp] += 1
                    else: art2_line3_f[age_grp] += 1
                else:
                    if is_male: art2_line1_m[age_grp] += 1
                    else: art2_line1_f[age_grp] += 1

                if kp_cat:
                    art2_kp[kp_cat][gender] += 1
                    art2_kp[kp_cat]["Total"] += 1

                # MMD
                dur = r.get("art_refill_duration")
                mmd_cat = "3-5 months"
                try:
                    d_val = float(dur)
                    if d_val > 12: # days
                        if d_val < 90: mmd_cat = "<3 months"
                        elif d_val < 180: mmd_cat = "3-5 months"
                        else: mmd_cat = "6+ Months"
                    else: # months
                        if d_val < 3: mmd_cat = "<3 months"
                        elif d_val < 6: mmd_cat = "3-5 months"
                        else: mmd_cat = "6+ Months"
                except:
                    mmd_cat = "3-5 months"

                mmd_breakdown[mmd_cat][gender] += 1
                mmd_breakdown[mmd_cat]["Total"] += 1

                # DSD Model
                dsd_str = str(r.get("art_dsd_model") or "").upper()
                if "PHARMACY" in dsd_str:
                    art2_dsd["Community Pharmacy Refill"][gender] += 1
                    art2_dsd["Community Pharmacy Refill"]["Total"] += 1
                elif "CAG" in dsd_str or "GROUP" in dsd_str:
                    art2_dsd["Community ART Groups (CAG)"][gender] += 1
                    art2_dsd["Community ART Groups (CAG)"]["Total"] += 1
                elif "FAST" in dsd_str:
                    art2_dsd["Facility Fast Track"][gender] += 1
                    art2_dsd["Facility Fast Track"]["Total"] += 1
                elif "ADOLESCENT" in dsd_str or "YOUTH" in dsd_str:
                    art2_dsd["Adolescent & Youth Friendly"][gender] += 1
                    art2_dsd["Adolescent & Youth Friendly"]["Total"] += 1

                # --- ART 3 & 4: Viral Load Documented & Suppressed ---
                vl = r.get("art_viral_load")
                vl_date = parse_date(r.get("art_vl_date"))
                vl_valid = True
                if vl_date and end_date and vl_date > end_date:
                    vl_valid = False

                if vl_valid and vl is not None and str(vl).strip() not in ["", "nan", "None"]:
                    if is_male: art3_vl_m[age_grp] += 1
                    else: art3_vl_f[age_grp] += 1

                    if kp_cat:
                        art3_kp[kp_cat][gender] += 1
                        art3_kp[kp_cat]["Total"] += 1

                    # Suppression check
                    is_supp = False
                    is_undetect = False
                    try:
                        vl_num = float(str(vl).replace("<", "").replace(">", "").strip())
                        if vl_num <= 1000: is_supp = True
                        if vl_num < 50: is_undetect = True
                    except:
                        vl_txt = str(vl).upper()
                        if "TARGET NOT DETECTED" in vl_txt or "<" in vl_txt or "NOT DETECTED" in vl_txt:
                            is_supp = True
                            is_undetect = True

                    if is_supp:
                        if is_male: art4_supp_m[age_grp] += 1
                        else: art4_supp_f[age_grp] += 1
                        if kp_cat:
                            art4_kp[kp_cat][gender] += 1
                            art4_kp[kp_cat]["Total"] += 1

                    if is_undetect:
                        if is_male: art4_undetect_m[age_grp] += 1
                        else: art4_undetect_f[age_grp] += 1

            # --- Treatment Interruption & Continuity (ART 5 - 9) (Periodic) ---
            st_date = parse_date(r.get("art_status_date"))
            in_period_st = bool(st_date and (not start_date or st_date >= start_date) and (not end_date or st_date <= end_date))

            if in_period_st:
                if "STOPPED" in st:
                    continuity["stopped"][gender] += 1
                    continuity["stopped"]["Total"] += 1
                elif "IIT" in st or "LOST" in st:
                    continuity["iit"][gender] += 1
                    continuity["iit"]["Total"] += 1
                elif "DIED" in st or "DEAD" in st:
                    continuity["died"][gender] += 1
                    continuity["died"]["Total"] += 1
                elif "TRANSFERRED OUT" in st:
                    continuity["transferred_out"][gender] += 1
                    continuity["transferred_out"]["Total"] += 1

                if "IIT" in prev_st and "ACTIVE" in st:
                    continuity["restarted"][gender] += 1
                    continuity["restarted"]["Total"] += 1

            # ART 8: Transferred in during reporting period
            # STRICT REQUIREMENT: Checked from RADET by Date of Registration and Care Entry Point.
            # If Date of Registration falls within preferred period, and Care Entry Point has Transfer-in.
            reg_date = parse_date(r.get("art_registration_date"))
            if not reg_date and not r.get("art_registration_date"):
                reg_date = parse_date(r.get("art_start_date"))
            in_period_reg = bool(reg_date and (not start_date or reg_date >= start_date) and (not end_date or reg_date <= end_date))
            if ("TRANSFER" in entry or "TRANSFER IN" in entry or "TRANSFER-IN" in entry) and in_period_reg:
                continuity["transferred_in"][gender] += 1
                continuity["transferred_in"]["Total"] += 1

            # --- HIV/TB Co-Infection (ART 10 - 17) (Periodic except ART 17) ---
            tb_scr_date = parse_date(r.get("art_tb_screened_date"))
            in_period_tb_scr = bool(tb_scr_date and (not start_date or tb_scr_date >= start_date) and (not end_date or tb_scr_date <= end_date))

            # ART 10: Screened for TB in period
            if in_period_tb_scr:
                tb_rows["art10_screened"][gender][tb_grp] += 1

                # ART 11: Presumptive TB in period
                tb_st = str(r.get("art_tb_status", "")).upper()
                if "PRESUMPTIVE" in tb_st:
                    tb_rows["art11_presumptive"][gender][tb_grp] += 1

            # ART 12: Evaluated with diagnostic test in period
            tb_sample_date = parse_date(r.get("art_tb_sample_date")) or tb_scr_date
            in_period_tb_sample = bool(tb_sample_date and (not start_date or tb_sample_date >= start_date) and (not end_date or tb_sample_date <= end_date))
            tb_test = r.get("art_tb_test_type") or r.get("art_tb_sample_date")
            if tb_test and in_period_tb_sample:
                tb_rows["art12_evaluated"][gender][tb_grp] += 1

            # ART 13: TB Diagnosed in period
            tb_res = str(r.get("art_tb_result", "")).upper()
            if ("DETECTED" in tb_res or "POSITIVE" in tb_res) and in_period_tb_sample:
                tb_rows["art13_diagnosed"][gender][tb_grp] += 1

            # ART 14: TB Rx Started in period
            tb_rx_date = parse_date(r.get("art_tb_treatment_start"))
            in_period_tb_rx = bool(tb_rx_date and (not start_date or tb_rx_date >= start_date) and (not end_date or tb_rx_date <= end_date))
            if in_period_tb_rx:
                tb_rows["art14_rx_started"][gender][tb_grp] += 1

            # ART 15: Initiated TPT in period
            tpt_st = parse_date(r.get("art_tpt_start"))
            tpt_typ = str(r.get("art_tpt_type", "")).upper()
            in_period_tpt_st = bool(tpt_st and (not start_date or tpt_st >= start_date) and (not end_date or tpt_st <= end_date))
            if in_period_tpt_st:
                tb_rows["art15_tpt_total"][gender][tb_grp] += 1
                if "3HP" in tpt_typ:
                    tb_rows["art15b_tpt_3hp"][gender][tb_grp] += 1
                elif "3RH" in tpt_typ:
                    tb_rows["art15c_tpt_3rh"][gender][tb_grp] += 1
                else:
                    tb_rows["art15a_tpt_6h"][gender][tb_grp] += 1

            # ART 16: Completed TPT in period
            tpt_cp = parse_date(r.get("art_tpt_completion_date"))
            in_period_tpt_cp = bool(tpt_cp and (not start_date or tpt_cp >= start_date) and (not end_date or tpt_cp <= end_date))
            if in_period_tpt_cp:
                tb_rows["art16_comp_total"][gender][tb_grp] += 1
                if "3HP" in tpt_typ:
                    tb_rows["art16b_comp_3hp"][gender][tb_grp] += 1
                elif "3RH" in tpt_typ:
                    tb_rows["art16c_comp_3rh"][gender][tb_grp] += 1
                else:
                    tb_rows["art16a_comp_6h"][gender][tb_grp] += 1

            # ART 17: Ever Received TPT (CUMULATIVE per art.pdf: "ever received a course of TPT")
            if tpt_st or str(r.get("art_tpt_completion_status", "")).strip():
                tb_rows["art17_ever_tpt"][gender][tb_grp] += 1

            # --- Advanced HIV Disease (AHD) (ART 18 - 22) ---
            cd4 = str(r.get("art_cd4", "")).upper()
            stage = str(r.get("art_clinical_stage", "")).upper()
            if is_new_start and (cd4 or stage):
                ahd["art18_assessed"][gender] += 1
                ahd["art18_assessed"]["Total"] += 1

                is_ahd = "<200" in cd4 or "STAGE III" in stage or "STAGE IV" in stage or age_flt < 5
                if is_ahd:
                    ahd["art19_presenting"]["total"][gender] += 1
                    ahd["art19_presenting"]["total"]["Total"] += 1
                    ahd["art19_presenting"]["newly_enrolled"][gender] += 1
                    ahd["art19_presenting"]["newly_enrolled"]["Total"] += 1

                # CrAg Screening for newly enrolled AHD
                crag_grp = "age_10_14" if age_flt <= 14 else "age_15_plus"
                crag_res = str(r.get("art_tb_result", "")).upper()
                if "POS" in crag_res:
                    ahd["art20_crag"][crag_grp]["Positive"] += 1
                    ahd["art21_lp"][gender] += 1
                    ahd["art21_lp"]["Total"] += 1
                else:
                    ahd["art20_crag"][crag_grp]["Negative"] += 1
                ahd["art20_crag"][crag_grp]["Total"] += 1

            # --- Cervical Cancer (ART 23 & 24) (Women only) (Periodic) ---
            if not is_male:
                c_date = parse_date(r.get("art_cervical_screening_date"))
                in_period_c_scr = bool(c_date and (not start_date or c_date >= start_date) and (not end_date or c_date <= end_date))
                if in_period_c_scr:
                    c_grp = get_cervical_age_grp(r.get("age"))
                    c_type = str(r.get("art_cervical_screening_type", "")).upper()
                    if "ROUTINE" in c_type or "RESCREEN" in c_type:
                        cervical["art23_screening_type"]["Routine Rescreening"][c_grp] += 1
                    elif "FOLLOW" in c_type:
                        cervical["art23_screening_type"]["Post-Treatment Follow-up"][c_grp] += 1
                    else:
                        cervical["art23_screening_type"]["First Time Screening"][c_grp] += 1
                    cervical["art23_screening_type"]["Total Screened"][c_grp] += 1

                    c_meth = str(r.get("art_cervical_screening_method", "")).upper()
                    if "HPV" in c_meth: cervical["art23_screening_method"]["HPV-DNA Test"][c_grp] += 1
                    elif "PAP" in c_meth or "CYTO" in c_meth: cervical["art23_screening_method"]["Cytology (Pap Smear)"][c_grp] += 1
                    else: cervical["art23_screening_method"]["VIA"][c_grp] += 1

                    c_res = str(r.get("art_cervical_result", "")).upper()
                    if "POS" in c_res or "PRECANCER" in c_res:
                        cervical["art23_screening_result"]["Positive (Precancerous lesions)"][c_grp] += 1
                    elif "SUSPECT" in c_res or "INVASIVE" in c_res:
                        cervical["art23_screening_result"]["Suspected Invasive Cancer"][c_grp] += 1
                    else:
                        cervical["art23_screening_result"]["Negative"][c_grp] += 1

                # Treatment in period
                c_rx_date = parse_date(r.get("art_cervical_treatment_date"))
                in_period_c_rx = bool(c_rx_date and (not start_date or c_rx_date >= start_date) and (not end_date or c_rx_date <= end_date))
                if in_period_c_rx:
                    c_grp = get_cervical_age_grp(r.get("age"))
                    c_rx_meth = str(r.get("art_cervical_treatment_method", "")).upper()
                    if "CRYO" in c_rx_meth: cervical["art24_treatment"]["Cryotherapy"][c_grp] += 1
                    elif "LEEP" in c_rx_meth: cervical["art24_treatment"]["LEEP"][c_grp] += 1
                    elif "REFER" in c_rx_meth: cervical["art24_treatment"]["Referred for Invasive Care"][c_grp] += 1
                    else: cervical["art24_treatment"]["Thermal Ablation"][c_grp] += 1
                    cervical["art24_treatment"]["Total Treated"][c_grp] += 1

        # Summary Aggregations
        def row_tot(d): return sum(d.values())
        tot_art1_m = row_tot(art1_m)
        tot_art1_f = row_tot(art1_f)
        tot_art1 = tot_art1_m + tot_art1_f

        tot_l1_m = row_tot(art2_line1_m)
        tot_l1_f = row_tot(art2_line1_f)
        tot_l2_m = row_tot(art2_line2_m)
        tot_l2_f = row_tot(art2_line2_f)
        tot_l3_m = row_tot(art2_line3_m)
        tot_l3_f = row_tot(art2_line3_f)

        tx_curr_m = tot_l1_m + tot_l2_m + tot_l3_m
        tx_curr_f = tot_l1_f + tot_l2_f + tot_l3_f
        tx_curr_total = tx_curr_m + tx_curr_f

        tot_vl_m = row_tot(art3_vl_m)
        tot_vl_f = row_tot(art3_vl_f)
        tot_vl = tot_vl_m + tot_vl_f

        tot_supp_m = row_tot(art4_supp_m)
        tot_supp_f = row_tot(art4_supp_f)
        tot_supp = tot_supp_m + tot_supp_f

        tot_undetect_m = row_tot(art4_undetect_m)
        tot_undetect_f = row_tot(art4_undetect_f)
        tot_undetect = tot_undetect_m + tot_undetect_f

        supp_rate = round(tot_supp / tot_vl * 100, 1) if tot_vl > 0 else 0.0

        # Build formatted TB rows
        tb_formatted_rows = []
        tb_labels = [
            ("art10_screened", "ART 10: Clinically screened for TB during reporting period"),
            ("art11_presumptive", "ART 11: Identified as Presumptive TB"),
            ("art12_evaluated", "ART 12: Presumptive TB evaluated with diagnostic test"),
            ("art13_diagnosed", "ART 13: Diagnosed with Active TB"),
            ("art14_rx_started", "ART 14: Active TB clients initiated on anti-TB treatment"),
            ("art15a_tpt_6h", "ART 15a: Initiated TPT - Regimen 6H (Isoniazid)"),
            ("art15b_tpt_3hp", "ART 15b: Initiated TPT - Regimen 3HP (Isoniazid-Rifapentine)"),
            ("art15c_tpt_3rh", "ART 15c: Initiated TPT - Regimen 3RH (Rifampicin-Isoniazid)"),
            ("art15_tpt_total", "ART 15: Total Initiated TB Preventive Treatment (TPT)"),
            ("art16a_comp_6h", "ART 16a: Completed TPT - Regimen 6H"),
            ("art16b_comp_3hp", "ART 16b: Completed TPT - Regimen 3HP"),
            ("art16c_comp_3rh", "ART 16c: Completed TPT - Regimen 3RH"),
            ("art16_comp_total", "ART 16: Total Completed TB Preventive Treatment (TPT)"),
            ("art17_ever_tpt", "ART 17: Total Ever Received / Completed TPT Course")
        ]

        for k, lbl in tb_labels:
            m_vals = tb_rows[k]["Male"]
            f_vals = tb_rows[k]["Female"]
            m_tot = sum(m_vals.values())
            f_tot = sum(f_vals.values())
            tb_formatted_rows.append({
                "key": k,
                "label": lbl,
                "male": m_vals,
                "male_total": m_tot,
                "female": f_vals,
                "female_total": f_tot,
                "grand_total": m_tot + f_tot
            })

        # Build formatted Cervical rows
        def format_cervical_section(subdict):
            res = []
            for lbl, vals in subdict.items():
                tot = sum(vals.values())
                res.append({"label": lbl, "values": vals, "total": tot})
            return res

        return {
            "columns": age_cols,
            "cervical_columns": cervical_cols,
            "tb_columns": tb_cols,
            "summary": {
                "TX_NEW": tot_art1,
                "TX_CURR": tx_curr_total,
                "TX_CURR_MALE": tx_curr_m,
                "TX_CURR_FEMALE": tx_curr_f,
                "FIRST_LINE": tot_l1_m + tot_l1_f,
                "SECOND_LINE": tot_l2_m + tot_l2_f,
                "THIRD_LINE": tot_l3_m + tot_l3_f,
                "MMD_LT_3M": mmd_breakdown["<3 months"]["Total"],
                "MMD_3_TO_5M": mmd_breakdown["3-5 months"]["Total"],
                "MMD_GE_6M": mmd_breakdown["6+ Months"]["Total"],
                "VL_RESULT_AVAILABLE": tot_vl,
                "VL_SUPPRESSED_1000": tot_supp,
                "VL_SUPPRESSED_50": tot_undetect,
                "VIRAL_SUPPRESSION_RATE": f"{supp_rate}%",
                "INTERRUPTIONS_IIT": continuity["iit"]["Total"],
                "INTERRUPTIONS_STOPPED": continuity["stopped"]["Total"],
                "INTERRUPTIONS_DIED": continuity["died"]["Total"],
                "RESTARTED_ART": continuity["restarted"]["Total"],
                "TRANSFERRED_OUT": continuity["transferred_out"]["Total"],
                "TRANSFERRED_IN": continuity["transferred_in"]["Total"],
                "TB_SCREENED": sum(tb_rows["art10_screened"]["Male"].values()) + sum(tb_rows["art10_screened"]["Female"].values()),
                "TB_PRESUMPTIVE": sum(tb_rows["art11_presumptive"]["Male"].values()) + sum(tb_rows["art11_presumptive"]["Female"].values()),
                "TB_DIAGNOSED": sum(tb_rows["art13_diagnosed"]["Male"].values()) + sum(tb_rows["art13_diagnosed"]["Female"].values()),
                "TB_RX_STARTED": sum(tb_rows["art14_rx_started"]["Male"].values()) + sum(tb_rows["art14_rx_started"]["Female"].values()),
                "TPT_INITIATED": sum(tb_rows["art15_tpt_total"]["Male"].values()) + sum(tb_rows["art15_tpt_total"]["Female"].values()),
                "TPT_COMPLETED": sum(tb_rows["art16_comp_total"]["Male"].values()) + sum(tb_rows["art16_comp_total"]["Female"].values()),
                "AHD_ASSESSED": ahd["art18_assessed"]["Total"],
                "AHD_PRESENTING": ahd["art19_presenting"]["total"]["Total"],
                "CERVICAL_SCREENED": sum(cervical["art23_screening_type"]["Total Screened"].values()),
                "CERVICAL_POSITIVE": sum(cervical["art23_screening_result"]["Positive (Precancerous lesions)"].values()),
                "CERVICAL_TREATED": sum(cervical["art24_treatment"]["Total Treated"].values())
            },
            "art1_newly_started": {
                "male": art1_m, "male_total": tot_art1_m,
                "female": art1_f, "female_total": tot_art1_f,
                "total": {a: art1_m[a] + art1_f[a] for a in age_cols},
                "grand_total": tot_art1,
                "kp_breakdown": art1_kp,
                "initiation_setting": art1_setting
            },
            "art2_currently_on_art": {
                "first_line": {
                    "male": art2_line1_m, "male_total": tot_l1_m,
                    "female": art2_line1_f, "female_total": tot_l1_f,
                    "total": {a: art2_line1_m[a] + art2_line1_f[a] for a in age_cols},
                    "grand_total": tot_l1_m + tot_l1_f
                },
                "second_line": {
                    "male": art2_line2_m, "male_total": tot_l2_m,
                    "female": art2_line2_f, "female_total": tot_l2_f,
                    "total": {a: art2_line2_m[a] + art2_line2_f[a] for a in age_cols},
                    "grand_total": tot_l2_m + tot_l2_f
                },
                "third_line": {
                    "male": art2_line3_m, "male_total": tot_l3_m,
                    "female": art2_line3_f, "female_total": tot_l3_f,
                    "total": {a: art2_line3_m[a] + art2_line3_f[a] for a in age_cols},
                    "grand_total": tot_l3_m + tot_l3_f
                },
                "tx_curr_total": {
                    "male": {a: art2_line1_m[a] + art2_line2_m[a] + art2_line3_m[a] for a in age_cols},
                    "male_total": tx_curr_m,
                    "female": {a: art2_line1_f[a] + art2_line2_f[a] + art2_line3_f[a] for a in age_cols},
                    "female_total": tx_curr_f,
                    "total": {a: art2_line1_m[a] + art2_line2_m[a] + art2_line3_m[a] + art2_line1_f[a] + art2_line2_f[a] + art2_line3_f[a] for a in age_cols},
                    "grand_total": tx_curr_total
                },
                "mmd": mmd_breakdown,
                "dsd_models": art2_dsd,
                "kp_breakdown": art2_kp
            },
            "art3_viral_load": {
                "male": art3_vl_m, "male_total": tot_vl_m,
                "female": art3_vl_f, "female_total": tot_vl_f,
                "total": {a: art3_vl_m[a] + art3_vl_f[a] for a in age_cols},
                "grand_total": tot_vl,
                "kp_breakdown": art3_kp
            },
            "art4_suppression": {
                "suppressed_1000": {
                    "male": art4_supp_m, "male_total": tot_supp_m,
                    "female": art4_supp_f, "female_total": tot_supp_f,
                    "total": {a: art4_supp_m[a] + art4_supp_f[a] for a in age_cols},
                    "grand_total": tot_supp
                },
                "undetectable_50": {
                    "male": art4_undetect_m, "male_total": tot_undetect_m,
                    "female": art4_undetect_f, "female_total": tot_undetect_f,
                    "total": {a: art4_undetect_m[a] + art4_undetect_f[a] for a in age_cols},
                    "grand_total": tot_undetect
                },
                "suppression_rate": f"{supp_rate}%",
                "kp_breakdown": art4_kp
            },
            "treatment_interruption_continuity": continuity,
            "art_tb_coinfection": {
                "columns": tb_cols,
                "rows": tb_formatted_rows
            },
            "advanced_hiv_disease": ahd,
            "cervical_cancer": {
                "columns": cervical_cols,
                "screening_type": format_cervical_section(cervical["art23_screening_type"]),
                "screening_method": format_cervical_section(cervical["art23_screening_method"]),
                "screening_result": format_cervical_section(cervical["art23_screening_result"]),
                "treatment": format_cervical_section(cervical["art24_treatment"])
            }
        }

    @classmethod
    def calculate_tb_msf(cls, records, facility=None, start_date=None, end_date=None):
        """Calculates TB Monthly Summary Form matching TB.pdf."""
        age_cols = ["<1", "1-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50+"]
        
        def make_row_pair():
            return {
                "male": {a: 0 for a in age_cols},
                "female": {a: 0 for a in age_cols}
            }

        data = {
            "Total number of registered new and relapsed TB cases during the reporting period": make_row_pair(),
            "Previously Known Positives": make_row_pair(),
            "Newly Tested Positives": make_row_pair(),
            "HIV Negative": make_row_pair(),
            "Recently Tested Negative": make_row_pair(),
            "Newly Initiated on ART": make_row_pair(),
            "Already on ART": make_row_pair()
        }

        for r in records:
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            age_grp = get_tb_age_bracket(r.get("age"))
            sex = "male" if str(r.get("sex", "")).upper().startswith("M") else "female"

            # Check TB indicators if available in records
            is_tb = "TB" in str(r.get("hts_setting", "")).upper() or "TB" in str(r.get("hts_modality", "")).upper()
            res = str(r.get("hts_result", "")).lower()
            if is_tb:
                data["Total number of registered new and relapsed TB cases during the reporting period"][sex][age_grp] += 1
                if "pos" in res:
                    data["Newly Tested Positives"][sex][age_grp] += 1
                    data["Newly Initiated on ART"][sex][age_grp] += 1
                elif "neg" in res:
                    data["HIV Negative"][sex][age_grp] += 1

        formatted = []
        for label, pair in data.items():
            m_vals = pair["male"]
            f_vals = pair["female"]
            m_lt15 = sum(m_vals.get(a, 0) for a in ["<1", "1-4", "5-9", "10-14"])
            m_15plus = sum(m_vals.get(a, 0) for a in ["15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50+"])
            f_lt15 = sum(f_vals.get(a, 0) for a in ["<1", "1-4", "5-9", "10-14"])
            f_15plus = sum(f_vals.get(a, 0) for a in ["15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50+"])
            m_tot = sum(m_vals.values())
            f_tot = sum(f_vals.values())
            formatted.append({
                "indicator": label,
                "label": label,
                "male": m_vals,
                "m_lt15": m_lt15,
                "m_15plus": m_15plus,
                "male_total": m_tot,
                "m_tot": m_tot,
                "female": f_vals,
                "f_lt15": f_lt15,
                "f_15plus": f_15plus,
                "female_total": f_tot,
                "f_tot": f_tot,
                "grand_total": m_tot + f_tot,
                "total": m_tot + f_tot
            })

        return {"columns": age_cols, "rows": formatted}

    @classmethod
    def calculate_index_msf(cls, records, facility=None, start_date=None, end_date=None, radet_records=None, hts_records=None, registry_lookup=None, registry_hts_pos=None):
        """
        Calculates the official INDEX TESTING MONTHLY SUMMARY FORM (matching index msf.pdf, pages 1 & 2).
        Includes 7 standard sections across 12 age brackets (<1 to 50+):
          1. Number of HIV Positive clients offered index testing
          2. Number of HIV Positive clients accepting index testing
          3. Number of Children enumerated and Partners elicited from index client
          4. Number of contacts of index clients with Known HIV positive status
          5. Number of contacts of index clients with Documented HIV negative status
          6. Number of contacts of index clients tested HIV Positive
          7. Number of contacts of index clients tested HIV Negative
        """
        age_brackets = ["<1", "1-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50+"]

        def get_idx_age(val):
            try:
                a = float(val)
                if a < 1: return "<1"
                if a <= 4: return "1-4"
                if a <= 9: return "5-9"
                if a <= 14: return "10-14"
                if a <= 19: return "15-19"
                if a <= 24: return "20-24"
                if a <= 29: return "25-29"
                if a <= 34: return "30-34"
                if a <= 39: return "35-39"
                if a <= 44: return "40-44"
                if a <= 49: return "45-49"
                return "50+"
            except:
                return "25-29"

        # Demographics lookup: combine active radet/hts records with persistent registry_lookup
        lookup = dict(registry_lookup or {})
        if radet_records:
            for r in radet_records:
                pid = str(r.get("patient_id") or "").strip()
                code = str(r.get("client_code") or r.get("unique_id") or r.get("hospital_number") or "").strip()
                sex = str(r.get("sex") or "").strip()
                age = r.get("age")
                lp = parse_date(r.get("art_refill_date"))
                info = {"sex": sex, "age": age, "last_pickup": lp}
                if pid: lookup[pid] = info
                if code: lookup[code] = info

        if hts_records:
            for r in hts_records:
                pid = str(r.get("patient_id") or "").strip()
                code = str(r.get("client_code") or "").strip()
                sex = str(r.get("sex") or "").strip()
                age = r.get("age")
                dt = parse_date(r.get("hts_date"))
                res = str(r.get("hts_result") or "").strip().upper()
                if pid and pid not in lookup: lookup[pid] = {"sex": sex, "age": age, "hts_date": dt, "is_pos": "POS" in res}
                if code and code not in lookup: lookup[code] = {"sex": sex, "age": age, "hts_date": dt, "is_pos": "POS" in res}

        # Master index lookup from index report records
        idx_by_pid = {}
        idx_by_code = {}
        for r in (records or []):
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            pid = str(r.get("patient_id") or "").strip()
            code = str(r.get("client_code") or r.get("index_client_code") or "").strip()
            offered = str(r.get("index_offered") or "").strip().upper() in ["YES", "1", "TRUE"]
            accepted = str(r.get("index_accepted") or "").strip().upper() in ["YES", "1", "TRUE"]
            entry = str(r.get("index_entry_point") or r.get("hts_setting") or "").strip()
            dto = parse_date(r.get("index_date_offered") or r.get("index_date_elicited") or r.get("hts_date"))

            info = {"pid": pid, "code": code, "offered": offered, "accepted": accepted, "entry": entry, "dto": dto}
            if pid and pid not in ["nan", "None", ""]:
                if pid not in idx_by_pid:
                    idx_by_pid[pid] = info
                else:
                    if offered: idx_by_pid[pid]["offered"] = True
                    if accepted: idx_by_pid[pid]["accepted"] = True
            if code and code not in ["nan", "None", ""]:
                if code not in idx_by_code:
                    idx_by_code[code] = info
                else:
                    if offered: idx_by_code[code]["offered"] = True
                    if accepted: idx_by_code[code]["accepted"] = True

        combined_clients = {}

        # Stream 1: All Index Report clients active in this reporting period
        # Evaluates Date Offered, Date Elicited, Date Tested, or matching RADET last pickup date in period
        for r in (records or []):
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            pid = str(r.get("patient_id") or "").strip()
            code = str(r.get("client_code") or r.get("index_client_code") or "").strip()
            client_key = pid or code
            if not client_key or client_key in ["nan", "None"]: continue

            dto = parse_date(r.get("index_date_offered"))
            dte = parse_date(r.get("index_date_elicited"))
            dtt = parse_date(r.get("index_date_tested") or r.get("hts_date"))

            reg = lookup.get(pid) or lookup.get(code) or {}
            lp = parse_date(reg.get("last_pickup"))

            in_period = False
            if dto and (not start_date or dto >= start_date) and (not end_date or dto <= end_date):
                in_period = True
            elif dte and (not start_date or dte >= start_date) and (not end_date or dte <= end_date):
                in_period = True
            elif dtt and (not start_date or dtt >= start_date) and (not end_date or dtt <= end_date):
                in_period = True
            elif lp and (not start_date or lp >= start_date) and (not end_date or lp <= end_date):
                in_period = True
            elif not start_date and not end_date:
                in_period = True

            if in_period:
                offered = str(r.get("index_offered") or "").strip().upper() in ["YES", "1", "TRUE"]
                accepted = str(r.get("index_accepted") or "").strip().upper() in ["YES", "1", "TRUE"]
                entry = str(r.get("index_entry_point") or r.get("hts_setting") or "").strip()
                is_comm = "COMMUNITY" in entry.upper() or "OUTREACH" in entry.upper() or "MOBILE" in entry.upper()
                setting = "Community" if is_comm else "Facility"

                sex_raw = str(reg.get("sex") or "").strip().upper()
                sex = "Male" if sex_raw.startswith("M") else "Female"
                age = reg.get("age") or 30

                if client_key not in combined_clients:
                    combined_clients[client_key] = {
                        "pid": pid, "code": code, "sex": sex, "age": age,
                        "setting": setting, "offered": offered, "accepted": accepted, "source": "INDEX_FILE"
                    }
                else:
                    if offered: combined_clients[client_key]["offered"] = True
                    if accepted: combined_clients[client_key]["accepted"] = True

        # Stream 2: HTS Positives in period (newly diagnosed positives)
        hts_source = hts_records if hts_records else (registry_hts_pos or [])
        for r in hts_source:
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            res = str(r.get("hts_result") or "POS").strip().upper()
            dt = parse_date(r.get("hts_date") or r.get("date"))
            if "POS" in res:
                in_window = True
                if dt:
                    if start_date and dt < start_date: in_window = False
                    if end_date and dt > end_date: in_window = False
                elif start_date or end_date:
                    in_window = False

                if in_window:
                    pid = str(r.get("patient_id") or r.get("pid") or "").strip()
                    code = str(r.get("client_code") or r.get("code") or "").strip()
                    client_key = pid or code
                    if client_key and client_key not in combined_clients and client_key not in ["nan", "None"]:
                        sex_raw = str(r.get("sex") or "").strip().upper()
                        sex = "Male" if sex_raw.startswith("M") else "Female"
                        age = r.get("age") or 30
                        setting = str(r.get("hts_setting") or "")
                        is_comm = "COMMUNITY" in setting.upper() or "OUTREACH" in setting.upper()
                        combined_clients[client_key] = {
                            "pid": pid, "code": code, "sex": sex, "age": age,
                            "setting": "Community" if is_comm else "Facility", "offered": True, "accepted": True, "source": "HTS_POS"
                        }

        # Stream 3: RADET Pickups in period (clients on ART receiving pharmacy refills who were indexed)
        if radet_records:
            for r in radet_records:
                if should_filter_facility(facility):
                    fac = r.get("facility")
                    if fac and facility.lower() not in str(fac).lower(): continue

                lp = parse_date(r.get("art_refill_date"))
                if lp and (not start_date or lp >= start_date) and (not end_date or lp <= end_date):
                    pid = str(r.get("patient_id") or "").strip()
                    code = str(r.get("client_code") or r.get("unique_id") or r.get("hospital_number") or "").strip()
                    client_key = pid or code
                    if (client_key in idx_by_pid or client_key in idx_by_code) and client_key not in combined_clients:
                        sex_raw = str(r.get("sex") or "").strip().upper()
                        sex = "Male" if sex_raw.startswith("M") else "Female"
                        age = r.get("age") or 30
                        idx_info = idx_by_pid.get(pid) or idx_by_code.get(code) or {}
                        combined_clients[client_key] = {
                            "pid": pid, "code": code, "sex": sex, "age": age,
                            "setting": "Facility", "offered": idx_info.get("offered", True),
                            "accepted": idx_info.get("accepted", True), "source": "RADET_PICKUP"
                        }

        # Grids
        client_cols = ["Facility Male", "Facility Female", "Community Male", "Community Female"]
        grid_offered = {a: {c: 0 for c in client_cols} for a in age_brackets}
        grid_accepted = {a: {c: 0 for c in client_cols} for a in age_brackets}

        contact_cols = [
            "Children Facility Male", "Children Facility Female", "Children Community Male", "Children Community Female",
            "Partners Facility Male", "Partners Facility Female", "Partners Community Male", "Partners Community Female"
        ]
        grid_elicited = {a: {c: 0 for c in contact_cols} for a in age_brackets}
        grid_known_pos = {a: {c: 0 for c in contact_cols} for a in age_brackets}
        grid_doc_neg = {a: {c: 0 for c in contact_cols} for a in age_brackets}
        grid_tested_pos = {a: {c: 0 for c in contact_cols} for a in age_brackets}
        grid_tested_neg = {a: {c: 0 for c in contact_cols} for a in age_brackets}

        total_offered = 0
        total_accepted = 0
        total_elicited = 0
        total_known_pos = 0
        total_doc_neg = 0
        total_tested_pos = 0
        total_tested_neg = 0

        # Populate Section 1 (Offered) & Section 2 (Accepted)
        for c in combined_clients.values():
            ab = get_idx_age(c["age"])
            col_name = f"{c['setting']} {c['sex']}"
            if c["offered"]:
                grid_offered[ab][col_name] += 1
                total_offered += 1
            if c["accepted"]:
                grid_accepted[ab][col_name] += 1
                total_accepted += 1

        # Populate Sections 3 - 7 (Contacts) from index records
        for r in (records or []):
            if should_filter_facility(facility):
                fac = r.get("facility")
                if fac and facility.lower() not in str(fac).lower(): continue

            entry_raw = (str(r.get("index_entry_point") or "") + " " + str(r.get("hts_setting") or "")).strip().upper()
            setting = "Community" if ("COMMUNITY" in entry_raw or "OUTREACH" in entry_raw) else "Facility"

            cid = str(r.get("index_contact_id") or "").strip()
            if cid and cid != "None" and cid != "nan":
                c_sex_str = str(r.get("sex") or r.get("contact_sex") or "").strip().upper()
                contact_sex = "Male" if c_sex_str.startswith("M") else "Female"
                contact_age = r.get("age") or r.get("contact_age") or 0
                contact_age_bracket = get_idx_age(contact_age)

                try:
                    ca_num = float(contact_age)
                except:
                    ca_num = 25

                rel = str(r.get("index_relationship") or "").strip().lower()
                is_child = ca_num < 15
                prefix = "Children" if is_child else "Partners"
                target_col = f"{prefix} {setting} {contact_sex}"

                dte = parse_date(r.get("index_date_elicited") or r.get("index_date_offered") or r.get("hts_date"))
                in_elicit_window = True
                if dte:
                    if start_date and dte < start_date: in_elicit_window = False
                    if end_date and dte > end_date: in_elicit_window = False
                elif start_date or end_date:
                    in_elicit_window = False

                if in_elicit_window and not is_excluded_contact_name(r.get("index_contact_name"), "index_contact_name" in r):
                    grid_elicited[contact_age_bracket][target_col] += 1
                    total_elicited += 1

                    kp = str(r.get("index_known_pos") or "").strip().upper()
                    if kp in ["YES", "1", "POS", "POSITIVE"]:
                        grid_known_pos[contact_age_bracket][target_col] += 1
                        total_known_pos += 1

                dth = parse_date(r.get("index_date_tested") or r.get("hts_date") or r.get("index_date_elicited"))
                in_hts_window = True
                if dth:
                    if start_date and dth < start_date: in_hts_window = False
                    if end_date and dth > end_date: in_hts_window = False
                elif start_date or end_date:
                    in_hts_window = False

                if in_hts_window:
                    res = str(r.get("index_result") or r.get("hts_result") or "").strip().upper()
                    if "POS" in res:
                        grid_tested_pos[contact_age_bracket][target_col] += 1
                        total_tested_pos += 1
                    elif "NEG" in res:
                        grid_tested_neg[contact_age_bracket][target_col] += 1
                        total_tested_neg += 1
                    elif "DOC" in res or "PREV" in res:
                        grid_doc_neg[contact_age_bracket][target_col] += 1
                        total_doc_neg += 1

        def format_client_table(grid, title, total_label, tid):
            rows = []
            col_totals = {c: 0 for c in client_cols}
            grand_total = 0
            for a in age_brackets:
                row_vals = {c: grid[a][c] for c in client_cols}
                row_sum = sum(row_vals.values())
                row_vals["Total"] = row_sum
                grand_total += row_sum
                for c in client_cols: col_totals[c] += row_vals[c]
                rows.append({"age": a, "values": row_vals, "total": row_sum})
            col_totals["Total"] = grand_total
            return {
                "id": tid, "title": title, "total_label": total_label, "type": "clients",
                "columns": client_cols + ["Total"], "rows": rows, "total_row": col_totals, "grand_total": grand_total
            }

        def format_contact_table(grid, title, total_label, tid):
            rows = []
            col_totals = {c: 0 for c in contact_cols}
            grand_total = 0
            for a in age_brackets:
                row_vals = {}
                row_sum = 0
                is_under_15 = a in ["<1", "1-4", "5-9", "10-14"]
                for c in contact_cols:
                    if c.startswith("Children") and not is_under_15:
                        row_vals[c] = None
                    elif c.startswith("Partners") and is_under_15:
                        row_vals[c] = None
                    else:
                        v = grid[a][c]
                        row_vals[c] = v
                        row_sum += v
                        col_totals[c] += v
                row_vals["Total"] = row_sum
                grand_total += row_sum
                rows.append({"age": a, "values": row_vals, "total": row_sum})
            col_totals["Total"] = grand_total
            return {
                "id": tid, "title": title, "total_label": total_label, "type": "contacts",
                "columns": contact_cols + ["Total"], "rows": rows, "total_row": col_totals, "grand_total": grand_total
            }

        t1 = format_client_table(grid_offered, "Number of HIV Positive clients offered index testing", "Total number of HIV Positive clients offered index testing", "offered")
        t2 = format_client_table(grid_accepted, "Number of HIV Positive clients accepting index testing", "Total number of HIV Positive clients accepting index testing", "accepted")
        t3 = format_contact_table(grid_elicited, "Number of Children enumerated and Partners elicited from index client", "Total number of Children enumerated and Partners elicited", "elicited")
        t4 = format_contact_table(grid_known_pos, "Number of contacts of index clients with Known HIV positive status", "Total number of contacts of index clients with Known HIV positive status", "known_pos")
        t5 = format_contact_table(grid_doc_neg, "Number of contacts of index clients with Documented HIV negative status", "Total number of contacts of index clients with a Documented HIV negative status", "documented_neg")
        t6 = format_contact_table(grid_tested_pos, "Number of contacts of index clients tested HIV Positive", "Total number of contacts of index clients tested HIV positive", "tested_pos")
        t7 = format_contact_table(grid_tested_neg, "Number of contacts of index clients tested HIV Negative", "Total number of contacts of index clients tested HIV negative", "tested_neg")

        acc_rate = round(total_accepted / total_offered * 100, 1) if total_offered > 0 else 0.0
        elicit_ratio = round(total_elicited / total_accepted, 2) if total_accepted > 0 else 0.0
        total_tested = total_tested_pos + total_tested_neg
        pos_yield = round(total_tested_pos / total_tested * 100, 2) if total_tested > 0 else 0.0

        return {
            "summary": {
                "OFFERED": total_offered,
                "ACCEPTED": total_accepted,
                "ACCEPTANCE_RATE": f"{acc_rate}%",
                "CONTACTS_ELICITED": total_elicited,
                "ELICITATION_RATIO": elicit_ratio,
                "KNOWN_POS": total_known_pos,
                "DOCUMENTED_NEG": total_doc_neg,
                "TESTED_POS": total_tested_pos,
                "TESTED_NEG": total_tested_neg,
                "TOTAL_TESTED": total_tested,
                "POS_YIELD": f"{pos_yield}%"
            },
            "tables": [t1, t2, t3, t4, t5, t6, t7]
        }

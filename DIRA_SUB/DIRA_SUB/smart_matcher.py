import re
import datetime

class SmartColumnMatcher:
    """
    Intelligently maps varying, modified, or reordered column headers in health facility files
    to standardized indicator fields using token sets, fuzzy keyword matching, and semantic content inspection.
    """
    
    FIELD_ALIASES = {
        # Common
        "facility": [
            "facility", "facility name", "health facility", "site", "site name", "facility_name", "centre", "center", "datim facility"
        ],
        "state": ["state", "state name"],
        "lga": ["lga", "lga name", "local government"],
        "patient_id": [
            "patient id", "patient identifier", "client id", "patient uuid", "hospital num", "hospital number"
        ],
        "client_code": [
            "index client code/unique id", "index client code", "client code", "unique id", "art number", "unique art number"
        ],
        "age": ["age", "current age", "age at visit", "age in years", "client age", "client age in years", "index contact's age", "contact age"],
        "sex": ["sex", "gender", "client sex", "sex child", "index contact's sex", "contact sex"],
        "contact_age": ["index contact's age", "contact age", "contact's age"],
        "contact_sex": ["index contact's sex", "contact sex", "contact's sex"],
        "date_of_birth": ["date of birth", "dob", "birth date", "date of birth (yyyy-mm-dd)"],
        
        # HTS Fields
        "hts_date": [
            "date of current hiv testing (yyyy-mm-dd)", "date of current hiv testing", "date tested for hiv",
            "date client was tested for hiv", "date of visit (yyyy-mm-dd)", "date of visit", "hts date",
            "testing date", "date tested", "visit date", "test date", "date of test"
        ],
        "hts_result": [
            "final hiv test result", "hiv test result", "final result", "test result", "hiv status", "final hiv result", "hiv result"
        ],
        "hts_setting": ["setting", "hts setting", "client setting"],
        "hts_testing_setting": [
            "testing setting", "test setting", "service delivery point", "service point", "hts testing setting"
        ],
        "hts_modality": [
            "modality", "service delivery modality", "testing modality", "hts modality"
        ],
        "hts_counseling": ["counseling type", "type of counseling"],
        "hts_previously_tested": [
            "previously tested", "client previously tested", "tested previously"
        ],
        "hts_tested_this_year": [
            "have you been tested for hiv before within this year?",
            "have you been tested for hiv before within this year",
            "have you ever tested for hiv in the previous year?",
            "have you ever tested for hiv in the previous year",
            "tested before within this year", "previously tested within this year",
            "tested for hiv before within this year", "tested in previous year"
        ],
        "hts_previous_result": [
            "previous hts test result", "previous test result", "previous result", "previous hiv test result"
        ],
        
        # Index Testing Fields
        "index_offered": ["offered index testing", "index offered", "offered", "index testing offered"],
        "index_accepted": ["accepted index testing", "index accepted", "accepted", "index testing accepted"],
        "index_date_offered": ["date offered index testing", "date offered", "offered date"],
        "index_date_elicited": ["date of elicitation", "elicitation date", "date elicited", "elicited date"],
        "index_contact_id": ["index contact id", "contact id", "contact code", "contact identifier"],
        "index_contact_name": ["name of contact", "contact name", "index contact name"],
        "index_relationship": ["relationship to index", "relationship", "relation", "contact relationship"],
        "index_known_pos": ["known hiv positive", "known positive", "previously known positive"],
        "index_date_tested": ["date of hts (dd-mm-yyyy)", "date of hts", "date tested", "hts date", "date of test"],
        "index_result": ["hiv test result", "test result", "final hiv test result", "contact result"],
        "index_linked": ["date linked to treatment & care", "date linked to treatment", "date linked", "linked to art", "unique art number (uan)", "unique art number", "uan", "art number"],
        "index_entry_point": ["index client entry point", "client entry point", "entry point"],

        # PMTCT Fields
        "pmtct_date": [
            "date tested for hiv", "date of registration in index pregnancy", "anc registration date", "visit date", "registration date"
        ],
        "pmtct_reg_date": ["date of registration in index pregnancy", "anc registration date", "date of registration", "reg date"],
        "pmtct_test_date": ["date tested for hiv", "date client was tested for hiv", "date of current hiv testing"],
        "pmtct_entry": ["point of entry", "entry point", "service point"],
        "pmtct_modality": ["modality", "pmtct modality"],
        "pmtct_prev_pos": [
            "previously known hiv+ result", "previously known hiv+", "previously known positive", "known positive", "known pos"
        ],
        "pmtct_result": ["hiv test result", "test result", "hiv status", "final test result"],
        "pmtct_maternal_art": ["mother''s art start date", "mother art start date", "timing of art initiation in mother", "maternal art", "mother art"],
        "pmtct_syphilis": ["syphilis test result", "syphilis result", "syphilis test"],
        "pmtct_syphilis_treatment": ["syphilis treatment & referral result", "syphilis treatment and referral", "syphilis treatment"],
        "pmtct_hbv": ["hepatitis b test result", "hepatitis b result", "hep b result", "hbv result"],
        "pmtct_hbv_known": ["known hbv positive", "previously known hbv positive"],
        "pmtct_hbv_treatment": ["hepatitis b treatment and referral", "hepatitis b treatment", "hbv treatment"],
        "pmtct_retest_date": ["date of maternal retesting", "maternal retest date", "retest date"],
        "pmtct_retest_result": ["maternal retesting result", "retesting result", "retest result"],
        "pmtct_early_detect": ["hiv early detect result", "early detect result"],
        "pmtct_acute_suspect": ["suspected acute infection", "acute infection"],
        "pmtct_spoke_referral": ["referred from spokes site", "spokes site", "spoke referral"],
        "pmtct_viral_load": ["viral load", "vl result"],
        "pmtct_pregnancy_status": ["pregnancy status", "pregnant", "client pregnancy status"],

        # HEI (Child Follow-Up) Fields
        "hei_delivery_date": ["date of delivery", "delivery date", "dob child", "child date of birth", "child dob"],
        "hei_delivery_place": ["place of delivery", "delivery place"],
        "hei_outcome": ["birth outcome", "infant outcome", "child status"],
        "hei_arv_proph": ["date of arv prophylaxis commencemment", "arv prophylaxis", "date of arv prophylaxis", "prophylaxis timing"],
        "hei_arv_proph_type": ["type of prophylaxis (epnp or regular)", "type of prophylaxis", "prophylaxis type", "arv prophylaxis type", "arv regimen"],
        "hei_pcr_date": ["date of first dna pcr sample collection", "1st dna pcr sample collection date", "1st dna pcr", "eid date", "pcr sample date"],
        "hei_pcr_result": ["result of first dna pcr test", "1st dna pcr result", "pcr result", "eid result", "dna pcr result"],
        "hei_pcr_result_date": ["date first dna pcr result was received", "first dna pcr result date"],
        "hei_pcr2_date": ["date of second dna pcr test sample collection", "second dna pcr date", "2nd dna pcr date", "second dna pcr"],
        "hei_pcr2_result": ["result of second dna pcr test", "second dna pcr result", "2nd dna pcr result"],
        "hei_pcr2_result_date": ["date second dna pcr result was received", "second dna pcr result date"],
        "hei_child_art_date": ["child's art start date", "child art start date", "child art date"],
        "hei_final_date": ["date of child final outcome test", "child final outcome date"],
        "hei_final_result": ["result (child final outcome)", "child final outcome result", "final outcome"],
        "hei_mother_art_timing": ["mother's status\ttiming of art initiation in mother", "mother's status timing of art initiation in mother", "timing of art initiation in mother"],
        "hei_mother_art_start": ["mother's art start date"],
        "hei_mother_vl": ["vl result at 32-36 weeks ga", "current viral load result"],
        "hei_mother_vl_date": ["date of current vl", "date of vl result at 32-36 weeks ga"],

        # ART MSF Fields
        "art_registration_date": ["date of registration", "date of registration (yyyy-mm-dd)", "registration date", "reg date", "date registered"],
        "art_start_date": ["art start date (yyyy-mm-dd)", "art start date", "date art started", "treatment start date", "art initiation date"],
        "art_current_status": ["current art status", "current status", "art status", "patient status"],
        "art_status_date": ["date of current art status", "date current status (yyyy-mm-dd)", "date current status", "status date"],
        "art_refill_date": ["last pickup date (yyyy-mm-dd)", "last pickup date", "date of last refill", "last refill date", "refill date", "pickup date"],
        "art_refill_duration": ["months of arv refill", "last refill duration (days)", "last refill duration", "refill duration", "days of refill", "refill days"],
        "art_regimen": ["current art regimen", "current regimen", "regimen", "arv regimen"],
        "art_regimen_line": ["current regimen line", "regimen line", "line"],
        "art_clinical_stage": ["clinical staging at last visit", "clinical stage", "clinical staging"],
        "art_cd4": ["last cd4 count", "cd4 count", "cd4"],
        "art_cd4_date": ["date of last cd4 count", "cd4 date"],
        "art_viral_load": ["current viral load (c/ml)", "current viral load", "last viral load", "viral load", "vl result", "current vl"],
        "art_vl_date": ["date of current viral load (yyyy-mm-dd)", "date of last viral load (yyyy-mm-dd)", "date of current viral load", "vl date", "viral load date"],
        "art_previous_status": ["previous art status"],
        "art_care_entry": ["care entry point", "entry point"],
        "art_tb_screened_date": ["date of tb screening (yyyy-mm-dd)", "date of tb screening", "tb screening date"],
        "art_tb_status": ["tb status", "tb screening status", "tb screening type"],
        "art_tb_sample_date": ["date of tb sample collection (yyyy-mm-dd)", "date of tb sample collection"],
        "art_tb_test_type": ["tb diagnostic test type"],
        "art_tb_result": ["tb diagnostic result"],
        "art_tb_treatment_start": ["date of start of tb treatment (yyyy-mm-dd)", "date of start of tb treatment"],
        "art_tpt_start": ["date of tpt start (yyyy-mm-dd)", "date of tpt start", "tpt start date"],
        "art_tpt_type": ["tpt type", "type of tpt"],
        "art_tpt_completion_date": ["tpt completion date (yyyy-mm-dd)", "tpt completion date"],
        "art_tpt_completion_status": ["tpt completion status"],
        "art_tpt_eligible": ["eligible for tpt", "tpt eligible"],
        "art_enrollment_setting": ["art enrollment setting", "enrollment setting"],
        "art_dsd_model": ["current dsd model", "model devolved to", "dsd model"],
        "art_cervical_screening_date": ["date of cervical cancer screening (yyyy-mm-dd)", "date of cervical cancer screening"],
        "art_cervical_screening_type": ["cervical cancer screening type", "screening type"],
        "art_cervical_screening_method": ["cervical cancer screening method", "screening method"],
        "art_cervical_result": ["result of cervical cancer screening"],
        "art_cervical_treatment_date": ["date of precancerous lesions treatment (yyyy-mm-dd)", "date of precancerous lesions treatment"],
        "art_cervical_treatment_method": ["precancerous lesions treatment methods"],
        "art_verification_outcome": ["client verification outcome", "verification outcome", "client verification status"],
        "kp_type": ["kp type", "kp typology", "target population", "key population", "kp"]
    }

    @classmethod
    def clean_header(cls, text):
        if not text:
            return ""
        s = str(text).lower().strip()
        s = re.sub(r'[\(\)\[\]_\-\.\/\\]', ' ', s)
        s = re.sub(r'\s+', ' ', s).strip()
        return s

    @classmethod
    def token_similarity(cls, str1, str2):
        t1 = set(cls.clean_header(str1).split())
        t2 = set(cls.clean_header(str2).split())
        if not t1 or not t2: return 0
        intersection = t1.intersection(t2)
        return len(intersection) / max(len(t1), len(t2))

    @classmethod
    def is_row_data(cls, row_vals):
        """Checks if a row looks more like data than a header row."""
        if not row_vals:
            return False
        non_empty = [v for v in row_vals if v is not None and str(v).strip()]
        if not non_empty:
            return False

        # Look for dates, UUIDs, numeric ages, or known names
        data_signals = 0
        for val in non_empty:
            if isinstance(val, (datetime.date, datetime.datetime)):
                data_signals += 2
                continue
            s = str(val).strip()
            # UUID
            if re.match(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', s, re.I):
                data_signals += 3
            # Date string
            elif re.match(r'^\d{4}-\d{2}-\d{2}', s) or re.match(r'^\d{1,2}[-/]\d{1,2}[-/]\d{4}', s):
                data_signals += 2
            # Specific values
            elif s.upper() in ["YES", "NO", "MALE", "FEMALE", "BIOLOGICAL CHILD"]:
                data_signals += 2
            elif "CENTRE" in s.upper() or "HOSPITAL" in s.upper():
                data_signals += 1

        return data_signals >= 3

    @classmethod
    def map_columns(cls, actual_headers, sample_rows=None):
        """
        Maps headers to fields. If actual_headers is actually a data row,
        performs semantic content inspection over sample_rows.
        """
        mapping = {}
        cleaned_actual = [cls.clean_header(h) for h in actual_headers]

        # 1. Standard Header Mapping
        for field_name, aliases in cls.FIELD_ALIASES.items():
            best_idx = None
            best_score = 0

            for actual_idx, clean_act in enumerate(cleaned_actual):
                if not clean_act:
                    continue

                for alias in aliases:
                    clean_alias = cls.clean_header(alias)
                    
                    if clean_act == clean_alias:
                        best_score = 100
                        best_idx = actual_idx
                        break

                    sim = cls.token_similarity(clean_act, clean_alias)
                    if sim >= 0.5:
                        score = sim * 90
                        if score > best_score:
                            best_score = score
                            best_idx = actual_idx

                    if clean_alias in clean_act or clean_act in clean_alias:
                        score = (len(clean_alias) / max(len(clean_act), len(clean_alias))) * 85
                        if score > best_score:
                            best_score = score
                            best_idx = actual_idx

                if best_score == 100:
                    break

            if best_idx is not None and best_score >= 45:
                mapping[field_name] = {
                    "index": best_idx,
                    "original_name": str(actual_headers[best_idx]),
                    "score": round(best_score)
                }

        # 2. Semantic Fallback if headers were missing / data row
        if len(mapping) < 3 and sample_rows:
            semantic_map = cls.inspect_sample_data(sample_rows)
            for k, v in semantic_map.items():
                if k not in mapping:
                    mapping[k] = v

        return mapping

    @classmethod
    def inspect_sample_data(cls, sample_rows):
        """Semantically detects column types by inspecting values across rows."""
        semantic_map = {}
        if not sample_rows:
            return semantic_map

        num_cols = max(len(r) for r in sample_rows)
        yes_no_cols = []

        for c in range(num_cols):
            vals = [r[c] for r in sample_rows if c < len(r) and r[c] is not None]
            val_strs = [str(v).strip().upper() for v in vals if str(v).strip()]
            if not val_strs:
                continue

            # Facility
            if any('HEALTH CENTRE' in v or 'HOSPITAL' in v or 'CLINIC' in v or 'GH' in v for v in val_strs):
                if "facility" not in semantic_map:
                    semantic_map["facility"] = {"index": c, "original_name": f"Col_{c}_Facility", "score": 90}

            # Setting
            if set(val_strs).issubset({'FACILITY', 'COMMUNITY', 'COMMUNITY*'}):
                if "hts_setting" not in semantic_map:
                    semantic_map["hts_setting"] = {"index": c, "original_name": f"Col_{c}_Setting", "score": 90}

            # Sex
            if set(val_strs).issubset({'MALE', 'FEMALE', 'M', 'F'}):
                if "sex" not in semantic_map:
                    semantic_map["sex"] = {"index": c, "original_name": f"Col_{c}_Sex", "score": 90}

            # Relationship
            if any('CHILD' in v or 'PARTNER' in v or 'SPOUSE' in v for v in val_strs):
                if "index_relationship" not in semantic_map:
                    semantic_map["index_relationship"] = {"index": c, "original_name": f"Col_{c}_Relationship", "score": 90}

            # Dates
            has_dates = any(
                isinstance(v, (datetime.date, datetime.datetime)) or
                (isinstance(v, str) and len(v) >= 10 and (v[4] == '-' or (len(v) > 2 and v[2] == '/')))
                for v in vals
            )
            if has_dates:
                if "index_date_offered" not in semantic_map:
                    semantic_map["index_date_offered"] = {"index": c, "original_name": f"Col_{c}_Date", "score": 90}
                if "hts_date" not in semantic_map:
                    semantic_map["hts_date"] = {"index": c, "original_name": f"Col_{c}_Date", "score": 90}

            # Results
            if any('POSITIVE' in v or 'NEGATIVE' in v for v in val_strs):
                if "index_result" not in semantic_map:
                    semantic_map["index_result"] = {"index": c, "original_name": f"Col_{c}_Result", "score": 90}
                if "hts_result" not in semantic_map:
                    semantic_map["hts_result"] = {"index": c, "original_name": f"Col_{c}_Result", "score": 90}

            # Age
            try:
                nums = [float(v) for v in val_strs]
                if all(0 <= n <= 100 for n in nums) and "age" not in semantic_map:
                    semantic_map["age"] = {"index": c, "original_name": f"Col_{c}_Age", "score": 85}
            except Exception:
                pass

            # Yes/No columns
            if set(val_strs).issubset({'YES', 'NO', 'Y', 'N', '1', '0'}):
                yes_no_cols.append(c)

        if len(yes_no_cols) >= 1 and "index_offered" not in semantic_map:
            semantic_map["index_offered"] = {"index": yes_no_cols[0], "original_name": f"Col_{yes_no_cols[0]}_Offered", "score": 80}
        if len(yes_no_cols) >= 2 and "index_accepted" not in semantic_map:
            semantic_map["index_accepted"] = {"index": yes_no_cols[1], "original_name": f"Col_{yes_no_cols[1]}_Accepted", "score": 80}
        if len(yes_no_cols) >= 3 and "index_known_pos" not in semantic_map:
            semantic_map["index_known_pos"] = {"index": yes_no_cols[2], "original_name": f"Col_{yes_no_cols[2]}_KnownPos", "score": 80}

        return semantic_map

    @classmethod
    def identify_file_type(cls, actual_headers, filename=""):
        if filename:
            fn = filename.upper()
            if "INDEX" in fn or "FAMILY" in fn: return "INDEX"
            if "PMTCT" in fn and "CHILD" not in fn: return "PMTCT"
            if "CHILD" in fn or "HEI" in fn: return "HEI"
            if "RADET" in fn or "PATIENT" in fn or "ART" in fn: return "ART"
            if "HTS" in fn: return "HTS"
            if "AHD" in fn or "TB" in fn: return "AHD"

        cleaned = " ".join([cls.clean_header(h) for h in actual_headers])
        
        scores = {"HTS": 0, "INDEX": 0, "PMTCT": 0, "HEI": 0, "ART": 0, "AHD": 0}
        
        if "final hiv test result" in cleaned or "date of current hiv testing" in cleaned or "recency test" in cleaned:
            scores["HTS"] += 30
        if "elicitation" in cleaned or "offered index" in cleaned or "relationship to index" in cleaned or "biological child" in cleaned:
            scores["INDEX"] += 25
        if "dna pcr" in cleaned or "prophylaxis" in cleaned or "hei" in cleaned or "exposed infant" in cleaned:
            scores["HEI"] += 25
        if "anc" in cleaned or "pmtct" in cleaned or "pregnancy" in cleaned or "maternal" in cleaned:
            scores["PMTCT"] += 25
        if "regimen" in cleaned or "refill duration" in cleaned or "art start" in cleaned or "tx" in cleaned:
            scores["ART"] += 25
        if "cd4" in cleaned or "crag" in cleaned or "tb lam" in cleaned or "ahd" in cleaned:
            scores["AHD"] += 25
        if "hts" in cleaned or "modality" in cleaned or "counseling" in cleaned:
            scores["HTS"] += 10

        best_type = max(scores, key=scores.get)
        return best_type if scores[best_type] > 0 else "UNKNOWN"

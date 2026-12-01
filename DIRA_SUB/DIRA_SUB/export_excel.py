import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message=".*Workbook contains no default style.*")
import openpyxl
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from dhis_mappings import DPT_AGE_COLUMNS

def generate_report_workbook(reports_data, output_path):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)  # Remove default blank sheet

    title_font = Font(name="Segoe UI", size=13, bold=True, color="0F172A")
    meta_font = Font(name="Segoe UI", size=10, italic=True, color="475569")
    header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
    cell_font = Font(name="Segoe UI", size=10)
    bold_cell_font = Font(name="Segoe UI", size=10, bold=True)
    
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")  # Navy Blue
    male_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")    # Blue
    female_fill = PatternFill(start_color="DB2777", end_color="DB2777", fill_type="solid")  # Pink/Rose
    total_fill = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid")   # Teal
    section_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid") # Light Grey
    
    thin_border = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1')
    )

    age_cols = DPT_AGE_COLUMNS
    fac = reports_data.get("facility", "Health Facility")
    s_date = reports_data.get("start_date", "")
    e_date = reports_data.get("end_date", "")

    # Helper function to write 26-column gender/age matrix (like HTS or Index)
    def write_gender_matrix(ws, title, rows):
        ws.views.sheetView[0].showGridLines = True
        ws.cell(1, 1, title).font = title_font
        ws.cell(2, 1, f"Facility: {fac} | Period: {s_date} to {e_date}").font = meta_font

        ws.cell(4, 1, "Indicator / Service Point").font = header_font
        ws.cell(4, 1).fill = header_fill

        ws.cell(3, 2, "Male").font = header_font
        ws.cell(3, 2).fill = male_fill
        ws.cell(3, 2).alignment = Alignment(horizontal="center")
        ws.merge_cells(start_row=3, start_column=2, end_row=3, end_column=13)

        ws.cell(3, 14, "Female").font = header_font
        ws.cell(3, 14).fill = female_fill
        ws.cell(3, 14).alignment = Alignment(horizontal="center")
        ws.merge_cells(start_row=3, start_column=14, end_row=3, end_column=25)

        ws.cell(3, 26, "Totals").font = header_font
        ws.cell(3, 26).fill = total_fill
        ws.cell(3, 26).alignment = Alignment(horizontal="center")
        ws.merge_cells(start_row=3, start_column=26, end_row=3, end_column=28)

        col_idx = 2
        for a in age_cols:
            c = ws.cell(4, col_idx, a)
            c.font = header_font; c.fill = male_fill; c.alignment = Alignment(horizontal="center")
            col_idx += 1
        for a in age_cols:
            c = ws.cell(4, col_idx, a)
            c.font = header_font; c.fill = female_fill; c.alignment = Alignment(horizontal="center")
            col_idx += 1
        for tot_title in ["Male Total", "Female Total", "Grand Total"]:
            c = ws.cell(4, col_idx, tot_title)
            c.font = header_font; c.fill = total_fill; c.alignment = Alignment(horizontal="center")
            col_idx += 1

        curr_row = 5
        for r in rows:
            ws.cell(curr_row, 1, r["indicator"]).font = cell_font
            ws.cell(curr_row, 1).border = thin_border
            c_idx = 2
            for a in age_cols:
                val = r["male"].get(a, 0)
                cell = ws.cell(curr_row, c_idx, val if val > 0 else 0)
                cell.font = cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
                c_idx += 1
            for a in age_cols:
                val = r["female"].get(a, 0)
                cell = ws.cell(curr_row, c_idx, val if val > 0 else 0)
                cell.font = cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
                c_idx += 1
            for t_val in [r["male_total"], r["female_total"], r["grand_total"]]:
                cell = ws.cell(curr_row, c_idx, t_val)
                cell.font = bold_cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
                c_idx += 1
            curr_row += 1

    # 1. SHEET: 'dpt' (HTS Weekly Matrix)
    ws_dpt = wb.create_sheet(title="HTS Weekly Matrix")
    write_gender_matrix(ws_dpt, "RESDEA - HTS WEEKLY PERFORMANCE TRACKER", reports_data.get("dpt", {}).get("hts_matrix", []))

    # 2. SHEET: 'HTS Index Summary'
    ws_idx = wb.create_sheet(title="HTS Index Matrix")
    write_gender_matrix(ws_idx, "RESDEA - INDEX TESTING PERFORMANCE TRACKER", reports_data.get("dpt", {}).get("index_matrix", []))

    # Helper for MSF Grid (e.g. National HTS, PEPFAR Addendums)
    def write_msf_grid(ws, title, grid_data):
        ws.views.sheetView[0].showGridLines = True
        ws.cell(1, 1, title).font = title_font
        ws.cell(2, 1, f"Facility: {fac} | Period: {s_date} to {e_date}").font = meta_font
        cols = grid_data.get("columns", [])

        r_curr = 4
        for section_key, section_title in [
            ("negative_section", "Number of People who tested HIV negative and received results"),
            ("positive_section", "Number of people who tested HIV positive and received their results")
        ]:
            sec = grid_data.get(section_key, {})
            ws.cell(r_curr, 1, section_title).font = Font(name="Segoe UI", size=11, bold=True, color="1E3A8A")
            r_curr += 1

            ws.cell(r_curr, 1, "Age Group (years)").font = header_font
            ws.cell(r_curr, 1).fill = header_fill
            
            c_i = 2
            for c_name in cols:
                cell = ws.cell(r_curr, c_i, c_name)
                cell.font = header_font; cell.fill = header_fill; cell.alignment = Alignment(horizontal="center")
                c_i += 1
            cell = ws.cell(r_curr, c_i, "Total")
            cell.font = header_font; cell.fill = total_fill; cell.alignment = Alignment(horizontal="center")
            r_curr += 1

            for row_data in sec.get("rows", []):
                is_tot = row_data["age_group"] == "Total"
                ws.cell(r_curr, 1, row_data["age_group"]).font = bold_cell_font if is_tot else cell_font
                ws.cell(r_curr, 1).border = thin_border
                if is_tot: ws.cell(r_curr, 1).fill = section_fill

                c_i = 2
                for c_name in cols:
                    val = row_data["values"].get(c_name, 0)
                    cell = ws.cell(r_curr, c_i, val if val > 0 else 0)
                    cell.font = bold_cell_font if is_tot else cell_font
                    cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
                    if is_tot: cell.fill = section_fill
                    c_i += 1

                cell = ws.cell(r_curr, c_i, row_data["total"])
                cell.font = bold_cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
                if is_tot: cell.fill = total_fill; cell.font = header_font
                r_curr += 1

            r_curr += 2

    # 3. SHEET: 'National HTS MSF'
    ws_nat_hts = wb.create_sheet(title="National HTS MSF")
    write_msf_grid(ws_nat_hts, "RESDEA - NATIONAL HTS MONTHLY SUMMARY FORM", reports_data.get("msf", {}).get("national_hts", {}))

    # 3b. SHEET: 'HTS MSF Add PEPFAR 1'
    p1_data = reports_data.get("msf", {}).get("pepfar_part1", {})
    if p1_data and p1_data.get("columns"):
        ws_p1 = wb.create_sheet(title="HTS MSF Add PEPFAR 1")
        write_msf_grid(ws_p1, "RESDEA - HTS MSF ADDENDUM (PEPFAR PART 1)", p1_data)

    # 3c. SHEET: 'HTS MSF Add PEPFAR 2'
    p2_data = reports_data.get("msf", {}).get("pepfar_part2", {})
    if p2_data and p2_data.get("columns"):
        ws_p2 = wb.create_sheet(title="HTS MSF Add PEPFAR 2")
        write_msf_grid(ws_p2, "RESDEA - HTS MSF ADDENDUM (PEPFAR PART 2)", p2_data)

    # 4. SHEET: 'National ART MSF v25' (Full 4-Page Structure from art.pdf)
    ws_art = wb.create_sheet(title="National ART MSF v25")
    ws_art.views.sheetView[0].showGridLines = True
    ws_art.cell(1, 1, "RESDEA - NATIONAL ART MONTHLY SUMMARY FORM v25").font = title_font
    ws_art.cell(2, 1, f"Facility: {fac} | Period: {s_date} to {e_date}").font = meta_font

    art_data = reports_data.get("msf", {}).get("national_art_msf_v25", {})
    art_cols = art_data.get("columns", ["<1", "1-4", "5-9", "10-14", "15-19", "20-24", "25-49", "50+"])
    
    # Helper to write standard ART Age/Sex table
    def write_art_subtable(start_r, section_heading, male_dict, female_dict):
        ws_art.cell(start_r, 1, section_heading).font = Font(name="Segoe UI", size=11, bold=True, color="1E3A8A")
        ws_art.cell(start_r + 1, 1, "Sex").font = header_font; ws_art.cell(start_r + 1, 1).fill = header_fill
        c_i = 2
        for col_name in art_cols:
            c = ws_art.cell(start_r + 1, c_i, col_name)
            c.font = header_font; c.fill = header_fill; c.alignment = Alignment(horizontal="center")
            c_i += 1
        c = ws_art.cell(start_r + 1, c_i, "Total")
        c.font = header_font; c.fill = total_fill; c.alignment = Alignment(horizontal="center")

        # Male row
        ws_art.cell(start_r + 2, 1, "Male").font = cell_font; ws_art.cell(start_r + 2, 1).border = thin_border
        c_i = 2
        m_tot = 0
        for col_name in art_cols:
            val = male_dict.get(col_name, 0)
            m_tot += val
            cell = ws_art.cell(start_r + 2, c_i, val)
            cell.font = cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
            c_i += 1
        cell = ws_art.cell(start_r + 2, c_i, m_tot)
        cell.font = bold_cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center")

        # Female row
        ws_art.cell(start_r + 3, 1, "Female").font = cell_font; ws_art.cell(start_r + 3, 1).border = thin_border
        c_i = 2
        f_tot = 0
        for col_name in art_cols:
            val = female_dict.get(col_name, 0)
            f_tot += val
            cell = ws_art.cell(start_r + 3, c_i, val)
            cell.font = cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
            c_i += 1
        cell = ws_art.cell(start_r + 3, c_i, f_tot)
        cell.font = bold_cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center")

        # Total row
        ws_art.cell(start_r + 4, 1, "Total").font = bold_cell_font; ws_art.cell(start_r + 4, 1).border = thin_border; ws_art.cell(start_r + 4, 1).fill = section_fill
        c_i = 2
        for col_name in art_cols:
            val = male_dict.get(col_name, 0) + female_dict.get(col_name, 0)
            cell = ws_art.cell(start_r + 4, c_i, val)
            cell.font = bold_cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center"); cell.fill = section_fill
            c_i += 1
        cell = ws_art.cell(start_r + 4, c_i, m_tot + f_tot)
        cell.font = bold_cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center"); cell.fill = total_fill; cell.font = header_font
        return start_r + 6

    curr_art_r = 4
    # 1. Summary Block
    ws_art.cell(curr_art_r, 1, "ART EXECUTIVE SUMMARY").font = Font(name="Segoe UI", size=11, bold=True, color="1E3A8A")
    curr_art_r += 1
    ws_art.cell(curr_art_r, 1, "Core Indicator").font = header_font; ws_art.cell(curr_art_r, 1).fill = header_fill
    ws_art.cell(curr_art_r, 2, "Value").font = header_font; ws_art.cell(curr_art_r, 2).fill = header_fill
    curr_art_r += 1

    art_sum = art_data.get("summary", {})
    art_labels = [
        ("TX_NEW (Newly started on ART during period)", "TX_NEW"),
        ("TX_CURR (Currently receiving ART)", "TX_CURR"),
        ("TX_CURR 1st Line Regimen", "FIRST_LINE"),
        ("TX_CURR 2nd Line Regimen", "SECOND_LINE"),
        ("TX_CURR 3rd Line Regimen", "THIRD_LINE"),
        ("MMD < 3 Months (< 90 Days)", "MMD_LT_3M"),
        ("MMD 3 - 5 Months (90 - 179 Days)", "MMD_3_TO_5M"),
        ("MMD 6+ Months (180+ Days)", "MMD_GE_6M"),
        ("Viral Load Results Available", "VL_RESULT_AVAILABLE"),
        ("Virologic Suppression (<1,000 c/mL)", "VL_SUPPRESSED_1000"),
        ("Undetectable Viral Load (<50 c/mL)", "VL_SUPPRESSED_50"),
        ("Viral Suppression Rate", "VIRAL_SUPPRESSION_RATE"),
        ("Treatment Interruptions (IIT)", "INTERRUPTIONS_IIT"),
        ("Treatment Interruptions (Stopped)", "INTERRUPTIONS_STOPPED"),
        ("Treatment Interruptions (Died)", "INTERRUPTIONS_DIED"),
        ("Restarted ART after Interruption", "RESTARTED_ART"),
        ("Transferred Out", "TRANSFERRED_OUT"),
        ("Transferred In", "TRANSFERRED_IN"),
        ("Clinically Screened for TB", "TB_SCREENED"),
        ("Initiated TB Preventive Treatment (TPT)", "TPT_INITIATED"),
        ("Completed TB Preventive Treatment (TPT)", "TPT_COMPLETED"),
        ("Clients with Advanced HIV Disease (AHD)", "AHD_PRESENTING"),
        ("Women Screened for Cervical Cancer", "CERVICAL_SCREENED")
    ]
    for label, key in art_labels:
        ws_art.cell(curr_art_r, 1, label).font = cell_font; ws_art.cell(curr_art_r, 1).border = thin_border
        val = art_sum.get(key, 0)
        c = ws_art.cell(curr_art_r, 2, val)
        c.font = bold_cell_font; c.border = thin_border; c.alignment = Alignment(horizontal="center")
        curr_art_r += 1
    curr_art_r += 2

    # 2. ART 1: Newly Started
    curr_art_r = write_art_subtable(
        curr_art_r,
        "ART 1: Number of clients newly started on ART during reporting period",
        art_data.get("art1_newly_started", {}).get("male", {}),
        art_data.get("art1_newly_started", {}).get("female", {})
    )

    # 3. ART 2: 1st Line Regimen
    curr_art_r = write_art_subtable(
        curr_art_r,
        "ART 2A: Currently receiving ART - 1st Line Regimen",
        art_data.get("art2_currently_on_art", {}).get("first_line", {}).get("male", {}),
        art_data.get("art2_currently_on_art", {}).get("first_line", {}).get("female", {})
    )

    # 4. ART 2: 2nd Line Regimen
    curr_art_r = write_art_subtable(
        curr_art_r,
        "ART 2B: Currently receiving ART - 2nd Line Regimen",
        art_data.get("art2_currently_on_art", {}).get("second_line", {}).get("male", {}),
        art_data.get("art2_currently_on_art", {}).get("second_line", {}).get("female", {})
    )

    # 5. ART 3: Viral Load Result Available
    curr_art_r = write_art_subtable(
        curr_art_r,
        "ART 3: Viral Load result documented within 12 months (clients on ART >= 6m)",
        art_data.get("art3_viral_load", {}).get("male", {}),
        art_data.get("art3_viral_load", {}).get("female", {})
    )

    # 6. ART 4: Virologic Suppression (<1000 copies/ml)
    curr_art_r = write_art_subtable(
        curr_art_r,
        "ART 4: Virologic suppression (<1,000 copies/mL)",
        art_data.get("art4_suppression", {}).get("suppressed_1000", {}).get("male", {}),
        art_data.get("art4_suppression", {}).get("suppressed_1000", {}).get("female", {})
    )

    # 7. Treatment Interruption & Continuity
    ws_art.cell(curr_art_r, 1, "ART 5 - 9: Treatment Interruption & Client Continuity").font = Font(name="Segoe UI", size=11, bold=True, color="1E3A8A")
    curr_art_r += 1
    ws_art.cell(curr_art_r, 1, "Status / Continuity Category").font = header_font; ws_art.cell(curr_art_r, 1).fill = header_fill
    ws_art.cell(curr_art_r, 2, "Male").font = header_font; ws_art.cell(curr_art_r, 2).fill = male_fill; ws_art.cell(curr_art_r, 2).alignment = Alignment(horizontal="center")
    ws_art.cell(curr_art_r, 3, "Female").font = header_font; ws_art.cell(curr_art_r, 3).fill = female_fill; ws_art.cell(curr_art_r, 3).alignment = Alignment(horizontal="center")
    ws_art.cell(curr_art_r, 4, "Total").font = header_font; ws_art.cell(curr_art_r, 4).fill = total_fill; ws_art.cell(curr_art_r, 4).alignment = Alignment(horizontal="center")
    curr_art_r += 1

    continuity_data = art_data.get("treatment_interruption_continuity", {})
    cont_rows = [
        ("ART 5a: Stopped Treatment", continuity_data.get("stopped", {})),
        ("ART 5b: Interruption in Treatment / Lost to Follow-up (IIT)", continuity_data.get("iit", {})),
        ("ART 5c: Died", continuity_data.get("died", {})),
        ("ART 6: Restarted ART after treatment interruption", continuity_data.get("restarted", {})),
        ("ART 7: Transferred Out to another facility", continuity_data.get("transferred_out", {})),
        ("ART 8: Transferred In from another facility", continuity_data.get("transferred_in", {})),
        ("ART 9: Enrolled in Health Insurance Scheme", continuity_data.get("health_insurance", {}))
    ]
    for c_lbl, c_dict in cont_rows:
        ws_art.cell(curr_art_r, 1, c_lbl).font = cell_font; ws_art.cell(curr_art_r, 1).border = thin_border
        for col_idx, g_key in enumerate(["Male", "Female", "Total"], start=2):
            val = c_dict.get(g_key, 0)
            cell = ws_art.cell(curr_art_r, col_idx, val)
            cell.font = bold_cell_font if g_key == "Total" else cell_font
            cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
        curr_art_r += 1
    curr_art_r += 2

    # 8. TB Co-infection
    ws_art.cell(curr_art_r, 1, "ART 10 - 17: HIV/TB Co-Infection Services").font = Font(name="Segoe UI", size=11, bold=True, color="1E3A8A")
    curr_art_r += 1
    tb_hdrs = ["Service / Regimen", "Male <5", "Male 5-14", "Male 15+", "Male Total", "Female <5", "Female 5-14", "Female 15+", "Female Total", "Grand Total"]
    for c_idx, h in enumerate(tb_hdrs, start=1):
        cell = ws_art.cell(curr_art_r, c_idx, h)
        cell.font = header_font; cell.fill = header_fill; cell.alignment = Alignment(horizontal="center")
    curr_art_r += 1

    for tb_r in art_data.get("art_tb_coinfection", {}).get("rows", []):
        ws_art.cell(curr_art_r, 1, tb_r.get("label", "")).font = cell_font; ws_art.cell(curr_art_r, 1).border = thin_border
        m_vals = tb_r.get("male", {})
        f_vals = tb_r.get("female", {})
        vals_to_write = [
            m_vals.get("<5", 0), m_vals.get("5-14", 0), m_vals.get("15+", 0), tb_r.get("male_total", 0),
            f_vals.get("<5", 0), f_vals.get("5-14", 0), f_vals.get("15+", 0), tb_r.get("female_total", 0),
            tb_r.get("grand_total", 0)
        ]
        for c_idx, val in enumerate(vals_to_write, start=2):
            cell = ws_art.cell(curr_art_r, c_idx, val)
            is_tot_col = c_idx in [5, 9, 10]
            cell.font = bold_cell_font if is_tot_col else cell_font
            cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
        curr_art_r += 1

    curr_art_r += 2
    # 9. Cervical Cancer (ART 23 & 24)
    cerv_data = art_data.get("cervical_cancer", {})
    cerv_cols = cerv_data.get("columns", ["15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50+"])
    ws_art.cell(curr_art_r, 1, "ART 23 - 24: Cervical Cancer Screening & Treatment").font = Font(name="Segoe UI", size=11, bold=True, color="1E3A8A")
    curr_art_r += 1
    ws_art.cell(curr_art_r, 1, "Screening / Treatment Category").font = header_font; ws_art.cell(curr_art_r, 1).fill = header_fill
    c_idx = 2
    for c_h in cerv_cols:
        c = ws_art.cell(curr_art_r, c_idx, c_h)
        c.font = header_font; c.fill = header_fill; c.alignment = Alignment(horizontal="center")
        c_idx += 1
    c = ws_art.cell(curr_art_r, c_idx, "Total")
    c.font = header_font; c.fill = total_fill; c.alignment = Alignment(horizontal="center")
    curr_art_r += 1

    for cat_name, sec_key in [
        ("ART 23A: Screening Type", "screening_type"),
        ("ART 23B: Screening Method", "screening_method"),
        ("ART 23C: Screening Result", "screening_result"),
        ("ART 24: Precancerous Lesions Treatment", "treatment")
    ]:
        rows_list = cerv_data.get(sec_key, [])
        for r_item in rows_list:
            ws_art.cell(curr_art_r, 1, f"{cat_name} - {r_item.get('label', '')}").font = cell_font; ws_art.cell(curr_art_r, 1).border = thin_border
            c_idx = 2
            for c_h in cerv_cols:
                v = r_item.get("values", {}).get(c_h, 0)
                cell = ws_art.cell(curr_art_r, c_idx, v)
                cell.font = cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
                c_idx += 1
            cell = ws_art.cell(curr_art_r, c_idx, r_item.get("total", 0))
            cell.font = bold_cell_font; cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
            curr_art_r += 1

    # 7. SHEET: 'TB MSF'
    ws_tb = wb.create_sheet(title="TB Monthly Summary")
    ws_tb.views.sheetView[0].showGridLines = True
    ws_tb.cell(1, 1, "RESDEA - TB MONTHLY SUMMARY FORM").font = title_font
    ws_tb.cell(2, 1, f"Facility: {fac} | Period: {s_date} to {e_date}").font = meta_font

    tb_rows = reports_data.get("msf", {}).get("tb_msf", {}).get("rows", [])
    tb_headers = ["Indicator", "Male <15", "Male 15+", "Male Total", "Female <15", "Female 15+", "Female Total", "Grand Total"]
    for c_i, h in enumerate(tb_headers, start=1):
        cell = ws_tb.cell(4, c_i, h)
        cell.font = header_font; cell.fill = header_fill; cell.alignment = Alignment(horizontal="center")

    curr_tb_row = 5
    for r in tb_rows:
        ws_tb.cell(curr_tb_row, 1, r.get("indicator", "")).font = cell_font
        ws_tb.cell(curr_tb_row, 1).border = thin_border
        for c_i, k in enumerate(["m_lt15", "m_15plus", "m_tot", "f_lt15", "f_15plus", "f_tot", "total"], start=2):
            cell = ws_tb.cell(curr_tb_row, c_i, r.get(k, 0))
            cell.font = bold_cell_font if k in ["m_tot", "f_tot", "total"] else cell_font
            cell.border = thin_border; cell.alignment = Alignment(horizontal="center")
        curr_tb_row += 1


    # 8. SHEET: 'National PMTCT MSF'
    pm_data = reports_data.get("msf", {}).get("national_pmtct_msf", {})
    nat_pm = pm_data.get("national_msf", {})
    pep_pm = pm_data.get("pepfar_addendum", {})

    ws_pm_nat = wb.create_sheet(title="National PMTCT MSF")
    ws_pm_nat.views.sheetView[0].showGridLines = True
    ws_pm_nat.cell(1, 1, "RESDEA - NATIONAL PMTCT MONTHLY SUMMARY FORM (v25)").font = title_font
    ws_pm_nat.cell(2, 1, f"Facility: {fac} | Period: {s_date} to {e_date}").font = meta_font

    # Table 1: Antenatal Care Summary
    ws_pm_nat.cell(4, 1, "Antenatal Care Summary (Source: NHMIS ANC Register)").font = header_font
    ws_pm_nat.cell(4, 1).fill = header_fill
    ws_pm_nat.merge_cells(start_row=4, start_column=1, end_row=4, end_column=4)

    for c_i, h in enumerate(["Indicator", "<15 years", ">=15 years", "Total"], start=1):
        c = ws_pm_nat.cell(5, c_i, h)
        c.font = header_font; c.fill = male_fill if "15" in h else (total_fill if "Total" in h else header_fill)
        c.alignment = Alignment(horizontal="center" if c_i > 1 else "left")

    anc_dat = nat_pm.get("new_anc", {"<15": 0, ">=15": 0, "Total": 0})
    ws_pm_nat.cell(6, 1, "Number of new ANC Clients").font = cell_font
    ws_pm_nat.cell(6, 1).border = thin_border
    for c_i, k in enumerate(["<15", ">=15", "Total"], start=2):
        c = ws_pm_nat.cell(6, c_i, anc_dat.get(k, 0))
        c.font = bold_cell_font if k == "Total" else cell_font
        c.border = thin_border; c.alignment = Alignment(horizontal="center")

    # Table 2: PMTCT Services Summary
    r_idx = 8
    ws_pm_nat.cell(r_idx, 1, "PMTCT Services Summary (Source: PMTCT Register)").font = header_font
    ws_pm_nat.cell(r_idx, 1).fill = header_fill
    ws_pm_nat.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=11)
    r_idx += 1

    ws_pm_nat.cell(r_idx, 1, "Test / Service").font = header_font; ws_pm_nat.cell(r_idx, 1).fill = header_fill
    ws_pm_nat.cell(r_idx, 2, "Result / Outcome").font = header_font; ws_pm_nat.cell(r_idx, 2).fill = header_fill
    ws_pm_nat.cell(r_idx, 3, "ANC").font = header_font; ws_pm_nat.cell(r_idx, 3).fill = male_fill
    ws_pm_nat.cell(r_idx, 3).alignment = Alignment(horizontal="center")
    ws_pm_nat.merge_cells(start_row=r_idx, start_column=3, end_row=r_idx, end_column=5)

    ws_pm_nat.cell(r_idx, 6, "Labour & Delivery (L&D)").font = header_font; ws_pm_nat.cell(r_idx, 6).fill = female_fill
    ws_pm_nat.cell(r_idx, 6).alignment = Alignment(horizontal="center")
    ws_pm_nat.merge_cells(start_row=r_idx, start_column=6, end_row=r_idx, end_column=8)

    ws_pm_nat.cell(r_idx, 9, "Breastfeeding").font = header_font; ws_pm_nat.cell(r_idx, 9).fill = total_fill
    ws_pm_nat.cell(r_idx, 9).alignment = Alignment(horizontal="center")
    ws_pm_nat.merge_cells(start_row=r_idx, start_column=9, end_row=r_idx, end_column=11)
    r_idx += 1

    sub_hdrs = ["Test", "Status", "<15", ">=15", "Total", "<15", ">=15", "Total", "<15", ">=15", "Total"]
    for c_i, h in enumerate(sub_hdrs, start=1):
        c = ws_pm_nat.cell(r_idx, c_i, h)
        c.font = header_font; c.fill = header_fill; c.alignment = Alignment(horizontal="center")
    r_idx += 1

    serv_data = nat_pm.get("services_summary", {})
    test_configs = [
        ("HIV", ["Known Positive at entry", "Newly tested Positive", "Newly tested Negative"]),
        ("SYPHILIS", ["Newly tested Positive", "Newly tested Negative"]),
        ("HEPATITIS B", ["Known Positive at entry", "Newly tested Positive", "Newly tested Negative"])
    ]

    for t_name, outcomes in test_configs:
        t_dict = serv_data.get(t_name, {})
        for out in outcomes:
            o_dict = t_dict.get(out, {})
            ws_pm_nat.cell(r_idx, 1, t_name).font = bold_cell_font
            ws_pm_nat.cell(r_idx, 1).border = thin_border
            ws_pm_nat.cell(r_idx, 2, out).font = cell_font
            ws_pm_nat.cell(r_idx, 2).border = thin_border
            col_pos = 3
            for ep in ["ANC", "L&D", "Breastfeeding"]:
                ep_vals = o_dict.get(ep, {})
                for ag in ["<15", ">=15", "Total"]:
                    val = ep_vals.get(ag, 0)
                    c = ws_pm_nat.cell(r_idx, col_pos, val)
                    c.font = bold_cell_font if ag == "Total" else cell_font
                    c.border = thin_border; c.alignment = Alignment(horizontal="center")
                    col_pos += 1
            r_idx += 1

    # Table 6: Maternal ART
    r_idx += 1
    ws_pm_nat.cell(r_idx, 1, "Number of HIV Positive Pregnant & Breastfeeding Women on ART").font = header_font
    ws_pm_nat.cell(r_idx, 1).fill = header_fill
    ws_pm_nat.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=4)
    r_idx += 1

    for c_i, h in enumerate(["Maternal ART Timing", "<15 years", ">=15 years", "Total"], start=1):
        c = ws_pm_nat.cell(r_idx, c_i, h)
        c.font = header_font; c.fill = header_fill; c.alignment = Alignment(horizontal="center" if c_i > 1 else "left")
    r_idx += 1

    mat_art = nat_pm.get("maternal_art", {})
    for t_k in ["Prior on ART", "Initiated <36 weeks GA", "Initiated >=36 weeks GA", "Initiated at L&D", "Initiated during Breastfeeding"]:
        ws_pm_nat.cell(r_idx, 1, t_k).font = cell_font; ws_pm_nat.cell(r_idx, 1).border = thin_border
        t_vals = mat_art.get(t_k, {})
        for c_i, ag in enumerate(["<15", ">=15", "Total"], start=2):
            c = ws_pm_nat.cell(r_idx, c_i, t_vals.get(ag, 0))
            c.font = bold_cell_font if ag == "Total" else cell_font
            c.border = thin_border; c.alignment = Alignment(horizontal="center")
        r_idx += 1

    # Table 4: Retesting after Initial Negative
    r_idx += 1
    ws_pm_nat.cell(r_idx, 1, "Retesting After Initial HIV Negative Test").font = header_font
    ws_pm_nat.cell(r_idx, 1).fill = header_fill
    ws_pm_nat.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=11)
    r_idx += 1
    for c_i, h in enumerate(["Retest Outcome", "Status", "ANC <15", "ANC >=15", "ANC Tot", "L&D <15", "L&D >=15", "L&D Tot", "BF <15", "BF >=15", "BF Tot"], start=1):
        c = ws_pm_nat.cell(r_idx, c_i, h); c.font = header_font; c.fill = header_fill; c.alignment = Alignment(horizontal="center")
    r_idx += 1
    retest_dat = nat_pm.get("retesting", {})
    for out_name in ["Seroconverted", "Remained Negative"]:
        ws_pm_nat.cell(r_idx, 1, "Retesting").font = cell_font; ws_pm_nat.cell(r_idx, 1).border = thin_border
        ws_pm_nat.cell(r_idx, 2, out_name).font = cell_font; ws_pm_nat.cell(r_idx, 2).border = thin_border
        col_pos = 3
        o_dict = retest_dat.get(out_name, {})
        for ep in ["ANC", "L&D", "Breastfeeding"]:
            ep_vals = o_dict.get(ep, {})
            for ag in ["<15", ">=15", "Total"]:
                c = ws_pm_nat.cell(r_idx, col_pos, ep_vals.get(ag, 0))
                c.font = bold_cell_font if ag == "Total" else cell_font
                c.border = thin_border; c.alignment = Alignment(horizontal="center")
                col_pos += 1
        r_idx += 1

    # Table 11: Labour and Delivery Summary
    r_idx += 1
    ws_pm_nat.cell(r_idx, 1, "Labour and Delivery Summary (Source: NHMIS Delivery Register)").font = header_font
    ws_pm_nat.cell(r_idx, 1).fill = header_fill
    ws_pm_nat.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=4)
    r_idx += 1
    for c_i, h in enumerate(["Delivery Status", "Livebirth", "Stillbirth", "Total"], start=1):
        c = ws_pm_nat.cell(r_idx, c_i, h); c.font = header_font; c.fill = header_fill
        c.alignment = Alignment(horizontal="center" if c_i > 1 else "left")
    r_idx += 1
    deliv_dat = nat_pm.get("delivery_summary", {})
    for row_name in ["Booked", "Unbooked", "Total"]:
        ws_pm_nat.cell(r_idx, 1, row_name).font = bold_cell_font if row_name == "Total" else cell_font
        ws_pm_nat.cell(r_idx, 1).border = thin_border
        r_dict = deliv_dat.get(row_name, {})
        for c_i, col_name in enumerate(["Livebirth", "Stillbirth", "Total"], start=2):
            c = ws_pm_nat.cell(r_idx, c_i, r_dict.get(col_name, 0))
            c.font = bold_cell_font if "Total" in (row_name, col_name) else cell_font
            c.border = thin_border; c.alignment = Alignment(horizontal="center")
        r_idx += 1

    # Table 12: HEI ARV Prophylaxis Summary
    r_idx += 1
    ws_pm_nat.cell(r_idx, 1, "Child Follow up: HEI ARV Prophylaxis (Source: Child Follow Up Register)").font = header_font
    ws_pm_nat.cell(r_idx, 1).fill = header_fill
    ws_pm_nat.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=5)
    r_idx += 1
    for c_i, h in enumerate(["Prophylaxis Timing", "Single Regimen", "Dual Regimen", "Triple Regimen", "Total"], start=1):
        c = ws_pm_nat.cell(r_idx, c_i, h); c.font = header_font; c.fill = header_fill
        c.alignment = Alignment(horizontal="center" if c_i > 1 else "left")
    r_idx += 1
    proph_dat = nat_pm.get("child_prophylaxis", {})
    for timing in ["<=72 hours", ">72 hours", "Total"]:
        ws_pm_nat.cell(r_idx, 1, timing).font = bold_cell_font if timing == "Total" else cell_font
        ws_pm_nat.cell(r_idx, 1).border = thin_border
        t_dict = proph_dat.get(timing, {})
        for c_i, reg in enumerate(["Single Regimen", "Dual Regimen", "Triple Regimen", "Total"], start=2):
            c = ws_pm_nat.cell(r_idx, c_i, t_dict.get(reg, 0))
            c.font = bold_cell_font if "Total" in (timing, reg) else cell_font
            c.border = thin_border; c.alignment = Alignment(horizontal="center")
        r_idx += 1

    # Table 13 & 14: First DNA PCR
    r_idx += 1
    ws_pm_nat.cell(r_idx, 1, "First DNA PCR Testing Summary (Source: Child Follow Up Register)").font = header_font
    ws_pm_nat.cell(r_idx, 1).fill = header_fill
    ws_pm_nat.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=5)
    r_idx += 1
    for c_i, h in enumerate(["Indicator / Status", "<2months", "2-12 months", ">12months", "Total"], start=1):
        c = ws_pm_nat.cell(r_idx, c_i, h); c.font = header_font; c.fill = header_fill
        c.alignment = Alignment(horizontal="center" if c_i > 1 else "left")
    r_idx += 1
    pcr_dat = nat_pm.get("first_pcr", {})
    ws_pm_nat.cell(r_idx, 1, "Samples taken for first DNA PCR").font = bold_cell_font
    ws_pm_nat.cell(r_idx, 1).border = thin_border
    st_dict = pcr_dat.get("samples_taken", {})
    for c_i, stg in enumerate(["<2months", "2-12 months", ">12months", "Total"], start=2):
        c = ws_pm_nat.cell(r_idx, c_i, st_dict.get(stg, 0))
        c.font = bold_cell_font if stg == "Total" else cell_font
        c.border = thin_border; c.alignment = Alignment(horizontal="center")
    r_idx += 1
    res_dict = pcr_dat.get("results_received", {})
    for res_name in ["Positive", "Negative", "Total"]:
        ws_pm_nat.cell(r_idx, 1, f"Results Received: {res_name}").font = bold_cell_font if res_name == "Total" else cell_font
        ws_pm_nat.cell(r_idx, 1).border = thin_border
        rd = res_dict.get(res_name, {})
        for c_i, stg in enumerate(["<2months", "2-12 months", ">12months", "Total"], start=2):
            c = ws_pm_nat.cell(r_idx, c_i, rd.get(stg, 0))
            c.font = bold_cell_font if "Total" in (res_name, stg) else cell_font
            c.border = thin_border; c.alignment = Alignment(horizontal="center")
        r_idx += 1

    # 9. SHEET: 'PMTCT MSF Addendum' (PEPFAR)
    ws_pm_pep = wb.create_sheet(title="PMTCT MSF Addendum")
    ws_pm_pep.views.sheetView[0].showGridLines = True
    ws_pm_pep.cell(1, 1, "RESDEA - PMTCT MONTHLY SUMMARY FORM (PEPFAR ADDENDUM)").font = title_font
    ws_pm_pep.cell(2, 1, f"Facility: {fac} | Period: {s_date} to {e_date}").font = meta_font

    pep_ages = pep_pm.get("age_groups", ["<10", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50+"])
    pep_cols = ["Indicator", "Service Point"] + pep_ages + ["Total"]

    p_r = 4
    for c_i, h in enumerate(pep_cols, start=1):
        c = ws_pm_pep.cell(p_r, c_i, h)
        c.font = header_font; c.fill = total_fill if h == "Total" else header_fill
        c.alignment = Alignment(horizontal="center" if c_i > 2 else "left")
    p_r += 1

    # New ANC
    ws_pm_pep.cell(p_r, 1, "Number of new ANC clients").font = cell_font; ws_pm_pep.cell(p_r, 1).border = thin_border
    ws_pm_pep.cell(p_r, 2, "ANC").font = cell_font; ws_pm_pep.cell(p_r, 2).border = thin_border
    anc_pep_dat = pep_pm.get("new_anc", {})
    for c_i, a in enumerate(pep_ages + ["Total"], start=3):
        c = ws_pm_pep.cell(p_r, c_i, anc_pep_dat.get(a, 0))
        c.font = bold_cell_font if a == "Total" else cell_font
        c.border = thin_border; c.alignment = Alignment(horizontal="center")
    p_r += 1

    # HTS Summary (Known Pos, Tested, Tested Pos)
    hts_pep = pep_pm.get("hts_summary", {})
    hts_rows_def = [
        ("known_pos", "Number of pregnant women with previously known HIV positive infection"),
        ("tested", "Number of pregnant women HIV tested and received results"),
        ("tested_pos", "Number of pregnant women tested HIV positive")
    ]
    for m_k, m_lbl in hts_rows_def:
        m_dict = hts_pep.get(m_k, {})
        for ep in ["ANC", "L&D", "<72hrs Postpartum", ">72hrs Postpartum", "Total"]:
            ws_pm_pep.cell(p_r, 1, m_lbl).font = bold_cell_font if ep == "Total" else cell_font
            ws_pm_pep.cell(p_r, 1).border = thin_border
            ws_pm_pep.cell(p_r, 2, ep).font = bold_cell_font if ep == "Total" else cell_font
            ws_pm_pep.cell(p_r, 2).border = thin_border
            ep_dat = m_dict.get(ep, {})
            for c_i, a in enumerate(pep_ages + ["Total"], start=3):
                val = ep_dat.get(a, 0)
                c = ws_pm_pep.cell(p_r, c_i, val)
                c.font = bold_cell_font if (a == "Total" or ep == "Total") else cell_font
                c.border = thin_border; c.alignment = Alignment(horizontal="center")
            p_r += 1

    # Retesting
    retest_pep = pep_pm.get("retesting_summary", {})
    for m_k, m_lbl in [("retested", "Number of pregnant women retested after initial HIV negative test"), ("seroconverted", "Number of pregnant women retested who seroconverted to HIV positive")]:
        m_dict = retest_pep.get(m_k, {})
        for ep in ["ANC", "L&D", "<72hrs Postpartum", ">72hrs Postpartum", "Total"]:
            ws_pm_pep.cell(p_r, 1, m_lbl).font = bold_cell_font if ep == "Total" else cell_font
            ws_pm_pep.cell(p_r, 1).border = thin_border
            ws_pm_pep.cell(p_r, 2, ep).font = bold_cell_font if ep == "Total" else cell_font
            ws_pm_pep.cell(p_r, 2).border = thin_border
            ep_dat = m_dict.get(ep, {})
            for c_i, a in enumerate(pep_ages + ["Total"], start=3):
                c = ws_pm_pep.cell(p_r, c_i, ep_dat.get(a, 0))
                c.font = bold_cell_font if (a == "Total" or ep == "Total") else cell_font
                c.border = thin_border; c.alignment = Alignment(horizontal="center")
            p_r += 1

    # Maternal Cohort
    cohort_pep = pep_pm.get("maternal_cohort", {})
    for r_k, r_lbl in [
        ("already_on_art", "Number of HIV positive pregnant women already on ART prior to this pregnancy"),
        ("started_le_36w", "Number of HIV positive pregnant women newly started on ART during ANC <=36 weeks"),
        ("started_gt_36w", "Number of HIV positive pregnant women newly started on ART during ANC >36 weeks")
    ]:
        ws_pm_pep.cell(p_r, 1, r_lbl).font = cell_font; ws_pm_pep.cell(p_r, 1).border = thin_border
        ws_pm_pep.cell(p_r, 2, "Maternal Cohort").font = cell_font; ws_pm_pep.cell(p_r, 2).border = thin_border
        r_dat = cohort_pep.get(r_k, {})
        for c_i, a in enumerate(pep_ages + ["Total"], start=3):
            c = ws_pm_pep.cell(p_r, c_i, r_dat.get(a, 0))
            c.font = bold_cell_font if a == "Total" else cell_font
            c.border = thin_border; c.alignment = Alignment(horizontal="center")
        p_r += 1

    # PEPFAR Child Follow Up
    p_r += 1
    ws_pm_pep.cell(p_r, 1, "PMTCT Child Follow up Summary (Source: National PMTCT Child Follow Up Register)").font = header_font
    ws_pm_pep.cell(p_r, 1).fill = header_fill
    ws_pm_pep.merge_cells(start_row=p_r, start_column=1, end_row=p_r, end_column=6)
    p_r += 1

    cfu_pep = pep_pm.get("child_follow_up", {})
    hei_sent = cfu_pep.get("samples_sent", {})
    hei_res = cfu_pep.get("results", {})
    hei_link = cfu_pep.get("linked_to_care", {})

    for c_i, h in enumerate(["Indicator", "Result Outcome", "<=72 Hours", ">72 Hours - <2 Months", "2-12 Months", "Total"], start=1):
        c = ws_pm_pep.cell(p_r, c_i, h); c.font = header_font; c.fill = header_fill
        c.alignment = Alignment(horizontal="center" if c_i > 2 else "left")
    p_r += 1

    # 1. Samples sent
    ws_pm_pep.cell(p_r, 1, "No. of HEI with 2nd or more virologic test sample sent").font = cell_font
    ws_pm_pep.cell(p_r, 1).border = thin_border
    ws_pm_pep.cell(p_r, 2, "Samples Sent").font = cell_font
    ws_pm_pep.cell(p_r, 2).border = thin_border
    for c_i, col in enumerate(["<=72hours", ">72hours - <2Months", "2-12 Months", "Total"], start=3):
        c = ws_pm_pep.cell(p_r, c_i, hei_sent.get(col, 0))
        c.font = bold_cell_font if col == "Total" else cell_font
        c.border = thin_border; c.alignment = Alignment(horizontal="center")
    p_r += 1

    # 2. Results
    for res_lbl in ["Positive", "Negative", "Total"]:
        ws_pm_pep.cell(p_r, 1, "No. of HEI with 2nd or more virologic test result").font = cell_font
        ws_pm_pep.cell(p_r, 1).border = thin_border
        ws_pm_pep.cell(p_r, 2, res_lbl).font = bold_cell_font if res_lbl == "Total" else cell_font
        ws_pm_pep.cell(p_r, 2).border = thin_border
        rd = hei_res.get(res_lbl, {})
        for c_i, col in enumerate(["<=72hours", ">72hours - <2Months", "2-12 Months", "Total"], start=3):
            c = ws_pm_pep.cell(p_r, c_i, rd.get(col, 0))
            c.font = bold_cell_font if (col == "Total" or res_lbl == "Total") else cell_font
            c.border = thin_border; c.alignment = Alignment(horizontal="center")
        p_r += 1

    # 3. Linkage to care
    ws_pm_pep.cell(p_r, 1, "HEI tested positive and linked to care (started on ART)").font = bold_cell_font
    ws_pm_pep.cell(p_r, 1).border = thin_border
    ws_pm_pep.cell(p_r, 2, "ART Linkage").font = bold_cell_font
    ws_pm_pep.cell(p_r, 2).border = thin_border
    ws_pm_pep.cell(p_r, 3, "-").alignment = Alignment(horizontal="center"); ws_pm_pep.cell(p_r, 3).border = thin_border
    ws_pm_pep.cell(p_r, 4, hei_link.get("<2 Months", 0)).alignment = Alignment(horizontal="center"); ws_pm_pep.cell(p_r, 4).border = thin_border
    ws_pm_pep.cell(p_r, 5, hei_link.get("2-12 Months", 0)).alignment = Alignment(horizontal="center"); ws_pm_pep.cell(p_r, 5).border = thin_border
    c = ws_pm_pep.cell(p_r, 6, hei_link.get("Total", 0))
    c.font = bold_cell_font; c.border = thin_border; c.alignment = Alignment(horizontal="center")
    p_r += 1

    # 10. SHEET: 'Index Testing MSF'
    ws_idx_msf = wb.create_sheet(title="Index Testing MSF")
    ws_idx_msf.views.sheetView[0].showGridLines = True
    ws_idx_msf.cell(1, 1, "RESDEA - INDEX TESTING MONTHLY SUMMARY FORM").font = title_font
    ws_idx_msf.cell(2, 1, f"Facility: {fac} | Period: {s_date} to {e_date}").font = meta_font

    idx_msf_data = reports_data.get("msf", {}).get("index_msf", {})
    tables = idx_msf_data.get("tables", [])

    black_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
    curr_idx_row = 4

    for tbl in tables:
        ws_idx_msf.cell(curr_idx_row, 1, tbl.get("title", "")).font = bold_cell_font
        curr_idx_row += 1

        t_type = tbl.get("type", "clients")
        if t_type == "clients":
            ws_idx_msf.cell(curr_idx_row, 1, "Age").font = header_font
            ws_idx_msf.cell(curr_idx_row, 1).fill = header_fill
            ws_idx_msf.cell(curr_idx_row, 1).border = thin_border

            ws_idx_msf.merge_cells(start_row=curr_idx_row, start_column=2, end_row=curr_idx_row, end_column=3)
            c_fac = ws_idx_msf.cell(curr_idx_row, 2, "FACILITY")
            c_fac.font = header_font; c_fac.fill = header_fill; c_fac.alignment = Alignment(horizontal="center")
            ws_idx_msf.cell(curr_idx_row, 3).border = thin_border

            ws_idx_msf.merge_cells(start_row=curr_idx_row, start_column=4, end_row=curr_idx_row, end_column=5)
            c_comm = ws_idx_msf.cell(curr_idx_row, 4, "COMMUNITY")
            c_comm.font = header_font; c_comm.fill = header_fill; c_comm.alignment = Alignment(horizontal="center")
            ws_idx_msf.cell(curr_idx_row, 5).border = thin_border

            c_tot = ws_idx_msf.cell(curr_idx_row, 6, "Total")
            c_tot.font = header_font; c_tot.fill = header_fill; c_tot.alignment = Alignment(horizontal="center")
            c_tot.border = thin_border
            curr_idx_row += 1

            sub_headers = ["", "Male", "Female", "Male", "Female", ""]
            for sc_i, sh in enumerate(sub_headers[1:], start=2):
                sc = ws_idx_msf.cell(curr_idx_row, sc_i, sh)
                sc.font = header_font; sc.fill = header_fill; sc.alignment = Alignment(horizontal="center")
                sc.border = thin_border
            ws_idx_msf.cell(curr_idx_row, 1).border = thin_border
            curr_idx_row += 1

            for r_data in tbl.get("rows", []):
                age_lbl = r_data.get("age", "")
                ws_idx_msf.cell(curr_idx_row, 1, age_lbl).font = cell_font
                ws_idx_msf.cell(curr_idx_row, 1).border = thin_border
                vals = r_data.get("values", {})
                for col_i, col_k in enumerate(["Facility Male", "Facility Female", "Community Male", "Community Female", "Total"], start=2):
                    v = vals.get(col_k, 0)
                    c = ws_idx_msf.cell(curr_idx_row, col_i, v)
                    c.font = bold_cell_font if col_k == "Total" else cell_font
                    c.border = thin_border; c.alignment = Alignment(horizontal="center")
                curr_idx_row += 1

            tot_row = tbl.get("total_row", {})
            ws_idx_msf.cell(curr_idx_row, 1, tbl.get("total_label", "Total")).font = bold_cell_font
            ws_idx_msf.cell(curr_idx_row, 1).border = thin_border
            for col_i, col_k in enumerate(["Facility Male", "Facility Female", "Community Male", "Community Female", "Total"], start=2):
                v = tot_row.get(col_k, 0)
                c = ws_idx_msf.cell(curr_idx_row, col_i, v)
                c.font = bold_cell_font; c.border = thin_border; c.alignment = Alignment(horizontal="center")
                c.fill = total_fill
            curr_idx_row += 2

        else:
            ws_idx_msf.cell(curr_idx_row, 1, "Age").font = header_font
            ws_idx_msf.cell(curr_idx_row, 1).fill = header_fill
            ws_idx_msf.cell(curr_idx_row, 1).border = thin_border

            ws_idx_msf.merge_cells(start_row=curr_idx_row, start_column=2, end_row=curr_idx_row, end_column=5)
            c_ch = ws_idx_msf.cell(curr_idx_row, 2, "Children Enumerated")
            c_ch.font = header_font; c_ch.fill = header_fill; c_ch.alignment = Alignment(horizontal="center")

            ws_idx_msf.merge_cells(start_row=curr_idx_row, start_column=6, end_row=curr_idx_row, end_column=9)
            c_pt = ws_idx_msf.cell(curr_idx_row, 6, "Partners Elicited")
            c_pt.font = header_font; c_pt.fill = header_fill; c_pt.alignment = Alignment(horizontal="center")

            c_tot = ws_idx_msf.cell(curr_idx_row, 10, "Total")
            c_tot.font = header_font; c_tot.fill = header_fill; c_tot.alignment = Alignment(horizontal="center")
            c_tot.border = thin_border
            curr_idx_row += 1

            c_cols = [
                "Children Facility Male", "Children Facility Female", "Children Community Male", "Children Community Female",
                "Partners Facility Male", "Partners Facility Female", "Partners Community Male", "Partners Community Female",
                "Total"
            ]
            col_labels = ["Fac M", "Fac F", "Comm M", "Comm F", "Fac M", "Fac F", "Comm M", "Comm F", "Total"]
            ws_idx_msf.cell(curr_idx_row, 1, "").border = thin_border
            for col_i, cl in enumerate(col_labels, start=2):
                c = ws_idx_msf.cell(curr_idx_row, col_i, cl)
                c.font = header_font; c.fill = header_fill; c.alignment = Alignment(horizontal="center")
                c.border = thin_border
            curr_idx_row += 1

            for r_data in tbl.get("rows", []):
                age_lbl = r_data.get("age", "")
                ws_idx_msf.cell(curr_idx_row, 1, age_lbl).font = cell_font
                ws_idx_msf.cell(curr_idx_row, 1).border = thin_border
                vals = r_data.get("values", {})
                for col_i, col_k in enumerate(c_cols, start=2):
                    v = vals.get(col_k)
                    c = ws_idx_msf.cell(curr_idx_row, col_i, "" if v is None else v)
                    if v is None:
                        c.fill = black_fill
                    else:
                        c.font = bold_cell_font if col_k == "Total" else cell_font
                    c.border = thin_border; c.alignment = Alignment(horizontal="center")
                curr_idx_row += 1

            tot_row = tbl.get("total_row", {})
            ws_idx_msf.cell(curr_idx_row, 1, tbl.get("total_label", "Total")).font = bold_cell_font
            ws_idx_msf.cell(curr_idx_row, 1).border = thin_border
            for col_i, col_k in enumerate(c_cols, start=2):
                v = tot_row.get(col_k, 0)
                c = ws_idx_msf.cell(curr_idx_row, col_i, v)
                c.font = bold_cell_font; c.border = thin_border; c.alignment = Alignment(horizontal="center")
                c.fill = total_fill
            curr_idx_row += 2

    # Auto-adjust column widths for all sheets
    for ws in wb.worksheets:
        ws.column_dimensions['A'].width = 46
        for col in range(2, ws.max_column + 1):
            col_letter = get_column_letter(col)
            ws.column_dimensions[col_letter].width = 13

    wb.save(output_path)

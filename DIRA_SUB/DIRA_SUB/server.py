import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message=".*Workbook contains no default style.*")
import os
import sys
import json
import urllib.parse
import http.server
import socketserver
import tempfile
import re
import datetime
import traceback
import time
import webbrowser
import threading

from engine import ResdeaEngine, DiraEngine
from export_excel import generate_report_workbook
import dhis2_service

def get_app_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def get_resource_path(relative_path):
    local_p = os.path.join(get_app_dir(), relative_path)
    if os.path.exists(local_p):
        return local_p
    if getattr(sys, 'frozen', False):
        base_path = getattr(sys, '_MEIPASS', get_app_dir())
        p = os.path.join(base_path, relative_path)
        if os.path.exists(p):
            return p
        internal_p = os.path.join(get_app_dir(), "_internal", relative_path)
        if os.path.exists(internal_p):
            return internal_p
    return local_p

PORT = 8765
BASE_DIR = get_app_dir()
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

# Initialize Engine
print("Starting RESDEA Engine...")
engine = ResdeaEngine(uploads_dir=UPLOADS_DIR)
threading.Thread(target=engine.load_all, daemon=True).start()

def parse_multipart(body_bytes, content_type_header):
    m = re.search(r'boundary=([^;]+)', content_type_header)
    if not m:
        return []
    boundary = m.group(1).strip().strip('"').strip("'").encode('utf-8')
    parts = body_bytes.split(b'--' + boundary)
    
    files = []
    crlf = b'\r\n'
    double_crlf = b'\r\n\r\n'
    for part in parts:
        if not part or part == b'--' + crlf or part == b'--':
            continue
        if double_crlf not in part:
            continue
        header_data, file_content = part.split(double_crlf, 1)
        if file_content.endswith(crlf):
            file_content = file_content[:-2]
            
        header_text = header_data.decode('latin1', 'replace')
        fn_m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^;\r\n"]+)"?', header_text, re.IGNORECASE)
        name_m = re.search(r'\bname="?([^;\r\n"]+)"?', header_text, re.IGNORECASE)
        if fn_m:
            raw_fn = fn_m.group(1).strip().strip('"')
            filename = urllib.parse.unquote(raw_fn)
            field_name = name_m.group(1).strip().strip('"') if name_m else "files"
            filename = os.path.basename(filename)
            if filename:
                files.append({
                    "name": field_name,
                    "filename": filename,
                    "data": file_content
                })
    return files

class ResdeaHandler(http.server.BaseHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        params = urllib.parse.parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html_file = get_resource_path("index.html")
            if os.path.exists(html_file):
                with open(html_file, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self.wfile.write(b"<h1>RESDEA UI index.html not found</h1>")
            return

        elif path in ["/favicon.ico", "/sparrow.ico"]:
            ico_file = get_resource_path("sparrow.ico")
            if os.path.exists(ico_file):
                self.send_response(200)
                self.send_header("Content-Type", "image/x-icon")
                self.end_headers()
                with open(ico_file, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()
            return

        elif path == "/sparrow.png":
            png_file = get_resource_path("sparrow.png")
            if os.path.exists(png_file):
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.end_headers()
                with open(png_file, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()
            return

        elif path == "/api/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            res = {
                "status": "ready" if engine.loaded else "loading",
                "facilities": sorted(list(engine.facilities)),
                "files": engine.files_meta,
                "loaded": engine.loaded
            }
            self.wfile.write(json.dumps(res).encode('utf-8'))
            return

        elif path in ["/api/report", "/api/reports"]:
            try:
                facility = params.get("facility", ["ALL"])[0]
                start_date = params.get("start_date", ["2026-10-01"])[0]
                end_date = params.get("end_date", ["2026-10-31"])[0]

                reports = engine.get_all_reports(facility, start_date, end_date)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(reports).encode('utf-8'))
            except Exception as e:
                traceback.print_exc()
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
            return

        elif path in ["/api/export-excel", "/api/export_excel"]:
            facility = params.get("facility", ["ALL"])[0]
            start_date = params.get("start_date", ["2026-10-01"])[0]
            end_date = params.get("end_date", ["2026-10-31"])[0]

            reports = engine.get_all_reports(facility, start_date, end_date)
            safe_fac = re.sub(r'[^a-zA-Z0-9_-]', '_', facility)
            temp_file = os.path.join(tempfile.gettempdir(), f"RESDEA_{safe_fac}_{start_date}_{end_date}.xlsx")
            generate_report_workbook(reports, temp_file)

            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            self.send_header("Content-Disposition", f'attachment; filename="{os.path.basename(temp_file)}"')
            self.end_headers()
            with open(temp_file, "rb") as f:
                self.wfile.write(f.read())
            try: os.remove(temp_file)
            except Exception: pass
            return



        elif path == "/api/clear":
            engine.datasets = {k: [] for k in engine.datasets}
            engine.facilities = set()
            engine.files_meta = {}
            for f in os.listdir(UPLOADS_DIR):
                try: os.remove(os.path.join(UPLOADS_DIR, f))
                except Exception: pass
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "cleared"}).encode('utf-8'))
            return

        elif path == "/api/settings/dhis2":
            cfg = dhis2_service.get_dhis2_config()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(cfg).encode('utf-8'))
            return

        elif path == "/api/settings/facility":
            fcfg = dhis2_service.get_facility_config()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(fcfg).encode('utf-8'))
            return

        elif path == "/api/dhis2/states":
            show_all = params.get("all", ["false"])[0].lower() in ["1", "true", "yes"]
            states = dhis2_service.get_states(priority_only=not show_all)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"states": states}).encode('utf-8'))
            return

        elif path == "/api/dhis2/lgas":
            st = params.get("state", ["Lagos State"])[0]
            lgas = dhis2_service.get_lgas(st)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"lgas": lgas}).encode('utf-8'))
            return

        elif path == "/api/dhis2/facilities":
            st = params.get("state", ["ALL"])[0]
            lga = params.get("lga", ["ALL"])[0]
            facs = dhis2_service.get_facilities(st if st != "ALL" else None, lga if lga != "ALL" else None)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"facilities": facs}).encode('utf-8'))
            return

        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"404 Not Found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_length = int(self.headers.get('Content-Length', 0))
        content_type = self.headers.get('Content-Type', '')

        if parsed.path in ["/api/upload", "/api/upload/"]:
            try:
                if content_length <= 0:
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "error", "message": "No content received."}).encode('utf-8'))
                    return

                body = bytearray()
                bytes_remaining = content_length
                chunk_size = 65536
                while bytes_remaining > 0:
                    chunk = self.rfile.read(min(bytes_remaining, chunk_size))
                    if not chunk:
                        break
                    body.extend(chunk)
                    bytes_remaining -= len(chunk)

                uploaded_files = parse_multipart(bytes(body), content_type)
                if not uploaded_files:
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "status": "error",
                        "message": "No valid spreadsheet files recognized in upload. Please select .xlsx or .csv files."
                    }).encode('utf-8'))
                    return

                results = []
                for f in uploaded_files:
                    filename = f["filename"]
                    dest_path = os.path.join(UPLOADS_DIR, filename)
                    with open(dest_path, "wb") as out_f:
                        out_f.write(f["data"])
                    
                    try:
                        ftype = engine.process_file(dest_path, source_tag="Uploaded")
                    except Exception as err:
                        print(f"Error processing {filename}: {err}")
                        ftype = "ERROR"
                        engine.files_meta[filename] = {
                            "filename": filename,
                            "type": "Error",
                            "count": 0,
                            "columns_mapped": 0,
                            "total_columns": 0,
                            "size_mb": round(os.path.getsize(dest_path) / (1024*1024), 2) if os.path.exists(dest_path) else 0,
                            "status": f"Error: {err}",
                            "source": "Uploaded"
                        }
                    
                    meta = engine.files_meta.get(filename, {})
                    results.append({
                        "filename": filename,
                        "type": ftype or meta.get("type", "Unknown"),
                        "count": meta.get("count", 0),
                        "columns_mapped": meta.get("columns_mapped", 0),
                        "total_columns": meta.get("total_columns", meta.get("columns_total", 0))
                    })

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({
                    "status": "success",
                    "uploaded": results,
                    "facilities": sorted(list(engine.facilities))
                }).encode('utf-8'))
                return

            except Exception as e:
                print(f"Server exception in /api/upload: {e}")
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({
                    "status": "error",
                    "message": f"Server processing error: {str(e)}"
                }).encode('utf-8'))
                return

        elif parsed.path in ["/api/report", "/api/reports"]:
            try:
                body = self.rfile.read(content_length) if content_length > 0 else b"{}"
                data = json.loads(body.decode('utf-8')) if body else {}
                facility = data.get("facility", "ALL")
                start_date = data.get("start_date", "2026-10-01")
                end_date = data.get("end_date", "2026-10-31")

                reports = engine.get_all_reports(facility, start_date, end_date)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(reports).encode('utf-8'))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
            return

        elif parsed.path == "/api/settings/dhis2":
            try:
                body = self.rfile.read(content_length) if content_length > 0 else b"{}"
                data = json.loads(body.decode('utf-8')) if body else {}
                url = data.get("base_url", "").strip()
                usr = data.get("username", "").strip()
                pwd = data.get("password", "").strip()
                dhis2_service.save_dhis2_config(url, usr, pwd)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success", "message": "DHIS2 credentials saved successfully."}).encode('utf-8'))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
            return

        elif parsed.path == "/api/dhis2/test":
            try:
                body = self.rfile.read(content_length) if content_length > 0 else b"{}"
                data = json.loads(body.decode('utf-8')) if body else {}
                url = data.get("base_url")
                usr = data.get("username")
                pwd = data.get("password")
                res = dhis2_service.test_dhis2_connection(url, usr, pwd)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(res).encode('utf-8'))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
            return

        elif parsed.path == "/api/settings/facility":
            try:
                body = self.rfile.read(content_length) if content_length > 0 else b"{}"
                data = json.loads(body.decode('utf-8')) if body else {}
                state_name = data.get("state_name", "Lagos State")
                state_code = data.get("state_code", "la")
                lga_name = data.get("lga_name", "All LGAs")
                facility_name = data.get("facility_name", "All Facilities")
                org_unit_id = data.get("org_unit_id", "")
                state_prefix = data.get("state_prefix", "la")
                dhis2_service.save_facility_config(state_name, state_code, lga_name, facility_name, org_unit_id, state_prefix)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success", "message": "Facility configuration saved successfully."}).encode('utf-8'))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
            return

        elif parsed.path == "/api/dhis2/compare":
            try:
                body = self.rfile.read(content_length) if content_length > 0 else b"{}"
                data = json.loads(body.decode('utf-8')) if body else {}
                summary_type = data.get("summary_type", "WPT")
                facilities = data.get("facilities", [])
                period = data.get("period", "2026W39")
                start_date = data.get("start_date", "2026-09-21")
                end_date = data.get("end_date", "2026-09-27")

                if not facilities:
                    # Fallback to current facilities in engine
                    facilities = sorted(list(engine.facilities))[:1]

                cmp_res = dhis2_service.compare_dhis2_dataset(engine, summary_type, facilities, period, start_date, end_date)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(cmp_res).encode('utf-8'))
            except Exception as e:
                traceback.print_exc()
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
            return

        elif parsed.path == "/api/dhis2/push":
            try:
                body = self.rfile.read(content_length) if content_length > 0 else b"{}"
                data = json.loads(body.decode('utf-8')) if body else {}
                summary_type = data.get("summary_type", "WPT")
                facilities = data.get("facilities", [])
                period = data.get("period", "2026W39")
                start_date = data.get("start_date", "2026-09-21")
                end_date = data.get("end_date", "2026-09-27")

                if not facilities:
                    facilities = sorted(list(engine.facilities))

                push_res = dhis2_service.push_dhis2_dataset(engine, summary_type, facilities, period, start_date, end_date)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(push_res).encode('utf-8'))
            except Exception as e:
                traceback.print_exc()
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
            return

        else:
            self.send_response(404)
            self.end_headers()

def launch_browser():
    time.sleep(1.0)
    try:
        webbrowser.open(f"http://127.0.0.1:{PORT}")
    except Exception:
        pass

# Backward compatibility alias
DiraHandler = ResdeaHandler

if __name__ == "__main__":
    threading.Thread(target=launch_browser, daemon=True).start()
    server = http.server.ThreadingHTTPServer(("", PORT), ResdeaHandler)
    server.allow_reuse_address = True
    print(f"RESDEA Server active on http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()

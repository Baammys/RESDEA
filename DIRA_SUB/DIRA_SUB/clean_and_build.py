import os
import shutil
import stat
import subprocess
import zipfile

def remove_readonly(func, path, excinfo):
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        pass

base_dir = r"c:\Users\Admin\OneDrive - THINK POSITIVE LIVE POSITIVE SUPPORT INITIATIVE\Desktop\DIRA_SUB\DIRA_SUB"
dist_dir = os.path.join(base_dir, "dist", "RESDEA")
build_dir = os.path.join(base_dir, "build", "RESDEA")
desktop_resdea = r"c:\Users\Admin\OneDrive - THINK POSITIVE LIVE POSITIVE SUPPORT INITIATIVE\Desktop\RESDEA"
zip_path = r"c:\Users\Admin\OneDrive - THINK POSITIVE LIVE POSITIVE SUPPORT INITIATIVE\Desktop\RESDEA_Portable.zip"

# Kill any running RESDEA / legacy processes first
subprocess.run(["powershell", "-Command", "Get-Process -Name 'RESDEA','SIRAW','DIRA_SUB' -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)

for target in [dist_dir, build_dir]:
    if os.path.exists(target):
        print(f"Cleaning {target}...")
        for root, dirs, files in os.walk(target, topdown=False):
            for f in files:
                fp = os.path.join(root, f)
                try:
                    os.chmod(fp, stat.S_IWRITE)
                    os.remove(fp)
                except Exception:
                    pass
            for d in dirs:
                dp = os.path.join(root, d)
                try:
                    os.chmod(dp, stat.S_IWRITE)
                    os.rmdir(dp)
                except Exception:
                    pass
        try:
            shutil.rmtree(target, onexc=lambda fn, p, exc: (os.chmod(p, stat.S_IWRITE), fn(p)))
        except Exception as e:
            print(f"Note on rmtree: {e}")

print("Running PyInstaller for RESDEA.spec...")
cmd = ["py", "-m", "PyInstaller", "--noconfirm", "RESDEA.spec"]
res = subprocess.run(cmd, cwd=base_dir, capture_output=True, text=True)
print("STDOUT:", res.stdout[-1500:])
if res.returncode != 0:
    print("STDERR:", res.stderr[-1500:])
    print(f"PyInstaller FAILED with code {res.returncode}")
    exit(1)

print(f"PyInstaller exited successfully with code {res.returncode}")

# Copy to Desktop\RESDEA
if os.path.exists(dist_dir):
    print(f"Copying build artifacts to {desktop_resdea}...")
    os.makedirs(desktop_resdea, exist_ok=True)
    for item in os.listdir(dist_dir):
        s = os.path.join(dist_dir, item)
        d = os.path.join(desktop_resdea, item)
        if os.path.isdir(s):
            if os.path.exists(d):
                shutil.rmtree(d, onexc=lambda fn, p, exc: (os.chmod(p, stat.S_IWRITE), fn(p)))
            shutil.copytree(s, d)
        else:
            shutil.copy2(s, d)

    # Ensure uploads folder in Desktop\RESDEA has active spreadsheets
    src_uploads = os.path.join(base_dir, "uploads")
    dst_uploads = os.path.join(desktop_resdea, "uploads")
    os.makedirs(dst_uploads, exist_ok=True)
    if os.path.exists(src_uploads):
        for f in os.listdir(src_uploads):
            if f.endswith(".xlsx") or f.endswith(".csv"):
                sf = os.path.join(src_uploads, f)
                df = os.path.join(dst_uploads, f)
                shutil.copy2(sf, df)
                print(f"Copied active spreadsheet: {f}")

    # Copy helper files, templates, and database to Desktop\RESDEA (EXCLUDING ALL SOURCE CODE/.PY/HTML FILES)
    for hf in ["sparrow.ico", "sparrow.png", "HOW_TO_USE.txt", "Create_Desktop_Shortcut.bat", "run_resdea.bat", "resdea_registry.db"]:
        src_hf = os.path.join(base_dir, hf)
        if os.path.exists(src_hf):
            shutil.copy2(src_hf, os.path.join(desktop_resdea, hf))

    # Remove index.html from root if present (it is safely bundled inside _internal/index.html)
    root_html = os.path.join(desktop_resdea, "index.html")
    if os.path.exists(root_html):
        try:
            os.remove(root_html)
            print("Removed root index.html (safely bundled inside _internal)")
        except Exception:
            pass

    # Create batch launcher
    bat_content = '@echo off\r\ncd /d "%~dp0"\r\nstart "" "RESDEA.exe"\r\n'
    with open(os.path.join(desktop_resdea, "RESDEA.bat"), "w") as bf:
        bf.write(bat_content)

    # Ensure NO .py or source code files exist in Desktop\RESDEA (Portable binary only)
    for root, dirs, files in os.walk(desktop_resdea):
        for file in files:
            if file.endswith(".py") or file.endswith(".pyw"):
                py_path = os.path.join(root, file)
                try:
                    os.chmod(py_path, stat.S_IWRITE)
                    os.remove(py_path)
                    print(f"Removed source code file from distribution: {file}")
                except Exception as e:
                    print(f"Note removing {file}: {e}")

    print(r"Desktop\RESDEA deployed successfully (clean portable binary version)!")

    # Update Desktop\RESDEA_Portable.zip
    print(f"Creating portable zip: {zip_path}...")
    if os.path.exists(zip_path):
        try: os.remove(zip_path)
        except Exception: pass

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(desktop_resdea):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, os.path.dirname(desktop_resdea))
                zipf.write(file_path, arcname)

    print(f"Portable zip created: {round(os.path.getsize(zip_path)/(1024*1024), 2)} MB")

print("Build, Deploy & Package Complete for RESDEA!")

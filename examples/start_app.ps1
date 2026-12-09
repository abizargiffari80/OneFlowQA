# Nyalakan aplikasi contoh OneFlow QA di 127.0.0.1:8765
# Pemakaian: powershell -File examples\start_app.ps1
# Script SELALU set CWD ke root repo agar modul examples.app.main diimpor
# dari repo yang benar (CWD salah = DB salah - pelajaran tahap 0.5).
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
& "$root\.venv\Scripts\python.exe" -m uvicorn examples.app.main:app --host 127.0.0.1 --port 8765

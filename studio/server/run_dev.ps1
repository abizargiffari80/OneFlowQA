# Nyalakan backend studio OneFlow (mode dev, auto-reload saat kode berubah).
# Pemakaian: powershell -File studio\server\run_dev.ps1
Set-Location $PSScriptRoot
$venv = Resolve-Path "$PSScriptRoot\..\..\.venv\Scripts\python.exe"
& $venv -m uvicorn app:app --host 127.0.0.1 --port 8766 --reload --reload-dir $PSScriptRoot

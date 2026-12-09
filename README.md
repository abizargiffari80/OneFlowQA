# OneFlow QA — Pembuktian Robot Framework (Tahap 0 & 0.5)

Fondasi OneFlow: studio visual di atas Robot Framework. Repo ini berisi **pembuktian
risiko + pola dasar** — belum ada studio/UI. Semua yang spesifik aplikasi target
tertentu (konfigurasi, secret, suite) hidup di folder project di luar repo.

Laporan: **STAGE0_REPORT.md** (risiko inti) dan **STAGE05_REPORT.md** (pemisahan
project, app contoh, redaksi otomatis, round-trip lanjutan, clean install).

---

## 1. Prasyarat (Windows 11 — OS pengujian)

| Perangkat | Teruji dengan | Catatan |
| --- | --- | --- |
| Python | 3.14.6 | 3.12+ seharusnya jalan |
| Node.js | v24.15.0 | minimal 20.19+ untuk Appium 3 |
| npm | 11.12.1 | |
| Java JDK | 23 | untuk Android tooling |
| Appium Server 3 | 3.0.1 + driver uiautomator2 5.0.0 | hanya untuk suite Android |
| Android SDK + AVD API 34 | emulator 36.1.9, AVD `OneFlow_API_34` | butuh driver AEHD (admin) |

## 2. Instalasi dari nol

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt   # semua ter-pin
.venv\Scripts\rfbrowser.exe init                              # node deps Playwright

# Unduh APK My Demo App 2.3.0 (untuk suite Android):
New-Item -ItemType Directory -Force -Path examples\apk | Out-Null
Invoke-WebRequest `
  -Uri "https://github.com/saucelabs/my-demo-app-android/releases/download/2.3.0/mda-2.3.0-27.apk" `
  -OutFile examples\apk\my-demo-app-android-2.3.0.apk

# Opsional (suite Android) - tooling via $env:LOCALAPPDATA:
$SDK = "$env:LOCALAPPDATA\Android\Sdk"
npm install -g appium
appium driver install uiautomator2
& "$SDK\cmdline-tools\latest\bin\sdkmanager.bat" "system-images;android-34;google_apis;x86_64" --sdk_root="$SDK"
& "$SDK\cmdline-tools\latest\bin\avdmanager.bat" create avd -n OneFlow_API_34 -k "system-images;android-34;google_apis;x86_64" -d pixel_5
# akselerator (PowerShell ADMINISTRATOR, sekali):
& "$SDK\extras\google\Android_Emulator_Hypervisor_Driver\silent_install.bat"
```

Uji terverifikasi di folder bersih: lihat STAGE05_REPORT.md bagian clean install.

## 3. Aplikasi contoh (API + DB + web)

```powershell
powershell -File examples\start_app.ps1    # FastAPI + SQLite di 127.0.0.1:8765
```

- `POST /auth/login` → token JWT **atau** opaque (`mode`), `POST /orders` (Bearer),
  `GET /orders/{id}` (JSON), `GET /orders/{id}/page` (HTML publik),
  `POST /test/reset` (Bearer) = **cleanup data uji** dipanggil di teardown.
- User dummy: `demo@oneflow.local` / `demo-pass-123` (data DUMMY lokal —
  tetap diperlakukan sebagai secret agar mekanisme masking ikut teruji).
- DB: `examples/appdata/demo.db` (gitignored), seed otomatis saat start.

## 4. Menjalankan suite (langsung dengan `robot`)

```powershell
.venv\Scripts\activate

# 1) App contoh harus hidup (perintah di atas)
robot --outputdir results\examples tests\examples     # E2E generik + uji token
robot --outputdir results\saucedemo tests\saucedemo   # web publik (Browser library)
# Android (emulator + appium jalan dulu, ANDROID_HOME ter-set):
robot --outputdir results\mydemoapp tests\mydemoapp

# Uji negatif kebocoran (outputdir terpisah, sengaja bocor):
robot --outputdir results\negative_probe tests\probe
```

Capture console (untuk audit): `robot ... > results\console\nama.out 2> results\console\nama.err`

## 5. Konfigurasi per project (app-agnostic)

```
projects/<nama>.yaml            # non-secret: URL, endpoint, selector, tabel DB
env/<nama>/.env.<env>.local     # SECRET (tidak di-commit; .example tersedia)
tests/<nama>/                   # suite .robot
```

- Menambah project = 1 yaml + 1 env local + folder suite. Tidak ada kode OneFlow yang berubah.
- Project eksternal (di luar repo) didukung: yaml, env, suite, dan tools-nya
  hidup di folder project sendiri (contoh nyata sudah berjalan — lihat
  STAGE05_REPORT.md).
- Secret TIDAK PERNAH ditulis literal di `.robot`.

## 6. Redaksi otomatis (secret tidak masuk log)

- `resources/redaction_listener.py` menyamarkan nilai secret (semua env local,
  kunci bertanda PASSWORD/TOKEN/SECRET/API_KEY) + varian URL-encoded + pola JWT
  di setiap pesan sebelum masuk `output.xml`/`log.html`.
- Listener menempel otomatis lewat **library `SecretStore.py`** (pembawa
  `ROBOT_LIBRARY_LISTENER`) yang dimuat oleh `tests/__init__.robot` dan
  `tests/<project>/__init__.robot` — berlaku untuk `robot` langsung.
- **RF 7.5.1 tidak mendukung robot.toml** (terverifikasi) dan `Import Listener`
  bukan keyword BuiltIn — untuk run di luar pola `tests/`, pakai flag:
  `robot --listener resources/redaction_listener.py ...`
- Secret yang LAHIR saat run (token dari login) didaftarkan otomatis oleh
  `SecretStore` (`register_runtime_secret`) — termasuk varian URL-encoded-nya.
- Catatan fakta: **JWT itu URL-safe** — `quote`/`quote_plus` tidak mengubahnya;
  varian encoded hanya relevan untuk secret berkarakter khusus.

## 7. Tools pembuktian

| Tool | Fungsi |
| --- | --- |
| `python tools\roundtrip_test.py` | Buka→simpan `.robot` lossless (byte-identik, EOL+BOM asli), idempoten, edit/tambah/hapus/pindah step, file dengan IF/FOR/komentar/baris lanjutan |
| `python tools\secret_leak_check.py` | Scan `results/` (minus `negative_probe`) — secret, canary, varian URL-encoded, pola JWT |
| `python tools\secret_leak_check.py --selftest` | Uji negatif detektor: file sengaja bocor WAJIB terdeteksi |
| `python tools\secret_leak_check.py --dir <folder>` | Scan folder tertentu (mis. hasil probe negatif → exit 1 diharapkan) |

## 8. Struktur folder

```
OneFlow QA/
├─ projects/            # config per project (non-secret) — termasuk "examples"
├─ env/<project>/       # .env.<env>.local (SECRET, gitignored) + .example
├─ tests/               # suite .robot (+ __init__.robot pembawa listener)
├─ resources/           # SecretStore.py (library generik), redaction_listener.py, resource
├─ examples/            # aplikasi contoh (FastAPI + SQLite) + start_app.ps1
├─ studio/              # builder tahap 1: server/ (FastAPI) + web/ (React)
├─ tools/               # roundtrip_test, secret_leak_check, fixtures
├─ results/             # output run (gitignored; folder negative_probe dikecualikan checker)
└─ requirements.txt     # dependency ter-pin
```

## 9. Studio (tahap 1 - builder)

Buka & sunting `.robot` sebagai alur kartu + tab Code (Monaco lokal). Belum ada
run dari UI (tahap 2). Semua operasi memakai parsing `robot.api` dengan layer
simpan yang memelihara EOL+BOM (buka→simpan tanpa ubah = byte identik).

```powershell
# terminal 1 - backend studio (127.0.0.1:8766, auto-reload)
powershell -File studio\server\run_dev.ps1

# terminal 2 - web builder (localhost:5173, proxy /api ke 8766)
powershell -File studio\web\run_dev.ps1
# (sekali saja: cd studio\web; npm install)
```

- Builder tahap 1.5 menyunting file `.robot` NYATA di `tests/` (bukan mock).
- Layar awal: pilih template (Test API / API + Database / Mulai kosong) atau buka
  file yang ada. Kartu disimpan sebagai blok `# kartu: <jenis>` + baris .robot.
- Konflik file (berubah di luar studio) → tawaran Muat ulang / Timpa.
- Undo/Redo memakai snapshot teks (restore byte-identik).
- Test UI otomatis: `cd studio\web; npm run test:e2e` (butuh dua server di atas jalan).

- Undo/Redo memakai snapshot teks (restore = byte identik berkat layer simpan).
- Kartu nonaktif = idiom `Run Keyword If    ${False}    <step asli>` (reversibel).
- Katalog "+ tambah kartu" berasal dari Libdoc atas library yang diimpor file.
- Test backend: `cd studio\server && ..\..\.venv\Scripts\python.exe -m pytest test_api.py -q`

## 10. Keamanan

- Secret hanya di `env/**/**.local` (gitignored). `.example` berisi placeholder.
- Verifikasi DB hanya SELECT; pemilik environment disarankan user read-only.
- File `.robot` dapat mengeksekusi kode — jangan jalankan file dari sumber tak dikenal.
- Studio hanya bind `127.0.0.1` dan menolak Host/Origin di luar lokal.
- Password yang pernah lewat percakapan (chat) sebaiknya dirotasi.

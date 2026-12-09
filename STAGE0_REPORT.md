# STAGE0 REPORT — OneFlow QA Tahap 0 (Pembuktian)

Tanggal: 3 Desember 2026 · Mesin uji: Windows 11 · Semua angka berasal dari run nyata.

**Catatan Tahap 0.5:** semua yang spesifik aplikasi target tertentu dipindah ke
folder project eksternal di luar repo (lihat `STAGE05_REPORT.md`). Laporan ini
kini hanya berisi temuan generik milik OneFlow. Bukti run terhadap aplikasi
target eksternal ada di folder eksternal tersebut (`STAGE0_EVIDENCE.md`).

## 1. Ringkasan status

| Item | Status |
| --- | --- |
| Skenario E2E lintas platform: login API → buat data → verifikasi DB → cek web | LULUS 4/4 (bukti run di folder project eksternal) |
| (a) Secret tidak muncul di log.html / output.xml / folder results | LULUS — checker 0 kecocokan |
| (b) `.robot` round-trip via `robot.api.parsing` | LULUS |
| (c) AppiumLibrary + Appium 3 | LULUS (suite Android UI-only) |
| (d) Instalasi Browser library di Windows | LULUS |
| Robotstudio (github.com/isaacgraper/robotstudio) | Nilai: bangun sendiri — review di `tools/robotstudio-review/REVIEW.md` |

## 2. Temuan generik (berlaku untuk OneFlow, bukan satu aplikasi)

### Masking secret (risiko a)

Lapisan yang terbukti perlu dan bekerja:

1. Secret hanya lewat variabel dari `env/<project>/.env.<env>.local` — tidak
   pernah literal di `.robot`.
2. Token yang lahir saat run disimpan di memori keyword Python (tidak
   dikembalikan ke test, tidak di-log).
3. Listener redaksi menulis ulang setiap pesan log (API v3) — nilai secret,
   varian URL-encoded, dan pola JWT disamarkan sebelum masuk `output.xml`/`log.html`.

Fakta empiris yang menentukan desain (probe di `results/probe/`):

- Tipe `Secret` RF 7.4+ hanya menutup sebagian jalur: pesan milik keyword tetap
  bocor (Log, repr dict, substitusi di Evaluate), sedangkan `<arg>` di output.xml
  berisi teks sumber unresolved (aman).
- RequestsLibrary menge-log body penuh di level INFO default (truncasi baru
  terjadi di atas 10.000 karakter).
- Nilai dari variablefile yang dibungkus `Secret` ditampilkan RF sebagai
  `<secret>` di log (masking native untuk jalur ini).

### Round-trip `.robot` (risiko b)

- Buka → simpan tanpa ubah harus byte-identik. Penghalangnya di Windows:
  `model.save()` menulis **CRLF** (text-mode) dan **menghilangkan BOM**.
- Solusi: layer simpan menulis ulang meniru EOL + BOM asli file
  (`tools/roundtrip_test.py` — lossless, idempoten, edit/tambah/hapus/pindah step).
- Fixture kompleks (IF/ELSE, FOR, komentar bertingkat, baris lanjutan) lulus semua operasi.

### Appium 3 (risiko c)

- Appium server 3.0.1 + driver uiautomator2 5.0.0 + AppiumLibrary 3.2.1
  terbukti jalan end-to-end di emulator API 34 (AVD dibuat via avdmanager,
  butuh driver AEHD terpasang dengan hak admin).
- `Input Value` AppiumLibrary 3.2.1 rusak dengan uiautomator2
  (`'WebElement' object has no attribute 'set_value'`) — gunakan `Input Text`.
- `uiautomator dump` (CLI) konflik dengan sesi uiautomator2 — untuk
  debugging gunakan keyword `Log Source`.
- Server Appium wajib dijalankan dengan `ANDROID_HOME` ter-set.

### Browser library di Windows (risiko d)

- Instalasi + `rfbrowser init` sukses (Node v24); suite web UI lulus.
- Timeout navigasi default 10 detik terlalu cepat untuk server yang dingin —
  atur `Set Browser Timeout` dari konfigurasi.

## 3. Versi ter-pin (requirements.txt) & lisensi

| Package | Versi | Lisensi |
| --- | --- | --- |
| robotframework | 7.5.1 | Apache-2.0 |
| robotframework-requests | 0.9.7 | Apache-2.0 |
| robotframework-databaselibrary | 2.5.0 | Apache-2.0 |
| robotframework-browser | 21.1.0 | Apache-2.0 |
| robotframework-appiumlibrary | 3.2.1 | Apache-2.0 |
| pymssql | 2.4.6 | LGPL-2.1 (untuk DB SQL Server; dicatat) |
| PyYAML | 6.0.4 | MIT |
| fastapi / uvicorn | 0.165.1 / 0.55.0 | MIT / BSD-3 |
| (transitif) Appium-Python-Client 6.7.0, requests 2.34.2, selenium 4.54.0, pythonlibcore 4.6.0, assertion-engine 5.0.1 | — | Apache-2.0/BSD |

Lingkungan teruji: Python 3.14.6, Node v24.15.0, npm 11.12.1, emulator 36.1.9.

## 4. Keterbatasan & keputusan

1. Prinsip least-privilege DB: gunakan user **read-only** dari pemilik
   environment (suite hanya SELECT; pembuatan data lewat API aplikasi).
2. Pesan FAIL/WARN bisa tercetak ke console sebelum listener menyunting —
   keyword OneFlow tidak pernah menaruh secret di pesan; disiplin ini wajib.
3. Redaksi listener mencocokkan nilai persis dari env (marker
   PASSWORD/TOKEN/SECRET/API_KEY) + varian URL-encoded + pola JWT.
4. `model.save()` tidak lossless di Windows tanpa layer pemelihara EOL+BOM.
5. Kredensial demo publik (situs demo) bukan bukti masking; bukti masking
   memakai secret riil dari env project.

## 5. Robotstudio — nilai: bangun sendiri

Review statis: `tools/robotstudio-review/REVIEW.md`. Inti: lisensi MIT,
repo sangat muda (25 commit dalam 2 hari, v0.1.0 alpha), UI Blockly (bukan
alur kartu), tanpa status live, round-trip `.robot` lossy. Pola backend-nya
(FastAPI + subprocess robot) layak ditiru; membangun sendiri di atas
`robot.api.parsing` murni lebih murah daripada fork.

## 6. Cara mereproduksi

```powershell
.venv\Scripts\activate
powershell -File examples\start_app.ps1          # app contoh
robot --outputdir results\examples tests\examples
robot --outputdir results\saucedemo tests\saucedemo
robot --outputdir results\mydemoapp tests\mydemoapp   # perlu emulator+appium
python tools\roundtrip_test.py
python tools\secret_leak_check.py
```

## 7. Keamanan

- Secret hanya di `env/**/**.local` (gitignored).
- Password/kredensial yang pernah lewat percakapan sebaiknya dirotasi
  setelah pembuktian selesai.

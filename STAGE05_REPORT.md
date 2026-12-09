# STAGE05 REPORT — Tahap 0.5 (Pemisahan project, app contoh, redaksi otomatis)

Tanggal: 4 Desember 2026 · Windows 11 · Semua klaim di bawah berasal dari run nyata,
dengan pembagian eksplisit: **[DIUJI]**, **[BELUM DIUJI]**, **[ASUMSI]**.

## 0. Ringkasan

| # | Item | Status |
| --- | --- | --- |
| 1 | Karantina project eksternal ke folder di luar repo | ✅ SELESAI (tanpa git init) |
| 2 | Aplikasi contoh `examples/` (API+DB+web+cleanup) | ✅ DIUJI |
| 3 | E2E ulang dengan keyword generik + token antar-step | ✅ DIUJI (8/8) |
| 4 | Redaksi aktif otomatis utk semua run | ✅ DIUJI (dengan temuan penting soal robot.toml) |
| 5 | Uji kebocoran console + uji negatif + non-JWT + URL-encoded | ✅ DIUJI |
| 6 | Round-trip: tambah/hapus/pindah + IF/FOR/komentar/lanjutan + EOL asli | ✅ DIUJI |
| 7 | README baru + instalasi folder bersih | ✅ DIUJI |

## 1. Karantina project eksternal [DIUJI - pemindahan; suite TIDAK dijalankan]

Seluruh yang spesifik aplikasi target eksternal dipindah ke **folder project
di luar repo OneFlow** (lokasi tidak dicantumkan di repo — diminta pemiliknya):
config project, env berisi secret, suite, library khusus, tools diagnosa DB,
hasil run tahap 0, plus README, `.gitignore`, dan bukti laporan eksternal.
`env/loader.py` (generik) ikut disalin agar suite tetap bisa jalan dengan izin.

- Tidak ada git init (folder maupun repo) — sesuai instruksi.
- **Nol akses** ke API/DB project eksternal sepanjang tahap 0.5 — tidak ada
  request, tidak ada koneksi DB, tidak ada pembacaan isi env (file dipindah utuh).
- `STAGE0_REPORT.md` di OneFlow kini hanya memuat temuan generik + pointer.
- Audit grep repo terhadap penanda project eksternal: **bersih**.

## 2. Aplikasi contoh [DIUJI]

`examples/app/main.py` — FastAPI 0.165.1 + uvicorn 0.55.0 + SQLite (stdlib):

| Endpoint | Fungsi |
| --- | --- |
| `GET /health` | liveness (dipakai `Tunggu App Siap`) |
| `POST /auth/login` | `{email,password,mode:"jwt"/"opaque"}` → `{succeeded,data:{token}}` |
| `POST /orders` (Bearer) | buat order → 201 `{data:{id,status:"CREATED"}}` |
| `GET /orders/{id}` | detail JSON (publik) |
| `GET /orders/{id}/page` | halaman HTML status order (publik, `data-testid`) |
| `POST /test/reset` (Bearer) | **cleanup**: hapus semua order uji |
| `GET /debug/echo?q=` | echo query — khusus uji redaksi URL-encoded |

- DB `examples/appdata/demo.db` (gitignored), user dummy di-seed saat start.
- JWT dibuat stdlib (HMAC-SHA256) — cukup untuk demo, bukan implementasi produksi.
- Smoke test manual lulus: login → order → page → reset → 401 tanpa token.

## 3. E2E generik [DIUJI - 8/8 lulus]

`tests/examples/`: `e2e_api_db_web.robot` (4 test) + `token_types.robot` (4 test).
**Tanpa Python khusus project** — hanya:

- `resources/SecretStore.py` (generik): token/secret disimpan di memori library
  per alias (`Simpan Secret`/`Ambil Secret`), `Login Api Dan Simpan Token`,
  `Post/Get Json Dengan Token`, `Tunggu App Siap`. Body request/response tidak
  pernah di-log; exception jaringan dibungkus tanpa URL.
- DatabaseLibrary (`sqlite3`, query berparameter `?`) + Browser library.
- Config: `projects/examples.yaml` + `env/examples/.env.staging.local` (dummy).

Alur teruji: login API → token tersimpan internal → buat order (token lewat alias)
→ `SELECT ... WHERE id = ?` di SQLite → halaman web (New Page, `data-testid`
status/id) → screenshot → teardown cleanup (`/test/reset`).

**Token antar-step tanpa muncul di log**: dua jalur — (1) memori library by alias
(token tak pernah masuk variabel), (2) lewat variabel `${token}` yang nilainya
disamarkan listener. Keduanya teruji.

## 4. Redaksi otomatis [DIUJI - dengan temuan mekanisme]

Dua kandidat mekanisme GUGUR (terverifikasi, bukan asumsi):

1. **`robot.toml` TIDAK didukung RF 7.5.1** — nol penyebutan "toml" di seluruh
   paket robot yang terpasang (grep). Coba-coba `[tool.robot]` maupun top-level
   tidak berpengaruh. `robot.toml` di root kini hanya komentar dokumentasi.
2. **`Import Listener` bukan keyword BuiltIn** — suite setup gagal
   "No keyword with name 'Import Listener' found." (keyword itu milik Browser library).

Mekanisme final yang TERUJI AKTIF:

- `SecretStore.py` membawa listener sebagai **`ROBOT_LIBRARY_LISTENER`**
  (instance dibuat saat import library).
- `tests/<project>/__init__.robot` dan `tests/__init__.robot` memuat library itu
  via keyword BuiltIn `Import Library` → semua suite di bawah `tests/` terlindungi,
  termasuk yang tidak mengimpor SecretStore langsung.
- Untuk run di luar pola `tests/`: `robot --listener resources/redaction_listener.py ...`
  (didokumentasikan di README).
- Secret yang lahir saat run didaftarkan otomatis: `register_runtime_secret()`
  dipanggil SecretStore saat login/simpan — menutup token non-JWT & varian
  URL-encoded yang tidak ada di env file.

Bukti masking aktif: pesan yang SENGAJA menuliskan secret terenkode tampil di
output.xml sebagai `ENCODED-DELIBERATE: *****`, dan checker (item 5) bersih.

Keterbatasan minor: baris "[OneFlow redaction] aktif ..." (print saat import
library) tidak muncul di console/output — stdout saat impor library ditelan RF.
Aktivasi dibuktikan lewat perilaku masking, bukan print.

## 5. Uji kebocoran diperketat [DIUJI]

- **Console (stdout/stderr)**: setiap run final di-capture ke
  `results/console/<nama>.out/.err` dan ikut dipindai checker → bersih.
- **Uji negatif #1 (selftest)**: `secret_leak_check.py --selftest` membuat file
  env palsu + 4 file "bocor" (password mentah, password URL-encoded `p%40ss%20w0rd%2342`,
  canary, token non-JWT) → **semua terdeteksi**, file bersih tidak false-positive → exit 0.
- **Uji negatif #2 (run nyata)**: `tests/probe/negative_leak_probe.robot` sengaja
  menuliskan canary ke log + console (`Log To Console`) → checker atas
  `results/negative_probe` **mendektesi canary di console.out, log.html, output.xml**
  → exit 1 (sesuai harapan). Direktori `negative_probe` dikecualikan dari scan
  run bersih.
- **Token non-JWT**: app menerbitkan token opaque (32 hex, bukan `eyJ`) → dipakai
  membuat order ✓; redaksinya lewat registrasi runtime ✓.
- **URL-encoded**: temuan penting — **JWT itu URL-safe** (`quote`/`quote_plus`
  tidak mengubah `.` `-` `_`), sehingga uji varian encoded memakai secret
  berkarakter khusus (`p@ss w0rd#42` → `p%40ss+w0rd%2342`); keduanya di-log
  sengaja dan keduanya tersamarkan.
- **Temuan tambahan (di luar kendali OneFlow)**: **access-log uvicorn mencetak
  query string penuh** — JWT mentah muncul di console APP. Rekomendasi: matikan
  pencatatan query pada app nyata / jangan kirim secret lewat URL.

## 6. Round-trip diperluas [DIUJI - exit 0 untuk 8 file]

`tools/roundtrip_test.py` + fixture `tools/fixtures/complex.robot`
(IF/ELSE, FOR, komentar bertingkat, baris lanjutan `...`, RETURN).

Operasi via AST + hasil verifikasi baris: **EDIT** (1 nilai berubah + 1 komentar),
**TAMBAH** (1 step), **HAPUS** (1 step, termasuk baris lanjutannya),
**PINDAH** (2 step bertukar urutan) — semua baris lain utuh.

Fakta EOL/BOM (penting untuk tahap 1):
- `model.save()` di Windows menulis **CRLF dan menghilangkan BOM**
  (text-mode translation) — terverifikasi byte-level.
- Layer simpan OneFlow (`save_preserving_eol`) menulis ulang meniru **EOL + BOM
  asli** file → round-trip tak tersentuh kini **byte identik penuh** untuk semua
  8 file (CRLF tetap CRLF, BOM tetap BOM).

## 7. README + clean install [DIUJI]

- README ditulis ulang (struktur baru, app contoh, redaksi otomatis, tools,
  pola project eksternal).
- **Clean install** di `%TEMP%\opencode\oneflow_clean` (salinan repo tanpa
  venv/results/folder eksternal/`*.local`):
  - venv + `pip install -r requirements.txt`: **63 detik**
  - `rfbrowser init`: total **137 detik**
  - `.env.staging.local` dibuat dari `.example` (simulasi user)
  - app contoh dinyalakan dari folder bersih + `robot tests/examples`:
    **8/8 lulus (exit 0)**, checker bersih, round-trip lulus di folder itu juga.
- **Pelajaran prosedur**: menjalankan app dengan CWD salah membuatnya mengimpor
  kode repo LAIN dan menulis ke DB yang salah (gejala: order "hilang").
  `examples/start_app.ps1` kini selalu `Set-Location` ke root repo.

## 8. Status rinci

**Sudah diuji**: semua butir 1-7 di atas, dengan bukti exit code & isi file.

**Belum diuji**:
- Suite `saucedemo`/`mydemoapp` belum diulang di tahap 0.5 (kode tidak berubah
  kecuali `__init__` baru; saucedemo/mydemoapp butuh jaringan/emulator).
  Jalur mereka direvisi (`__init__`) tapi tidak dieksekusi ulang.
- Listener lewat flag `--listener` pada run di luar pola `tests/` (mekanisme
  yang sama sudah terbukti lewat library listener; flag tidak dijalankan terpisah).
- Suite project eksternal di lokasi barunya (sengaja - menunggu izinmu).

**Hanya asumsi**:
- Wheel Python 3.12/3.13 untuk semua dependency (hanya 3.14 yang diuji).
- Perilaku RF versi lain (semua teruji di 7.5.1 saja).
- SQLite cukup untuk skala tahap berikutnya; migrasi ke server DB akan mengubah
  placeholder query dan modul koneksi (sudah dipisahkan di config).

## 9. Saran tambahan untuk spec (dari temuan tahap 0.5)

1. Tahap 1 wajib memakai **layer simpan dengan pemeliharaan EOL+BOM** —
   `model.save()` mentah tidak lossless di Windows.
2. Konvensi penamaan library Python: **nama file = nama kelas (CamelCase,
   tanpa underscore)** — underscore membuat RF memperlakukan file sebagai
   module-library (0 keyword, hanya WARN).
3. Jangan bergantung pada robot.toml (tidak ada di RF 7.5.1); redaksi memakai
   pola `__init__.robot` + `--listener`.
4. Aplikasi nyata: matikan logging query string; secret jangan lewat URL.
5. `pythonlibcore`: hindari `from __future__ import annotations`? — TIDAK
   diperlukan (terbukti bukan penyebab); union hint `str | None` juga aman.

## 10. Keamanan

- Token akses admin dari aplikasi eksternal yang pernah lewat percakapan
  saat tahap 0.5 dimulai: jangan dipakai; biarkan kedaluwarsa (masa berlaku
  pendek) dan pertimbangkan rotasi secret signing oleh pemilik aplikasi.
- Semua secret tetap hanya di `env/**/**.local`; tidak ada yang masuk file
  repo, log, atau laporan.

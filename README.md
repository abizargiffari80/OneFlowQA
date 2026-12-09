# OneFlow QA

**OneFlow QA** adalah studio visual untuk menyusun dan menjalankan test otomatis **web, API, database, dan (segera) Android** dalam satu alur. Kamu menyusun test sebagai kartu langkah, dan hasilnya adalah file `.robot` biasa yang berjalan di atas [Robot Framework](https://robotframework.org/).

Gratis, berjalan di komputermu sendiri, dan tidak butuh server bersama.

> **Status:** pengembangan aktif (Tahap 1.7). Builder visual, layar Environment, dan kartu API Request sudah jalan. **Pages (Page Object) serta Project/Test explorer masih rencana** (belum jadi). Tombol Run dari UI, status per langkah, dan hasil visual menyusul di Tahap 2. Lihat [Roadmap](#roadmap).

## Kenapa OneFlow QA

- **Satu alur lintas platform.** Satu test bisa login lewat API, mengecek data di database, lalu memverifikasi tampilan di web.
- **Tanpa menulis kode.** Test disusun dari kartu: Login, API Request, Database Query, aksi web, Assert. Yang suka kode tetap bisa membuka tab Code.
- **File `.robot` adalah satu-satunya sumber kebenaran.** Tidak ada format tersembunyi. Test tetap bisa dijalankan lewat `robot` tanpa studio, dibaca di Git, dan dipakai di CI.
- **Fleksibel untuk aplikasi apa saja.** Alamat, akun, dan koneksi database diatur di *Environment* (Dev, UAT, dan seterusnya), bukan ditulis di test.
- **Aman untuk project kantor.** Nilai *Secret* tidak pernah masuk file test, log, laporan, atau Git. Environment bertanda UAT meminta konfirmasi sebelum tes jalan.

## Cara kerja singkat

1. Buka studio dan pilih template atau **Mulai kosong**.
2. Tambah langkah dengan tombol **+**, lalu isi kolomnya. Variable dipakai dengan `{{nama}}`.
3. Atur target di **Environment**: variable, Secret, dan koneksi database.
4. Catat halaman web dan elemennya di **Pages** (Page Object), supaya perubahan tampilan cukup diubah satu kali. *(rencana, Tahap 1.7)*
5. Simpan. Studio menulis file `.robot`. Jalankan dengan `robot`, atau dengan tombol Run setelah Tahap 2 selesai.

## Konsep utama

| Konsep | Arti |
| --- | --- |
| Project | Satu aplikasi yang dites: test, Environment, Pages, dan Secret-nya sendiri |
| Kartu / langkah | Satu aksi dalam test (API Request, Database Query, Click, Assert, dan lainnya) |
| Environment | Satu target tes dengan variable dan koneksi database sendiri |
| Variable | Nilai bernama, dipakai sebagai `{{nama}}`. Jenis Default atau Secret |
| Extract | Menyimpan nilai dari response, database, atau halaman untuk dipakai langkah berikutnya |
| Assert | Pemeriksaan hasil: sama dengan, mengandung, ada, regex, dan lainnya |
| Pages | Daftar halaman web dan elemennya (Page Object) |

## Teknologi

| Bagian | Yang dipakai |
| --- | --- |
| Mesin test | Robot Framework 7.5.1 |
| Web | Browser library (Playwright) |
| API | RequestsLibrary dan `resources/api_client.py` |
| Database | DatabaseLibrary (SQLite, PostgreSQL, MySQL, SQL Server) |
| Android | AppiumLibrary, Appium 3 dengan UiAutomator2 |
| Studio, backend | Python, FastAPI (hanya di `127.0.0.1`) |
| Studio, frontend | React 18, TypeScript, Vite, Tailwind CSS, dnd-kit, Monaco Editor |
| Pembacaan `.robot` | `robot.api.parsing` (round-trip aman untuk EOL dan BOM) |
| Pengujian | pytest, Playwright, `robot` itu sendiri |

## Roadmap

| Tahap | Isi | Status |
| --- | --- | --- |
| 0 sampai 1.6 | Bukti kelayakan, pemisahan config, builder visual | Selesai |
| 1.7 | Kartu lengkap: Environment, API Request penuh, Database Query, aksi web, Assert | Berjalan |
| 1.7 (lanjutan) | Pages (Page Object), Project dan Test explorer | Rencana |
| 2 | Run dari UI, status langsung per kartu, Cancel, halaman hasil, riwayat | Berikutnya |
| 2.5 | Data acak, data-driven, IF, FOR, Wait Until, Group, Setup dan Teardown | Rencana |
| 3 | Import cURL dan Postman, pilih elemen dari halaman, Tag, ekspor untuk CI | Rencana |
| 4 | Android | Rencana |
| 5 | Asisten AI opsional (lokal) | Rencana |

Spesifikasi lengkap ada di [`SPEC.md`](SPEC.md). Laporan tiap tahap ada di file `STAGE*_REPORT.md`.

---

# Setup dan referensi teknis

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

## 3. Menjalankan Studio

```powershell
# terminal 1 - backend studio (127.0.0.1:8766, auto-reload)
powershell -File studio\server\run_dev.ps1

# terminal 2 - web builder (localhost:5173, proxy /api ke 8766)
powershell -File studio\web\run_dev.ps1
# (sekali saja: cd studio\web; npm install)
```

Buka `http://localhost:5173`.

- Layar awal: pilih template (Test API / API + Database / Mulai kosong) atau buka file yang ada.
- Builder menyunting file `.robot` NYATA di `tests/`. Kartu disimpan sebagai blok `# kartu: <jenis>` diikuti baris `.robot`. Isian yang belum lengkap disimpan sebagai komentar `# draf: ...` supaya file tetap valid dan tidak ada yang hilang.
- Kartu nonaktif ditulis dengan awalan `# nonaktif: ` dan bisa diaktifkan kembali. (Idiom `Run Keyword If ${False}` sudah ditinggalkan karena terbukti merusak assignment dan argumen ber-ELSE.)
- **Environment** (tombol di header): variable Default atau Secret, koneksi database, dan tanda UAT/staging. Tersimpan di `projects/<project>.yaml`; nilai Secret hanya di `env/<project>/.env.<nama>.local` dan tidak pernah dikembalikan ke UI.
- Kartu API Request punya tab Permintaan, Params, Header, Auth, Body, Extract, dan Assert Response. Runtime-nya memakai `resources/api_client.py`.
- Konflik file (berubah di luar studio) menampilkan pilihan Muat ulang atau Timpa.
- Undo dan Redo memakai snapshot teks (restore byte-identik berkat layer simpan yang menjaga EOL dan BOM).
- Katalog "+ tambah langkah" untuk keyword bebas berasal dari Libdoc atas library dan resource yang diimpor file (nama argumen asli, mis. `base_url`, `first`).
- **Belum ada** (rencana): tombol Run dari UI (Tahap 2), tab Pages, dan sidebar Project/Test explorer. Saat ini test dibuka dari layar awal; jalankan lewat `robot` (bagian 6).

Test studio:

```powershell
# backend
cd studio\server
..\..\.venv\Scripts\python.exe -m pytest test_api.py -q

# UI otomatis (butuh dua server di atas jalan)
cd studio\web
npm run test:e2e
```

## 4. Aplikasi contoh (API + DB + web)

```powershell
powershell -File examples\start_app.ps1    # FastAPI + SQLite di 127.0.0.1:8765
```

- `POST /auth/login` → token JWT **atau** opaque (`mode`), `POST /orders` (Bearer),
  `GET /orders/{id}` (JSON), `GET /orders/{id}/page` (HTML publik),
  `POST /test/reset` (Bearer) = **cleanup data uji** dipanggil di teardown.
- User dummy: `demo@oneflow.local` / `demo-pass-123` (data DUMMY lokal untuk aplikasi contoh,
  tetap diperlakukan sebagai Secret agar mekanisme masking ikut teruji). Jangan dipakai di tempat lain.
- DB: `examples/appdata/demo.db` (diabaikan Git), seed otomatis saat start.

## 5. Konfigurasi per project (app-agnostic)

```
projects/<nama>.yaml            # non-secret: URL, endpoint, selector, tabel DB, Environment
env/<nama>/.env.<env>.local     # SECRET (tidak di-commit; .example tersedia)
tests/<nama>/                   # suite .robot
```

- Menambah project = 1 yaml + 1 env local + folder suite. Tidak ada kode OneFlow yang berubah.
- Project eksternal (di luar repo) didukung: yaml, env, suite, dan tools-nya hidup di folder project sendiri
  (contoh nyata sudah berjalan, lihat STAGE05_REPORT.md).
- Secret TIDAK PERNAH ditulis literal di `.robot`.

## 6. Menjalankan suite (langsung dengan `robot`)

```powershell
.venv\Scripts\activate

# 1) App contoh harus hidup (perintah di bagian 4)
robot --outputdir results\examples tests\examples     # E2E generik + uji token
robot --outputdir results\saucedemo tests\saucedemo   # web publik (Browser library)
# Android (emulator + appium jalan dulu, ANDROID_HOME ter-set):
robot --outputdir results\mydemoapp tests\mydemoapp

# Uji negatif kebocoran (outputdir terpisah, sengaja bocor):
robot --outputdir results\negative_probe tests\probe
```

Capture console (untuk audit) — folder `results\console` harus ada dulu:

```powershell
New-Item -ItemType Directory -Force results\console | Out-Null
robot --outputdir results\examples tests\examples > results\console\examples.out 2> results\console\examples.err
```

## 7. Redaksi otomatis (Secret tidak masuk log)

- `resources/redaction_listener.py` menyamarkan nilai Secret (semua env local, kunci bertanda
  PASSWORD/TOKEN/SECRET/API_KEY) + varian URL-encoded + pola JWT di setiap pesan sebelum masuk
  `output.xml` dan `log.html`.
- Listener menempel otomatis lewat **library `SecretStore.py`** (pembawa `ROBOT_LIBRARY_LISTENER`)
  yang dimuat oleh `tests/__init__.robot` dan `tests/<project>/__init__.robot`. Berlaku untuk `robot` langsung.
- **RF 7.5.1 tidak mendukung robot.toml** (terverifikasi) dan `Import Listener` bukan keyword BuiltIn.
  Untuk run di luar pola `tests/`, pakai flag: `robot --listener resources/redaction_listener.py ...`
- Secret yang LAHIR saat run (token dari login) didaftarkan otomatis oleh `SecretStore`
  (`register_runtime_secret`), termasuk varian URL-encoded-nya.
- Catatan: **JWT itu URL-safe**, jadi `quote` dan `quote_plus` tidak mengubahnya; varian encoded
  hanya relevan untuk Secret berkarakter khusus.

## 8. Tools pembuktian

| Tool | Fungsi |
| --- | --- |
| `python tools\roundtrip_test.py` | Buka lalu simpan `.robot` lossless (byte-identik, EOL+BOM asli), idempoten, edit/tambah/hapus/pindah step, file dengan IF/FOR/komentar/baris lanjutan |
| `python tools\secret_leak_check.py` | Scan `results/` (minus `negative_probe`): Secret, canary, varian URL-encoded, pola JWT |
| `python tools\secret_leak_check.py --selftest` | Uji negatif detektor: file sengaja bocor WAJIB terdeteksi |
| `python tools\secret_leak_check.py --dir <folder>` | Scan folder tertentu (mis. hasil probe negatif, exit 1 diharapkan) |

## 9. Struktur folder

```
OneFlow QA/
├─ projects/            # config per project (non-secret), termasuk "examples"
├─ env/<project>/       # .env.<env>.local (SECRET, diabaikan Git) + .example
├─ tests/               # suite .robot (+ __init__.robot pembawa listener)
├─ resources/           # SecretStore.py, redaction_listener.py, api_client.py, resource bersama
├─ examples/            # aplikasi contoh (FastAPI + SQLite) + start_app.ps1
├─ studio/              # server/ (FastAPI) + web/ (React)
├─ tools/               # roundtrip_test, secret_leak_check, fixtures
├─ results/             # output run (diabaikan Git; negative_probe dikecualikan checker)
└─ requirements.txt     # dependency ter-pin
```

## 10. Keamanan

- Secret hanya di `env/**/*.local` (diabaikan Git). Berkas `.example` berisi placeholder.
- Verifikasi database default hanya SELECT; pemilik environment disarankan memakai user read-only.
- File `.robot` dapat mengeksekusi kode. Jangan jalankan file dari sumber tak dikenal.
- Studio hanya bind `127.0.0.1`, menolak Host dan Origin di luar lokal, dan API-nya memakai token sesi.
- Proses lokal lain di komputer yang sama masih bisa membaca token sesi; model ancaman ini ditujukan untuk pemakaian pribadi.
- Password yang pernah lewat percakapan (chat) sebaiknya dirotasi.

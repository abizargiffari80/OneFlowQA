# OneFlow QA Spec v1.3

8 Desember 2026 · @Abizar · Menggantikan v1.2 (v1.1 & v1.2 dibiarkan sebagai
sejarah). v1.3 **mengembalikan aturan v1.1 yang sempat hilang** (Desain visual
builder, Aturan sinkronisasi, API lokal, Android) dan menambahkan changelog
eksplisit. Tidak ada aturan v1.1 yang dihapus; yang berubah didaftarkan.

> Changelog lengkap v1.1 → v1.3 ada di bagian "Perubahan & pemulihan aturan".

## Visi dan keputusan utama (tetap)

OneFlow adalah studio visual di atas Robot Framework, dipasang tiap pengguna di
komputernya sendiri: test disusun sebagai alur kartu, Robot Framework yang
menjalankannya. Backend Python, frontend React. Studio menyunting dan memantau;
semua eksekusi dilakukan `robot` sebagai proses terpisah.

Prinsip: gratis, lokal, satu pengguna per instalasi, tanpa AI sebagai syarat,
app-agnostic (URL, selector, skema DB, path APK, package name dari konfigurasi).

## Roadmap (status terkini)

| Tahap | Isi | Status |
| --- | --- | --- |
| 0 | Pembuktian risiko | ✅ selesai (STAGE0_REPORT.md) |
| 0.5 | Pemisahan project eksternal, app contoh, redaksi otomatis, round-trip lanjutan | ✅ selesai (STAGE05_REPORT.md) |
| 1 | Builder: buka/simpan `.robot`, alur kartu, panel properti, tab Code | berjalan |
| 2 | Run dari UI, status live per kartu, cancel, hasil, riwayat | - |
| 3 | Pemilih variabel, template, import cURL, Record Selector | - |
| 4 | Android (AppiumLibrary) | fondasi terbukti di tahap 0 |
| 5 | AI opsional via Ollama | - |

## Struktur repo & project eksternal

```
OneFlow QA/            <- repo (generik saja)
  projects/<nama>.yaml     config non-secret per project
  env/<nama>/              .env.<env>.local (SECRET, gitignored) + .example
  tests/<nama>/            suite .robot (+ __init__.robot)
  resources/               SecretStore.py, redaction_listener.py, *.resource
  examples/                aplikasi contoh resmi (FastAPI+SQLite+web) + APK
  tools/                   roundtrip_test.py, secret_leak_check.py, fixtures/
  results/                 output run (gitignored)
  studio/                  backend + web builder (tahap 1+)
<folder project eksternal>/   <- di luar repo; app target nyata + secret-nya
```

- Menambah project = 1 yaml + 1 env local + folder suite; kode OneFlow tidak berubah.
- Project eksternal memegang salinan `env/loader.py` + listener sendiri bila
  dijalankan mandiri.
- **Aplikasi contoh resmi** untuk semua pengembangan/pengujian OneFlow:
  `examples/` (FastAPI+SQLite+web, token JWT & opaque, endpoint cleanup
  `/test/reset`). Aplikasi lain hanya disentuh dengan izin pemiliknya.

## Format test dan sinkronisasi

- File `.robot` satu-satunya sumber kebenaran; tab Visual dan Code menyunting
  file yang sama.
- Baca/tulis memakai `robot.api.parsing` murni (get_model + ModelWriter).
- **Layer simpan wajib memelihara EOL dan BOM asli**: `model.save()` di Windows
  menulis CRLF dan menghilangkan BOM (terverifikasi); tulis ulang byte hasil
  save meniru EOL+BOM file sumber. Target: buka→simpan tanpa ubah = byte identik.
- Komentar dipertahankan; IF/FOR/TRY tampil sebagai kartu kode read-only.
- Uji round-trip (lossless, idempoten, edit/tambah/hapus/pindah step) wajib
  lulus sebelum fitur visual dikembangkan — sudah ada di `tools/roundtrip_test.py`.

## Keamanan (diperbarui dengan fakta terverifikasi)

- RF 7.4+ tipe `Secret` dari variablefile otomatis tampil `<secret>` di log,
  tetapi TIDAK menutup jalur: string polos hasil `.value`/unwrap keyword,
  body request/response, dan varian URL-encoded. Maka:
  1. **Listener redaksi OneFlow wajib aktif di SETIAP run robot** — dipasang
     studio (tahap 2: `--listener <ABSOLUTE path>`), plus pola `__init__.robot`
     untuk run manual.
  2. Listener menyamarkan: nilai env bertanda PASSWORD/TOKEN/SECRET/API_KEY,
     varian URL-encoded (quote/quote_plus), pola JWT, dan secret runtime yang
     didaftarkan `register_runtime_secret()` (dipanggil SecretStore).
  3. Token API disimpan di memori keyword Python (alias), bukan variabel test.
  4. Secret tidak pernah literal di `.robot`; tidak pernah di URL kecuali app
     memang mendukung auth query (dan access-log app dimatikan).
- Fakta penunjang: JWT bersifat URL-safe (quote/quote_plus tidak mengubahnya);
  RequestsLibrary menge-log body di level INFO; pesan FAIL/WARN bisa ke console
  sebelum listener — keyword tidak pernah menaruh secret di pesan.
- `robot --listener <path relatif>` GAGAL diam-diam (dianggap nama modul) —
  wajib path absolut, atau modul listener yang memenuhi API di level modul
  (`redaction_listener.py` sudah demikian).
- Verifikasi DB memakai query berparameter dan user **read-only** dari pemilik
  environment. Pembuatan data lewat API aplikasi; cleanup lewat endpoint app.
- File `.robot` bisa menjalankan kode; jangan jalankan file dari sumber tak dipercaya.
- Secret jangan pernah lewat percakapan/chat; yang terlanjur → rotasi.

## Konvensi kode (diperbarui)

- Python: type hints; **file library .robot harus CamelCase = nama kelas**
  (RF menolak kelas pada file ber-underscore: menjadi module-library 0 keyword).
- Keyword library: nama file = nama kelas; `@keyword` pada method publik;
  hindari efek samping import; `from __future__ import annotations` aman.
- TypeScript strict; semua dependency di-pin (requirements.txt + package.json).
- Tanpa menelan error; tanpa tombol/data tiruan pada fitur yang dinyatakan selesai.
- RF 7.5.1 **tidak mendukung robot.toml** — jangan gunakan untuk konfigurasi run.

## Keyword API generik (SecretStore.py)

- `Atur Auth` — style `bearer`/`header`/`query`, nama header, nama query param
  (dari config project).
- `Login Api Dan Simpan Token` — lokasi token dari config (`token_location`,
  JSON-path bertitik, mis. `data.token` / `result.token`).
- `Request Json Dengan Token` — method apa pun (GET/POST/PUT/PATCH/DELETE).
- Wrapper lama tetap: `Post Json Dengan Token`, `Get Json Dengan Token`,
  `Get Json Publik`, `Simpan/Ambil/Hapus Secret`, `Tunggu App Siap`.
- Body request/response tidak di-log; exception dibungkus tanpa URL.

## Eksekusi dan hasil (tahap 2 - aturan tambahan)

- Server menjalankan `robot` sebagai proses terpisah; **wajib** menyertakan
  `--listener <absolut>/resources/redaction_listener.py` di SETIAP run,
  termasuk dry-run dan preview.
- Satu run aktif; listener API untuk status live dipetakan ke kartu lewat
  file+nomor baris; hasil per run: output.xml, log.html, summary.json.
- Cancel menghentikan proses + browser + sesi Appium.

## Acceptance tahap 3 (perbaruan)

- [ ] Skenario login, buat data, cek database, cek web dibuat dari tab Visual
- [ ] File hasilnya lulus bila dijalankan dengan `robot` tanpa studio
- [ ] Status tiap kartu berubah saat run
- [ ] Assertion yang disalahkan menunjukkan expected, actual, screenshot
- [ ] Password/token tidak ditemukan di folder `results/` (checker exit 0)
- [ ] Edit manual di tab Code muncul benar di tab Visual
- [ ] Round-trip buka→simpan tanpa ubah = byte identik (EOL+BOM)

## Desain visual builder (DIKEMBALIKAN verbatim dari v1.1)

Alur vertikal dari atas ke bawah, bukan canvas bebas: urutan langsung terbaca
dan tidak ada garis yang perlu dirapikan.

**Aturan tampilan:**
- Satu kartu = satu keyword, dengan judul bahasa manusia. Nama keyword asli ada di detail.
- Warna hanya untuk status, selalu disertai ikon atau teks.
- Ikon dan label platform di tiap kartu.
- Tema gelap dan terang, jarak lega, tanpa gradient dan animasi berlebihan.
- Beberapa kartu bisa digabung menjadi satu kartu grup, disimpan sebagai user keyword.

**Aturan kemudahan:**
- Form dibangkitkan dari argumen keyword; yang wajib di atas, sisanya di bagian lanjutan.
- Nilai dari step sebelumnya dipilih dari dropdown.
- Palet menampilkan sedikit aksi pilihan; mode ahli membuka semua keyword.
- Ada undo, redo, duplikat, nonaktifkan kartu, dan shortcut `Ctrl+S` serta `Ctrl+Enter`.
- Layar kosong menawarkan template: API, API + database, end-to-end.
- Error menjelaskan kartu, expected, actual, screenshot, dan saran.

**Ukuran berhasil:** dari instalasi sampai contoh test lulus dalam 10 menit atau
kurang, dan test 4 kartu dibuat tanpa membuka tab Code.

**Status di Tahap 1.5:** sebagian sudah diterapkan (judul manusia, warna+ikon,
tema terang/gelap, template, undo/redo/duplikat/nonaktifkan, chip dari langkah
sebelumnya). Belum: form dari Libdoc penuh + mode ahli, kartu grup, error kaya
(expected/actual/screenshot - milik Tahap 2), dan pengukuran 10 menit resmi.

## Aturan sinkronisasi (DIKEMBALIKAN dari v1.1)

- Satu kartu bisa mewakili beberapa baris, misalnya menyusun body lalu `POST`,
  lewat user keyword di `resources/`.
- Posisi kartu tidak disimpan; layout dihitung dari urutan baris.
- Sintaks yang belum didukung (IF, FOR, TRY) tampil sebagai kartu kode read-only
  dan tidak diubah.
- Komentar dipertahankan.
- Bila file berubah di luar studio, tampilkan pilihan muat ulang atau timpa.
- Kode yang tidak bisa di-parse tetap di tab Code beserta lokasi error.
- Uji round-trip: buka lalu simpan tanpa perubahan harus menghasilkan file identik.

**Penerapan Tahap 1.5 (kartu):** kartu disimpan sebagai blok baris berpenanda
`# kartu: <jenis>` (posisi tidak disimpan, dihitung dari urutan). Konflik file
= hash sha256 + tawaran muat ulang/timpa. Round-trip byte-identik (EOL+BOM)
teruji. Nonaktifkan memakai prefix komentar `# nonaktif: ` (idiom
`Run Keyword If ${False}` TERBUKTI rusak untuk assignment/ELSE - lihat
STAGE15_REPORT).

## API lokal (DIKEMBALIKAN dari v1.1, diperluas)

`GET /tests`, `GET /tests/{id}`, `PUT /tests/{id}`, `GET /keywords`,
`POST /runs`, `GET /runs`, `GET /runs/{id}`, `GET /runs/{id}/events`,
`POST /runs/{id}/cancel`.

**Tambahan Tahap 1.5:** `GET /api/session`, `GET /api/templates`,
`GET /api/env-keys/{project}`, `POST /api/tests/create`,
`POST /api/tests/{id}/kartu`, `/kartu/fields`, `/kartu/toggle`,
`/items/move`, `/items/delete`, `PUT /api/tests/{id}/text` (dengan `base_hash`).
Server bind `127.0.0.1` + guard Host/Origin + token sesi.

## Android (DIKEMBALIKAN dari v1.1)

- Token yang tidak tampil di layar tidak bisa diambil lewat UI. Pakai login via
  API atau test hook di build debug.
- Skenario acceptance: buat order di app, baca order ID di layar, lalu
  verifikasi via API dan database. Dengan My Demo App (UI saja): cukup uji UI.
- Catatan teknis terbukti: `Input Value` AppiumLibrary 3.2.1 rusak di
  uiautomator2 → pakai `Input Text`; server Appium wajib pakai `ANDROID_HOME`;
  emulator butuh driver AEHD (admin).

## Test untuk OneFlow (DIKEMBALIKAN dari v1.1)

Round-trip parser, pemetaan kartu ke baris, redaction, cancel, dan end-to-end
terhadap aplikasi contoh. (Round-trip, redaction, dan end-to-end sudah ada;
pemetaan kartu→baris kini ada (pytest kartu); cancel menunggu Tahap 2.)

## Perubahan & pemulihan aturan (v1.1 → v1.3)

**Dipulihkan (tidak sempat ada di v1.2, kini dikembalikan verbatim):**
- Seluruh "Desain visual builder" (aturan tampilan, kemudahan, ukuran berhasil).
- Seluruh "Aturan sinkronisasi".
- Daftar "API lokal" v1.1 + tambahan Tahap 1.5.
- Bagian "Android" dan "Test untuk OneFlow".

**Berubah (dengan alasan, bukan penghapusan diam-diam):**
- Contoh skenario spec (`/auth/login`, `accessToken`) → disesuaikan ke aplikasi
  nyata yang diuji (`/identity/token`, `jwToken`); ditandai sebagai contoh.
- Struktur env: `env/staging.yaml` → `env/<project>/.env.<env>.local` +
  `projects/<project>.yaml` (multi-project).
- Masking secret: ditegaskan wajib listener redaksi (temuan Tahap 0/0.5).
- Nonaktifkan kartu: dari `Run Keyword If ${False}` → prefix `# nonaktif: `
  (idiom lama terbukti rusak).
- `robot.toml` tidak dipakai (RF 7.5.1 tidak mendukung) → `--listener` absolut
  atau pola `__init__.robot`.
- Roadmap Tahap 1.5 ditambahkan (UI ramah pemula + keamanan studio).

## Instruksi untuk coding agent

1. Satu tahap per sesi; rencana + pertanyaan dulu; berhenti untuk direview.
2. Jangan membuat mesin eksekusi/assertion/format sendiri.
3. Untuk UI: tunjukkan screenshot tiap layar; prototipe disetujui dulu
   sebelum disambungkan ke file asli.
4. Hanya app contoh untuk pengembangan; aplikasi lain butuh izin eksplisit.
5. Lisensi dan kompatibilitas dependency dicek lalu di-pin.
6. Laporkan hasil test, keterbatasan, dan cara menjalankan.

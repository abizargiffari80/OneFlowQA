# STAGE1 REPORT — Tahap 1 (Builder: buka/simpan, alur kartu, panel properti, tab Code)

Tanggal: 4 Desember 2026 · Windows 11 · Semua klaim dari run/interaksi nyata.

## 0. Ringkasan

| Bagian | Status |
| --- | --- |
| Pra-syarat A1-A5 (sebelum builder) | ✅ semua selesai dengan bukti (bagian 1) |
| B1 Backend studio (FastAPI + parsing service) | ✅ 10/10 pytest |
| B2 Prototipe UI (mock) + persetujuan | ✅ disetujui user (2+2 screenshot ditampilkan) |
| B3 Penyambungan ke file asli (buka/simpan/undo) | ✅ diverifikasi end-to-end di browser |
| B4 Drag-and-drop, palet Libdoc, duplikat, nonaktifkan, shortcut | ✅ drag & duplikat & nonaktifkan teruji di file nyata; undo byte-identik |

## 1. Pra-syarat A (sebelum builder)

- **A1** Run satu file di dalam tests/ → lulus, checker bersih. Probe di luar
  tests/ menghasilkan temuan mekanisme:
  - `--listener` dengan **path relatif gagal diam-diam** (RF menganggapnya nama
    modul). Solusi: `redaction_listener.py` kini memenuhi API listener **di
    level modul** (singleton) sehingga `--listener <path absolut>` bekerja —
    bukti: tanpa listener raw=2/encoded=2; dengan listener raw=0/encoded=0/`*****`=4.
  - Bonus: library `SecretStore` membawa listener via `ROBOT_LIBRARY_LISTENER`
    → suite yang mengimpornya otomatis terlindungi tanpa flag.
  - **Aturan baru (SPEC v1.2):** studio wajib selalu memasang listener sendiri
    pada setiap run (diterapkan di tahap 2).
- **A2** README: path `$env:LOCALAPPDATA` konsisten + langkah unduh APK 2.3.0.
- **A3** `PlaywrightTelematics` pindah ke luar repo; `STAGE0_REPORT.md` dirombak
  generik; audit grep penanda project eksternal: **bersih**.
- **A4** Keyword API generik: `Request Json Dengan Token` (semua method),
  `Atur Auth` (bearer/header kustom/query), `token_location` JSON-path.
  Teruji: `api_genericity.robot` (PATCH+GET, lokasi token alternatif,
  header kustom, query param).
- **A5** `SPEC.md` v1.2 dibuat (spec v1.1 dipertahankan sebagai sejarah).

## 2. B1 — Backend studio [DIUJI]

- `studio/server/robot_files.py`: daftar file (tanpa `__init__.robot`),
  load (teks+model), save teks (validasi node Error; parser RF ternyata
  pemaaf untuk FOR-tanpa-END/header tak dikenal — hanya END/ELSE yatim yang
  invalid), operasi step (move/add/update/delete) via AST, katalog Libdoc.
- `studio/server/app.py`: bind 127.0.0.1, guard Host/Origin, `Cache-Control:
  no-store` (model basi akibat cache browser = bug nyata yang ditemukan).
- `studio/server/test_api.py`: **10/10 lulus** — termasuk round-trip HTTP
  (GET→PUT tanpa ubah = byte identik), EOL+BOM dipertahankan oleh operasi,
  teks invalid ditolak (422) tanpa merusak file, path traversal ditolak,
  katalog Libdoc (BuiltIn/Collections/...).

Bug yang ditemukan & diperbaiki saat B1:
- `KeywordCall`/`LibraryImport` di RF 7.5 tidak punya `get_args()` — pakai
  `get_tokens(Token.ARGUMENT)`.
- Baris baru wajib diawali token SEPARATOR (tanpa itu baris kolom-0 dan
  keluar dari test).
- Token ASSIGN ditulis dengan akhiran `=`.
- Pydantic field tidak boleh bernama `from`.

## 3. B2 — Prototipe UI [DIUJI + disetujui]

Stack: Vite 5 + React 18 + TS strict + Tailwind 3.4 + dnd-kit + Monaco
(paket lokal, tanpa CDN). Data mock dengan bentuk persis GET /api/tests/{id}.
Screenshot ditampilkan (tab Visual, kartu terpilih + panel properti, tab Code
Monaco) → **disetujui user** untuk dilanjutkan.

## 4. B3/B4 — Penyambungan & interaksi penuh [DIUJI di file nyata]

Verifikasi di browser pada file latihan (`_studio_playground.robot`, salinan
suite contoh; dihapus setelah selesai):

| Aksi via UI | Hasil terverifikasi |
| --- | --- |
| Buka file nyata | daftar 8 file; konten kartu sesuai isi file |
| Edit properti kartu (debounce 600 ms) | tersimpan ke file (`Simpan TokenX` muncul di teks) |
| Undo | teks kembali **identik byte** dengan baseline |
| Duplikat kartu | jumlah step keyword 4→5 |
| Nonaktifkan kartu | step dibungkus `Run Keyword If    ${False}    ...` (reversibel, badge NONAKTIF) |
| Undo ×2 | kembali baseline |
| **Drag-and-drop** (drag mouse asli handle kartu 2 → posisi 1) | urutan tersimpan: Login naik ke posisi 1 (bukti screenshot + fetch model) |
| Undo setelah drag | kembali baseline byte-identik |
| Tab Code (Monaco lokal) | teks file nyata + highlight; Simpan/Ctrl+S/Ctrl+Enter = PUT teks |

Pelajaran implementasi yang dicatat untuk tahap 2:
- Event `blur` programatik tidak andal → commit properti memakai debounce
  600 ms + flush saat kartu berganti.
- Event sintetis tidak memicu dnd-kit (pointer capture) — drag verifikasi
  memakai event mouse asli (tools drag) yang setara dengan interaksi user.
- Respons API wajib `Cache-Control: no-store` (model basi = sumber bug lama).

## 5. Batas tahap 1

- Run dari UI belum ada (tahap 2). Tombol Simpan menyimpan TEKS tab Code;
  operasi kartu sudah tersimpan otomatis.
- Kartu IF/FOR/TRY read-only verbatim (sesuai spec); pengeditan blok lewat tab Code.
- Palet katalog teruji via API; panel pemilihnya berfungsi (buka/tutup/cari)
  — screenshot palet tidak sempat diabadikan (penutupan otomatis oleh klik
  sintetis), akan diabadikan ulang di tahap 2 bersama fitur lain.
- Undo/redo per file (riwayat hilang saat app dimuat ulang) — cukup untuk
  tahap 1; persistensi riwayat bisa jadi penyempurnaan.
- `npm create vite` tidak dipakai; scaffold ditulis manual agar versi ter-pin.

## 6. Cara menjalankan

Lihat README.md bagian "Studio (tahap 1)" — dua terminal: backend 8766, web 5173.

## 7. Status file

- `studio/server/` (app.py, robot_files.py, test_api.py) — Python type hints.
- `studio/web/` (React+TS strict, komponen: Explorer, StepCard, PropertyPanel,
  CodeTab, KeywordPalette; api.ts).
- Semua dependency di-pin (package.json exact versions).

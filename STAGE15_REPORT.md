# STAGE1.5 REPORT — UI ramah pemula, keamanan studio, spec (final)

Tanggal: 8 Desember 2026 · Windows 11 · Status: **[DIUJI]** / **[SEBAGIAN]** / **[BELUM]** / **[ASUMSI]**.

## Ringkasan 16 butir

| # | Butir | Status |
| --- | --- | --- |
| 1 | Judul kartu bahasa manusia | ✅ DIUJI |
| 2 | Input berlabel + contoh + keterangan | ✅ DIUJI |
| 3 | Variabel = chip dari daftar | ✅ DIUJI (pilih hasil langkah sebelumnya / config) |
| 4 | Create Dictionary/Set Variable digabung | ✅ DIUJI |
| 5 | Tombol + antar kartu, per kategori | ✅ DIUJI |
| 6 | Layar awal + "Mulai kosong" | ✅ DIUJI |
| 7 | Drag-and-drop tetap | ✅ DIUJI (via Playwright, file nyata) |
| 8 | Bug "= =" + isi file benar | ✅ DIUJI (assign dilucuti; validasi server) |
| 9 | Tanpa istilah teknis di UI | ✅ |
| 10 | Tema terang/gelap + status teks/ikon | ✅ DIUJI |
| 11 | SPEC.md kembalikan aturan v1.1 | ✅ DIUJI — **SPEC v1.3**: seluruh "Desain visual builder", "Aturan sinkronisasi", "API lokal", "Android", "Test untuk OneFlow" dikembalikan; changelog eksplisit |
| 12 | Token sesi API studio | ✅ DIUJI (401 tanpa header) |
| 13 | Deteksi file berubah di luar (hash) | ✅ DIUJI (409 + muat ulang/timpa; pytest) |
| 14 | Draft tab Code tak hilang | ✅ DIUJI (draft per file di memori) |
| 15 | Nonaktifkan pada VAR/ELSE/AND | ✅ DIUJI — idiom `Run Keyword If ${False}` TERBUKTI rusak (assignment→nilai ELSE, arg ber-ELSE jalan); diganti prefix `# nonaktif: ` |
| 16 | Test UI otomatis (buka/edit/drag/undo) | ✅ DIUJI — Playwright lulus |

## F3 — penyambungan UI ke file nyata [DIUJI]

Bukti (browser + disk + Playwright):
- **Buka file nyata** dari daftar → kartu dirender dari isi `.robot`.
- **Edit properti** (debounce 500 ms) → tersimpan ke file (`${EXAMPLES_API_URL}X` muncul di disk).
- **Drag kartu** (mouse asli) → urutan tersimpan (login↔kirim).
- **Nonaktifkan/Aktifkan** → `# nonaktif:` ditulis/dibuang; penanda `# kartu:` DIPERTAHANKAN; parse-balik tetap 1 kartu (bukan pecah jadi komentar).
- **Undo** → restore snapshot teks (byte-identik dengan sebelumnya).
- **Konflik file** → 409 → dialog "Muat ulang / Timpa".
- **Playwright**: `buka, edit, drag, undo pada file nyata` → **1 passed**.

## F4 — dokumen & test [DIUJI]

- **SPEC v1.3** (butir 11) — lihat SPEC.md; aturan v1.1 dipulihkan, perubahan didaftarkan.
- **Playwright UI otomatis** (butir 16) — `studio/web/e2e/ui.spec.ts` + `playwright.config.ts`.
- **README** — bagian Studio diperbarui (skrip `run_dev.ps1`, `test:e2e`).

## Bug yang ditemukan & diperbaiki selama F3 (nyata, reproducible)

1. Baris kartu tidak ter-indentasi saat buat file → jadi test baru. (fixed)
2. Password terbungkus ganda `%{%{...}}`. (fixed)
3. File builder pakai `%{ENV}` padahal variabel dari loader → tak resolve. Diganti
   `${...}` + impor `Variables ../env/loader.py`. (fixed)
4. `Kirim Data Ke API` kurang argumen `url`. (fixed)
5. Hasil kirim tidak di-assign `${order_id}`. (fixed)
6. `Query parameters=` skalar (butuh list) → keyword `Cek Nilai Di Database`. (fixed)
7. `kartu.expand` bisa hasilkan `.robot` rusak (payload menggantung, chip literal,
   `%{}` kosong) → validasi 422. (fixed)
8. Server 500 pada file berisi IF (`orelse` node tunggal). (fixed)
9. Nonaktifkan MEMBUANG penanda `# kartu:` + tanpa indentasi → grouping rusak. (fixed)
10. Deteksi "disabled" membaca baris yang sudah dibersihkan → selalu false. (fixed)
11. Baris kosong (`EmptyLine`) muncul sebagai kartu "KODE 1 BARIS". (fixed)
12. Daftar variabel config di panel hardcode (`EXAMPLES_API_KEY`) → ambil dari API. (fixed)

## Verifikasi akhir (bukti)

| Cek | Hasil |
| --- | --- |
| `pytest studio\server\test_api.py` | **19/19 lulus** |
| `python tools\roundtrip_test.py` | lulus (EOL+BOM byte-identik) |
| `python tools\secret_leak_check.py` | bersih (exit 0) |
| `npx tsc -b` (web) | exit 0 |
| `robot tests\examples` | 12/12 lulus |
| File hasil builder dijalankan `robot` nyata | exit 0 |
| Playwright UI (`npm run test:e2e`) | 1 passed |

## Pemetaan kartu → baris .robot (ringkas)

| Kartu | Baris yang dihasilkan |
| --- | --- |
| Login ke API | `${token}=    Login Ke API    <url> <endpoint> <email> ${ENV_PASSWORD}` |
| Kirim data (POST/PATCH) | `${payload}=    Create Dictionary    k=v ...` / `${order_id}=    Kirim Data Ke API    <url> <endpoint> ${payload} <method>` |
| Kirim data (DELETE) | `${order_id}=    Kirim Data Ke API    <url> <endpoint> ${None} DELETE` |
| Cek database | `Buka Database <file>` / `${nilai}=    Cek Nilai Di Database    <tabel> <kolom> <kunci>` |
| Buka halaman web | `New Browser <browser> headless=True` / `New Page <url><path>` |
| Cek hasil | `Should Be Equal    <a> <b>` |

Blok kartu disimpan dengan penanda `# kartu: <jenis>`; chip antar-langkah
(`@chip:N`) diekspansi jadi `${variabel}` dan dipulihkan saat dibaca.
Password memakai referensi env (`${EXAMPLES_DEMO_PASSWORD}` dari loader) -
nilai tak pernah masuk file/log.

## BELUM diuji / keterbatasan (jujur)

- **Run dari UI** = Tahap 2 (belum). Tab Code tersambung, tapi belum ada tombol Jalankan.
- **Kartu grup** (gabung beberapa kartu jadi user keyword) belum.
- **Mode ahli / palet dari Libdoc** penuh belum (palet berbasis templat).
- **Error kaya** (expected/actual/screenshot) milik Tahap 2.
- **Android** belum diulang di sesi ini (emulator/Appium mati; terakhir lulus Tahap 0).
- Drag diuji via Playwright dgn mouse nyata; **uji di perangkat sentuh** belum.
- Playwright mengasumsikan backend+web sudah jalan (bukan webServer otomatis).

## ASUMSI
- Chip mengikuti nomor langkah yang tampak user; memindah kartu bisa memutus chip
  → server MENOLAK (422), UI belum menandai otomatis sebelum simpan.
- Penomoran langkah menghitung semua item kecuali Documentation/baris kosong.
- Token sesi mencegah halaman asing; proses lokal lain di mesin sama tetap bisa
  membaca `/api/session` (batas model ancaman).

## Cara menjalankan
Lihat README bagian "Studio (tahap 1)" — dua terminal (`run_dev.ps1`), lalu
`npm run test:e2e` untuk test UI.

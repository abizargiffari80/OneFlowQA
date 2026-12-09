# PROJECT REVIEW — OneFlow QA (review total, 8 Des 2026)

Review menyeluruh dengan bukti run nyata. Semua klaim di bawah diverifikasi di mesin ini.

## 1. Status tiap lapisan (bukti)

| Lapisan | Bukti | Hasil |
| --- | --- | --- |
| App contoh (examples) | `robot tests\examples` | **12/12 lulus** |
| Mesin kartu ↔ .robot | file hasil builder dijalankan `robot` nyata ke app | **exit 0 (1/1 lulus)** |
| Server studio | `pytest studio\server\test_api.py` | **19/19 lulus** |
| Round-trip .robot | `python tools\roundtrip_test.py` | lulus (EOL+BOM byte-identik) |
| Kebocoran secret | `python tools\secret_leak_check.py` | bersih (63 file) |
| Frontend TS | `npx tsc -b` | exit 0 |
| Android (Appium 3) | terverifikasi di Tahap 0 | belum diulang di sesi ini |

## 2. Bug yang DITEMUKAN & DIPERBAIKI di review ini

Semuanya nyata (reproducible), bukan asumsi:

1. **File hasil "buat file" bisa rusak: baris kartu tidak ter-indentasi** →
   baris dedent menjadi *test case baru* ("2 tests" muncul, kartu jadi nama test).
   Perbaikan: indentasi 4 spasi diterapkan pada blok kartu.
2. **Password terbungkus ganda `%{%{EXAMPLES_DEMO_PASSWORD}}`** → perbaikan:
   field password = nama kunci polos; pembungkus `%{...}`/`${...}` dibersihkan.
3. **File builder memakai `%{ENV}` (env OS) padahal project memuat variabel via
   loader `.env`** → file hasil builder tidak akan resolve `%{}` saat `robot` biasa.
   Perbaikan: pakai `${EXAMPLES_...}` + `Variables ../env/loader.py <project> staging`
   otomatis di ***Settings***.
4. **`Kirim Data Ke API` butuh 4 argumen (url) tapi ekspansi hanya 3** → kartu
   "Kirim data" tanpa url. Perbaikan: field "Alamat server" ditambahkan ke kartu.
5. **Hasil `Kirim Data Ke API` tidak di-assign** → `${order_id} not found`.
   Perbaikan: kartu berproduce menulis `${order_id}=    Kirim Data Ke API ...`.
6. **`Query parameters=${order_id}` skalar** (harus list) → ValueError.
   Perbaikan: keyword baru `Cek Nilai Di Database` (membangun list; chip tetap
   terlihat di file sebagai argumen → round-trip chip tetap benar).
7. **`kartu.expand` bisa menghasilkan .robot rusak** (mis. `${payload}` tanpa
   `Create Dictionary`, chip `@chip:` literal, `%{}` kosong). Perbaikan: validasi
   server-side → 422 dengan pesan jelas (ditambah 2 test regresi).
8. **Server 500 pada file berisi IF** (`android_ui.robot`) karena
   `_statement_lines` mengiterasi `orelse` yang berupa node tunggal. Dilaporkan di
   log backend; diperbaiki (tangani orelse/finally node maupun list).
9. **Placeholder UI**: daftar "variabel config" di panel masih hardcode
   (`EXAMPLES_API_KEY` yang tidak ada). Perbaikan: diambil dari
   `GET /api/env-keys/<project>`.

## 3. Bersih-bersih (housekeeping)
- Menghapus 12 skrip debug sementara `studio/server/_dbg*.py`.
- `.gitignore` ditambah `.pytest_cache/`, `*.tsbuildinfo`, `results/_gen*/`.
- Verifikasi: tidak ada sisa file generated/debug di repo.

## 4. Yang MASIH PENDING (butuh keputusanmu)

| # | Pending | Catatan |
| --- | --- | --- |
| P1 | **UI builder masih prototipe (data contoh, di memori)** | Penyambungan ke file nyata (F3) belum — server API-nya SUDAH siap & terbukti. Menunggu persetujuanmu atas prototipe. |
| P2 | **SPEC v1.3** (butir 11) | Kembalikan aturan v1.1 yang hilang verbatim (Desain visual builder dll) + daftar perubahan. Belum dihapus apa pun tanpa izin. |
| P3 | **Playwright test UI formal** (butir 16) | Verifikasi UI selama ini via otomasi browser ad-hoc, belum suite formal. |
| P4 | **STAGE15 final + screenshot semua layar** | Menunggu F3/F4 selesai. |
| P5 | **Android belum diulang** | Emulator + Appium server mati; suite `mydemoapp` terakhir lulus di Tahap 0. |
| P6 | **Git belum di-init** | Kamu tunda sebelumnya; `.gitignore` sudah siap. |
| P7 | **Studio server tanpa auto-reload** | Ubah template/kode → perlu restart backend (friksi dev). Bisa ditambah `--reload` untuk dev. |
| P8 | **Probe negatif** `tests/probe/negative_leak_probe.robot` | Sengaja bocor; dikecualikan checker default. Jika ada yang menjalankan `robot tests`, canary bocor ke `results/` — itu memang tujuan probe; didokumentasikan. |

## 5. Kendala desain (asumsi/terbatas)
- Chip mengikuti **nomor langkah**; memindah kartu bisa membuat chip "patah".
  Server kini MENOLAK chip patah (422) alih-alih menulis file rusak; UI belum
  menandai otomatis sebelum simpan.
- Token sesi studio mencegah halaman asing, tapi proses lokal lain di mesin sama
  tetap bisa memanggil `/api/session` (batas model ancaman, didokumentasikan).
- User DB pada project eksternal masih `admin` (bukan read-only) — di luar repo ini.

## 6. Rekomendasi urutan lanjut
1. Setujui prototipe → **F3** (sambungkan UI ke file nyata; create/edit/move/
   disable/chip tersimpan; konflik file lewat UI) → **F4** (SPEC v1.3 + Playwright
   + laporan final).
2. Lalu Tahap 2 (run dari UI) — wajib menyuntik `--listener` absolut tiap run
   (aturan SPEC v1.2).
3. Housekeeping opsional: `--reload` dev server; rapikan tools Android sekali-pakai.

## 7. Cara verifikasi ulang
```powershell
# app contoh
powershell -File examples\start_app.ps1
# suite contoh
.venv\Scripts\robot.exe --outputdir results\examples tests\examples
# server studio
cd studio\server; ..\..\.venv\Scripts\python.exe -m pytest test_api.py -q
# round-trip + kebocoran
python tools\roundtrip_test.py
python tools\secret_leak_check.py
# web
cd studio\web; npm run dev   # http://localhost:5173
```

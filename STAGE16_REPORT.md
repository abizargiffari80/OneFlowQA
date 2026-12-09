# STAGE1.6 REPORT — Perbaikan UI (tata letak, kartu generik, navigasi, keadaan kosong)

Tanggal: 8 Desember 2026 · Status: **menunggu verifikasi user** (screenshot terlampir).
Bukti screenshot: `studio/web/e2e-shots/` (layout-1280/1024/768/390, beginner-final,
handwritten-file). Test: `cd studio\web; npm run test:e2e` → **7 passed**.

## Masalah yang kamu laporkan → status

| # | Masalah | Perbaikan | Bukti |
| --- | --- | --- | --- |
| 1 | Panel menimpa konten; header terpotong | Panel jadi **kolom grid** di ≥1024px; **drawer** di <1024px; header **wrap**; tanpa scroll horizontal | layout-1280/1024/768/390 |
| 2 | File lama tampil "(baris)/(tanpa argumen)" | Baris ditampilkan **judul manusiawi** + **argumen berlabel** (Libdoc) & bisa diedit | handwritten-file |
| 3 | Tak ada tombol Kembali | Tombol **"← Semua test"** + peringatan draft belum disimpan | semua layout |
| 4 | Keadaan kosong tanpa tombol + ; klik kartu tak mengisi panel | Tombol nyata **"+ Tambah langkah pertama"**; semua `+` buka menu kategori; seleksi kartu selalu mengisi panel | beginner-final |

## Perbaikan A–D (rincian)

**A. Tata letak.** Header: baris terpisah, `flex-wrap`, tombol `whitespace-nowrap`.
Konten: `grid lg:grid-cols-[minmax(0,1fr)_360px]`; panel = kolom `sticky`, bukan
overlay. `<1024px`: tombol **"Properti"** membuka drawer (bisa ditutup, klik luar).
`overflow-x-hidden`, `min-w-0`, `truncate`. Teruji tanpa scroll horizontal di
**1280/1024/768/390**.

**B. Kartu generik.** Item `row` kini punya `keyword`/`args`/`assign`/`comment` +
`arg_names` + `keyword_doc` (Libdoc, best-effort). UI menampilkan judul manusiawi
(mis. "Login API Dan Simpan Token") + argumen berlabel (`arg1: …` bila Libdoc tak
punya). Panel mengizinkan edit keyword/argumen/assignment/komentar → tersimpan
via endpoint baru `POST /api/tests/{id}/row/update`. Aturan: tidak menampilkan
"(baris)"/"(tanpa argumen)" bila baris berisi.

**C. Navigasi.** `← Semua test` kembali ke layar awal; jika ada draft tab Code
belum disimpan → `confirm()`.

**D. Keadaan kosong & interaksi.** Tombol "+ Tambah langkah pertama" nyata;
semua `+` membuka palet kategori; kartu baru kini **diisi dari contoh** templat
(sebelumnya kosong → 422 "'Alamat server' wajib diisi"); seleksi kartu tidak
direset oleh muat-ulang pasca-operasi.

## Test baru (penyebab masalah lolos)

`studio/web/e2e/stage16.spec.ts` + `ui.spec.ts`:
1. **Alur pemula**: Mulai kosong → + → pilih kartu → isi kolom → (auto-simpan) →
   Kembali → buka lagi → nilai masih ada. ✅
2. **Viewport 1280/1024/768/390**: semua tombol header di dalam viewport, tidak
   overlap (`getBoundingClientRect`), `scrollWidth <= innerWidth`. ✅
3. **File tulisan tangan** (`api_genericity.robot`): tidak ada teks "(baris)". ✅
4. (regresi) buka/edit/drag/undo pada file nyata. ✅

## Bug nyata yang ditemukan saat 1.6 & diperbaiki
- Kartu baru ditambahkan dengan field kosong → **422** (validasi server menolak).
  → prefill dari `contoh` templat.
- Seleksi kartu hilang setiap muat-ulang pasca-operasi → panel balik "Klik satu
  langkah…". → pertahankan seleksi.
- Baris generik tidak menyertakan keyword/args di model → tampil "(baris)". → dilengkapi.
- `ArgInfo` (Libdoc) `str()` menyertakan tipe (`message: object`) → ambil `.name`.
- Navigasi/keadaan-kosong/drawer: diperbaiki seperti di atas.

## Verifikasi teknis
| Cek | Hasil |
| --- | --- |
| Playwright (7 test) | **7 passed** |
| pytest studio | **20/20** |
| roundtrip `.robot` | lulus |
| secret leak check | bersih |
| `tsc -b` | 0 |
| `robot tests\examples` | lulus |

## F0 (awal Tahap 2) — 3 catatan
1. **Chip berlabel manusia**: ringkasan kartu & panel menampilkan chip ("Alamat server",
   "Email akun uji", "Hasil langkah N"); `${...}` hanya di tab Code; ringkasan sans-serif.
   Label diambil dari `projects/<p>.yaml` → `labels` (bisa diubah user), fallback humanisasi.
2. **Kartu baru tidak diisi nilai app contoh**: kolom kosong + placeholder + "Perlu diisi";
   selama belum lengkap ditulis sebagai blok komentar aman (`# belum lengkap: <jenis>`)
   sehingga file tetap valid .robot. Isi otomatis hanya dari pengaturan project user.
3. **Teks password awam**: "Pilih password dari pengaturan project"; titik tetap `••••••`.
   Bukti: `e2e-shots/layout-1280.png`, `e2e-shots/handwritten-file.png`.

## BELUM / keterbatasan
- Argumen berlabel bergantung Libdoc library umum (BuiltIn/Collections/String/
  OperatingSystem/DateTime); keyword dari `resources/` custom jatuh ke `argN`.
- Drawer <1024 diuji otomatis hanya sampai header/scroll (bukan interaksi buka-tutup).
- Uji di perangkat sentuh nyata belum.
- **Aku belum mengklaim "selesai"** — menunggu kamu mencoba sendiri.

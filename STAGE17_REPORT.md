# STAGE1.7 REPORT — Kartu lengkap (Slice A: A1–A3 + rapikan)

Tanggal: 8 Desember 2026 · Status: **A1, A2, A3 SELESAI; A4 BELUM**. Menunggu coba-mu.

## Status per item

| Item | Status | Bukti |
| --- | --- | --- |
| A1 bug isian hilang saat mengetik | ✅ DIUJI | draf `# draf: {json}` di file + simpan tanpa muat ulang; Playwright "ketik lambat" lulus; `e2e-shots/a1-draft-tersimpan.png` |
| A2 tak ada sintaks internal (@cfg/@chip) di UI; variabel = chip manusia | ✅ DIUJI | `e2e-shots/handwritten-file.png`; placeholder kartu diganti teks manusia |
| A3 layar Environment | ✅ DIUJI (baca/tulis) | `e2e-shots/...`; endpoint `/api/environments`; secret ke `.env.<slug>.local` |
| A4 kartu API Request (tab) | ⏳ BELUM | berikutnya |

## Rapikan (6)

1. Placeholder `@cfg:`/`@chip:N` dihapus dari semua kartu (termasuk lama) → chip berlabel. ✅
2. Judul panel kanan sticky (`Judul` sticky top-0) — tidak terpotong saat scroll. ✅
3. Ringkasan "Jenis kirim" tidak lagi mengarang "Buat (POST)" bila belum dipilih → "Jenis kirim belum dipilih". ✅
4. Kalimat validasi jadi utuh: "Pisahkan dengan koma, mis. nama=Buku, jumlah=1. Wajib untuk Buat (POST) dan Ubah (PATCH)." ✅
5. Status "Ubah kartu — tersimpan" dibersihkan saat kembali ke layar awal / buka file. ✅
6. "Mulai kosong": tanya nama test, simpan di `tests/` (bukan `examples/`), file internal (`_*`, `probe/*`, `__init__`) disembunyikan dari daftar. ✅

## A3 — Environment (ringkas)
- Header: tombol **Environment: <nama aktif>** → layar Environment.
- Layar: daftar environment, nama, **Tag** (Default / UAT-staging hati-hati), tabel **Variable** (Nama/Nilai/Jenis Default|Secret; Secret tampil `••••`), **Database connection** (jenis SQLite/PostgreSQL/MySQL/SQL Server, host, port, nama DB, user, password dari variable Secret), **Runtime variables** (kosong sampai run).
- Penyimpanan: non-rahasia → `projects/<p>.yaml` (`environments:`), Secret → `env/<p>/.env.<slug>.local`. Endpoint `GET/PUT /api/environments/{project}`. Test pytest memastikan nilai Secret **tidak pernah dikembalikan**.
- Contoh terisi: `Dev contoh` (aktif) + `UAT · hati-hati`.

## Verifikasi
| Cek | Hasil |
| --- | --- |
| Playwright (8 test) | **8/8 lulus** |
| pytest studio | **21/21** |
| roundtrip `.robot` | lulus |
| secret leak check | bersih |
| `tsc -b` | 0 |
| `robot tests\examples` | 12/12 |

## Catatan / keterbatasan
- A3 baru **baca/tulis**; **wiring** environment aktif ke run (`--variablefile env/loader.py:<project>:<slug>`) menyusul di Tahap 2 Fase 1, bersama konfirmasi environment hati-hati.
- Template "Web: login" (dari mockup) menunggu aksi web di Slice B.
- Insiden internal: glob pembersihan sempat menghapus `examples/e2e_api_db_web.robot` — **dipulihkan** dan suite 12/12 hijau kembali.
- A4 (kartu API Request) belum dikerjakan.

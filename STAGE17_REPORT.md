# STAGE1.7 REPORT — Kartu lengkap (Slice A)

Tanggal: 9 Desember 2026 · Status: **A1–A4 SELESAI + 7 blocker diperbaiki**. Menunggu coba-mu.

## Blocker yang diminta (sebelum A4) — selesai

| # | Item | Status | Bukti |
| --- | --- | --- | --- |
| 1 | "Buka halaman web" TIDAK mengisi "Alamat dasar" dengan hasil langkah; kolom kosong sampai dipilih | ✅ | `kartu.parse_fields` tidak lagi mengarang `@cfg:`; nilai `@chip:` yang lengket dibersihkan saat dibaca (`robot_files.build_items`); screenshot `17-buka-halaman.png` — kartu jadi "Halaman belum diisi." |
| 2 | Daftar "Sisipkan variable" dari Environment AKTIF + hasil langkah; label = nama apa adanya; Secret hanya di kolom password/token | ✅ | `KartuPanel.chipsTersedia/chipsSecret`; chip = `alamat_server, alamat_web, email_uji, product_name`; kunci lama (`Uji`, `Jwt Secret`, `Url Secret`, `Canary`) hilang; `password_uji` hanya muncul di kolom Password; pytest `test_env_keys...` + Playwright `17-login-chips.png` |
| 3 | SQLite sembunyikan Host/Port/User/Password; password tidak terpilih otomatis (default kosong) | ✅ | `EnvironmentScreen.tsx`; seed `projects/examples.yaml` `password_secret: ''`; screenshot `17-db-sqlite.png` / `17-db-postgres.png` |
| 4 | Tombol kembali di header; "dipilih = aktif"; tombol "Jadikan environment aktif" dihapus | ✅ | Header `← Back to test` / `← Home`; env yang dipilih = aktif (chip `● … · aktif`); tombol lama dihapus |
| 5 | "Cek hasil" tak lagi menulis "Bandingkan dan"; "Keyword bebas (lanjutan)" menampilkan isi | ✅ | Ringkasan `KartuCard.tsx`: "Harus sama: A dengan B" / "Cek hasil belum diisi."; keyword: "Panggil <kw> (args) → assign" |
| 6 | Label kolom tabel Variable pakai English | ✅ | `NAME / VALUE / TYPE` |
| 7 | git init + .gitignore (env/**/.env*.local, results/, node_modules, __pycache__, Telematics) + secret_leak_check sebelum commit | ✅ | Repo sudah di-init & di-push sebelumnya; `.gitignore` diperkuat; `secret_leak_check` bersih; commit `1aa5464` |

## A4 — kartu "Kirim permintaan API"

- Panel bertab: **Permintaan** (method/URL/Path/timeout) · **Params** · **Header** · **Auth** (Tanpa / Token dari login / Basic / API key) · **Body** (Tanpa / JSON / Form / Teks) · **Extract** (body.x / header.x / status → variabel) · **Assert Response** (status, body memuat teks).
- Generate `.robot` valid + **parse-balik lossless**: konfigurasi utuh disimpan sebagai `# draf: {...}` di akhir blok; server membaca ulang persis.
- Library runtime baru **`resources/api_client.py`** (real `requests`): keyword `Kirim Permintaan API` (status/body/json/headers) & `Ambil Dari Respons` (status / body / header.X / json.a.b.c).
- Server menambah import `resources/api_client.py` otomatis.
- Bukti: pytest `test_api_request_kartu_roundtrip` + `test_api_request_belum_lengkap_simpan_draf`; Playwright tab test; robot asli GET `/health` + POST `/auth/login` → **2/2 PASS**; screenshot `17-api-request.png`.

## Verifikasi

| Cek | Hasil |
| --- | --- |
| Playwright (studio/web) | **11/11 lulus** |
| pytest studio | **25/25** |
| roundtrip `.robot` | lulus (lossless+EOL) |
| secret leak check | bersih |
| `tsc -b` | 0 |
| robot `resources/api_client.py` (GET/POST asli) | 2/2 |
| robot `tests\examples` | 12/12 (tidak berubah) |

## Catatan / keterbatasan
- Nilai sel yang memuat **2+ spasi** akan terpisah di format .robot (batasan umum robot space-separated); hindari spasi ganda pada nilai.
- Wiring environment aktif ke run (`--variablefile env/loader.py:<project>:<slug>`) + konfirmasi environment hati-hati menyusul di Tahap 2 Fase 1 (baru sampai "baca/tulis" di A3).
- `tests/test_saya*.robot` adalah file eksplorasi lama; kartu `buka-halaman`-nya sekarang tampil kosong berkat pembersihan chip.

## Berikutnya
**Tahap 2 Fase 1** — Run + status per kartu (kartu "Perlu diisi" menolak Run; nonaktif = Dilewati; environment + alamat target di bar Run; konfirmasi env hati-hati; SSE tanpa token di URL; redasi stdout/stderr; `results/runs/` di `.gitignore`; `secret_leak_check` atas folder run). Lalu Slice B (DB card, Assert Value, aksi web).

# OneFlow QA Spec v1.1

Dec 3, 2026 · @Abizar

## Visi dan keputusan utama

OneFlow adalah studio visual di atas Robot Framework, yang dipasang tiap pengguna di komputernya sendiri: kamu menyusun test sebagai alur kartu, Robot Framework yang menjalankannya. Ini revisi kedua dari v1.1 dan menggantikan v1.0 sepenuhnya.

**Kenapa tidak membuat mesin sendiri:** runner, assertion, report, dan library web, API, database, serta mobile sudah tersedia. Tenaga bisa dipakai untuk hal yang jadi pembeda: tampilan enak dilihat dan mudah digunakan.

| Topik | Revisi pertama | Sekarang |
| --- | --- | --- |
| Mesin eksekusi | Runner TypeScript sendiri | Robot Framework |
| Format test | YAML buatan sendiri | File `.robot` standar |
| Visual builder | Form dulu, canvas ditunda | Alur kartu drag-and-drop, dikerjakan pertama |
| Bahasa backend | TypeScript | Python |
| Frontend | React | React (tetap) |

**Konsekuensi:** backend memakai Python, bukan TypeScript. Sebagai gantinya, test tetap bisa dijalankan tanpa OneFlow.

**Alternatif yang sudah ada:** [Robotstudio](https://github.com/isaacgraper/robotstudio) sudah menawarkan editor blok (Blockly) untuk Robot Framework, berlisensi MIT. Saat dicek 3 Desember 2026 proyeknya masih sangat kecil (1 star, 25 commit). Coba dulu sebelum menulis kode; bisa jadi referensi.

**Prinsip:** gratis, lokal, satu pengguna per instalasi, tanpa AI sebagai syarat, dan tidak memakai kode atau data kantor tanpa izin. OneFlow tidak terikat aplikasi tertentu: URL, selector, skema database, path APK, dan package name berasal dari konfigurasi project pengguna.

## Roadmap

Mulai dari pembuktian risiko, lalu builder, karena itu fitur yang paling penting.

| Tahap | Isi | Selesai bila |
| --- | --- | --- |
| 0 | Skenario contoh ditulis manual di Robot Framework; coba Robotstudio; uji risiko di bawah | Skenario lulus dan tiap risiko punya jawaban |
| 1 | Builder: buka dan simpan `.robot`, alur kartu, panel properti, tab Code | File dibuka, diedit visual, disimpan tanpa kehilangan isi |
| 2 | Run dari UI, status live per kartu, cancel, halaman hasil, riwayat | Gagal bisa dilacak ke kartunya dalam satu klik |
| 3 | Pemilih variabel, template, import cURL, Record Selector untuk web | Skenario API + DB + web dibuat tanpa mengetik sintaks |
| 4 | Android dengan AppiumLibrary | Satu skenario Android + API + DB lulus |
| 5 | AI opsional via Ollama | Draft AI direview sebelum disimpan |

**Risiko yang diuji di tahap 0:**

- [ ] Password dan token tidak muncul di `log.html` atau `output.xml`
- [ ] File `.robot` bisa dibaca, diubah, dan disimpan tanpa kehilangan komentar
- [ ] AppiumLibrary berjalan dengan Appium 3 dan app uji
- [ ] Instalasi Browser library lancar di komputermu

**Ditunda:** multi-user, agent remote, eksekusi paralel, scheduling, CI/CD, iOS, dan editor visual untuk IF atau FOR.

## Aplikasi contoh

Contoh hanya untuk membangun dan menguji OneFlow; pengguna menggantinya dengan aplikasi mereka lewat konfigurasi.

| Kebutuhan | Contoh | Catatan |
| --- | --- | --- |
| Web UI | [Sauce Demo](https://www.saucedemo.com/) | Latihan login, katalog, checkout; tidak diandalkan untuk API atau database |
| Android | [My Demo App Android](https://github.com/saucelabs/my-demo-app-android/releases), versi 2.3.0 | Package `com.saucelabs.mydemoapp.android`; uji dulu di emulator API 34 atau 35 |
| Web + API + database | Project sendiri yang boleh dipakai, atau aplikasi kecil di `examples/` | Wajib untuk membuktikan data mengalir lintas platform |

- Sauce Demo dan My Demo App tidak diasumsikan berbagi data. Order di app tidak dipakai untuk diverifikasi di web.
- Skenario acceptance Android lintas platform membutuhkan aplikasi yang API atau databasenya bisa diakses. Dengan My Demo App, cukup uji UI.
- URL, credential, dan APK project sendiri tidak di-commit ke repo OneFlow.

## Arsitektur

Studio hanya menyunting dan memantau; semua eksekusi dilakukan Robot Framework.

&#91;embedded content: arsitektur · studio, file .robot, dan mesin\]

| Bagian | Pilihan |
| --- | --- |
| UI | React, TypeScript, Vite, Tailwind, shadcn/ui |
| Drag-and-drop | dnd-kit, alur vertikal dengan layout otomatis |
| Tab Code | Monaco |
| Server | Python, FastAPI, bind ke `127.0.0.1` |
| Baca dan tulis test | `robot.api.parsing` ([dokumentasi API](https://robot-framework.readthedocs.io/en/master/autodoc/robot.api.html)) |
| Daftar keyword dan argumen | Libdoc |
| Status live | Listener API, diteruskan ke UI lewat Server-Sent Events |
| Hasil | Folder per run: `output.xml`, `log.html`, `summary.json` |

Pin semua versi. [Browser library](https://github.com/MarketSquare/robotframework-browser/releases) memakai Playwright dan butuh Python, Robot Framework, serta Node dengan versi minimum tertentu. Appium 3 butuh Node.js 20.19 dan npm 10 ke atas ([pengumuman](https://appium.io/docs/en/3.0/blog/2025/08/07/-appium-3/)).

**Struktur project test:** `tests/`, `resources/` (keyword buatan sendiri), `env/staging.yaml`, `.env.staging.local`, `results/`.

## Desain visual builder

Alur vertikal dari atas ke bawah, bukan canvas bebas: urutan langsung terbaca dan tidak ada garis yang perlu dirapikan.

&#91;embedded content: mockup layar builder · isi contoh\]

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

**Ukuran berhasil:** dari instalasi sampai contoh test lulus dalam 10 menit atau kurang, dan test 4 kartu dibuat tanpa membuka tab Code.

## Format test dan sinkronisasi

File `.robot` adalah satu-satunya sumber; tab Visual dan Code menyunting file yang sama.

Contoh target tahap 0. Argumen library perlu diverifikasi terhadap versi yang kamu pasang.

```robotframework
*** Settings ***
Library    Browser
Library    RequestsLibrary
Library    DatabaseLibrary

*** Test Cases ***
Buat Dan Verifikasi Order
    [Tags]    regression
    ${auth}=    Create Dictionary    email=${EMAIL}    password=%{QA_PASSWORD}
    ${login}=    POST    ${API_URL}/auth/login    json=${auth}    expected_status=200
    VAR    ${token}    ${login.json()}[data][accessToken]
    ${headers}=    Create Dictionary    Authorization=Bearer ${token}
    ${body}=    Create Dictionary    productId=SKU-001    quantity=${1}
    ${order}=    POST    ${API_URL}/orders    json=${body}    headers=${headers}    expected_status=201
    VAR    ${order_id}    ${order.json()}[data][id]
    Connect To Database    psycopg2    ${DB_NAME}    ${DB_USER}    %{DB_PASSWORD}    ${DB_HOST}    ${DB_PORT}
    ${params}=    Create List    ${order_id}
    ${rows}=    Query    SELECT status FROM orders WHERE id = %s    parameters=${params}
    Length Should Be    ${rows}    1
    New Browser    chromium
    New Page    ${WEB_URL}/orders/${order_id}
    Get Text    data-testid=order-status    ==    ${rows}[0][0]
    [Teardown]    Disconnect From Database
```

Contoh ini mengasumsikan halaman order bisa dibuka tanpa login web.

**Aturan sinkronisasi:**

- Satu kartu bisa mewakili beberapa baris, misalnya menyusun body lalu `POST`, lewat user keyword di `resources/`.
- Posisi kartu tidak disimpan; layout dihitung dari urutan baris.
- Sintaks yang belum didukung (IF, FOR, TRY) tampil sebagai kartu kode read-only dan tidak diubah.
- Komentar dipertahankan.
- Bila file berubah di luar studio, tampilkan pilihan muat ulang atau timpa.
- Kode yang tidak bisa di-parse tetap di tab Code beserta lokasi error.
- Uji round-trip: buka lalu simpan tanpa perubahan harus menghasilkan file identik.

## Eksekusi dan hasil

Server menjalankan `robot` sebagai proses terpisah, sehingga run yang macet bisa dihentikan tanpa mematikan studio.

- Satu run aktif pada satu waktu. Suite adalah folder; filter memakai tag.
- Listener mengirim mulai dan selesai tiap keyword ke UI, dipetakan ke kartu lewat file dan nomor baris.
- Status: running, pass, fail, skip, cancelled, interrupted.
- Cancel menghentikan proses beserta browser dan sesi Appium, lalu diuji di Windows atau OS yang kamu pakai.
- Tiap run menyimpan salinan file test, `output.xml`, `log.html`, screenshot, dan `summary.json`.
- Halaman hasil menampilkan ringkasan per kartu, dengan tautan ke `log.html` untuk detail teknis.

**API lokal:** `GET /tests`, `GET /tests/{id}`, `PUT /tests/{id}`, `GET /keywords`, `POST /runs`, `GET /runs`, `GET /runs/{id}`, `GET /runs/{id}/events`, `POST /runs/{id}/cancel`.

**Android:** token yang tidak tampil di layar tidak bisa diambil lewat UI. Pakai login via API atau test hook di build debug. Skenario acceptance: buat order di app, baca order ID di layar, lalu verifikasi via API dan database.

## Keamanan dan acceptance

Risiko terbesar: Robot Framework mencatat banyak nilai di log, termasuk hasil assignment seperti token.

- Contoh di atas belum aman soal ini. Selesaikan di tahap 0, misalnya dengan tipe secret bila library mendukung, atau keyword pembungkus.
- Secret dibaca dari `.env.<environment>.local` (tidak terenkripsi, wajib di `.gitignore`).
- Samarkan secret di UI, `summary.json`, dan event live.
- Pakai user database read-only; ini lebih bisa diandalkan daripada memeriksa teks SQL.
- SQL selalu memakai parameter, bukan variabel yang ditempel ke teks query.
- Server hanya bind ke `127.0.0.1`, memeriksa Host dan Origin, serta memakai token sesi.
- File `.robot` bisa menjalankan kode. Jangan jalankan file dari sumber yang tidak dipercaya.

**Test untuk OneFlow:** round-trip parser, pemetaan kartu ke baris, redaction, cancel, dan end-to-end terhadap aplikasi contoh.

**Acceptance tahap 3:**

- [ ] Skenario login, buat order, cek database, cek web dibuat dari tab Visual
- [ ] File hasilnya juga lulus bila dijalankan dengan `robot` tanpa studio
- [ ] Status tiap kartu berubah saat run
- [ ] Assertion yang sengaja disalahkan menunjukkan expected, actual, dan screenshot
- [ ] Password dan token tidak ditemukan di folder `results/`
- [ ] Edit manual di tab Code muncul benar di tab Visual

## Instruksi untuk coding agent

Kerjakan satu tahap per sesi dan berhenti untuk direview.

1. Periksa repo, tulis rencana singkat dan daftar pertanyaan sebelum menulis kode.
2. Jangan membuat mesin eksekusi, assertion, atau format test sendiri; pakai Robot Framework.
3. Jangan mengerjakan fitur tahap berikutnya.
4. Python dengan type hint, TypeScript strict, tanpa menelan error.
5. Cek lisensi dan kompatibilitas tiap dependency, lalu pin versinya.
6. Tulis test round-trip sebelum fitur edit visual.
7. Tidak ada tombol atau data tiruan di fitur yang dinyatakan selesai.
8. Untuk UI, tunjukkan screenshot tiap layar di akhir tahap.
9. Laporkan hasil test, keterbatasan, dan cara menjalankan.

**Prompt pembuka:** "Baca spec OneFlow QA v1.1 revisi Robot Framework. Kerjakan hanya tahap 0. Tulis rencana dan pertanyaan dulu, tunggu persetujuan saya."

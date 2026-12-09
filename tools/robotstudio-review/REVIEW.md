# Review Robotstudio (isaacgraper/robotstudio) untuk OneFlow QA

> Hasil analisis statis (tanpa menjalankan kode) — clone `--depth 50` ke
> `tools/robotstudio-review/robotstudio`, tanggal review 2026-12-03.

## 1. Ringkasan

Robotstudio adalah **visual authoring + execution environment untuk Robot
Framework** dengan arsitektur **model-first**: dokumen Pydantic
(`*.canvas.json`) sebagai source of truth, diedit lewat editor **Blockly**
(blok puzzle, bukan flow kartu), lalu dirender ke `.robot` oleh generator
teks sendiri. Backend-nya **Python/FastAPI + Pydantic v2 + robotframework**,
frontend React 18 + Vite. Import `.robot` memakai **AST resmi
`robot.api.get_model`**; run dieksekusi lewat **`subprocess.run`** proses
terpisah dengan timeout dan single-flight lock — **tanpa streaming live
(SSE/WebSocket), hanya polling/await**.

Ukuran: **66 file tracked (~550 KB)**, backend ±3.230 LOC Python, frontend
±2.190 LOC TS, test ±670 LOC. Proyek **sangat muda**: 25 commit total, semua
antara **2026-11-23 s.d. 2026-11-24** (commit pertama = "Initial commit"),
versi 0.1.0 Alpha, satu penulis.

**Rekomendasi: BANGUN SENDIRI — jadikan robotstudio referensi pola** (bukan
fork). Backend-nya memang persis stack OneFlow (FastAPI/robot.api), tapi
frontend-nya Blockly (paradigma berbeda dari builder kartu dnd-kit), tidak
ada Monaco, tidak ada SSE, dan round-trip `.robot`-nya **bukan lossless**
(bukti di §4/§5).

## 2. Data Repo

| Item | Nilai |
| --- | --- |
| Lisensi | **MIT** (`LICENSE`, © 2026 Isaac Kleimmann Graper; SPDX di `pyproject.toml:7`) |
| Jumlah commit | **25** (seluruh riwayat; depth 50 tidak terpotong) |
| Commit terakhir | `c0c5c09` — 2026-11-24 14:20 -0300, "Merge PR #4 ci/publish-on-release" |
| Rentang aktivitas | 2026-11-23 → 2026-11-24 (~2 hari; repo berumur ±10 hari saat review) |
| Kontributor | 1 (isaacgraper) |
| Versi | 0.1.0, classifier "Development Status :: 3 - Alpha" |
| CI/CD | GitHub Actions: lint+ruff+mypy+pytest+publish PyPI (`ci.yml`, `publish.yml`) |

### Struktur folder

```
src/robotstudio/
├── api/        app.py (302), schemas.py (59)     — FastAPI + endpoint
├── generator/  writer.py (276), validation.py (100)
├── workspace/  store.py (130), import_robot.py (634), demo.py (117)
├── runner/     execution.py (214)
├── exports/    junit.py, tabular.py, bundle.py
├── keywords/   catalog.py (179) — palette via libdoc
├── mcp/        server.py (364) — MCP stdio opsional
├── model/      canvas.py (186), results.py (28) — Pydantic models
└── cli.py (248), settings.py (12)
tests/          7 file, 667 LOC + golden/demo.robot
web/            React 18 + Blockly 13.5 + Vite 5 + TS 5.3
```

### Teknologi

- **Backend** (`pyproject.toml:28-34`): `fastapi>=0.115`, `pydantic>=2.6`,
  `robotframework>=7.0`, `uvicorn[standard]>=0.30`, `loguru`. Python
  ≥3.11. Tooling: Poetry, ruff (E,F,I,W,D,UP,B), mypy, pytest, `py.typed`.
- **Frontend** (`web/package.json:11-15`): `blockly@^13.5`, `react@^18.2`,
  `react-dom`; Vite + TypeScript. **Tidak ada dnd-kit, tidak ada Monaco,
  tidak ada state library (zustand/redux), tidak ada test frontend.**
- Ekstra: MCP server (`mcp>=1.2,<2`), Docker multi-stage, export JUnit/CSV/ZIP.

## 3. Cara Kerja Parser & Runner (bukti file:baris)

### 3.1 Menyunting file `.robot` — dua arah asimetris

**Import (.robot → model): AST resmi robot.api.**
`src/robotstudio/workspace/import_robot.py:9` mengimpor `from robot.api import
get_model` dan `:571` memanggil `model = get_model(source)`. Seluruh blok
di-mapping manual dari `robot.parsing.model.blocks` (IF/FOR/WHILE/TRY/VAR —
baris 10-43) ke model canvas Pydantic (`model/canvas.py`). Penanganan cukup
lengkap: nested control flow (`_parse_if_stmt`, :260), linked-list TRY/EXCEPT
(`:325-373`), setup/teardown, template, metadata.

**Export (model → .robot): generator teks buatan sendiri, BUKAN
robot.api.ModelWriter.**
`src/robotstudio/generator/writer.py:306-324` (`write_document`) menyusun
list of lines manual: `INDENT = "    "` (:24), join 4 spasi antar cell,
`escape_cell` untuk nilai berisi spasi ganda (:30-45). Tidak menggunakan
`robot.api.Token`/`ModelWriter` sama sekali — artinya formatting asli file
(indentasi user, pemisah 2 vs 4 spasi, line continuation `...`, komentar
inline) **tidak pernah dipertahankan**; output selalu dinormalisasi ulang.

Tidak ada parser buatan sendiri untuk sintaks `.robot` — yang custom hanya
lapisan ekstraksi token AST → model (banyak pakai `getattr` defensif, mis.
`import_robot.py:106-152`) dan renderer teks di writer.py.

### 3.2 Menjalankan robot — proses terpisah, sinkron

`src/robotstudio/runner/execution.py:77-104`:

```python
command = [sys.executable, "-m", "robot", "--outputdir", str(robot_dir), ...]
completed = subprocess.run(command, cwd=str(workspace.root),
                           capture_output=True, text=True, timeout=timeout, ...)
```

- Proses terpisah (`python -m robot`), **argv fixed tanpa shell** → aman dari
  command injection; path suite berasal dari stem tervalidasi regex
  (`store.py:17,62-65`).
- Hasil dibaca dari `output.xml` via `robot.api.ExecutionResult`
  (`execution.py:13,163`) → `CaseResult` Pydantic.
- **Single-flight**: `threading.Lock` non-blocking, run kedua ditolak 409
  (`execution.py:32,57-62`; `app.py:203-204`).
- Timeout keras default 600 s (`execution.py:22,47,106-109`).
- Dry-run validasi in-process dengan `suite.run(dryrun=True)`
  (`generator/validation.py:57-88`).

### 3.3 Status live — TIDAK ADA

Endpoint run adalah **POST sinkron yang menunggu selesai**
(`api/app.py:191-207`, `def run(...)` di threadpool), lalu `GET /api/runs`
untuk riwayat. **Tidak ada WebSocket, tidak ada SSE, tidak ada endpoint
status per-run yang bisa dipolling saat berjalan** — UI hanya menampilkan
spinner "Running..." sampai respons datang (`web/src/App.tsx:108-125,227-229`).
Riwayat run disimpan sebagai `summary.json` per run di `workspace/.runs/`.

## 4. Kualitas & Risiko

### Kualitas — di atas rata-rata untuk proyek alpha

- Type safety baik: mypy ketat (`pyproject.toml:87-92`), Pydantic v2 di
  semua boundary, `py.typed`, sedikit `Any` di Python. Sisi frontend
  sebaliknya: banyak `any` (`App.tsx:16,21-22,296`,
  `serialization.ts` cast `as any`), types hanya di `types/canvas.ts`.
- Error handling konsisten: exception domain (`WorkspaceError`, `RunError`,
  `RunBusyError`) → HTTPException 400/404/409; atomic write via
  tempfile+replace (`store.py:145-157`); subprocess.TimeoutExpired &
  OSError ditangani (`execution.py:106-113`).
- **Test ada dan bermakna**: 7 file pytest (667 LOC) mencakup workspace,
  runner, exports, API, MCP, validation, writer + golden file. CI menjalankan
  lint+mypy+test. **Tidak ada test frontend.**
- Kebersihan kode bagus: docstring Google-style, modul kecil terpisah jelas,
  ruff ketat.

### Risiko konkret (dengan bukti)

1. **Round-trip `.robot` tidak lossless.** Import AST→canvas membuang info:
   - `import_robot.py:694` — `resources=[]` **hardcoded**: baris `Resource`
     hilang total saat import;
   - `import_robot.py:434-438` — `[Documentation]` di body test/keyword
     **di-downgrade jadi `CommentStep`** (komentar);
   - `import_robot.py:441-444` — statement tak dikenal dijadikan `RawStep`
     berupa `" ".join(token values)` → **pemisah cell (2+ spasi) hilang**,
     regenerasi menghasilkan satu cell panjang yang salah;
   - variabel list/dict (`@{list}` multi-nilai, `&{dict}`) hanya diambil
     nilai pertama (`_first_arg_value`, :115-127);
   - `settings.test_timeout` dideklarasikan tapi **tidak pernah diisi**
     (`import_robot.py:583,702`).
   Test round-trip yang ada (`tests/test_workspace.py:33-39`) hanya
   **JSON document → .robot → JSON** (stabilitas), **bukan `.robot` →
   import → export → `.robot` identik**. Kesimpulan: buka→simpan file
   `.robot` eksternal **dapat kehilangan/mengubah isi**.
2. **Global mutable state** `_SOURCE_LINES` (`import_robot.py:75-81`):
   daftar baris source disimpan global untuk ekstraksi nama variabel →
   **race condition** antar request concurrent di FastAPI (import dua file
   bersamaan saling menimpa). Dalam praktik endpoint import jarang — tapi
   ini pola yang tidak boleh ditiru.
3. **Path handling kurang ketat di 2 titik** (severity rendah, tool lokal):
   - SPA catch-all `app.py:347-352`: `candidate = WEB_DIST / path` tanpa
     normalisasi/containment check untuk `..` → potensi membaca file di
     luar `web_dist` via path traversal (read-only);
   - `load_run` (`execution.py:205-210`): `run_id` **tidak divalidasi**
     (beda dengan `stem` yang di-regex ketat di `store.py:62-65`).
   Keduanya tidak dieksploitasi lewat `/` biasa (Starlette memisahkan
   segmen), tapi tidak ada pertahanan eksplisit.
4. **Tidak ada auth**; CLI menerima `--host` bebas dan run **default
   diizinkan** (`settings.py:11-13`, `ROBOTSTUDIO_ALLOW_RUN` default
   `"true"`) → kalau dibinding ke 0.0.0.0, siapa pun di jaringan bisa
   mengeksekusi suite (yang bisa memanggil library apa pun). CORS sudah
   dibatasi localhost (`app.py:71-82`) — mitigasi parsial untuk browser,
   bukan untuk klien non-browser.
5. **Bug frontend potensial**: `BlocklyEditor.tsx:66` — `useEffect`
   re-inisialisasi workspace dengan dependency `keywordOptions` yang
   **dibuat ulang tiap render** (`App.tsx:163`, tanpa `useMemo`) → setiap
   perubahan state App dapat me-dispose/muat ulang editor Blockly.
6. XSS rendah: React tanpa `dangerouslySetInnerHTML`; hasil robot
   dirender sebagai teks. SQL tidak ada (tanpa DB). Command injection
   tidak ada (argv fixed, `subprocess` tanpa shell).

## 5. Kecocokan dengan Kebutuhan OneFlow QA

| Kebutuhan OneFlow | Robotstudio | Cocok? |
| --- | --- | --- |
| Builder alur **kartu drag-and-drop (dnd-kit)** | Editor **Blockly** — blok puzzle vertikal, bukan canvas kartu/bebas | ✗ Paradigma berbeda total; tidak bisa "ditambahi dnd-kit" |
| **Tab Code (Monaco)** | Tidak ada editor kode; hanya preview read-only `<pre>` (`App.tsx:277-286`) | ✗ |
| **Baca/tulis .robot via `robot.api.parsing`** | Import ya (`get_model`, `import_robot.py:571`); tulis via generator teks sendiri; round-trip lossy | ~ Pola benar, implementasi lossy |
| **Run dari UI + status live via SSE** | Run sinkron blocking + polling; **tanpa SSE/WebSocket** | ✗ Harus dibangun (background task + event stream) |
| **Backend FastAPI/Python** | **Persis**: FastAPI + Pydantic v2 + robotframework + uvicorn | ✓ |
| Multi-user/arsip runs yang kaya | Single-flight 1 run/proses, flat file `.runs/` | ~ |

Yang **layak dijadikan referensi/meniru polanya** (bukan fork utuh):
- `runner/execution.py` — pola subprocess argv-fixed + timeout +
  single-flight + parsing `output.xml` via `robot.api.ExecutionResult`;
- `generator/validation.py` — `TestSuite.from_string` + `dryrun=True`
  untuk validasi cepat;
- `workspace/store.py` — stem regex + atomic write + layout
  `.canvas.json`/`.robot`/`.runs`;
- `keywords/catalog.py` — palette keyword via libdoc;
- Model Pydantic dokumen suite (`model/canvas.py`) sebagai titik awal skema.

Yang **tidak reusable** untuk OneFlow: seluruh `web/` (Blockly blocks,
mutators, serialization — 2.200 LOC terikat Blockly), `mcp/` dan `cli.py`
(opsional, bisa ditulis ulang mudah), `generator/writer.py` (lebih aman
memakai `robot.api` ModelWriter/AST round-trip agar lossless).

## 6. Rekomendasi Final

### **BANGUN SENDIRI — robotstudio sebagai referensi, bukan fondasi.**

Alasan berbasis bukti:

1. **Frontend tidak bisa dipakai**: 100% UI-nya Blockly
   (`web/package.json:12`; `BlocklyEditor.tsx`), sedangkan OneFlow butuh
   builder kartu dnd-kit + Monaco. Fork berarti menulis ulang ±100%
   frontend (2.190 LOC) — tidak ada "modifikasi kecil".
2. **Fitur inti OneFlow yang tidak ada di robotstudio**: status live via
   SSE (tidak ada streaming sama sekali, `app.py:191-207`) dan editor kode
   Monaco (tidak ada). Dua-duanya masuk wilayah "bangun baru", bukan
   "ubah fork".
3. **Round-trip `.robot`-nya lossy** (§4.1: `resources=[]` hardcoded di
   `import_robot.py:694`, `Documentation`→comment di :434-438, `RawStep`
   merusak pemisah cell di :441-444, tanpa test round-trip file asli).
   OneFlow yang menjadikan file `.robot` artefak utama sebaiknya
   **bertahan di level AST `robot.api`** (parse → edit AST → tulis via
   ModelWriter) sehingga buka→simpan aman — pendekatan arsitektural yang
   berbeda dari canvas→render robotstudio.
4. **Backend-nya benar stack-nya tapi kecil dan polos**: ±3.230 LOC Python
   tanpa dependensi aneh; bagian berharga (runner, validation, store)
   masing-masing <250 LOC dan mudah ditulis ulang mengikuti pola yang sama
   dengan perbaikan (hilangkan global state, tambah sanitasi path,
   background-task + SSE). Memfork berarti membawa CLI+MCP+exports yang
   tidak dibutuhkan OneFlow dan model data yang terikat desain Blockly
   serialization.
5. **Maturitas proyek sangat rendah**: 25 commit dalam ±2 hari (2026-11-23
   → 11-24), v0.1.0 Alpha, 1 penulis, tanpa issue history yang terlihat,
   tanpa test frontend, ada bug re-init Blockly yang menandakan UI belum
   pernah dipakai intensif. Risiko "menempel pada moving target" tinggi,
   sementara lisensinya MIT — **menyalin pola/cuplikan adalah sah dan
   lebih sehat** daripada fork.

Catatan praktis: bila suatu saat ingin pakai saja, robotstudio tetap bisa
dipasang (`pip install robotstudio`) sebagai pembanding UX — tapi untuk
fondasi OneFlow QA, bangun FastAPI backend sendiri dengan robotstudio
sebagai referensi pola runner/validator/workspace, dan kelola `.robot`
melalui AST `robot.api` murni agar round-trip lossless.

## 7. Kutipan Kode Kunci

**Import via AST resmi** — `src/robotstudio/workspace/import_robot.py:9,571`:
```python
from robot.api import get_model
...
model = get_model(source)
```

**Global state berisiko** — `import_robot.py:75-81`:
```python
_SOURCE_LINES: list[str] = []
def _set_source_lines(source: str) -> None:
    global _SOURCE_LINES
    _SOURCE_LINES = source.splitlines()
```

**Resource import dibuang** — `import_robot.py:694`:
```python
settings = SuiteSettings(
    ...
    resources=[],          # hardcoded: baris "Resource ..." hilang
```

**Writer = generator teks murni** — `generator/writer.py:24,306-308`:
```python
INDENT = "    "
def write_document(document: CanvasDocument) -> str:
    lines: list[str] = []
    lines.extend(_section("Settings", _render_import_header(document.settings)))
```

**Runner proses terpisah, argv fixed** — `runner/execution.py:77-104`:
```python
command = [sys.executable, "-m", "robot", "--outputdir", str(robot_dir), ...]
completed = subprocess.run(command, cwd=str(workspace.root),
    capture_output=True, text=True, timeout=timeout, check=False)
```

**Single-flight + busy error** — `execution.py:57-58`:
```python
if not _ACTIVE.acquire(blocking=False):
    raise RunBusyError("Another run is already in progress")
```

**Run sinkron, tanpa streaming** — `api/app.py:192-207`:
```python
@app.post("/api/suites/{stem}/run", response_model=RunResponse)
def run(stem: str, request: RunRequest | None = None) -> RunResponse:
    ...
    summary = run_suite(_store(app), stem, timeout=options.timeout, ...)
```

**Dry-run in-process** — `generator/validation.py:73-80`:
```python
result = suite.run(dryrun=True, output=None, log=None, report=None,
                   stdout=stream, stderr=stream)
```

**SPA catch-all tanpa containment check** — `api/app.py:347-351`:
```python
@app.get("/{path:path}", include_in_schema=False)
def spa(path: str) -> FileResponse:
    candidate = WEB_DIST / path
    if candidate.is_file():
        return FileResponse(candidate)
```

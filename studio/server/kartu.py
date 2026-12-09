"""Mesin kartu builder tahap 1.5.

Kartu = templat dengan field berlabel; server mengembangkan field menjadi
baris .robot (satu kartu bisa beberapa baris). File tetap sumber kebenaran:
kartu disimpan sebagai blok baris berpenanda `# kartu: <id>` dan dibaca
kembali (parse-balik) termasuk field-nya.

Referensi antar-langkah (chip): nilai field boleh berisi `@chip:<N>`
(N = nomor langkah kartu, mulai 1) yang dirender UI sebagai chip bernama dan
diekspansi menjadi nama variabel langkah tersebut (${token}, ${order_id}, ...).
Referensi variabel config: `@cfg:<KEY>` -> ${KEY}.
"""
from __future__ import annotations

import json
import re

# --- katalog templat -------------------------------------------------------

FIELDS_LOGIN = [
    {"key": "url", "label": "Alamat server", "contoh": "alamat_server", "keterangan": "Alamat API tanpa endpoint. Pilih dari Environment atau tulis langsung.", "wajib": True, "type": "chips", "sumber": "env"},
    {"key": "endpoint", "label": "Endpoint login", "contoh": "/auth/login", "keterangan": "Bagian setelah alamat server", "wajib": True, "type": "text"},
    {"key": "email", "label": "Email", "contoh": "email_uji", "keterangan": "Akun uji. Pilih dari Environment atau tulis langsung.", "wajib": True, "type": "chips", "sumber": "env"},
    {"key": "password_env", "label": "Password", "contoh": "password_uji", "keterangan": "Pilih password dari Environment (variable Secret). Tidak ditampilkan dan tidak masuk log.", "wajib": True, "type": "secret-env"},
]

TEMPLATES: dict[str, dict] = {
    "login-api": {
        "label": "Login ke API",
        "kategori": "API",
        "fields": FIELDS_LOGIN,
        "produce": {"var": "token", "label": "Token login"},
        "imports": [{"type": "Library", "name": "SecretStore.py"}, {"type": "Resource", "name": "kartu.resource"}],
    },
    "kirim-data": {
        "label": "Kirim data",
        "kategori": "API",
        "fields": [
            {"key": "url", "label": "Alamat server", "contoh": "alamat_server", "keterangan": "Alamat server (dari Environment atau tulis langsung).", "wajib": False, "type": "chips", "sumber": "env"},
            {"key": "method", "label": "Jenis kirim", "contoh": "", "keterangan": "Apa yang dilakukan ke data.", "wajib": True, "type": "pilihan", "pilihan": ["POST", "PATCH", "DELETE"]},
            {"key": "endpoint", "label": "Endpoint", "contoh": "/orders", "keterangan": "Tujuan data dikirim.", "wajib": True, "type": "text"},
            {"key": "data_kv", "label": "Data yang dikirim", "contoh": "nama=Buku, jumlah=1", "keterangan": "Pisahkan dengan koma, mis. nama=Buku, jumlah=1. Wajib untuk Buat (POST) dan Ubah (PATCH).", "wajib": False, "type": "text"},
        ],
        "produce": {"var": "order_id", "label": "ID data baru"},
        "imports": [{"type": "Resource", "name": "kartu.resource"}],
        "butuh": "login-api",
    },
    "api-request": {
        "label": "Kirim permintaan API",
        "kategori": "API",
        "fields": [
            {
                "key": "cfg",
                "label": "Konfigurasi permintaan",
                "contoh": "",
                "keterangan": "Atur method, URL, Params, Header, Auth, Body, Extract, dan Assert lewat tab di panel.",
                "wajib": False,
                "type": "text",
            },
        ],
        "produce": {"var": "resp", "label": "Response"},
        "imports": [{"type": "Library", "name": "api_client.py"}],
    },
    "cek-database": {
        "label": "Cek database",
        "kategori": "Database",
        "fields": [
            {"key": "db_rel", "label": "File database", "contoh": "examples/appdata/demo.db", "keterangan": "Relatif terhadap root repo", "wajib": True, "type": "text"},
            {"key": "tabel", "label": "Tabel", "contoh": "orders", "keterangan": "Tabel yang dibaca", "wajib": True, "type": "text"},
            {"key": "kolom", "label": "Kolom", "contoh": "status", "keterangan": "Kolom yang dibaca", "wajib": True, "type": "text"},
            {"key": "kunci", "label": "Kunci pencarian", "contoh": "", "keterangan": "Pilih hasil dari langkah sebelumnya.", "wajib": True, "type": "chips"},
        ],
        "produce": {"var": "nilai_db", "label": "Nilai di database"},
        "imports": [{"type": "Library", "name": "DatabaseLibrary"}, {"type": "Resource", "name": "kartu.resource"}],
    },
    "buka-halaman": {
        "label": "Buka halaman web",
        "kategori": "Web",
        "fields": [
            {"key": "base", "label": "Alamat dasar", "contoh": "alamat_web", "keterangan": "Alamat web/aplikasi (dari Environment atau tulis langsung).", "wajib": True, "type": "chips", "sumber": "env"},
            {"key": "path", "label": "Path halaman", "contoh": "/halo", "keterangan": "Boleh menyisipkan variable, mis. /orders/{{order_id}}.", "wajib": True, "type": "chips"},
            {"key": "browser", "label": "Peramban", "contoh": "chromium", "keterangan": "Chromium/Firefox/WebKit", "wajib": False, "type": "text"},
        ],
        "produce": None,
        "imports": [{"type": "Library", "name": "Browser"}],
    },
    "cek-hasil": {
        "label": "Cek hasil",
        "kategori": "Pemeriksaan",
        "fields": [
            {"key": "nilai_a", "label": "Nilai pertama", "contoh": "", "keterangan": "Pilih hasil dari langkah sebelumnya.", "wajib": True, "type": "chips"},
            {"key": "nilai_b", "label": "Harus sama dengan", "contoh": "CREATED", "keterangan": "Nilai harapan atau hasil langkah sebelumnya.", "wajib": True, "type": "chips"},
        ],
        "produce": None,
        "imports": [],
    },
    "keyword": {
        "label": "Keyword bebas (lanjutan)",
        "kategori": "Lanjutan",
        "fields": [
            {"key": "keyword", "label": "Nama keyword", "contoh": "Log", "keterangan": "Keyword Robot Framework", "wajib": True, "type": "text"},
            {"key": "assign", "label": "Simpan ke variabel", "contoh": "${hasil}", "keterangan": "Kosongkan bila tidak perlu", "wajib": False, "type": "text"},
            {"key": "args_csv", "label": "Argumen", "contoh": "halo, dunia", "keterangan": "Pisahkan dengan koma", "wajib": False, "type": "text"},
        ],
        "produce": None,
        "imports": [],
    },
}

KATEGORI_URUT = ["API", "Database", "Web", "Pemeriksaan", "Lanjutan"]

# nama keyword baris pertama tiap templat (untuk mengenali blok saat parse-balik)
LINE_KEYWORD = {
    "login-api": "Login Ke API",
    "kirim-data": "Kirim Data Ke API",
    "api-request": "Kirim Permintaan API",
    "cek-database": "Buka Database",
    "buka-halaman": "New Browser",
    "cek-hasil": "Should Be Equal",
    "keyword": None,  # bebas
}

MARKER = "# kartu: "
NONAKTIF_PREFIX = "# nonaktif: "
BELUM = "# belum lengkap: "
DRAF_PREFIX = "# draf: "


def encode_draf(fields: dict) -> str:
    """Nilai setengah jadi -> komentar `# draf: {json}` (aman, ikut diparse balik)."""
    bersih = {str(k): str(v) for k, v in (fields or {}).items()}
    return DRAF_PREFIX + json.dumps(bersih, ensure_ascii=False, separators=(",", ":"))


def decode_draf(line: str) -> dict | None:
    s = line.strip()
    if not s.startswith(DRAF_PREFIX):
        return None
    try:
        obj = json.loads(s[len(DRAF_PREFIX) :])
    except json.JSONDecodeError:
        return None
    return {str(k): str(v) for k, v in obj.items()} if isinstance(obj, dict) else None


def load_cfg(fields: dict) -> dict:
    """Baca konfigurasi kartu "Kirim permintaan API" dari field `cfg`.

    Nilai boleh berupa dict langsung atau string JSON (dari UI/draf)."""
    raw = (fields or {}).get("cfg", {})
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        obj = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    return obj if isinstance(obj, dict) else {}


def resolve_value(value: str, varmap: dict[int, str], cfg: dict[str, str]) -> str:
    """Ganti @chip:N -> nama variabel langkah N; @cfg:KEY -> ${KEY}.

    Chip yang tak bisa diselesaikan (langkah tanpa hasil / di luar jangkauan)
    DITOLAK - jangan pernah menulis '@chip:' literal ke file .robot.
    """
    out = str(value)
    for m in re.findall(r"@chip:(\d+)", out):
        idx = int(m)
        var = varmap.get(idx)
        if not var:
            raise ValueError(
                f"Chip 'hasil langkah {idx}' tidak bisa dipakai (langkah itu tidak "
                f"menghasilkan nilai, atau sudah dipindah/dihapus). Pilih ulang."
            )
        out = out.replace(f"@chip:{idx}", f"${{{var}}}")
    for key in re.findall(r"@cfg:([A-Za-z0-9_]+)", out):
        out = out.replace(f"@cfg:{key}", f"${{{key}}}")
        _ = cfg
    # Tampilan manusia `{{nama}}` (dari panel) -> `${nama}` di file .robot.
    for key in re.findall(r"\{\{([A-Za-z0-9_]+)\}\}", out):
        out = out.replace("{{" + key + "}}", f"${{{key}}}")
    return out


def is_lengkap(template_id: str, fields: dict) -> bool:
    """True bila semua field wajib terisi (kartu siap diekspansi)."""
    f = {k: str(v or "").strip() for k, v in (fields or {}).items()}

    def ne(k: str) -> bool:
        return bool(f.get(k))

    if template_id == "api-request":
        cfg = load_cfg(fields)
        return bool(str(cfg.get("method", "")).strip()) and bool(str(cfg.get("url", "")).strip())
    if template_id == "login-api":
        return all(ne(k) for k in ("url", "endpoint", "email", "password_env"))
    if template_id == "kirim-data":
        base = ne("url") and ne("method") and ne("endpoint")
        if f.get("method") in ("POST", "PATCH"):
            return base and ne("data_kv")
        return base
    if template_id == "cek-database":
        return all(ne(k) for k in ("db_rel", "tabel", "kolom", "kunci"))
    if template_id == "buka-halaman":
        return ne("path")
    if template_id == "cek-hasil":
        return ne("nilai_a") and ne("nilai_b")
    if template_id == "keyword":
        return ne("keyword")
    raise ValueError(f"Templat tidak dikenal: {template_id}")


def expand(template_id: str, fields: dict, varname: str | None, resolve) -> list[str]:
    """Field -> baris .robot. Kembalikan [] bila kartu belum lengkap
    (pemanggil menulis blok placeholder komentar agar file tetap valid).

    Chip yang tak bisa diselesaikan tetap DITOLAK (raise) - itu error nyata.
    """
    f = {k: resolve(v) for k, v in (fields or {}).items()}

    if not is_lengkap(template_id, fields or {}):
        return []

    if template_id == "login-api":
        url = f["url"].strip()
        endpoint = f["endpoint"].strip()
        email = f["email"].strip()
        env = f["password_env"].strip()
        if env.startswith("%{") and env.endswith("}"):
            env = env[2:-1]
        prefix = f"${{{varname}}}=    " if varname else ""
        return [f"{prefix}Login Ke API    {url}    {endpoint}    {email}    ${{{env}}}"]

    if template_id == "kirim-data":
        url = f["url"].strip()
        method = f["method"].strip()
        endpoint = f["endpoint"].strip()
        data = (f.get("data_kv") or "").strip()
        prefix = f"${{{varname}}}=    " if varname else ""
        if method in ("POST", "PATCH"):
            pairs = [p.strip() for p in data.split(",") if p.strip()]
            return [
                "${payload}=    Create Dictionary    " + "    ".join(pairs),
                f"{prefix}Kirim Data Ke API    {url}    {endpoint}    ${{payload}}    {method}",
            ]
        return [f"{prefix}Kirim Data Ke API    {url}    {endpoint}    ${{None}}    {method}"]

    if template_id == "api-request":
        cfg = load_cfg(fields)
        if not is_lengkap(template_id, fields or {}):
            return []
        lines: list[str] = []
        params = [p for p in (cfg.get("params") or []) if str(p.get("k", "")).strip()]
        if params:
            cells = []
            for p in params:
                cells.append(resolve(str(p.get("k", ""))))
                cells.append(resolve(str(p.get("v", ""))))
            lines.append("${params}=    Create Dictionary    " + "    ".join(cells))
        headers = [h for h in (cfg.get("headers") or []) if str(h.get("k", "")).strip()]
        if headers:
            cells = []
            for h in headers:
                cells.append(resolve(str(h.get("k", ""))))
                cells.append(resolve(str(h.get("v", ""))))
            lines.append("${headers}=    Create Dictionary    " + "    ".join(cells))
        method = str(cfg.get("method", "GET") or "GET").upper()
        url = resolve(str(cfg.get("url", "")) + str(cfg.get("path", "")))
        timeout = str(cfg.get("timeout") or "10s").strip()
        auth = cfg.get("auth") or {}
        auth_type = str(auth.get("type", "none") or "none")
        call = [f"method={method}", f"url={url}", f"timeout={timeout}"]
        if params:
            call.append("params=${params}")
        if headers:
            call.append("headers=${headers}")
        call.append(f"auth={auth_type}")
        if auth_type == "token" and str(auth.get("token", "")).strip():
            call.append("auth_token=" + resolve(str(auth.get("token", ""))))
        elif auth_type == "basic":
            call.append("auth_user=" + resolve(str(auth.get("user", ""))))
            if str(auth.get("password", "")).strip():
                call.append("auth_password=" + resolve(str(auth.get("password", ""))))
        elif auth_type == "apikey":
            call.append("api_key_name=" + resolve(str(auth.get("key_name", ""))))
            if str(auth.get("key_value", "")).strip():
                call.append("api_key=" + resolve(str(auth.get("key_value", ""))))
        body = cfg.get("body") or {}
        btype = str(body.get("type", "none") or "none")
        call.append(f"body_type={btype}")
        if btype != "none" and str(body.get("text", "")).strip():
            call.append("body=" + resolve(str(body.get("text", ""))))
        rv = varname or "resp"
        prefix = f"${{{varname}}}=    " if varname else ""
        lines.append(prefix + "Kirim Permintaan API    " + "    ".join(call))
        for e in cfg.get("extract") or []:
            src = str(e.get("from", "")).strip()
            var = str(e.get("var", "")).strip()
            if src and var:
                lines.append(f"${{{var}}}=    Ambil Dari Respons    ${{{rv}}}    {src}")
        a = cfg.get("assert") or {}
        if str(a.get("status", "")).strip():
            lines.append(f"Should Be Equal As Integers    ${{{rv}}}[status]    {str(a.get('status')).strip()}")
        if str(a.get("contains", "")).strip():
            lines.append(f"Should Contain    ${{{rv}}}[body]    " + resolve(str(a.get("contains", ""))))
        return lines

    if template_id == "cek-database":
        return [
            f"Buka Database    {f['db_rel'].strip()}",
            f"${{{varname}}}=    Cek Nilai Di Database    {f['tabel'].strip()}    {f['kolom'].strip()}    {f['kunci'].strip()}",
        ]

    if template_id == "buka-halaman":
        browser = (f.get("browser") or "chromium").strip()
        return [
            f"New Browser    {browser}    headless=True",
            f"New Page    {f.get('base', '')}{f['path'].strip()}",
        ]

    if template_id == "cek-hasil":
        return [f"Should Be Equal    {f['nilai_a'].strip()}    {f['nilai_b'].strip()}"]

    if template_id == "keyword":
        keyword = f["keyword"].strip()
        assign = (f.get("assign") or "").strip()
        args = [a.strip() for a in (f.get("args_csv") or "").split(",") if a.strip()]
        prefix = f"{assign}    " if assign else ""
        return [f"{prefix}{keyword}" + ("    " + "    ".join(args) if args else "")]

    raise ValueError(f"Templat tidak dikenal: {template_id}")


def line_count(template_id: str) -> int:
    """Jumlah baris konten templat saat semua field terisi sesuai bentuk baku."""
    if template_id == "kirim-data":
        return 2  # bentuk baku dengan data; tanpa data 1 - ditangani parse
    if template_id in ("login-api", "buka-halaman", "cek-hasil", "keyword", "api-request"):
        return 1
    if template_id == "cek-database":
        return 3
    raise ValueError(template_id)


def field_def(template_id: str, key: str) -> dict | None:
    for f in (TEMPLATES.get(template_id) or {}).get("fields", []):
        if f.get("key") == key:
            return f
    return None


def env_only_keys(template_id: str) -> set[str]:
    """Field yang hanya boleh diisi variable Environment (bukan hasil langkah)."""
    return {
        f["key"]
        for f in (TEMPLATES.get(template_id) or {}).get("fields", [])
        if f.get("sumber") == "env"
    }


def infer_template(first_content_line: str) -> str | None:
    cells = [c.strip() for c in re.split(r"\s{2,}", first_content_line.strip()) if c.strip()]
    core = cells[1:] if (cells and cells[0].startswith("${") and cells[0].endswith("=")) else cells
    key = core[0] if core else ""
    reverse = {v: k for k, v in LINE_KEYWORD.items() if v}
    if key in reverse:
        return reverse[key]
    if "Create Dictionary" in first_content_line:
        return "kirim-data"
    return None


def parse_fields(template_id: str, lines: list[str], varmap: dict[int, str]) -> dict:
    """Baris konten (sudah tanpa prefix nonaktif) -> fields. varmap: var -> idx."""
    def chipify(value: str) -> str:
        for var, idx in varmap.items():
            if var and f"${{{var}}}" in value:
                value = value.replace(f"${{{var}}}", f"@chip:{idx}")
        return value

    def cells(line: str) -> list[str]:
        return [c.strip() for c in re.split(r"\s{2,}", line.strip()) if c.strip()]

    def buang_assign(c: list[str]) -> list[str]:
        if c and c[0].startswith("${") and c[0].endswith("="):
            return c[1:]
        return c

    if template_id == "login-api":
        c = buang_assign(cells(lines[0]))
        # c = [Login Ke API, url, endpoint, email, ${pw}]
        pw = c[4] if len(c) > 4 else ""
        pw_env = pw[2:-1] if pw.startswith("${") and pw.endswith("}") else pw
        return {"url": chipify(c[1]) if len(c) > 1 else "", "endpoint": c[2] if len(c) > 2 else "", "email": c[3] if len(c) > 3 else "", "password_env": pw_env}
    if template_id == "kirim-data":
        if lines[0].strip().startswith("${payload}="):
            pairs = cells(lines[0])[2:]
            data_kv = ", ".join(pairs)
            call = buang_assign(cells(lines[1]))
            url = chipify(call[1]) if len(call) > 1 else ""
            endpoint = chipify(call[2]) if len(call) > 2 else ""
            method = call[-1] if len(call) > 4 else "POST"
            return {"url": url, "method": method, "endpoint": endpoint, "data_kv": data_kv}
        call = buang_assign(cells(lines[0]))
        url = chipify(call[1]) if len(call) > 1 else ""
        endpoint = chipify(call[2]) if len(call) > 2 else ""
        return {"url": url, "method": call[-1] if len(call) > 4 else "DELETE", "endpoint": endpoint, "data_kv": ""}
    if template_id == "cek-database":
        db_rel = cells(lines[0])[1] if len(cells(lines[0])) > 1 else ""
        call_line = next((l for l in lines if "Cek Nilai Di Database" in l), lines[-1])
        c = buang_assign(cells(call_line))
        # c = [Cek Nilai Di Database, tabel, kolom, kunci]
        return {
            "db_rel": db_rel,
            "tabel": c[1] if len(c) > 1 else "",
            "kolom": c[2] if len(c) > 2 else "",
            "kunci": chipify(c[3]) if len(c) > 3 else "",
        }
    if template_id == "buka-halaman":
        c1 = cells(lines[0])
        c2 = cells(lines[1]) if len(lines) > 1 else []
        browser = c1[1] if len(c1) > 1 else "chromium"
        full = chipify(c2[1]) if len(c2) > 1 else ""
        # Item 1.7: JANGAN mengarang alamat dasar. Ambil hanya bila URL
        # benar-benar diawali referensi variabel (mis. ${alamat_server}/halo).
        base = ""
        path = full
        m = re.match(r"^(\$\{[A-Za-z0-9_]+\})", full)
        if m:
            base = chipify(m.group(1))
            path = full[len(m.group(1)) :]
        return {"base": base, "path": path, "browser": browser}
    if template_id == "cek-hasil":
        c = cells(lines[0])
        return {"nilai_a": chipify(c[1]) if len(c) > 1 else "", "nilai_b": chipify(c[2]) if len(c) > 2 else ""}
    if template_id == "keyword":
        c = cells(lines[0])
        assign = ""
        first = c[0] if c else ""
        if first.startswith("${") and first.endswith("="):
            assign = first[:-1]
            c = c[1:]
        keyword = c[0] if c else ""
        args_csv = ", ".join(c[1:])
        return {"keyword": keyword, "assign": assign, "args_csv": args_csv}
    return {}

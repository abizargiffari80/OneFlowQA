"""Test API studio tahap 1: round-trip via HTTP + operasi step.

Semua test bekerja pada salinan fixture di direktori sementara
(ONEFLOW_DATA_ROOT) - file asli tests/ tidak disentuh.
"""
from pathlib import Path
import os
import shutil
import tempfile

import pytest
from fastapi.testclient import TestClient

import robot_files

FIXTURE = """*** Settings ***
Documentation     Fixture studio tahap 1.
Library           Collections

*** Variables ***
${AWAL}           satu

*** Test Cases ***
Test Pertama
    [Documentation]    Test untuk round-trip studio.
    # Komentar pembuka
    Log    pesan awal
    Should Be Equal    ${AWAL}    satu

Test Kedua
    Log    halo
    Log    dunia
"""


@pytest.fixture()
def client():
    tmp = Path(tempfile.mkdtemp(prefix="studio-api-"))
    (tmp / "tests" / "demo").mkdir(parents=True)
    (tmp / "tests" / "demo" / "fixture.robot").write_text(FIXTURE, encoding="utf-8")
    (tmp / "env" / "examples").mkdir(parents=True)
    (tmp / "env" / "examples" / ".env.staging.local").write_text(
        "EXAMPLES_DEMO_PASSWORD=demo-pass-123\nEXAMPLES_JWT_SECRET=rahasia-demo\n",
        encoding="utf-8",
    )
    (tmp / "projects").mkdir(parents=True, exist_ok=True)
    (tmp / "projects" / "demo.yaml").write_text("project: demo\n", encoding="utf-8")
    old = os.environ.get("ONEFLOW_DATA_ROOT")
    os.environ["ONEFLOW_DATA_ROOT"] = str(tmp)
    import importlib

    importlib.reload(robot_files)
    from app import app as fastapp

    c = TestClient(fastapp)
    tok = c.get("/api/session").json()["token"]
    c.headers.update({"X-OneFlow-Session": tok})
    yield c, tmp
    if old is None:
        os.environ.pop("ONEFLOW_DATA_ROOT", None)
    else:
        os.environ["ONEFLOW_DATA_ROOT"] = old
    shutil.rmtree(tmp, ignore_errors=True)


def test_list_tests(client):
    c, _ = client
    r = c.get("/api/tests")
    assert r.status_code == 200
    ids = [t["id"] for t in r.json()]
    assert ids == ["demo/fixture.robot"]


def test_roundtrip_get_put_text_identik(client):
    c, tmp = client
    r = c.get("/api/tests/demo/fixture.robot")
    assert r.status_code == 200
    original = (tmp / "tests" / "demo" / "fixture.robot").read_bytes()
    text = r.json()["text"]
    p = c.put("/api/tests/demo/fixture.robot/text", json={"text": text})
    assert p.status_code == 200
    assert (tmp / "tests" / "demo" / "fixture.robot").read_bytes() == original


def test_model_menampilkan_kartu_dan_komentar(client):
    c, _ = client
    model = c.get("/api/tests/demo/fixture.robot").json()["model"]
    test1 = model["tests"][0]
    assert test1["name"] == "Test Pertama"
    kinds = [(s["kind"], s.get("keyword", s.get("text", ""))) for s in test1["steps"]]
    assert ("comment", "# Komentar pembuka") in kinds
    assert ("keyword", "Log") in kinds
    assert ("keyword", "Should Be Equal") in kinds
    log_step = next(s for s in test1["steps"] if s.get("keyword") == "Log")
    assert log_step["args"] == ["pesan awal"]


def test_move_step(client):
    c, tmp = client
    p = c.post(
        "/api/tests/demo/fixture.robot/steps/move",
        json={"test": "Test Kedua", "from_index": 1, "to_index": 0},
    )
    assert p.status_code == 200
    text = (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")
    halo = text.index("Log    halo")
    dunia = text.index("Log    dunia")
    assert dunia < halo  # setelah move: dunia pindah ke atas
    # Komentar & test lain tidak berubah
    assert "# Komentar pembuka" in text
    assert "Test Pertama" in text


def test_add_update_delete_step(client):
    c, tmp = client
    path = tmp / "tests" / "demo" / "fixture.robot"
    r = c.post(
        "/api/tests/demo/fixture.robot/steps/add",
        json={"test": "Test Kedua", "after_index": -1, "keyword": "Log", "args": ["tambahan"], "comment": "# catatan"},
    )
    assert r.status_code == 200
    assert "Log    tambahan    # catatan" in path.read_text(encoding="utf-8-sig")

    r = c.post(
        "/api/tests/demo/fixture.robot/steps/update",
        json={"test": "Test Kedua", "step_index": 2, "keyword": "Log", "args": ["diubah"], "comment": ""},
    )
    assert r.status_code == 200, f"respons update: {r.status_code} {r.text[:300]}"
    text = path.read_text(encoding="utf-8-sig")
    assert "Log    diubah" in text
    assert "Log    tambahan" not in text

    r = c.post(
        "/api/tests/demo/fixture.robot/steps/delete",
        json={"test": "Test Kedua", "step_index": 2},
    )
    assert r.status_code == 200
    assert "Log    diubah" not in path.read_text(encoding="utf-8-sig")


def test_simpan_teks_tidak_valid_ditolak(client):
    c, tmp = client
    # END tanpa FOR = error sintaks yang PASTI menghasilkan node Error
    # (terverifikasi: parser RF pemaaf utk FOR-tanpa-END dan header tak dikenal)
    p = c.put(
        "/api/tests/demo/fixture.robot/text",
        json={"text": "*** Test Cases ***\nTest Rusak\n    END\n"},
    )
    assert p.status_code == 422, f"respons: {p.status_code} {p.text[:300]}"
    # File asli tidak berubah
    assert "Test Rusak" not in (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")


def test_path_keluar_root_ditolak(client):
    c, _ = client
    r = c.get("/api/tests/../env/loader.py")
    assert r.status_code in (403, 404, 422)


def test_add_step_dengan_assign(client):
    c, tmp = client
    r = c.post(
        "/api/tests/demo/fixture.robot/steps/add",
        json={"test": "Test Kedua", "after_index": -1, "keyword": "Log", "args": ["pesan"], "assign": ["${hasil}"]},
    )
    assert r.status_code == 200
    text = (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")
    assert "${hasil}=    Log    pesan" in text


def test_keywords_catalog(client):
    c, _ = client
    r = c.get("/api/keywords/demo/fixture.robot")
    assert r.status_code == 200
    libs = {entry["library"]: entry for entry in r.json()}
    assert "BuiltIn" in libs
    builtin_names = [k["name"] for k in libs["BuiltIn"]["keywords"]]
    assert "Log" in builtin_names
    assert "Should Be Equal" in builtin_names


def test_sesi_wajib_tanpa_header(client):
    from fastapi.testclient import TestClient

    from app import app as fastapp

    c2 = TestClient(fastapp)
    r = c2.get("/api/tests")
    assert r.status_code == 401
    s = c2.get("/api/session")
    assert s.status_code == 200


def test_env_keys_hanya_nama(client):
    c, tmp = client
    r = c.get("/api/env-keys/examples")
    assert r.status_code == 200
    keys = r.json()
    assert "EXAMPLES_DEMO_PASSWORD" in keys
    body = r.text
    assert "demo-pass-123" not in body  # nilai tidak pernah dikirim


def test_kartu_login_parse_balik_dan_env_ref(client):
    c, tmp = client
    r = c.post(
        "/api/tests/demo/fixture.robot/kartu",
        json={
            "test": "Test Pertama",
            "after_item": -1,
            "template": "login-api",
            "fields": {
                "url": "http://127.0.0.1:8765",
                "endpoint": "/auth/login",
                "email": "demo@oneflow.local",
                "password_env": "EXAMPLES_DEMO_PASSWORD",
            },
        },
    )
    assert r.status_code == 200
    items = c.get("/api/tests/demo/fixture.robot?test=Test%20Pertama").json()["items"]
    cards = [i for i in items if i["kind"] == "card"]
    assert cards and cards[0]["template"] == "login-api"
    assert cards[0]["fields"]["url"] == "http://127.0.0.1:8765"
    assert cards[0]["produce_var"] == "token"
    text = (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")
    assert "Login Ke API" in text
    assert "${EXAMPLES_DEMO_PASSWORD}" in text
    assert "demo-pass-123" not in text  # password tidak masuk file


def test_kartu_chip_antar_langkah(client):
    c, tmp = client
    r = c.post(
        "/api/tests/demo/fixture.robot/kartu",
        json={
            "test": "Test Pertama",
            "after_item": -1,
            "template": "login-api",
            "fields": {"url": "http://127.0.0.1:8765", "endpoint": "/auth/login", "email": "demo@oneflow.local", "password_env": "EXAMPLES_DEMO_PASSWORD"},
        },
    )
    assert r.status_code == 200
    r = c.post(
        "/api/tests/demo/fixture.robot/kartu",
        json={
            "test": "Test Pertama",
            "after_item": -1,
            "template": "kirim-data",
            "fields": {"url": "${EXAMPLES_API_URL}", "method": "POST", "endpoint": "/orders", "data_kv": "product=Buku, quantity=1"},
        },
    )
    assert r.status_code == 200
    r = c.post(
        "/api/tests/demo/fixture.robot/kartu",
        json={
            "test": "Test Pertama",
            "after_item": -1,
            "template": "cek-database",
            "fields": {"db_rel": "examples/appdata/demo.db", "tabel": "orders", "kolom": "status", "kunci": "@chip:5"},
        },
    )
    assert r.status_code == 200
    text = (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")
    assert "Create Dictionary    product=Buku    quantity=1" in text
    assert "Kirim Data Ke API" in text
    assert "Cek Nilai Di Database    orders    status    ${order_id}" in text  # chip -> variabel kirim
    items = c.get("/api/tests/demo/fixture.robot?test=Test%20Pertama").json()["items"]
    cards = [i for i in items if i["kind"] == "card"]
    assert [k["template"] for k in cards] == ["login-api", "kirim-data", "cek-database"]
    assert cards[2]["fields"]["kunci"] == "@chip:5"  # parse-balik chip


def test_kartu_update_field_ekspansi_ulang(client):
    c, tmp = client
    c.post(
        "/api/tests/demo/fixture.robot/kartu",
        json={
            "test": "Test Pertama",
            "after_item": -1,
            "template": "login-api",
            "fields": {"url": "http://127.0.0.1:8765", "endpoint": "/auth/login", "email": "demo@oneflow.local", "password_env": "EXAMPLES_DEMO_PASSWORD"},
        },
    )
    items = c.get("/api/tests/demo/fixture.robot?test=Test%20Pertama").json()["items"]
    idx = next(i for i, it in enumerate(items) if it["kind"] == "card")
    sha = c.get("/api/tests/demo/fixture.robot?test=Test%20Pertama").json()["sha256"]
    r = c.post(
        "/api/tests/demo/fixture.robot/kartu/fields",
        json={"test": "Test Pertama", "item": idx, "fields": {"url": "http://127.0.0.1:9999", "endpoint": "/auth/login", "email": "demo@oneflow.local", "password_env": "EXAMPLES_DEMO_PASSWORD"}, "base_hash": sha},
    )
    assert r.status_code == 200
    text = (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")
    assert "http://127.0.0.1:9999" in text


def test_konflik_hash_dan_timpa(client):
    c, tmp = client
    sha1 = c.get("/api/tests/demo/fixture.robot?test=Test%20Pertama").json()["sha256"]
    # file berubah DI LUAR studio (tulis langsung)
    (tmp / "tests" / "demo" / "fixture.robot").write_text(FIXTURE + "\n# ubahan luar\n", encoding="utf-8")
    r = c.put("/api/tests/demo/fixture.robot/text", json={"text": FIXTURE, "base_hash": sha1})
    assert r.status_code == 409
    r = c.put("/api/tests/demo/fixture.robot/text", json={"text": FIXTURE, "base_hash": sha1, "force": True})
    assert r.status_code == 200
    r = c.put("/api/tests/demo/fixture.robot/text", json={"text": FIXTURE, "base_hash": sha1, "force": True})
    assert r.status_code == 200


def test_buat_file_dari_template(client):
    c, tmp = client
    r = c.post("/api/tests/create", json={"id": "demo/baru.robot", "template": "test-api"})
    assert r.status_code == 200
    text = (tmp / "tests" / "demo" / "baru.robot").read_text(encoding="utf-8-sig")
    # F0#2 + A1: template membuat kartu KOSONG dengan draf, bukan nilai contoh
    assert "# draf: " in text
    assert "Login Ke API" not in text
    assert "# draf: " in text  # A1: kartu kosong menyimpan draf, bukan hilang
    assert "SecretStore.py" in text
    assert "env/loader.py" in text
    r = c.post("/api/tests/create", json={"id": "demo/baru.robot", "template": "kosong"})
    assert r.status_code == 422  # sudah ada


def test_kartu_belum_lengkap_ditulis_placeholder(client):
    """F0: kartu baru boleh kosong -> ditulis sebagai blok komentar aman, file tetap valid."""
    c, tmp = client

    def add(template, fields):
        return c.post(
            "/api/tests/demo/fixture.robot/kartu",
            json={"test": "Test Kedua", "after_item": -1, "template": template, "fields": fields},
        )

    # login kosong (belum lengkap) -> 200, simpan draf
    r = add("login-api", {})
    assert r.status_code == 200, r.text
    text = (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")
    assert "# draf: " in text
    assert "Login Ke API" not in text  # tidak ada baris nyata sampai lengkap
    assert "%{}" not in text

    # A1: nilai setengah jadi TERSIMPAN di draf & kembali saat dibaca
    items = c.get("/api/tests/demo/fixture.robot?test=Test%20Kedua").json()["items"]
    idx = next(i for i, it in enumerate(items) if it.get("template") == "login-api")
    r = c.post(
        "/api/tests/demo/fixture.robot/kartu/fields",
        json={"test": "Test Kedua", "item": idx, "fields": {"url": "http://127.0.0.1:9999", "endpoint": ""}},
    )
    assert r.status_code == 200, r.text
    items = c.get("/api/tests/demo/fixture.robot?test=Test%20Kedua").json()["items"]
    login = next(it for it in items if it.get("template") == "login-api")
    assert login["fields"].get("url") == "http://127.0.0.1:9999"  # tidak hilang

    # chip tak bisa diselesaikan tetap DITOLAK (error nyata)
    r = add("cek-hasil", {"nilai_a": "@chip:99", "nilai_b": "CREATED"})
    assert r.status_code == 422, r.text
    assert "@chip:99" not in (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")

    # lengkapi login -> baris nyata muncul
    items = c.get("/api/tests/demo/fixture.robot?test=Test%20Kedua").json()["items"]
    idx = next(i for i, it in enumerate(items) if it.get("template") == "login-api")
    r = c.post(
        "/api/tests/demo/fixture.robot/kartu/fields",
        json={"test": "Test Kedua", "item": idx, "fields": {"url": "http://x", "endpoint": "/l", "email": "a@b", "password_env": "EXAMPLES_DEMO_PASSWORD"}},
    )
    assert r.status_code == 200, r.text
    text = (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")
    assert "Login Ke API" in text
    assert "# belum lengkap: login-api" not in text


def test_kirim_data_delete_tanpa_body(client):
    c, tmp = client
    c.post(
        "/api/tests/demo/fixture.robot/kartu",
        json={"test": "Test Kedua", "after_item": -1, "template": "login-api", "fields": {"url": "http://x", "endpoint": "/l", "email": "a@b", "password_env": "EXAMPLES_DEMO_PASSWORD"}},
    )
    r = c.post(
        "/api/tests/demo/fixture.robot/kartu",
        json={"test": "Test Kedua", "after_item": -1, "template": "kirim-data", "fields": {"url": "${EXAMPLES_API_URL}", "method": "DELETE", "endpoint": "/orders/1", "data_kv": ""}},
    )
    assert r.status_code == 200, r.text
    text = (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")
    assert "Kirim Data Ke API    ${EXAMPLES_API_URL}    /orders/1    ${None}    DELETE" in text


def test_baris_punya_nama_argumen_dan_bisa_diubah(client):
    c, tmp = client
    data = c.get("/api/tests/demo/fixture.robot?test=Test%20Pertama").json()
    rows = [it for it in data["items"] if it["kind"] == "row"]
    assert rows, "tidak ada baris keyword"
    log_row = next((r for r in rows if r.get("keyword") == "Log"), None)
    assert log_row is not None
    # nama argumen Log dari Libdoc = ['message', 'level']
    assert log_row["arg_names"][:1] == ["message"]
    # ubah baris
    idx = next(i for i, it in enumerate(data["items"]) if it is log_row or it.get("keyword") == "Log")
    r = c.post(
        "/api/tests/demo/fixture.robot/row/update",
        json={"test": "Test Pertama", "item": idx, "keyword": "Log", "args": ["pesan-baru"], "comment": ""},
    )
    assert r.status_code == 200, r.text
    text = (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")
    assert "Log    pesan-baru" in text


def test_environment_simpan_dan_secret_tidak_dikembalikan(client):
    c, tmp = client
    r = c.put(
        "/api/environments/demo",
        json={
            "active": "Dev",
            "environments": [
                {
                    "name": "Dev",
                    "warning": False,
                    "variables": [
                        {"name": "a", "value": "x", "type": "default"},
                        {"name": "p", "value": "rahasia123", "type": "secret"},
                    ],
                    "database": {"type": "sqlite", "database": "a.db"},
                }
            ],
        },
    )
    assert r.status_code == 200, r.text
    d = c.get("/api/environments/demo").json()
    assert d["active"] == "Dev"
    secret = next(v for v in d["environments"][0]["variables"] if v["type"] == "secret")
    assert secret["value"] == ""  # nilai rahasia tidak pernah dikembalikan
    envfile = tmp / "env" / "demo" / ".env.dev.local"
    assert envfile.exists() and "p=rahasia123" in envfile.read_text(encoding="utf-8-sig")
    # nilai non-rahasia tersimpan di yaml
    assert "x" not in envfile.read_text(encoding="utf-8-sig")


def test_kolom_env_tidak_diisi_hasil_langkah(client):
    """Item 1.7: kolom khusus Environment (Alamat dasar/login URL) tidak boleh
    berisi hasil langkah; dibersihkan saat dibaca; parse tidak mengarang alamat."""
    c, tmp = client
    path = tmp / "tests" / "demo" / "fixture.robot"
    # 1) draf lama berisi hasil langkah (@chip:1) -> dibaca sebagai kosong
    path.write_text(
        "*** Test Cases ***\n"
        "Test Buka\n"
        "    # kartu: buka-halaman\n"
        '    # draf: {"base":"@chip:1","path":"","browser":""}\n',
        encoding="utf-8",
    )
    items = c.get("/api/tests/demo/fixture.robot?test=Test%20Buka").json()["items"]
    card = next(i for i in items if i.get("template") == "buka-halaman")
    assert card["fields"]["base"] == ""  # dibersihkan, kolom kosong sampai dipilih

    # 2) kartu lengkap dengan URL literal: parse-balik tidak boleh mengarang alamat
    path.write_text(
        "*** Test Cases ***\n"
        "Test Buka\n"
        "    # kartu: buka-halaman\n"
        "    New Browser    chromium    headless=True\n"
        "    New Page    /halo\n",
        encoding="utf-8",
    )
    items = c.get("/api/tests/demo/fixture.robot?test=Test%20Buka").json()["items"]
    card = next(i for i in items if i.get("template") == "buka-halaman")
    assert card["fields"]["base"] == ""
    assert card["fields"]["path"] == "/halo"


def test_template_menandai_kolom_env(client):
    """Item 1.7: template menandai kolom alamat/email sebagai sumber 'env'."""
    c, _ = client
    t = c.get("/api/templates").json()["templates"]

    def sumber(tid: str, key: str):
        return next(f for f in t[tid]["fields"] if f["key"] == key).get("sumber")

    assert sumber("buka-halaman", "base") == "env"
    assert sumber("login-api", "url") == "env"
    assert sumber("login-api", "email") == "env"
    # path tetap boleh memakai hasil langkah
    assert sumber("buka-halaman", "path") is None


def test_api_request_kartu_roundtrip(client):
    """A4: kartu 'Kirim permintaan API' -> .robot valid + parse-balik lossless."""
    import json

    c, tmp = client
    # login dulu supaya ada langkah penghasil token (@chip:1)
    r = c.post(
        "/api/tests/demo/fixture.robot/kartu",
        json={"test": "Test Kedua", "after_item": -1, "template": "login-api", "fields": {"url": "http://x", "endpoint": "/l", "email": "a@b", "password_env": "EXAMPLES_DEMO_PASSWORD"}},
    )
    assert r.status_code == 200, r.text
    cfg = {
        "method": "POST",
        "url": "@cfg:alamat_server",
        "path": "/orders",
        "timeout": "15s",
        "params": [{"k": "q", "v": "@cfg:email_uji"}],
        "headers": [{"k": "X-Trace", "v": "abc"}],
        "auth": {"type": "token", "token": "@chip:3"},
        "body": {"type": "json", "text": '{"product":"Buku"}'},
        "extract": [{"from": "json.data.id", "var": "order_id"}],
        "assert": {"status": "201", "contains": "CREATED"},
    }
    r = c.post(
        "/api/tests/demo/fixture.robot/kartu",
        json={"test": "Test Kedua", "after_item": -1, "template": "api-request", "fields": {"cfg": json.dumps(cfg)}},
    )
    assert r.status_code == 200, r.text
    text = (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")
    assert "Kirim Permintaan API" in text
    assert "${resp}=    Kirim Permintaan API" in text
    assert "Create Dictionary    q    ${email_uji}" in text
    assert "auth_token=${token}" in text
    assert "${order_id}=    Ambil Dari Respons    ${resp}    json.data.id" in text
    assert "Should Be Equal As Integers    ${resp}[status]    201" in text
    assert "resources/api_client.py" in text
    # parse-balik lossless: cfg kembali identik
    items = c.get("/api/tests/demo/fixture.robot?test=Test%20Kedua").json()["items"]
    card = next(i for i in items if i.get("template") == "api-request")
    assert json.loads(card["fields"]["cfg"]) == cfg
    assert card["perlu_diisi"] is False


def test_api_request_belum_lengkap_simpan_draf(client):
    import json

    c, tmp = client
    r = c.post(
        "/api/tests/demo/fixture.robot/kartu",
        json={"test": "Test Kedua", "after_item": -1, "template": "api-request", "fields": {"cfg": json.dumps({"method": "GET", "url": ""})}},
    )
    assert r.status_code == 200, r.text
    text = (tmp / "tests" / "demo" / "fixture.robot").read_text(encoding="utf-8-sig")
    assert "Kirim Permintaan API" not in text  # belum lengkap: hanya draf
    assert "# draf:" in text
    items = c.get("/api/tests/demo/fixture.robot?test=Test%20Kedua").json()["items"]
    card = next(i for i in items if i.get("template") == "api-request")
    assert json.loads(card["fields"]["cfg"])["method"] == "GET"
    assert card["perlu_diisi"] is True


def test_nama_argumen_libdoc(client):
    """Item B3: nama argumen asli dari Libdoc, bukan arg1/arg2/items."""
    c, _ = client
    data = c.get("/api/tests/demo/fixture.robot?test=Test%20Pertama").json()
    row = next(r for r in data["items"] if r.get("keyword") == "Should Be Equal")
    assert row["arg_names"][:2] == ["first", "second"]
    assert not any(a.lower().startswith("arg") for a in row["arg_names"])
    # varargs (**items) -> 'Nilai N', bukan 'items'/'argN'
    c.post("/api/tests/demo/fixture.robot/steps/add", json={"test": "Test Kedua", "after_index": -1, "keyword": "Create Dictionary", "args": ["a=1", "b=2"]})
    data = c.get("/api/tests/demo/fixture.robot?test=Test%20Kedua").json()
    cd = next(r for r in data["items"] if r.get("keyword") == "Create Dictionary")
    assert cd["arg_names"] == ["Nilai 1", "Nilai 2"]


def test_resolve_tampilan_kurung_kurawal():
    """Item B2: `{{nama}}` dari panel -> `${nama}` di file; @chip/@cfg tetap didukung."""
    import kartu

    assert kartu.resolve_value("{{alamat_server}}/orders", {}, {}) == "${alamat_server}/orders"
    assert kartu.resolve_value("@chip:1/x", {1: "token"}, {}) == "${token}/x"
    assert kartu.resolve_value("@cfg:email_uji", {}, {}) == "${email_uji}"


def test_projects_dan_tree(client):
    c, _ = client
    info = c.get("/api/projects").json()
    names = [p["name"] for p in info["projects"]]
    assert "demo" in names
    tree = c.get("/api/tree/demo").json()

    suites = []

    def collect(nodes):
        for n in nodes:
            if n["kind"] == "suite":
                suites.append(n)
            else:
                collect(n.get("children", []))

    collect(tree["nodes"])
    fix = next(s for s in suites if s["name"] == "fixture.robot")
    assert [t["name"] for t in fix["tests"]] == ["Test Pertama", "Test Kedua"]
    # aktif bisa diganti
    r = c.post("/api/projects/active", json={"project": "demo"})
    assert r.status_code == 200 and r.json()["active"] == "demo"


def test_explorer_crud_folder_suite_testcase(client):
    c, tmp = client
    r = c.post("/api/explorer/op", json={"project": "demo", "op": "mkdir", "rel": "demo/sub"})
    assert r.status_code == 200, r.text
    r = c.post("/api/explorer/op", json={"project": "demo", "op": "create_suite", "rel": "demo/sub/baru", "test_name": "Uji X"})
    assert r.status_code == 200, r.text
    baru = tmp / "tests" / "demo" / "sub" / "baru.robot"
    assert baru.exists() and "Uji X" in baru.read_text(encoding="utf-8-sig")
    # tambah test case
    r = c.post("/api/explorer/op", json={"project": "demo", "op": "tc_add", "rel": "demo/sub/baru.robot", "test_name": "Uji Y"})
    assert r.status_code == 200, r.text
    assert "Uji Y" in baru.read_text(encoding="utf-8-sig")
    # rename test case
    r = c.post("/api/explorer/op", json={"project": "demo", "op": "tc_rename", "rel": "demo/sub/baru.robot", "test": "Uji Y", "new_name": "Uji Z"})
    assert r.status_code == 200, r.text
    assert "Uji Z" in baru.read_text(encoding="utf-8-sig")
    # rename suite
    r = c.post("/api/explorer/op", json={"project": "demo", "op": "rename", "rel": "demo/sub/baru.robot", "new_name": "baru2.robot"})
    assert r.status_code == 200, r.text
    assert (tmp / "tests" / "demo" / "sub" / "baru2.robot").exists()
    # duplikat suite
    r = c.post("/api/explorer/op", json={"project": "demo", "op": "duplicate", "rel": "demo/sub/baru2.robot"})
    assert r.status_code == 200, r.text
    assert (tmp / "tests" / "demo" / "sub" / "baru2 copy.robot").exists()
    # tolak keluar folder project
    r = c.post("/api/explorer/op", json={"project": "demo", "op": "mkdir", "rel": "examples/xx"})
    assert r.status_code == 422
    # hapus folder (konfirmasi di UI)
    r = c.post("/api/explorer/op", json={"project": "demo", "op": "delete", "rel": "demo/sub"})
    assert r.status_code == 200 and not (tmp / "tests" / "demo" / "sub").exists()


def test_move_suite_memperbaiki_import_relatif(client):
    c, tmp = client
    c.post("/api/explorer/op", json={"project": "demo", "op": "mkdir", "rel": "demo/deep/er"})
    c.post("/api/explorer/op", json={"project": "demo", "op": "create_suite", "rel": "demo/deep/er/s.robot"})
    p = tmp / "tests" / "demo" / "deep" / "er" / "s.robot"
    assert "../../../resources/kartu.resource" in p.read_text(encoding="utf-8-sig")
    r = c.post("/api/explorer/op", json={"project": "demo", "op": "move", "rel": "demo/deep/er/s.robot", "dest": "demo"})
    assert r.status_code == 200, r.text
    moved = tmp / "tests" / "demo" / "s.robot"
    assert moved.exists()
    txt = moved.read_text(encoding="utf-8-sig")
    assert "../resources/kartu.resource" in txt
    assert "../../../resources" not in txt


def test_eol_bom_dipertahankan_oleh_operasi(client):
    import robot_files as rf_mod

    c, tmp = client
    path = tmp / "tests" / "crlf.robot"
    data = FIXTURE.replace("\n", "\r\n").encode("utf-8-sig")
    path.write_bytes(data)
    print("root server:", rf_mod.data_root(), "| file ada:", path.exists(), "| target:", rf_mod.tests_dir() / "crlf.robot")
    r = c.post(
        "/api/tests/crlf.robot/steps/move",
        json={"test": "Test Kedua", "from_index": 1, "to_index": 0},
    )
    assert r.status_code == 200, f"respons: {r.status_code} {r.text[:300]}"
    after = path.read_bytes()
    assert after.startswith(b"\xef\xbb\xbf")  # BOM asli
    assert b"\r\n" in after and after.count(b"\r\n") >= data.count(b"\r\n")  # CRLF asli

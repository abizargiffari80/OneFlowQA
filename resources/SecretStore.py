"""Keyword generik OneFlow: API + penyimpanan secret tanpa jejak di log.

Project-agnostic — tidak ada endpoint/field khusus aplikasi di sini.
Prinsip:
  - Token dan secret lain disimpan di memori kelas (satu proses run),
    dirujuk lewat alias — TIDAK dikembalikan sebagai nilai yang di-log.
  - Body request/response TIDAK pernah di-log; hanya status.
  - Exception jaringan dibungkus agar URL/nilai tidak bocor di pesan error.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import requests
from robot.api import logger
from robot.api.deco import keyword
from robot.api.types import Secret

_UNSET = object()


def _load_redaction_module():
    """Muat (atau pakai yang sudah ada) modul listener redaksi satu folder."""
    name = "oneflow_redaction_runtime"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).resolve().parent / "redaction_listener.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sys.modules[name] = module
    return module


def _unwrap(value) -> str:
    if isinstance(value, Secret):
        return value.value
    return str(value)


def _register_runtime_secret(value: str) -> None:
    """Daftarkan token runtime ke listener redaksi (jika ada), agar nilai
    mentah + varian URL-encoded ikut disamarkan di log."""
    try:
        _load_redaction_module().register_runtime_secret(value)
    except Exception:  # listener opsional — kegagalan tidak boleh menggagalkan test
        pass


try:
    # Listener redaksi menempel pada library ini: SETIAP suite yang mengimpor
    # SecretStore otomatis mendapat redaksi aktif (tahap 0.5 #4).
    _REDACTION = _load_redaction_module()
except Exception:
    _REDACTION = None


class SecretStore:
    ROBOT_LIBRARY_SCOPE = "GLOBAL"
    ROBOT_LIBRARY_LISTENER = _REDACTION.RedactListener() if _REDACTION else []

    _auth_config: dict = {"style": "bearer", "header": "Authorization", "query_param": "token"}

    @keyword
    def atur_auth(self, style: str = "bearer", header: str = "Authorization", query_param: str = "token") -> None:
        """Konfigurasi cara token dikirim: bearer / header kustom / query param.

        style=bearer -> header `<header>: Bearer <token>` (default Authorization)
        style=header -> header `<header>: <token>` tanpa prefix
        style=query  -> query string `?<query_param>=<token>`
        """
        if style not in ("bearer", "header", "query"):
            raise AssertionError(f"Auth style tidak dikenal: {style} (bearer/header/query)")
        SecretStore._auth_config = {"style": style, "header": header, "query_param": query_param}

    _store: dict[str, str] = {}  # class-level: dibagi antar instance import

    @keyword
    def simpan_secret(self, alias: str, value) -> None:
        """Simpan nilai rahasia di memori library, dirujuk lewat alias."""
        plain = _unwrap(value)
        self._store[alias] = plain
        _register_runtime_secret(plain)

    @keyword
    def ambil_secret(self, alias: str) -> str:
        """Ambil nilai rahasia. PEMAKAIAN DIHARUSKAN langsung dipakai, tidak di-log.

        Nilai yang dikembalikan akan tersamarkan oleh listener redaksi bila
        masuk pesan log — tapi jangan mengandalkan itu untuk Log manual.
        """
        if alias not in self._store:
            raise AssertionError(f"Secret '{alias}' belum disimpan (Simpan Secret dulu)")
        return self._store[alias]

    @keyword
    def hapus_semua_secret(self) -> None:
        """Bersihkan memori secret (dipakai di teardown)."""
        self._store.clear()

    @keyword
    def tunggu_app_siap(self, base_url: str, path: str = "/health", tries: int = 15) -> None:
        """Poll endpoint health sampai merespons 200 (app contoh harus sudah jalan)."""
        import time

        url = f"{base_url.rstrip('/')}{path}"
        last = ""
        for _ in range(tries):
            try:
                resp = requests.get(url, timeout=3)
                if resp.status_code == 200:
                    logger.info("App contoh siap")
                    return
                last = f"HTTP {resp.status_code}"
            except requests.RequestException as err:
                last = type(err).__name__
            time.sleep(2)
        raise AssertionError(
            f"App contoh tidak siap ({last}). Jalankan: powershell -File examples\\start_app.ps1"
        )

    @staticmethod
    def _pick_path(body: dict, dotted: str):
        """Ambil nilai dari dict berdasar path bertitik, mis. 'data.token'."""
        current = body
        for part in dotted.split("."):
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        return current

    @keyword
    def login_api_dan_simpan_token(
        self,
        base_url: str,
        path: str,
        email: str,
        password,
        alias: str = "token",
        mode: str | None = None,
        token_location: str | None = None,
    ) -> None:
        """Login API; token disimpan internal di bawah `alias`.

        Lokasi token dalam respons dikonfigurasi lewat `token_location`
        (JSON-path bertitik, mis. 'data.token' atau 'result.token');
        default 'data.token'. Body request/response tidak di-log.
        """
        payload: dict = {"email": email, "password": _unwrap(password)}
        if mode:
            payload["mode"] = mode
        url = f"{base_url.rstrip('/')}{path}"
        try:
            resp = requests.post(url, json=payload, timeout=15)
        except requests.RequestException as err:
            raise AssertionError(f"Login API gagal terhubung: {type(err).__name__}") from None
        if resp.status_code != 200:
            raise AssertionError(f"Login API gagal: HTTP {resp.status_code} (body tidak di-log)")
        body = resp.json()
        token = self._pick_path(body, token_location or "data.token")
        if not body.get("succeeded") or not token:
            raise AssertionError(
                f"Login API HTTP 200 tetapi token tidak ditemukan di lokasi "
                f"'{token_location or 'data.token'}'"
            )
        self._store[alias] = str(token)
        _register_runtime_secret(str(token))
        logger.info(f"Login API berhasil; token disimpan internal (alias '{alias}')")

    def _authorized_request(self, method: str, base_url: str, path: str, alias: str, body=None):
        if alias not in self._store:
            raise AssertionError(f"Token '{alias}' belum ada — login dulu")
        cfg = SecretStore._auth_config
        url = f"{base_url.rstrip('/')}{path}"
        headers: dict = {}
        params: dict = {}
        token = self._store[alias]
        if cfg["style"] == "bearer":
            headers[cfg["header"]] = f"Bearer {token}"
        elif cfg["style"] == "header":
            headers[cfg["header"]] = token
        else:
            params[cfg["query_param"]] = token
        try:
            return requests.request(method, url, json=body, headers=headers, params=params, timeout=15)
        except requests.RequestException as err:
            raise AssertionError(f"Request gagal terhubung: {type(err).__name__}") from None

    @keyword
    def request_json_dengan_token(
        self,
        method: str,
        base_url: str,
        path: str,
        body: dict | None = None,
        alias: str = "token",
        expected_status: int = 200,
    ) -> dict:
        """Request JSON dengan method apa pun (GET/POST/PUT/PATCH/DELETE/...)
        memakai konfigurasi auth dari `Atur Auth`. Mengembalikan {status_code, json}."""
        method = method.upper()
        if method not in ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"):
            raise AssertionError(f"HTTP method tidak dikenal: {method}")
        resp = self._authorized_request(method, base_url, path, alias, body)
        if resp.status_code != expected_status:
            raise AssertionError(
                f"{method} {path}: HTTP {resp.status_code}, diharapkan {expected_status} (body tidak di-log)"
            )
        parsed = resp.json() if resp.content else {}
        return {"status_code": resp.status_code, "json": parsed}

    @keyword
    def post_json_dengan_token(
        self, base_url: str, path: str, body: dict | None = None, alias: str = "token", expected_status: int = 201
    ) -> dict:
        """POST JSON dengan Bearer token. Mengembalikan {status_code, json}."""
        resp = self._authorized_request("POST", base_url, path, alias, body)
        if resp.status_code != expected_status:
            raise AssertionError(
                f"POST {path}: HTTP {resp.status_code}, diharapkan {expected_status} (body tidak di-log)"
            )
        parsed = resp.json() if resp.content else {}
        return {"status_code": resp.status_code, "json": parsed}

    @keyword
    def get_json_dengan_token(
        self, base_url: str, path: str, alias: str = "token", expected_status: int = 200
    ) -> dict:
        """GET JSON dengan Bearer token. Mengembalikan {status_code, json}."""
        resp = self._authorized_request("GET", base_url, path, alias)
        if resp.status_code != expected_status:
            raise AssertionError(
                f"GET {path}: HTTP {resp.status_code}, diharapkan {expected_status} (body tidak di-log)"
            )
        parsed = resp.json() if resp.content else {}
        return {"status_code": resp.status_code, "json": parsed}

    @keyword
    def get_json_publik(self, base_url: str, path: str, expected_status: int = 200) -> dict:
        """GET JSON publik (tanpa auth). Hati-hati: respons bisa berisi secret
        bila path memang menampilkannya — gunakan hanya untuk uji redaksi."""
        url = f"{base_url.rstrip('/')}{path}"
        try:
            resp = requests.get(url, timeout=15)
        except requests.RequestException as err:
            raise AssertionError(f"GET gagal terhubung: {type(err).__name__}") from None
        if resp.status_code != expected_status:
            raise AssertionError(f"GET {path}: HTTP {resp.status_code}, diharapkan {expected_status}")
        return {"status_code": resp.status_code, "json": resp.json() if resp.content else {}}

    @keyword
    def log_respons_dengan_sengaja(self, response: dict, level: str = "INFO") -> None:
        """Keyword UJI NEGATIF: sengaja menulis isi respons ke log.

        Dipakai hanya oleh suite probe untuk membuktikan listener/checker bekerja.
        """
        logger.write(str(response), level)

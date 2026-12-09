"""Listener Robot Framework OneFlow QA: menyamarkan secret di semua pesan log.

Cara aktif (untuk `robot` langsung):
  - tests/<project>/__init__.robot dan tests/__init__.robot memuat
    SecretStore.py yang membawa listener ini sebagai ROBOT_LIBRARY_LISTENER.
  - Untuk run di luar pola itu: --listener resources/redaction_listener.py
  - Terverifikasi: RF 7.5.1 TIDAK mendukung robot.toml, dan 'Import Listener'
    bukan keyword BuiltIn.

Mekanisme:
  - Listener API v3: log_message dipanggil untuk SETIAP pesan sebelum
    ditulis ke output.xml dan log.html.
  - Nilai secret dibaca dari SEMUA env/<project>/.env.<env>.local untuk kunci
    bertanda PASSWORD / TOKEN / SECRET / API_KEY.
  - Kunci ber-CANARY sengaja TIDAK disamarkan (untuk uji negatif checker).
  - Selain nilai mentah, varian URL-encoded (quote & quote_plus) ikut
    disamarkan. Catatan: JWT bersifat URL-safe, varian encoded-nya identik.
  - Pola JWT (header.payload.signature base64url) ikut disamarkan.
  - register_runtime_secret() mendaftarkan secret yang lahir saat run
    (dipanggil SecretStore saat login).
  - Dedupe: instance kedua menonaktifkan diri (import berulang tidak
    menggandakan kerja).
"""
from pathlib import Path
import re
from urllib.parse import quote, quote_plus

SECRET_KEY_MARKERS = ("PASSWORD", "TOKEN", "SECRET", "API_KEY")
JWT_PATTERN = re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
ROOT = Path(__file__).resolve().parents[1]


def _read_env_file(env_file: Path) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    if not env_file.exists():
        return pairs
    for raw in env_file.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip().upper().lstrip("\ufeff")
        value = value.strip()
        if value:
            pairs.append((key, value))
    return pairs


def _collect_secrets() -> list[tuple[str, str]]:
    """Semua nilai secret dari seluruh env/<project>/.env.<env>.local."""
    pairs: list[tuple[str, str]] = []
    env_root = ROOT / "env"
    if not env_root.exists():
        return pairs
    for project_dir in sorted(env_root.iterdir()):
        if not project_dir.is_dir():
            continue
        for env_file in sorted(project_dir.glob(".env.*.local")):
            pairs.extend(_read_env_file(env_file))
    return pairs


class RedactListener:
    ROBOT_LISTENER_API_VERSION = 3

    _registered = False  # class-level: dedupe antar import berulang
    _active: list["RedactListener"] = []

    def __init__(self):
        self._enabled = not RedactListener._registered
        RedactListener._registered = True
        self._variants: list[tuple[str, list[str]]] = []
        for key, value in _collect_secrets():
            if "CANARY" in key:
                continue  # canary tidak disamarkan - untuk uji negatif checker
            self._add_value(key, value)
        if self._enabled:
            RedactListener._active.append(self)
            names = ", ".join(key for key, _ in self._variants)
            print(f"[OneFlow redaction] aktif untuk {len(self._variants)} kunci: {names}")

    def _add_value(self, key: str, value: str) -> None:
        variants = {value}
        if len(value) >= 4:
            try:
                variants.add(quote(value, safe=""))
                variants.add(quote_plus(value))
            except Exception:  # pragma: no cover - karakter aneh pun diabaikan
                pass
        usable = [v for v in variants if v]
        if usable:
            self._variants.append((key, usable))

    def _redact(self, text: str) -> str:
        redacted = text
        for _, variants in self._variants:
            for variant in variants:
                if variant in redacted:
                    redacted = redacted.replace(variant, "*****")
        if "eyJ" in redacted:
            redacted = JWT_PATTERN.sub("*****", redacted)
        return redacted

    def log_message(self, message):
        if not self._enabled:
            return
        text = message.message
        if not text:
            return
        redacted = self._redact(text)
        if redacted != text:
            message.message = redacted

    # API v2 fallback (bila dipakai via --listener gaya lama)
    def _log_message(self, message):
        if not self._enabled:
            return
        text = message["message"]
        redacted = self._redact(text)
        if redacted != text:
            message["message"] = redacted


def register_runtime_secret(value: str) -> None:
    """Daftarkan secret yang LAHIR saat run (mis. token dari login) ke semua
    listener aktif, sehingga nilai mentah + varian URL-encoded ikut
    disamarkan walau tidak ada di env file."""
    if not value or len(value) < 4:
        return
    for listener in RedactListener._active:
        if not listener._enabled:
            continue
        listener._add_value("RUNTIME", value)


# ---------------------------------------------------------------------------
# Dukungan listener level-MODUL.
# Terverifikasi: `robot --listener <path-file>` mengimpor file sebagai MODUL
# (bukan kelas), sehingga modul ini sendiri harus memenuhi API listener.
# Delegate ke satu instance singleton (env dibaca sekali per proses).
# ---------------------------------------------------------------------------
_singleton: RedactListener | None = None


def _get_singleton() -> RedactListener:
    global _singleton
    if _singleton is None:
        _singleton = RedactListener()
    return _singleton


ROBOT_LISTENER_API_VERSION = 3


def log_message(message):
    _get_singleton().log_message(message)


def _log_message(message):
    _get_singleton()._log_message(message)

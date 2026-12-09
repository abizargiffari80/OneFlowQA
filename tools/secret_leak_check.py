"""Checker kebocoran secret OneFlow QA (risiko a — tahap 0 dan 0.5).

Memindai file hasil run (output.xml, log.html, console capture, dll) untuk:
  - nilai secret dari SEMUA env/*/.env.*.local yang kuncinya memenuhi marker
    (PASSWORD / TOKEN / SECRET / API_KEY),
  - nilai CANARY (kunci mengandung "CANARY") — secret palsu untuk uji negatif,
  - varian URL-encoded (quote & quote_plus) dari nilai di atas,
  - pola JWT (header.payload.signature base64url) di file xml/html/txt/log.

Dikecualikan dari pemindaian default: folder hasil bernama `negative_probe`
(di sana kebocoran DISENGAJA untuk uji negatif).

Pemakaian:
    python tools/secret_leak_check.py                 # scan results/ default
    python tools/secret_leak_check.py --dir results/examples --dir results/console
    python tools/secret_leak_check.py --selftest      # uji detektor sendiri

Exit code: 0 = bersih; 1 = ditemukan kebocoran; 2 = setup gagal; 3 = selftest gagal.
"""
from pathlib import Path
import argparse
import re
import shutil
import sys
import tempfile
from urllib.parse import quote, quote_plus

ROOT = Path(__file__).resolve().parents[1]
MARKERS = ("PASSWORD", "TOKEN", "SECRET", "API_KEY")
JWT = re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
SCAN_TEXT_EXT = {".xml", ".html", ".txt", ".log", ".out", ".err", ".json"}


def collect_from_env(env_root: Path) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """Kembalikan (secrets, canaries): (nama_kunci, nilai)."""
    secrets: list[tuple[str, str]] = []
    canaries: list[tuple[str, str]] = []
    if not env_root.exists():
        return secrets, canaries
    for project_dir in sorted(env_root.iterdir()):
        if not project_dir.is_dir():
            continue
        for env_file in sorted(project_dir.glob(".env.*.local")):
            for raw in env_file.read_text(encoding="utf-8-sig").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip().upper().lstrip("\ufeff")
                value = value.strip()
                if not value:
                    continue
                if "CANARY" in key:
                    canaries.append((key, value))
                elif any(marker in key for marker in MARKERS):
                    secrets.append((key, value))
    return secrets, canaries


def variants_of(value: str) -> list[str]:
    """Nilai mentah + varian URL-encoded (khusus nilai cukup panjang)."""
    out = [value]
    if len(value) >= 4:
        try:
            for v in (quote(value, safe=""), quote_plus(value)):
                if v and v != value and v not in out:
                    out.append(v)
        except Exception:  # pragma: no cover
            pass
    return out


def iter_files(dirs: list[Path], exclude_names: set[str]) -> list[Path]:
    files: list[Path] = []
    for base in dirs:
        if base.is_file():
            files.append(base)
            continue
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if path.is_file() and not any(part in exclude_names for part in path.relative_to(base).parts):
                files.append(path)
    return files


def scan(dirs: list[Path], secrets, canaries, exclude_names: set[str]) -> list[tuple[Path, str]]:
    hits: list[tuple[Path, str]] = []
    targets: list[tuple[str, list[str]]] = []
    for key, value in secrets + canaries:
        targets.append((key, variants_of(value)))
    for path in iter_files(dirs, exclude_names):
        suffix = path.suffix.lower()
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for key, variants in targets:
            for variant in variants:
                if variant in text:
                    label = f"nilai {key}"
                    if variant != next(v for v in variants if v):  # varian encoded
                        label = f"nilai {key} (URL-encoded)"
                    hits.append((path, label))
                    break
        if suffix in SCAN_TEXT_EXT and JWT.search(text):
            hits.append((path, "pola JWT"))
    return hits


def selftest() -> int:
    """Buktikan detektor menemukan: secret mentah, secret URL-encoded,
    canary, dan token non-JWT. Gagal (exit 3) bila ada yang terlewat."""
    tmp = Path(tempfile.mkdtemp(prefix="oneflow-leak-selftest-"))
    try:
        env_dir = tmp / "env" / "selftest"
        env_dir.mkdir(parents=True)
        (env_dir / ".env.staging.local").write_text(
            "TEST_PASSWORD=p@ss w0rd#42\n"
            "TEST_CANARY=canary-selftest-77\n"
            "TEST_TOKEN_KEY=fake-opaque-token-deadbeef\n",
            encoding="utf-8",
        )
        leak_raw = tmp / "leak_raw.txt"
        leak_raw.write_text("isi log: password=p@ss w0rd#42 selesai", encoding="utf-8")
        leak_encoded = tmp / "leak_encoded.txt"
        leak_encoded.write_text("isi log: q=p%40ss%20w0rd%2342 selesai", encoding="utf-8")
        leak_canary = tmp / "leak_canary.txt"
        leak_canary.write_text("console: CANARY-DI-CONSOLE: canary-selftest-77", encoding="utf-8")
        leak_token = tmp / "leak_token.txt"
        leak_token.write_text("token=fake-opaque-token-deadbeef (non-JWT)", encoding="utf-8")
        clean = tmp / "clean.txt"
        clean.write_text("tidak ada rahasia di sini", encoding="utf-8")

        secrets, canaries = collect_from_env(tmp / "env")
        found = scan(
            [tmp], secrets, canaries, exclude_names=set()
        )
        found_labels = {f"{p.name} :: {label}" for p, label in found}
        expected = {
            "leak_raw.txt :: nilai TEST_PASSWORD",
            "leak_encoded.txt :: nilai TEST_PASSWORD (URL-encoded)",
            "leak_canary.txt :: nilai TEST_CANARY",
            "leak_token.txt :: nilai TEST_TOKEN_KEY",
        }
        missing = expected - found_labels
        false_positives = [label for label in found_labels if "clean.txt" in label]
        if missing or false_positives:
            print("SELFTEST GAGAL:")
            for m in missing:
                print(f"  tidak terdeteksi: {m}")
            for f in false_positives:
                print(f"  false positive: {f}")
            return 3
        print("SELFTEST LULUS: secret mentah, URL-encoded, canary, dan token non-JWT terdeteksi; file bersih lolos.")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="OneFlow QA secret leak checker")
    parser.add_argument("--dir", action="append", default=[], help="folder/file tambahan untuk dipindai")
    parser.add_argument("--selftest", action="store_true", help="uji detektor dengan file sengaja bocor")
    args = parser.parse_args()

    if args.selftest:
        return selftest()

    secrets, canaries = collect_from_env(ROOT / "env")
    if not secrets and not canaries:
        print("Tidak ada nilai untuk dipindai — cek env local.")
        return 2

    dirs = [ROOT / "results"] + [Path(d).resolve() for d in args.dir]
    exclude = {"negative_probe"}
    files = iter_files(dirs, exclude)
    print(
        f"Memeriksa {len(secrets)} secret + {len(canaries)} canary "
        f"di {len(files)} file (folder negative_probe dikecualikan)."
    )
    hits = scan(dirs, secrets, canaries, exclude)
    if hits:
        print("DITEMUKAN KEBOCORAN:")
        for path, label in hits:
            print(f"  - {path.relative_to(ROOT)} :: {label}")
        return 1
    print("TIDAK ADA secret/canary ditemukan. Bersih.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

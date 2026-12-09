"""Variablefile Robot Framework OneFlow QA.

Pemakaian:
    robot --variablefile env/loader.py:<project>:<env> tests/<project>

Menggabungkan:
  1. projects/<project>.yaml -> bagian "variables" (non-secret).
  2. env/<project>/.env.<env>.local -> secret & URL lokal (tidak di-commit).

Semua kunci dari kedua sumber menjadi variabel Robot Framework.
"""
from pathlib import Path

import yaml
from robot.api.types import Secret

ROOT = Path(__file__).resolve().parents[1]

SECRET_KEY_MARKERS = ("PASSWORD", "TOKEN", "SECRET", "API_KEY")


def get_variables(project: str, env: str = "staging") -> dict:
    project_file = ROOT / "projects" / f"{project}.yaml"
    if not project_file.exists():
        raise FileNotFoundError(f"Config project tidak ditemukan: {project_file}")

    cfg = yaml.safe_load(project_file.read_text(encoding="utf-8")) or {}
    variables: dict = dict(cfg.get("variables") or {})

    local_file = ROOT / "env" / project / f".env.{env}.local"
    if local_file.exists():
        for raw in local_file.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip().lstrip("\ufeff")
            value = value.strip()
            if value and any(marker in key.upper() for marker in SECRET_KEY_MARKERS):
                # Bungkus sebagai Secret: tipe yang dikenali RF & DatabaseLibrary,
                # sehingga tidak tampil sebagai nilai di argumen keyword.
                variables[key] = Secret(value)
            else:
                variables[key] = value
    else:
        print(
            f"[OneFlow loader] {local_file.name} tidak ada untuk project '{project}' — "
            f"hanya variabel dari {project_file.name} yang dipakai."
        )

    return variables

"""Uji butir 15 (tahap 1.5): apakah idiom nonaktif `Run Keyword If ${False}`
aman untuk (a) assignment, (b) argumen ber-ELSE, (c) argumen ber-AND?

Dijalankan dengan robot nyata (subprocess) lalu output.xml diperiksa:
apakah keyword yang seharusnya 'tidak jalan' ternyata dieksekusi.
"""
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

VENV_ROBOT = Path(__file__).resolve().parents[2] / ".venv" / "Scripts" / "robot.exe"

SUITE = """*** Test Cases ***
Assignment dibungkus
    ${x}=    Run Keyword If    ${False}    Set Variable    nilaiA    ELSE    Set Variable    nilaiB
    Log    x=${x}

ELSE di argumen
    Run Keyword If    ${False}    Log    pesanUtama    ELSE    Log    pesanELSE

AND di argumen
    Run Keyword If    ${False}    Log    pesanAND1    AND    Log    pesanAND2
    Log    selesai-AND
"""


def run_suite() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="disable-test-"))
    (tmp / "disable.robot").write_text(SUITE, encoding="utf-8")
    proc = subprocess.run(
        [str(VENV_ROBOT), "--outputdir", str(tmp / "out"), str(tmp / "disable.robot")],
        capture_output=True,
        text=True,
        timeout=120,
    )
    out = tmp / "out" / "output.xml"
    assert out.exists(), f"robot gagal: {proc.stdout[-500:]} {proc.stderr[-500:]}"
    return out


def executed_logs(out_xml: Path) -> list[str]:
    """Kumpulkan teks argumen Log yang BENAR-BENAR dieksekusi."""
    root = ET.parse(out_xml).getroot()
    logs = []
    for kw in root.iter("kw"):
        name = kw.get("name") or ""
        if name == "Log":
            for msg in kw.iter("msg"):
                if msg.text and msg.text.startswith("x=") is False:
                    logs.append(msg.text)
    # sederhanakan: ambil semua msg INFO dalam kw Log
    return logs


def test_hasil_idiom_nonaktif():
    out = run_suite()
    logs = executed_logs(out)
    x_value = ""
    for kw in ET.parse(out).getroot().iter("kw"):
        if (kw.get("name") or "") == "Log":
            for msg in kw.iter("msg"):
                if msg.text and msg.text.startswith("x="):
                    x_value = msg.text
    temuan = {
        "logs": logs,
        "x_value": x_value,
        "assignment_bocor": x_value not in ("x=None", "x=", "x=False"),
        "else_bocor": any("pesanELSE" in l for l in logs),
        "and_bocor": any("pesanAND1" in l or "pesanAND2" in l for l in logs),
    }
    print("TEMUAN:", temuan)
    # Dokumentasi (bukan gagal): hasil nyata dicetak untuk menentukan desain.
    assert True

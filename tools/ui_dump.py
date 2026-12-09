"""Dump UI emulator Android ke teks terstruktur (untuk debugging selector).

Pemakaian:
    adb shell uiautomator dump /sdcard/ui.xml  (dijalankan dulu, atau tool ini yang menjalankan)
    python tools/ui_dump.py [--pull]

Mencetak: resource-id (disingkat), class, text, content-desc, clickable.
"""
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ADB = Path.home() / "AppData" / "Local" / "Android" / "Sdk" / "platform-tools" / "adb.exe"
TMP = Path(__file__).resolve().parents[1] / "results" / "ui_dump.xml"
PREFIX = "com.saucelabs.mydemoapp.android:id/"


def main() -> int:
    if "--pull" in sys.argv or not TMP.exists():
        subprocess.run([str(ADB), "shell", "uiautomator", "dump", "/sdcard/ui.xml"], check=False)
        subprocess.run([str(ADB), "pull", "/sdcard/ui.xml", str(TMP)], check=False)
    root = ET.parse(TMP).getroot()
    count = 0
    for node in root.iter("node"):
        rid = node.get("resource-id") or ""
        if PREFIX in rid:
            count += 1
            print(
                f"id={rid.replace(PREFIX, ''):28s} class={node.get('class') or '':28s} "
                f"text={(node.get('text') or '')[:22]!r:26s} "
                f"desc={(node.get('content-desc') or '')[:30]!r:34s} clickable={node.get('clickable')}"
            )
    print(f"\n{count} node dengan package id")
    return 0


if __name__ == "__main__":
    sys.exit(main())

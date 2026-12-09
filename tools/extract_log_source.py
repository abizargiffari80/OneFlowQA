"""Ekstrak pesan Log Source (XML halaman appium) terakhir dari output.xml."""
from pathlib import Path
import html
import sys
import xml.etree.ElementTree as ET

out = Path(__file__).resolve().parents[1] / "results" / "mydemoapp" / "output.xml"
dest = Path(__file__).resolve().parents[1] / "results" / "debug_ui" / "final_source.xml"

root = ET.parse(out).getroot()
sources = []
for msg in root.iter("msg"):
    text = msg.text or ""
    if "resource-id" in text and "com.saucelabs.mydemoapp" in text:
        sources.append(text)

print(f"{len(sources)} Log Source ditemukan")
if not sources:
    sys.exit(1)

last = sources[-1]
# Log Source bisa membungkus dengan header "Log Source:" dsb — ambil mulai dari '<?xml' atau '<hierarchy'.
idx = last.find("<hierarchy")
if idx == -1:
    idx = last.find("<?xml")
if idx > 0:
    last = last[idx:]
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text(html.unescape(last), encoding="utf-8")
print(f"XML terakhir ({len(last)} char) disimpan ke {dest}")

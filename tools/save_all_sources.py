"""Simpan semua Log Source ke file + ringkas tombol & kolomnya."""
from pathlib import Path
import xml.etree.ElementTree as ET

out = Path(__file__).resolve().parents[1] / "results" / "mydemoapp" / "output.xml"
dest_dir = Path(__file__).resolve().parents[1] / "results" / "debug_ui"
dest_dir.mkdir(parents=True, exist_ok=True)

root = ET.parse(out).getroot()
i = 0
for msg in root.iter("msg"):
    text = msg.text or ""
    if "resource-id" in text and "com.saucelabs.mydemoapp" in text and len(text) > 1000:
        i += 1
        path = dest_dir / f"src_{i:02d}.xml"
        path.write_text(text, encoding="utf-8")
        # ringkas: tombol & edittext (tag = nama kelas, bukan 'node')
        try:
            tree = ET.fromstring(text)
        except ET.ParseError as err:
            print(f"src_{i:02d}: PARSE ERROR {err}")
            continue
        buttons = []
        fields = []
        for node in tree.iter():
            rid = (node.get("resource-id") or "").replace("com.saucelabs.mydemoapp.android:id/", "")
            cls = node.get("class") or ""
            if node.get("text") and ("Bt" in rid or "Btn" in rid or cls.endswith("Button")):
                buttons.append(f"{rid}={node.get('text')!r}")
            if cls.endswith("EditText"):
                fields.append(f"{rid}={node.get('text') or 'KOSONG'!r}")
        print(f"src_{i:02d}: tombol={buttons}")
        print(f"        fields={fields}")

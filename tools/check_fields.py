"""Cetak kolom form checkout dari final_source.xml (debug)."""
from pathlib import Path
import xml.etree.ElementTree as ET

root = ET.parse(Path(__file__).resolve().parents[1] / "results" / "debug_ui" / "final_source.xml").getroot()
for node in root.iter("node"):
    rid = (node.get("resource-id") or "").replace("com.saucelabs.mydemoapp.android:id/", "")
    cls = node.get("class") or ""
    if "ET" in rid or "Error" in rid or (rid and cls == "android.widget.EditText"):
        print(f"{rid:22s} text={(node.get('text') or '')!r:26s} displayed={node.get('displayed')}")

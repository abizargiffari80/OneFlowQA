"""Ringkas semua Log Source di output.xml: jumlah node package + penanda layar."""
from pathlib import Path
import xml.etree.ElementTree as ET

out = Path(__file__).resolve().parents[1] / "results" / "mydemoapp" / "output.xml"
root = ET.parse(out).getroot()

markers = ("completeTV", "loginTV", "paymentBtn", "itemTV", "fullNameET", "cartRL", "productTV")
i = 0
for msg in root.iter("msg"):
    text = msg.text or ""
    if "resource-id" in text and "com.saucelabs.mydemoapp" in text:
        i += 1
        hits = {m: text.count(m) for m in markers if text.count(m)}
        print(f"source#{i:02d} len={len(text):7d} penanda={hits}")

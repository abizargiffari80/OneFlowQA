"""Cari bounds elemen kunci di final_source.xml (debug layar review order)."""
from pathlib import Path
import xml.etree.ElementTree as ET

root = ET.parse(Path(__file__).resolve().parents[1] / "results" / "debug_ui" / "final_source.xml").getroot()
pfx = "com.saucelabs.mydemoapp.android:id/"
want = ("paymentBtn", "completeTV", "thankYouTV", "totalAmountTV", "checkoutSV", "cartBt")
for node in root.iter("node"):
    rid = node.get("resource-id") or ""
    if any(rid.endswith(w) for w in want):
        print(
            rid.replace(pfx, ""),
            node.get("bounds"),
            repr((node.get("text") or "")[:24]),
            "clickable=" + str(node.get("clickable")),
        )
for node in root.iter("node"):
    print("screen bounds:", node.get("bounds"))
    break

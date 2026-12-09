"""Baca file XML hasil uiautomator dump dan cetak node package app.

Pemakaian:
    python tools/ui_read.py results/debug_ui/snap_5.xml
"""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

PREFIX = "com.saucelabs.mydemoapp.android:id/"


def main() -> int:
    if len(sys.argv) < 2:
        print("pemakaian: python tools/ui_read.py <file.xml>")
        return 2
    root = ET.parse(sys.argv[1]).getroot()
    count = 0
    for node in root.iter("node"):
        rid = node.get("resource-id") or ""
        if PREFIX in rid:
            count += 1
            short = rid.replace(PREFIX, "")
            text = (node.get("text") or "")[:24]
            desc = (node.get("content-desc") or "")[:34]
            print(
                f"id={short:26s} class={node.get('class') or '':26s} "
                f"text={text!r:28s} desc={desc!r:38s} clickable={node.get('clickable')}"
            )
    print(f"\n{count} node dengan package id")
    return 0


if __name__ == "__main__":
    sys.exit(main())

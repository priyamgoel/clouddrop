"""Derive printed page numbers for the index from the rendered PDF."""

import json
from pathlib import Path

import fitz

from build_report import TOC_ENTRIES

HERE = Path(__file__).resolve().parent
pdf = fitz.open(HERE / "CloudDrop_Report.pdf")
pages = [p.get_text("text") for p in pdf]

base = None
index_page = None
for i, text in enumerate(pages):
    lines = [line.strip() for line in text.splitlines()]
    if index_page is None and any(line == "INDEX" for line in lines):
        index_page = i
        continue
    if index_page is not None and any(line == "Abstract" for line in lines):
        base = i
        break
if base is None:
    raise SystemExit("Abstract heading not found after the index")

mapping = {}
missing = []
for label, _level in TOC_ENTRIES:
    found = None
    for i in range(base, len(pages)):
        lines = [line.strip() for line in pages[i].splitlines()]
        if label in lines:
            found = i
            break
    if found is None:
        missing.append(label)
    else:
        mapping[label] = str(found - base + 1)

(HERE / "page_map.json").write_text(json.dumps(mapping, indent=2), encoding="utf-8")
print(f"base physical page: {base + 1} (displayed 1)")
print(f"resolved {len(mapping)}/{len(TOC_ENTRIES)} entries")
if missing:
    print("MISSING:", missing)
for k, v in mapping.items():
    print(f"{v:>3}  {k}")

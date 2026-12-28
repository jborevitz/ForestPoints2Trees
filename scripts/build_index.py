#!/usr/bin/env python3
"""Combine sites/*/ into docs/sites.json, which the web viewer reads."""
import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sites = []
for f in root.glob("sites/*/site.json"):
    s = json.loads(f.read_text())
    s["trees"] = {}
    for r in csv.DictReader(open(f.parent / "trees.csv")):
        s["trees"][r["tree"]] = dict(type=r["likely_type"], crown=r["crown_state"], notes=r["phenology_notes"], width=float(r["crown_width_m"]), h={}, cover={}, points={})
        if r.get("name_basis"):
            s["trees"][r["tree"]]["basis"] = r["name_basis"]
    for r in csv.DictReader(open(f.parent / "measurements.csv")):
        t = s["trees"][r["tree"]]
        t["h"][r["survey"]] = float(r["height_m"])
        t["cover"][r["survey"]] = float(r["crown_cover"]) if r["crown_cover"] else None
        t["points"][r["survey"]] = int(r["points"])
    s["surveys"].sort(key=lambda v: v["date"])
    sites.append(s)
sites.sort(key=lambda s: s.get("order", 99))
(root / "docs/sites.json").write_text(json.dumps(sites, indent=1, ensure_ascii=False) + "\n")
print(f"{len(sites)} sites, {sum(len(s['surveys']) for s in sites)} surveys")

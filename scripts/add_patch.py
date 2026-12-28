#!/usr/bin/env python3
"""Take the drone survey out of a review file made by ribbon_oaks_patch.py and add it to the site.

    python scripts/add_patch.py ribbon_oaks_test_patch.html && python scripts/build_index.py
"""
import base64
import csv
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE, DATE = ROOT / "sites/ribbon-oaks", "2026-12-27"

files = json.loads(re.search(r"<script>\{const F=(\{.*?\});window\.fetch", Path(sys.argv[1]).read_text(), re.S)[1])
get = {k: gzip.decompress(base64.b64decode(v)) for k, v in files.items()}
name = f"ribbon-oaks_{DATE}"
meta, blob, site = json.loads(get[f"data/{name}.json"]), get[f"data/{name}.bin"], json.loads(get["sites.json"])[0]
lidar = json.loads((ROOT / "docs/data/ribbon-oaks_2018-02.json").read_text())
assert len(blob) == 12 * (meta["n"] + meta["nv"]) + 4 * meta["ni"], "cloud is incomplete"
assert meta["origin_epsg28355"] == lidar["origin_epsg28355"], "the two surveys have different centres"
place = {t[0]: t for t in lidar["trees"]}
assert all(place[t[0]] == t for t in meta["trees"]), "a tree label would move between surveys"
(ROOT / f"docs/data/{name}.bin").write_bytes(blob)
(ROOT / f"docs/data/{name}.json").write_text(json.dumps(meta))
s = json.loads((SITE / "site.json").read_text())
s["surveys"] = [v for v in s["surveys"] if v["date"] != DATE] + [dict(
    date=DATE, label="Drone, 27 December 2026", drone="DJI Mini 5 Pro",
    note="Test patch only, 100 m across, from 78 angled photos. The rest of the site is still to come.")]
(SITE / "site.json").write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n")
m = SITE / "measurements.csv"
rows = [r for r in csv.reader(open(m)) if r[0] != DATE]
rows += [[DATE, t, round(v["h"][DATE], 1), "", v["points"][DATE]] for t, v in site["trees"].items() if DATE in v["h"]]
with open(m, "w", newline="") as f:
    csv.writer(f, lineterminator="\n").writerows(rows)
print(meta["n"], "points,", sum(r[0] == DATE for r in rows), "trees measured")

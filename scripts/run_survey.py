#!/usr/bin/env python3
"""Photos in, web-ready survey out. Allow about an hour for 130 photos on a laptop CPU.

  python scripts/run_survey.py PHOTO_FOLDER --site duffy-ainslie --date 2026-12-26 --work work/duffy_1226
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from fp2t import cameras, cloud, dense, photos, trees, web  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("photos", type=Path)
ap.add_argument("--site", required=True)
ap.add_argument("--date", required=True)
ap.add_argument("--work", type=Path, required=True)
ap.add_argument("--start", help="first photo time to use, e.g. '2026-12-26 19:04'")
ap.add_argument("--end")
ap.add_argument("--box", type=float, nargs=4, metavar=("E0", "E1", "N0", "N1"), help="keep only this area, e.g. to leave out houses")
ap.add_argument("--mesh", action="store_true", help="also build tree objects")
a = ap.parse_args()

site = json.loads((root / "sites" / a.site / "site.json").read_text())
a.work.mkdir(parents=True, exist_ok=True)
inv = photos.inventory(a.photos, site["epsg"])
if a.start:
    inv = inv[inv.time >= pd.Timestamp(a.start)]
if a.end:
    inv = inv[inv.time < pd.Timestamp(a.end)]
angled = bool((inv.pitch > -80).sum() >= 8)
print(f"{len(inv)} photos, {(inv.pitch > -80).sum()} angled; {'solving' if angled else 'fixing'} the focal length")
origin = np.array([np.floor(inv.E.min() / 100) * 100, np.floor(inv.N.min() / 100) * 100, 0.])
rec, report = cameras.solve(a.photos, inv, a.work / "sfm", origin, refine_focal=angled)
print(json.dumps(report, indent=1))
P, rgb, n = dense.Survey.from_colmap(rec, a.photos, inv).fuse(agree=3 if len(inv) > 60 else 2)
if a.box:
    e, m = P[:, 0] + origin[0], P[:, 1] + origin[1]
    k = (e > a.box[0]) & (e < a.box[1]) & (m > a.box[2]) & (m < a.box[3])
    P, rgb = P[k], rgb[k]
keep, h = cloud.clean(P)
P, rgb, h = P[keep], rgb[keep], h[keep]
cloud.write_las(a.work / f"{a.site}_{a.date}.las", P, rgb, origin, site["epsg"])
T = pd.read_csv(root / "sites" / a.site / "trees.csv")
rows, web_trees = [], []
for t in T.itertuples():
    x, y = t.easting - origin[0], t.northing - origin[1]
    r = trees.measure(P, h, x, y, t.crown_width_m)
    rows.append(dict(survey=a.date, tree=t.tree, height_m=round(r["height_m"], 2), crown_cover=round(r["crown_cover"], 2), points=r["points"]))
    web_trees.append((t.tree, x, y, r["height_m"], t.crown_width_m))
new = pd.DataFrame(rows).dropna()
mf = root / "sites" / a.site / "measurements.csv"
old = pd.read_csv(mf) if mf.exists() else new.iloc[:0]
pd.concat([old[old.survey != a.date], new]).to_csv(mf, index=False)
meshes = {}
if a.mesh:
    tall = np.nonzero(h > 1.5)[0]
    own = trees.assign(P[tall], list(zip(T.easting - origin[0], T.northing - origin[1])), T.crown_width_m)
    for i, t in enumerate(T.tree):
        if (own == i).sum() > 500:
            m = trees.mesh_crown(P[tall][own == i], rgb[tall][own == i])
            if m is not None:
                meshes[t] = m
                m.export(a.work / f"{a.site}_{a.date}_{t}.glb")
web.export(root / "docs/data", f"{a.site}_{a.date}", P, rgb, h, origin, web_trees, meshes)
print(new.to_string(index=False))
print("Now add the survey to site.json and run scripts/build_index.py")

#!/usr/bin/env python3
"""Ribbon Oaks: check the whole-area drone cloud and pack a private review file.

    python scripts/ribbon_oaks_whole.py PYLIDARTERRAIN_FOLDER TILES_FOLDER OUT_FOLDER

Nothing here changes the public page. Needs docs/data/ribbon-oaks_2018-02.* for the LiDAR tab.
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np

import ribbon_oaks as ro
import ribbon_oaks_drone as rd
import standalone
from fp2t import trees, web

C, DATE = rd.C, "2026-12-27"


def ground_check(site, P, h, block=100):
    """Drone minus LiDAR on open ground: 1 m cells with a class 2 return, nothing tall within 3 m.
    Returns one row per cell: (x, y, difference), metres from CENTRE."""
    from scipy import ndimage as ndi
    G = site.P - C
    lh = site.P[:, 2] - site.ground(site.P[:, 0], site.P[:, 1])
    o, shape = np.array([ro.BOX[0], ro.BOX[2]]) - C[:2], (int(ro.BOX[1] - ro.BOX[0]), int(ro.BOX[3] - ro.BOX[2]))
    cell = lambda q: tuple(np.floor(q[:, :2] - o).astype(int).T)
    tall = np.zeros(shape, bool)
    tall[cell(G[lh > .6])] = True
    tall[tuple(v[h > 1.2] for v in cell(P))] = True
    tall = ndi.binary_dilation(tall, iterations=3)
    g = G[(site.cls == 2)]
    i, j = cell(P)
    flat, order = i * shape[1] + j, None
    order = np.argsort(flat, kind="stable")
    flat = flat[order]
    gi, gj = cell(g)
    key = np.unique((gi * shape[1] + gj)[~tall[gi, gj]])
    a, b = np.searchsorted(flat, key), np.searchsorted(flat, key, "right")
    return np.array([(k // shape[1] + o[0] + .5, k % shape[1] + o[1] + .5, np.median(h[order[p:q]]))
                     for k, p, q in zip(key, a, b) if q - p >= 10])


def measure(site, P, h, least_cover=.7):
    """{tree: measurements} where the drone points cover enough of the 2018 crown circle."""
    from scipy.spatial import cKDTree
    t, out = cKDTree(P[:, :2]), {}
    for n, x, y, H, w in site.rows():
        i = t.query_ball_point([x, y], w / 2)
        m = trees.measure(P[i], h[i], x, y, w)
        if np.isfinite(m["height_m"]) and m["crown_cover"] >= least_cover:
            out[n] = m
    return out


def review(site, P, rgb, h, out, note, n_tall=800_000, n_low=300_000, gap=.35):
    """One .html with both surveys, for looking at before anything is published."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    g = lambda xy: site.ground(xy[:, 0] + C[0], xy[:, 1] + C[1]) - C[2]
    web.export(out, f"ribbon-oaks_{DATE}", P, rgb, h, C, site.rows(), centre=(0, 0, 0), ground=g, epsg=28355, height_step=1 / 6,
               height_max=35, focus=(-60, -20, 0), dist=720, max_dist=1500, n_tall=n_tall, n_low=n_low, gap=gap)
    for e in ("json", "bin"):
        shutil.copy(ro.ROOT / f"docs/data/ribbon-oaks_{ro.LIDAR}.{e}", out)
    s = json.loads((ro.SITE / "site.json").read_text())
    s["name"] = "Ribbon Oaks, whole area (review)"
    s["surveys"] = [v for v in s["surveys"] if v["date"] != DATE] + [dict(date=DATE, label="Drone, 27 December 2026", drone="DJI Mini 5 Pro", note=note)]
    names = {r["tree"]: r for r in ro.csv.DictReader(open(ro.SITE / "species_names.csv"))}
    got, s["trees"] = measure(site, P, h), {}
    for t, x, y, H, w in site.rows():
        n = names.get(t, {})
        e = dict(type=n.get("species", ""), basis=n.get("basis", ""), notes=n.get("note", ""), crown="",
                 h={ro.LIDAR: H}, cover={}, points={ro.LIDAR: int(site.crowns.returns[int(t)])})
        if t in got:
            e["h"][DATE], e["points"][DATE] = got[t]["height_m"], got[t]["points"]
        s["trees"][t] = e
    f = out / "ribbon_oaks_whole_area_review.html"
    return f, standalone.pack(f, s, out), got


if __name__ == "__main__":
    site = ro.Site(sys.argv[1])
    P, rgb, seen, h = rd.load(sys.argv[2], site.public_2026, share=.25)
    d = ground_check(site, P.astype(float), h)[:, 2]
    print(f"open ground: {len(d)} cells, median {np.median(d):+.2f} m, within 0.3 m {np.mean(np.abs(d) < .3):.0%}")
    f, size, got = review(site, P.astype(float), rgb, h, sys.argv[3], "Whole area, from 248 angled photos.")
    print(f, round(size / 1e6, 1), "MB,", len(got), "of", len(site.rows()), "trees measured")

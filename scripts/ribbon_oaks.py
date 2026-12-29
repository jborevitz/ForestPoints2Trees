#!/usr/bin/env python3
"""Ribbon Oaks: put the 2018 LiDAR in the viewer, in the frame the drone cloud will share.

    python scripts/ribbon_oaks.py PYLIDARTERRAIN_FOLDER

Everything is EPSG:28355 and AHD. `load` gives one ground surface (LiDAR class 2), one mapped
area, one centre and one tree list. Use the same four for the drone cloud, so that nothing
moves when the viewer switches surveys.
"""
import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import ndimage as ndi
from scipy.interpolate import LinearNDInterpolator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fp2t import web  # noqa: E402

SITE = ROOT / "sites/ribbon-oaks"
CENTRE = (654120., 5966540., 1165.)           # E, N, AHD. Shared by every survey: do not change
BOX = (653600., 654700., 5966200., 5966900.)  # working window, larger than the mapped area
LIDAR = "2018-02"
# House pad, loop drive, water tank and parking (from the February 2026 drone scan): not published
PRIVATE = [(653767., 653884., 5966566., 5966658.)]
# North fence, traced on the December 2026 photos (EPSG:28355, to about 2 m). The 2026 cloud stops
# here, so the neighbour's house and shed are not shown. West of the road the line is carried on
# straight. East of the last point the fence is lost under the trees, so nothing is cut there.
NORTH_FENCE = [(653600., 5966808.), (653732., 5966770.), (653783., 5966755.), (653818., 5966745.), (653838., 5966739.),
               (653861., 5966732.), (653884., 5966726.), (653905., 5966720.), (653928., 5966713.), (653973., 5966701.),
               (654016., 5966688.), (654044., 5966681.), (654091., 5966667.), (654133., 5966655.), (654160., 5966647.)]
# Other things never to publish from December 2026
NOT_PUBLIC_2026 = [(653755., 653822., 5966776., 5966834.),   # neighbour's buildings, already north of the fence
                   (653825., 653836., 5966588., 5966600.)]   # vehicles beside the slab
CELL = 2.


class Site:
    def __init__(s, lidar_repo):
        import laspy
        repo = Path(lidar_repo)
        las = laspy.read(str(repo / "data/point_clouds/avonside_Berridale201802_ELVIS_clip.laz"))
        P, c = np.c_[las.x, las.y, las.z], np.asarray(las.classification)
        k = (P[:, 0] > BOX[0]) & (P[:, 0] < BOX[1]) & (P[:, 1] > BOX[2]) & (P[:, 1] < BOX[3]) & (c != 7)
        s.P, s.cls = P[k], c[k]
        G = s.P[s.cls == 2]
        x, y = np.arange(BOX[0], BOX[1] + 1), np.arange(BOX[2], BOX[3] + 1)
        z = LinearNDInterpolator(G[:, :2] - CENTRE[:2], G[:, 2])(*np.meshgrid(x - CENTRE[0], y - CENTRE[1]))
        miss = np.isnan(z)
        s.dtm = z[tuple(ndi.distance_transform_edt(miss, return_distances=False, return_indices=True))]
        s.crowns = pd.read_csv(repo / "examples/avonside_vegetation/data/avonside_tree_crowns_2018.csv")
        s.crowns.index += 1                    # tree number = row number, from 1
        s.cams = pd.read_csv(SITE / "ribbon_oaks_cameras_2026-12-27.csv")
        s.area = s._area(s.P[s.cls == 6])
        s.trees = s.crowns[s.inside(s.crowns.easting, s.crowns.northing)]

    def ground(s, x, y):
        """LiDAR ground height (class 2), m AHD."""
        return ndi.map_coordinates(s.dtm, [np.atleast_1d(y) - BOX[2], np.atleast_1d(x) - BOX[0]], order=1, mode="nearest")

    def hillshade(s, x, y):
        """Light from the north-west, 0.3 to 1."""
        gy, gx = np.gradient(ndi.gaussian_filter(s.dtm, 1.5))
        n = np.stack([-gx, -gy, np.ones_like(gx)], -1) / np.sqrt(1 + gx ** 2 + gy ** 2)[..., None]
        a = .3 + .7 * np.clip(n @ (np.array([-.6, .5, .62]) / np.linalg.norm([-.6, .5, .62])), 0, 1)
        return ndi.map_coordinates(a, [y - BOX[2], x - BOX[0]], order=1, mode="nearest")

    def _area(s, buildings):
        """Cells that three or more photos look at, less the house pad and any building."""
        X, Y = np.meshgrid(np.arange(BOX[0], BOX[1], CELL) + CELL / 2, np.arange(BOX[2], BOX[3], CELL) + CELL / 2)
        Q = np.c_[X.ravel(), Y.ravel(), s.ground(X.ravel(), Y.ravel()) + 8]
        seen = np.zeros(len(Q), int)
        for r in s.cams.itertuples():
            R = np.array([[r.r11, r.r12, r.r13], [r.r21, r.r22, r.r23], [r.r31, r.r32, r.r33]])
            d = Q - [r.easting, r.northing, r.height_ahd]
            q = d @ R.T
            z = np.maximum(q[:, 2], 1e-3)
            u, v = q[:, 0] / z * r.fx + r.cx, q[:, 1] / z * r.fy + r.cy
            seen += (q[:, 2] > 1) & (u > 0) & (u < 4096) & (v > 0) & (v < 3072) & (np.linalg.norm(d, axis=1) < 180)
        a = ndi.binary_opening(ndi.binary_closing(np.pad(seen.reshape(X.shape) >= 3, 9), iterations=8), iterations=3)[9:-9, 9:-9]
        lab, _ = ndi.label(a)
        a = ndi.binary_fill_holes(lab == np.bincount(lab[lab > 0]).argmax())
        s.mapped = a.copy()                    # with the house pad and buildings: for the bare-soil work
        for x0, x1, y0, y1 in PRIVATE + [(b[0] - 12, b[0] + 12, b[1] - 12, b[1] + 12) for b in buildings]:
            a &= ~((X > x0 - CELL / 2) & (X < x1 + CELL / 2) & (Y > y0 - CELL / 2) & (Y < y1 + CELL / 2))
        return a

    def inside(s, x, y, area=None):
        """True inside the mapped area. area=s.mapped: with the house pad and buildings."""
        area = s.area if area is None else area
        i, j = ((np.asarray(y) - BOX[2]) // CELL).astype(int), ((np.asarray(x) - BOX[0]) // CELL).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < area.shape[0]) & (j < area.shape[1])
        return ok & area[i.clip(0, area.shape[0] - 1), j.clip(0, area.shape[1] - 1)]

    def public_2026(s, x, y, pad=False):
        """What the 2026 drone cloud may show: nothing north of the fence. pad=True adds the house pad, site cut and slab."""
        ok = s.inside(x, y, s.mapped if pad else s.area)
        x, y = np.asarray(x, float), np.asarray(y, float)
        E, N = np.array(NORTH_FENCE).T
        ok = ok & ~((x < E[-1]) & (y > np.interp(x, E, N)))
        for x0, x1, y0, y1 in NOT_PUBLIC_2026:
            ok = ok & ~((x > x0) & (x < x1) & (y > y0) & (y < y1))
        return ok

    def rows(s):
        """(number, x, y, 2018 height, crown width). Labels use these in every survey, so they never move."""
        return [(str(t.Index), t.easting - CENTRE[0], t.northing - CENTRE[1], t.height_m, t.crown_diameter_m) for t in s.trees.itertuples()]

    def export(s, survey, P, rgb, h, **kw):
        g = lambda xy: s.ground(xy[:, 0] + CENTRE[0], xy[:, 1] + CENTRE[1]) - CENTRE[2]
        return web.export(ROOT / "docs/data", f"ribbon-oaks_{survey}", P - CENTRE, rgb, h, CENTRE, s.rows(),
                          centre=(0, 0, 0), ground=g, epsg=28355, height_step=1 / 6, height_max=35,
                          focus=(-60, -20, 0), dist=720, max_dist=1500, **kw)


def write_tables(s):
    names = {r["tree"]: r for r in csv.DictReader(open(SITE / "species_names.csv"))}
    missing = set(names) - set(map(str, s.trees.index))
    if missing:
        raise SystemExit(f"named trees outside the mapped area: {missing}")
    with open(SITE / "trees.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("tree,easting,northing,crown_width_m,crown_state,likely_type,name_basis,phenology_notes".split(","))
        for t in s.trees.itertuples():
            n = names.get(str(t.Index), {})
            w.writerow([t.Index, t.easting, t.northing, t.crown_diameter_m, "", n.get("species", ""), n.get("basis", ""), n.get("note", "")])
    old = SITE / "measurements.csv"
    keep = [r for r in csv.reader(open(old))][1:] if old.exists() else []
    with open(old, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("survey,tree,height_m,crown_cover,points".split(","))
        w.writerows([LIDAR, t.Index, t.height_m, "", t.returns] for t in s.trees.itertuples())
        w.writerows(r for r in keep if r[0] != LIDAR)


if __name__ == "__main__":
    s = Site(sys.argv[1])
    h = s.P[:, 2] - s.ground(s.P[:, 0], s.P[:, 1])
    k = s.inside(s.P[:, 0], s.P[:, 1]) & (h > -1) & (h < 45)
    P, h = s.P[k], h[k]
    write_tables(s)
    m = s.export(LIDAR, P, np.full((len(P), 3), 190, np.uint8), h, gap=.75, colour=False,
                 shade=np.where(h < .6, s.hillshade(P[:, 0], P[:, 1]), 1))
    print(f"{m['n']} points shown of {len(P)}, {len(P) / s.area.sum() / CELL ** 2:.2f} per m2, {len(s.trees)} trees, {s.area.sum() * CELL ** 2 / 1e4:.1f} ha")

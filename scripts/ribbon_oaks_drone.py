#!/usr/bin/env python3
"""Ribbon Oaks: drone cloud of 27 December 2026, in the same frame as the LiDAR.

    python scripts/ribbon_oaks_drone.py PYLIDARTERRAIN_FOLDER OUT_FOLDER PHOTO_FOLDER [PHOTO_FOLDER ...]

Uses the solved cameras as they are and builds the whole mapped area. Every step is saved in
OUT_FOLDER as it finishes, so a stopped run carries on. Use a new OUT_FOLDER after changing
settings. The tiles include everything mapped. Pass `Site.public_2026` to `load` for anything that
other people will see: it leaves out the houses, sheds, tanks and vehicles.
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ribbon_oaks as ro  # noqa: E402
from fp2t import sweep  # noqa: E402

C = np.array(ro.CENTRE)
PATCH = (85., 185., -47., 53.)     # 100 m around trees 89, 240 and 112, metres from CENTRE
TILE = 100


def area_box(site):
    """The box around the mapped area, metres from CENTRE."""
    i, j = np.nonzero(site.mapped)
    e, n = ro.BOX[0] + ro.CELL * np.array([j.min(), j.max() + 1]), ro.BOX[2] + ro.CELL * np.array([i.min(), i.max() + 1])
    return tuple(np.r_[e - C[0], n - C[1]])


def near_area(site, m=10):
    """(x, y) -> True inside the mapped area or within about `m` metres of it."""
    a = ndi.binary_dilation(site.mapped, iterations=int(m / ro.CELL))
    f = lambda v, lo, n: ((np.asarray(v) - lo) // ro.CELL).astype(int).clip(0, n - 1)
    return lambda x, y: a[f(np.asarray(y) + C[1], ro.BOX[2], a.shape[0]), f(np.asarray(x) + C[0], ro.BOX[0], a.shape[1])]


def setup(site, photo_folders, box=None, **kw):
    """box: metres from CENTRE. Without one, the whole mapped area."""
    cams = {int(k.dji_number): (np.array([[k.r11, k.r12, k.r13], [k.r21, k.r22, k.r23], [k.r31, k.r32, k.r33]]),
                                np.array([k.easting, k.northing, k.height_ahd]) - C) for k in site.cams.itertuples()}
    if box is None:
        box = area_box(site)
        kw.setdefault("wanted", near_area(site))
    k = site.cams.iloc[0]
    return sweep.Sweep(cams, [[k.fx, 0, k.cx], [0, k.fy, k.cy], [0, 0, 1]], [k.k1, k.k2, k.p1, k.p2], (4096, 3072),
                       sweep.find_photos(photo_folders), lambda x, y: site.ground(np.asarray(x) + C[0], np.asarray(y) + C[1]) - C[2], box, **kw)


def save(f, write):
    """Write to a temporary name first, so a stopped run never leaves half a file."""
    tmp = f.with_name("tmp_" + f.name)
    write(tmp)
    tmp.rename(f)


def depths(s, out, log=print, order=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    t, todo = time.time(), [n for n in (order or s.roi) if len(s.neighbours(n)) >= 2]
    for j, n in enumerate(todo):
        f = out / f"{n}.npy"
        if not f.exists():
            save(f, lambda tmp: np.save(tmp, s.depth(n)))
            log(f"{j + 1}/{len(todo)} photo {n}, {time.time() - t:.0f} s", flush=True)
    return {n: np.load(out / f"{n}.npy", mmap_mode="r") for n in sorted(todo)}


def points(s, X, out, keep, threads=4, log=print):
    """Agreed points of each photo inside the mapped area, one file per photo."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)

    def one(n):
        f = out / f"{n}.npz"
        if f.exists():
            return
        P, Q, A = s.agreed(X, n)
        k = keep(P[:, 0], P[:, 1])
        P, Q, A = s.thin(P[k], Q[k], A[k])
        save(f, lambda tmp: np.savez(tmp, P=P.astype(np.float32), rgb=Q, seen=A.astype(np.uint8)))
        log(f"photo {n}: {len(P)} points", flush=True)
    with ThreadPoolExecutor(threads) as ex:
        list(ex.map(one, X))


def clumps(P, h, voxel=.35, least=40):
    """False for small clumps floating more than 1 m above the LiDAR ground, as cloud.clean does."""
    keep, t = np.ones(len(P), bool), np.nonzero(h > 1)[0]
    if len(t):
        k = np.floor((P[t] - P.min(0)) / voxel).astype(int) + 1
        occ = np.zeros(k.max(0) + 2, bool)
        occ[tuple(k.T)] = True
        lab, _ = ndi.label(occ, np.ones((3, 3, 3)))
        keep[t[np.bincount(lab[occ])[lab[tuple(k.T)]] < least]] = False
    return keep


def tiles(s, folder, out, log=print, margin=6):
    """Join the photos' points in 100 m tiles, thin to 0.1 m and drop stray clumps."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    parts = [np.load(f) for f in sorted(Path(folder).glob("[0-9]*.npz"), key=lambda f: int(f.stem))]
    P, Q, A = [np.concatenate([p[k] for p in parts]) for k in ("P", "rgb", "seen")]
    for x in range(int(s.box[0] // TILE), int(s.box[1] // TILE) + 1):
        i = np.nonzero((P[:, 0] >= x * TILE - margin) & (P[:, 0] < (x + 1) * TILE + margin))[0]
        for y in range(int(s.box[2] // TILE), int(s.box[3] // TILE) + 1):
            k = i[(P[i, 1] >= y * TILE - margin) & (P[i, 1] < (y + 1) * TILE + margin)]
            f = out / f"{x}_{y}.npz"
            if not len(k) or f.exists():
                continue
            p, q, a = s.thin(P[k].astype(float), Q[k], A[k].astype(int))
            h = p[:, 2] - s.ground(p[:, 0], p[:, 1])
            ok = (h > -1) & (h < 45)
            p, q, a, h = p[ok], q[ok], a[ok], h[ok]
            ok = clumps(p, h) & (p[:, 0] >= x * TILE) & (p[:, 0] < (x + 1) * TILE) & (p[:, 1] >= y * TILE) & (p[:, 1] < (y + 1) * TILE)
            save(f, lambda tmp: np.savez(tmp, P=p[ok].astype(np.float32), rgb=q[ok], seen=a[ok].astype(np.uint8), h=h[ok].astype(np.float32)))
            log(f"tile {x}_{y}: {ok.sum()} points", flush=True)


def load(folder, keep=None, share=1., seed=5):
    """(P relative to CENTRE, rgb, seen, height above the LiDAR ground).
    keep: (easting, northing) -> bool. share: random part of the points to load."""
    parts, rng = [], np.random.default_rng(seed)
    for f in sorted(Path(folder).glob("[-0-9]*.npz")):
        d = np.load(f)
        P = d["P"]
        k = np.ones(len(P), bool) if keep is None else keep(P[:, 0].astype(float) + C[0], P[:, 1].astype(float) + C[1])
        k &= rng.random(len(P)) < share
        parts.append([P[k], d["rgb"][k], d["seen"][k], d["h"][k]])
    return [np.concatenate(v) for v in zip(*parts)]


if __name__ == "__main__":
    site, out = ro.Site(sys.argv[1]), Path(sys.argv[2])
    s = setup(site, sys.argv[3:])
    X = depths(s, out / "depth")
    s.keep_images = 8
    points(s, X, out / "points", lambda x, y: site.inside(x + C[0], y + C[1], site.mapped))
    tiles(s, out / "points", out / "tiles")
    print(len(load(out / "tiles", site.public_2026)[0]), "points")

#!/usr/bin/env python3
"""Ribbon Oaks: drone cloud of 27 December 2026, in the same frame as the LiDAR.

    python scripts/ribbon_oaks_drone.py PYLIDARTERRAIN_FOLDER OUT_FOLDER PHOTO_FOLDER [PHOTO_FOLDER ...]

Uses the solved cameras as they are. Depth maps are kept in OUT_FOLDER, so a stopped run carries on.
"""
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ribbon_oaks as ro  # noqa: E402
from fp2t import sweep  # noqa: E402

C = np.array(ro.CENTRE)
PATCH = (85., 185., -47., 53.)     # 100 m around trees 89, 240 and 112, metres from CENTRE


def setup(site, photo_folders, box=PATCH, **kw):
    cams = {int(k.dji_number): (np.array([[k.r11, k.r12, k.r13], [k.r21, k.r22, k.r23], [k.r31, k.r32, k.r33]]),
                                np.array([k.easting, k.northing, k.height_ahd]) - C) for k in site.cams.itertuples()}
    k = site.cams.iloc[0]
    return sweep.Sweep(cams, [[k.fx, 0, k.cx], [0, k.fy, k.cy], [0, 0, 1]], [k.k1, k.k2, k.p1, k.p2], (4096, 3072),
                       sweep.find_photos(photo_folders), lambda x, y: site.ground(np.asarray(x) + C[0], np.asarray(y) + C[1]) - C[2], box, **kw)


def depths(s, out, log=print):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    X, t = {}, time.time()
    todo = [n for n in s.roi if len(s.neighbours(n)) >= 2]
    for j, n in enumerate(todo):
        f = out / f"{n}.npy"
        if f.exists():
            X[n] = np.load(f, mmap_mode="r")
            continue
        x = s.depth(n)
        np.save(out / f"tmp{n}.npy", x)
        (out / f"tmp{n}.npy").rename(f)
        X[n] = x
        log(f"{j + 1}/{len(todo)} photo {n}, {time.time() - t:.0f} s", flush=True)
    return X


if __name__ == "__main__":
    site = ro.Site(sys.argv[1])
    s = setup(site, sys.argv[3:])
    P, rgb, seen = s.fuse(depths(s, Path(sys.argv[2]) / "depth"))
    np.savez(Path(sys.argv[2]) / "patch.npz", P=P.astype(np.float32), rgb=rgb, seen=seen.astype(np.uint8))
    print(len(P), "points")

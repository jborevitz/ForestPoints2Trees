"""Ground height, stray-point removal and LAS export."""
import numpy as np
import pandas as pd
from scipy import ndimage as ndi


def ground_surface(P, q=.05):
    """Return a function (x, y) -> ground height, from a 1 m low-percentile grid."""
    o = np.floor(P[:, :2].min(0))
    ij = (P[:, :2] - o).astype(int)
    W, H = ij.max(0) + 1
    g = pd.DataFrame({"k": ij[:, 1] * W + ij[:, 0], "z": P[:, 2]}).groupby("k").z.quantile(q)
    a = np.full(H * W, np.nan)
    a[g.index] = g.values
    a = a.reshape(H, W)
    a = a[tuple(ndi.distance_transform_edt(np.isnan(a), return_distances=False, return_indices=True))]
    med = ndi.median_filter(a, 13)
    a = np.where(a < med - 1.5, med, a)                      # pits below ground
    disc = np.hypot(*np.mgrid[-9:10, -9:10]) <= 9
    low = ndi.grey_opening(a, footprint=disc)                # removes crowns up to ~18 m wide
    G = ndi.gaussian_filter(np.where(a - low < .6, a, low), 1.2)
    return lambda x, y: ndi.map_coordinates(
        G, [np.atleast_1d(y) - o[1] - .5, np.atleast_1d(x) - o[0] - .5], order=1, mode="nearest")


def clean(P, max_height=24., voxel=.35, min_voxels=40):
    """Drop points far above/below ground and small floating clumps. Returns (keep, height)."""
    gz = ground_surface(P)
    h = P[:, 2] - gz(P[:, 0], P[:, 1])
    keep = (h > -1) & (h < max_height)
    t = np.nonzero(keep & (h > 1))[0]
    if len(t):
        k = np.floor((P[t] - P.min(0)) / voxel).astype(int) + 1
        occ = np.zeros(k.max(0) + 2, bool)
        occ[tuple(k.T)] = True
        lab, _ = ndi.label(occ, np.ones((3, 3, 3)))
        keep[t[np.bincount(lab[occ])[lab[tuple(k.T)]] < min_voxels]] = False
    return keep, h


def write_las(path, P, rgb, origin, epsg=32755):
    import laspy
    import pyproj
    hd = laspy.LasHeader(point_format=2, version="1.2")
    hd.offsets, hd.scales = list(origin), [.001] * 3
    hd.add_crs(pyproj.CRS.from_epsg(epsg))
    las = laspy.LasData(hd)
    las.x, las.y, las.z = (P + np.asarray(origin)).T
    las.red, las.green, las.blue = (rgb.astype(np.uint16) * 257).T
    las.write(str(path))


def read_las(path, origin):
    import laspy
    las = laspy.read(str(path))
    P = np.c_[las.x, las.y, las.z] - np.asarray(origin)
    return P, (np.c_[las.red, las.green, las.blue] // 257).astype(np.uint8)

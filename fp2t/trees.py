"""Measure trees and turn crowns into closed 3D objects."""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree


def measure(P, h, x, y, crown_width, min_h=1.5, cell=.25):
    """Height (99th percentile), and the share of the crown circle that has points.

    `crown_cover` is a survey-quality number as much as a tree trait: a thin crown and a
    poorly overlapped flight both lower it. Only compare it between like-for-like flights.
    """
    r = crown_width / 2
    m = (np.hypot(P[:, 0] - x, P[:, 1] - y) < r) & (h > min_h)
    if m.sum() < 200:
        return dict(points=int(m.sum()), height_m=np.nan, crown_cover=0.)
    cells = len(np.unique(np.floor(P[m][:, :2] / cell).astype(int), axis=0))
    return dict(points=int(m.sum()), height_m=float(np.percentile(h[m], 99)),
                crown_cover=min(1., cells * cell ** 2 / (np.pi * r * r)))


def assign(P, centres, widths, slack=1.08):
    """Index of the nearest crown (scaled by its width) for each point, or -1."""
    d = np.stack([np.hypot(P[:, 0] - x, P[:, 1] - y) / (w / 2 * slack) for (x, y), w in zip(centres, widths)])
    return np.where(d.min(0) < 1, d.argmin(0), -1)


def mesh_crown(P, rgb, cell=.24, blur=.75, level=.22, min_faces=200):
    """Closed surface around the observed foliage (marching cubes on point occupancy).

    It wraps what the photos saw. It is slightly thicker than the foliage, and undersides
    are missing unless angled photos saw them, so do not read it as crown volume yet.
    """
    import trimesh
    from skimage.measure import marching_cubes
    lo = P.min(0) - 1
    shape = np.ceil((P.max(0) + 1 - lo) / cell).astype(int) + 1
    occ = np.zeros(shape, bool)
    occ[tuple(np.floor((P - lo) / cell).astype(int).T)] = True
    d = ndi.gaussian_filter(ndi.binary_closing(occ).astype(np.float32), blur)
    V, F, _, _ = marching_cubes(np.pad(d, 1), level)
    m = trimesh.Trimesh((V - 1) * cell + lo + cell / 2, F)
    parts = [p for p in m.split(only_watertight=False) if len(p.faces) >= min_faces]
    if not parts:
        return None
    m = trimesh.util.concatenate(parts)
    trimesh.smoothing.filter_taubin(m, iterations=3)
    m.fix_normals(multibody=True)
    _, nn = cKDTree(P).query(m.vertices, k=min(3, len(P)))
    c = rgb[nn].reshape(len(m.vertices), -1, 3).mean(1).astype(np.uint8)
    m.visual.vertex_colors = np.c_[c, np.full(len(c), 255, np.uint8)]
    return m

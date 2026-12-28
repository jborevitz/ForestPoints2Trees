"""Plane sweep on a made-up steep forest: a small box, and the same photos in a box 1 km long."""
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fp2t import sweep  # noqa: E402

TREES = [(-8., 0., 14., 11.), (10., 6., 20., 13.)]           # x, y, height, crown width
SLOPE = .17                                                  # 170 m of relief over 1 km
CELL, W, H, F = .12, 480, 360, 320.
SMALL, BIG = (-25., 25., -20., 20.), (-500., 500., -20., 20.)


def ground(x, y):
    return SLOPE * np.asarray(x, float)


def surface(x, y):
    z = np.zeros(np.broadcast(x, y).shape)
    for a, b, h, w in TREES:
        r = np.hypot(x - a, y - b) / (w / 2)
        z = np.maximum(z, np.where(r < 1, h - 4 * r ** 2, 0))
    return z + ground(x, y)


@pytest.fixture(scope="module")
def photos():
    rng, n = np.random.default_rng(0), 1400
    tex = sum(ndi.gaussian_filter(rng.random((n, n, 3)), (k, k, 0)) * k for k in (1.2, 3, 8))
    tex = np.clip((tex - tex.mean()) / tex.std() * 45 + 125, 0, 255).astype(np.uint8)
    R, cams, imgs = np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1.]]), {}, {}
    u, v = np.meshgrid(np.arange(W), np.arange(H))
    dx, dy = (u - W / 2) / F, -(v - H / 2) / F
    for i, (cx, cy) in enumerate((a, b) for a in (-24, -12, 0, 12, 24) for b in (-12, 0, 12)):
        c = np.array([cx, cy, 70. + SLOPE * cx])
        t, hit = np.full((H, W), 30.), np.zeros((H, W), bool)
        while not hit.all() and t.min() < 95:
            hit |= c[2] - t <= surface(cx + dx * t, cy + dy * t)
            t = np.where(hit, t, t + .05)
        X, Y = cx + dx * t, cy + dy * t
        imgs[i], cams[i] = tex[(Y / CELL + n / 2).astype(int) % n, (X / CELL + n / 2).astype(int) % n], (R, c)
    return cams, imgs


def make(photos, box, **kw):
    cams, imgs = photos
    K = [[F, 0, W / 2], [0, F, H / 2], [0, 0, 1]]
    return sweep.Sweep(cams, K, np.zeros(4), (W, H), imgs, ground, box, scale=1., threads=2, read=lambda im: im, **kw)


@pytest.fixture(scope="module")
def clouds(photos):
    out = []
    for box in (SMALL, BIG):
        s = make(photos, box)
        P, _, _ = s.fuse({n: s.depth(n) for n in s.roi})
        out.append(P[(np.abs(P[:, 0]) < 22) & (np.abs(P[:, 1]) < 17)])
    return out


def test_a_long_box_keeps_the_photos_and_their_own_heights(photos):
    a, b = make(photos, SMALL), make(photos, BIG)
    assert set(a.roi) == set(b.roi) == set(photos[0])
    for n in b.roi:
        lo, hi, steps = b.heights(n)
        assert b.zrange[n][1] - b.zrange[n][0] < 80 and 240 <= steps <= 400
    assert not make(photos, BIG, wanted=lambda x, y: x > 200).roi


def test_points_lie_on_the_surface_in_both_boxes(clouds):
    for P in clouds:
        err = np.abs(P[:, 2] - surface(P[:, 0], P[:, 1]))
        assert len(P) > 20_000 and np.median(err) < .25
        for x, y, h, w in TREES:
            k = np.hypot(P[:, 0] - x, P[:, 1] - y) < w / 2
            assert abs(np.percentile(P[k, 2] - ground(P[k, 0], P[k, 1]), 99) - h) < .8


def test_smoothing_is_the_same_with_threads():
    c = np.random.default_rng(1).random((37, 53, 20), np.float32)
    assert (sweep.smooth_cost(c.copy()) == sweep.smooth_cost(c.copy(), threads=4)).all()

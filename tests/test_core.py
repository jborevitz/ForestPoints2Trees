"""End-to-end check on a made-up forest where we know the right answers."""
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fp2t import cloud, dense, mission, trees, web  # noqa: E402

TREES = [("A", -6., 0., 9., 7.), ("B", 8., 3., 6., 6.)]      # id, x, y, height, crown width
SLOPE = .04
CELL = .05


def height(x, y):
    z = np.zeros(np.broadcast(x, y).shape)
    for _, cx, cy, H, w in TREES:
        r = np.hypot(x - cx, y - cy) / (w / 2)
        z = np.maximum(z, np.where(r < 1, H - 2.5 * r ** 2, 0))
    return z + SLOPE * x


@pytest.fixture(scope="module")
def survey():
    rng = np.random.default_rng(0)
    n = 1400
    tex = sum(ndi.gaussian_filter(rng.random((n, n, 3)), (s, s, 0)) * s for s in (1.2, 3, 8))
    tex = np.clip((tex - tex.mean()) / tex.std() * 45 + 125, 0, 255).astype(np.uint8)
    w, h, f = 480, 360, 325.
    K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.]])
    R = np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1.]])
    cams, imgs = {}, {}
    u, v = np.meshgrid(np.arange(w), np.arange(h))
    d = np.stack([(u - w / 2) / f, -(v - h / 2) / f], -1)
    for i, (cx, cy) in enumerate((a, b) for a in (-10, -5, 0, 5, 10) for b in (-5, 0, 5)):
        c = np.array([cx, cy, 30.])
        t = np.full((h, w), 30 - 12.)                         # march down until we hit the surface
        hit = np.zeros((h, w), bool)
        while not hit.all() and t.min() < 34:
            hit |= c[2] - t <= height(cx + d[..., 0] * t, cy + d[..., 1] * t)
            t = np.where(hit, t, t + .03)
        X, Y = cx + d[..., 0] * t, cy + d[..., 1] * t
        imgs[str(i)] = tex[(Y / CELL + n / 2).astype(int) % n, (X / CELL + n / 2).astype(int) % n]
        cams[str(i)] = (R, c)
    s = dense.Survey(cams, K, np.zeros(4), (w, h), imgs, {k: (-90., 0.) for k in cams}, lambda x, y: -.8, scale=1., max_tree=14)
    P, rgb, _ = s.fuse(log=lambda *_: None)
    keep, hh = cloud.clean(P)
    return P[keep], rgb[keep], hh[keep]


def test_points_lie_on_the_surface(survey):
    P, _, _ = survey
    top = np.abs(P[:, 2] - height(P[:, 0], P[:, 1]))
    assert len(P) > 50_000 and np.median(top) < .1


def test_tree_heights(survey):
    P, _, h = survey
    for _, x, y, H, w in TREES:
        m = trees.measure(P, h, x, y, w)
        assert abs(m["height_m"] - H) < .4
        assert m["crown_cover"] > .8


def test_strays_are_removed(survey):
    P, _, _ = survey
    bad = np.r_[np.random.default_rng(1).normal([0, -8, 12], .1, (60, 3)), [[2., 2., 60.]]]
    keep, _ = cloud.clean(np.r_[P, bad])
    assert not keep[-61:].any() and keep[:-61].mean() > .99


def test_mesh_and_web_export(survey, tmp_path):
    P, rgb, h = survey
    tall = h > 1.5
    own = trees.assign(P[tall], [(t[1], t[2]) for t in TREES], [t[4] for t in TREES])
    meshes = {t[0]: trees.mesh_crown(P[tall][own == i], rgb[tall][own == i]) for i, t in enumerate(TREES)}
    assert all(m.is_watertight for m in meshes.values())
    j = web.export(tmp_path, "s", P, rgb, h, (0, 0, 0), [(t[0], t[1], t[2], t[3], t[4]) for t in TREES], meshes, 4000, 4000)
    assert (tmp_path / "s.bin").stat().st_size == 12 * (j["n"] + j["nv"]) + 4 * j["ni"]
    assert json.loads((tmp_path / "s.json").read_text())["trees"][0][0] == "A"


def test_shared_centre_keeps_trees_still(survey, tmp_path):
    """Two surveys covering different ground must put a tree, and its points, in the same place."""
    P, rgb, h = survey
    kw = dict(centre=(1., 2., 3.), ground=lambda xy: SLOPE * xy[:, 0], height_step=1 / 6, height_max=35)
    out = []
    for name, k in (("a", np.ones(len(P), bool)), ("b", P[:, 0] > -4)):
        j = web.export(tmp_path, name, P[k], rgb[k], h[k], (0, 0, 0), [("B", 8., 3., 6., 6.)], n_tall=10**6, n_low=10**6, **kw)
        q = np.frombuffer((tmp_path / f"{name}.bin").read_bytes(), "<u2", 4 * j["n"]).reshape(-1, 4)[:, :3] / 65535 * j["scale"] + j["off"]
        out.append((j["trees"], q[q[:, 0] > -4].max(0)))
        assert np.abs(q.max(0) + kw["centre"] - P[k].max(0)).max() < .01
    assert out[0][0] == out[1][0] and np.abs(out[0][1] - out[1][1]).max() < .01


def test_las_round_trip(survey, tmp_path):
    P, rgb, _ = survey
    o = (695800, 6095800, 0)
    cloud.write_las(tmp_path / "a.las", P, rgb, o)
    P2, rgb2 = cloud.read_las(tmp_path / "a.las", o)
    assert np.abs(P - P2).max() < .002 and (rgb == rgb2).all()


def test_mission(tmp_path):
    dummy = tmp_path / "dummy.kmz"
    kml = '<kml xmlns:wpml="x"><Document><Folder><wpml:autoFlightSpeed>2.5</wpml:autoFlightSpeed>{}</Folder></Document></kml>'
    with zipfile.ZipFile(dummy, "w") as z:
        z.writestr("wpmz/template.kml", kml.format(""))
        z.writestr("wpmz/waylines.wpml", kml.format("<Placemark></Placemark><Placemark></Placemark>"))
    pts = mission.add_helpers(mission.lawnmower(-36, 36, -25, 25) + mission.inward_ring(-36, 36, -25, 25))
    legs = [np.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(pts, pts[1:])]
    assert max(legs) < 60
    pts = mission.follow_ground(pts, lambda x, y: SLOPE * x, (-36, 0), 38)
    ll = lambda x, y: (149 + x / 90900, -35 + y / 110950)
    r = mission.write_kmz(tmp_path / "o.kmz", dummy, pts, ll, max_height=45)
    way = zipfile.ZipFile(tmp_path / "o.kmz").read("wpmz/waylines.wpml").decode()
    assert way.count("<Placemark>") == r["waypoints"] == len(pts)
    assert max(map(float, re.findall(r"executeHeight>([\d.]+)<", way))) == r["highest_m"] <= 45
    with pytest.raises(ValueError):
        mission.write_kmz(tmp_path / "o2.kmz", dummy, pts, ll, max_height=39)


def test_overlap_matches_the_flight():
    f, s = mission.overlap(38, 4, 7, tree=15)
    assert .82 < f < .87 and .77 < s < .82

"""Pack a survey for docs/index.html: one .bin (points, then tree objects) and one .json.

.bin layout, little-endian: points uint16 x,y,z,shade; points uint8 r,g,b,height*10;
mesh vertices uint16 x,y,z,shade; mesh uint8 r,g,b,height*10; triangles uint32.
Heights are stored in steps of 0.1 m (up to 25.5 m) unless `height_step` says otherwise.
"""
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


def export(out_dir, survey_id, P, rgb, h, origin, trees, meshes=(), n_tall=800_000, n_low=300_000,
           gap=.11, dist=110, seed=3, centre=None, ground=None, epsg=32755, height_step=.1,
           height_max=20, focus=(0, 0, 2), max_dist=600, colour=True, shade=None):
    """trees: rows of (id, x, y, height_m, crown_width_m); meshes: {id: trimesh}.

    centre: the point put at the middle of the viewer, in the same coordinates as P. Give every
    survey of a site the same one, or the trees jump when switching. By default each survey is
    centred on its own points. ground: function (n, 2) -> ground height, in place of P[:, 2] - h.
    height_max: top of the height colours. colour=False: the survey has no photo colour.
    shade: brightness of each point, 0 to 1, to show the shape of the ground.
    """
    rng, out = np.random.default_rng(seed), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    gt, gz = cKDTree(P[::20, :2]), (P[:, 2] - h)[::20]
    ground = ground or (lambda xy: gz[gt.query(xy)[1]])
    h8 = lambda v: np.clip(v / height_step, 0, 255)
    V, near = np.zeros((0, 3)), np.zeros(len(P), bool)
    M = list(dict(meshes).values())
    if M:
        V = np.concatenate([m.vertices for m in M])
        N = np.concatenate([m.vertex_normals for m in M])
        C = np.concatenate([np.asarray(m.visual.vertex_colors)[:, :3] for m in M]).astype(float)
        base = np.cumsum([0] + [len(m.vertices) for m in M])
        F = np.concatenate([m.faces + base[i] for i, m in enumerate(M)]).astype("<u4")
        near = (cKDTree(V).query(P, distance_upper_bound=.55)[0] < .55) & (h > 1.5)
    pick = lambda i, n: rng.choice(i, min(len(i), n), False)
    a = rng.permutation(np.r_[pick(np.nonzero(~near & (h > .6))[0], n_tall), pick(np.nonzero(~near & (h <= .6))[0], n_low)])
    ix = np.r_[a, pick(np.nonzero(near)[0], 90_000)].astype(int)
    ctr = np.asarray(centre, float) if centre is not None else np.r_[(P[:, :2].min(0) + P[:, :2].max(0)) / 2, np.median(P[h < .6, 2])]
    al = np.r_[P[ix], V]
    lo, span = al.min(0), np.ptp(al, 0)
    q = lambda x, w: np.c_[np.round((x - lo) / span * 65535), w].astype("<u2")
    parts = [q(P[ix], np.full(len(ix), 65535) if shade is None else np.asarray(shade)[ix] * 65535), np.c_[rgb[ix], h8(h[ix])].astype(np.uint8)]
    if M:
        L = np.array([-.45, -.35, .82]) / np.linalg.norm([-.45, -.35, .82])
        parts += [q(V, (.42 + .58 * np.clip(N @ L, 0, 1)) * 65535),
                  np.c_[np.clip(C * 1.25, 0, 255), h8(V[:, 2] - ground(V[:, :2]))].astype(np.uint8), F]
    (out / f"{survey_id}.bin").write_bytes(b"".join(np.ascontiguousarray(p).tobytes() for p in parts))
    rows = [[t, round(x - ctr[0], 1), round(y - ctr[1], 1), round(float(np.ravel(ground(np.array([[x, y]])))[0]) + H - ctr[2] + 1, 1), round(H, 1), round(w, 1)]
            for t, x, y, H, w in trees if np.isfinite(H)]
    meta = dict(id=survey_id, n=len(ix), n_other=len(a), nv=len(V), ni=int(F.size) if M else 0,
                scale=span.tolist(), off=(lo - ctr).tolist(), focus=list(focus), dist=dist, gap=gap,
                max_dist=max_dist, height_step=height_step, height_max=height_max, colour=colour,
                full_points=len(P), **{f"origin_epsg{epsg}": [round(float(o + c), 2) for o, c in zip(origin, ctr)]}, trees=rows)
    (out / f"{survey_id}.json").write_text(json.dumps(meta, allow_nan=False))
    return meta

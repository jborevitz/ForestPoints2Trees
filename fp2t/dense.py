"""Multi-view plane-sweep stereo for tree crowns. CPU only, no CUDA needed.

For each photo we test ~200 heights. At each height the neighbouring photos are warped onto
the photo and compared (normalised cross-correlation at three window sizes). The best few
neighbours are averaged, so a branch hidden in one view does not spoil the match. The cost
volume is smoothed (semi-global matching), and a point is kept only when several photos
agree on where it is.
"""
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np


def smooth_cost(cost, p1=.05, p2=.6):
    """Semi-global aggregation along four directions. cost: (H, W, heights)."""
    out = np.zeros_like(cost)

    def path(c, o):
        L = c[0].copy()
        o[0] += L
        for i in range(1, len(c)):
            m = L.min(1, keepdims=True)
            a = np.full_like(L, 1e3); a[:, 1:] = L[:, :-1] + p1
            b = np.full_like(L, 1e3); b[:, :-1] = L[:, 1:] + p1
            L = c[i] + np.minimum(np.minimum(L, a), np.minimum(b, m + p2)) - m
            o[i] += L
    ct, ot = cost.transpose(1, 0, 2), out.transpose(1, 0, 2)
    for c, o in ((cost, out), (cost[::-1], out[::-1]), (ct, ot), (ct[::-1], ot[::-1])):
        path(c, o)
    return out


class Survey:
    """cams: {name: (R, centre)} with R world->camera; K: 3x3 for full-size photos;
    dist: OpenCV (k1, k2, p1, p2); images: {name: BGR array} or a function name -> array;
    angles: {name: (pitch, yaw)} in degrees; ground_z: function (x, y) -> lowest ground height."""

    def __init__(s, cams, K, dist, size, images, angles, ground_z, scale=.2, max_tree=22.):
        s.cams, s.angles, s.ground_z, s.max_tree = cams, angles, ground_z, max_tree
        s.w, s.h = int(size[0] * scale), int(size[1] * scale)
        K = np.asarray(K, float)
        s.f = K[0, 0] * scale
        s.K = np.array([[s.f, 0, s.w / 2], [0, s.f, s.h / 2], [0, 0, 1.]])
        s.maps = cv2.initUndistortRectifyMap(K, np.asarray(dist, float), None, s.K, (s.w, s.h), cv2.CV_32FC1)
        s._get = images if callable(images) else images.__getitem__
        s._cache, s.blur = {}, max(.8, .4 / scale)

    @classmethod
    def from_colmap(cls, rec, photo_dir, inv, **kw):
        c = list(rec.cameras.values())[0]
        fx, fy, cx, cy, *d = c.params
        cams = {}
        for i in rec.images.values():
            if i.has_pose:
                cams[i.name] = (i.cam_from_world().matrix()[:, :3], i.projection_center())
        P = np.array([p.xyz for p in rec.points3D.values()])

        def ground_z(x, y):
            q = P[np.hypot(P[:, 0] - x, P[:, 1] - y) < 30, 2]
            return np.percentile(q if len(q) > 30 else P[:, 2], 3)
        ang = {r.file: (r.pitch, r.yaw) for r in inv.itertuples()}
        return cls(cams, [[fx, 0, cx], [0, fy, cy], [0, 0, 1]], d, (c.width, c.height),
                   lambda n: cv2.imread(str(photo_dir / n)), ang, ground_z, **kw)

    def image(s, n):
        if n not in s._cache:
            s._cache[n] = cv2.remap(cv2.GaussianBlur(s._get(n), (0, 0), s.blur), *s.maps, cv2.INTER_LINEAR)
        return s._cache[n]

    def neighbours(s, n):
        """Photos taken 3.5 m or more away that look the same way."""
        p, y = s.angles[n]
        down, near = p < -80, []
        for m in s.cams:
            pm, ym = s.angles[m]
            if m == n or (pm < -80) != down or abs((ym - y + 180) % 360 - 180) > 25:
                continue
            b = np.linalg.norm(s.cams[m][1] - s.cams[n][1])
            if 3.5 < b < (13 if down else 22):
                near.append((b, m))
        near.sort()
        k = min(6 if down else 4, len(near))
        return [near[i][1] for i in sorted(set(np.linspace(0, len(near) - 1, k).round().astype(int)))] if k else []

    def depth(s, n, steps=208, windows=(5, 11, 21)):
        """Vertical distance below the camera for each pixel (NaN where unknown)."""
        nb = s.neighbours(n)
        R1, c1 = s.cams[n]
        zg = c1[2] - s.ground_z(*c1[:2])
        lo, hi = 1 / (zg + 5), 1 / max(zg - s.max_tree, 9)
        inv, Ki = np.linspace(lo, hi, steps), np.linalg.inv(s.K)
        gray = lambda k: cv2.cvtColor(s.image(k), cv2.COLOR_BGR2GRAY).astype(np.float32)

        def stats(g, w):
            m = cv2.blur(g, (w, w))
            return m, np.sqrt(np.maximum(cv2.blur(g * g, (w, w)) - m * m, 1.))
        g1 = gray(n)
        st, gs = [stats(g1, w) for w in windows], [gray(m) for m in nb]
        nv = np.array([0, 0, 1.]) @ R1.T
        vol = np.empty((s.h, s.w, steps), np.float32)

        def one(k):
            scores = []
            for m, g in zip(nb, gs):
                R2, c2 = s.cams[m]
                R, t = R2 @ R1.T, R2 @ (c1 - c2)
                H = s.K @ (R + np.outer(t, -nv * inv[k])) @ Ki
                w2 = cv2.warpPerspective(g, H, (s.w, s.h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=-1.)
                ok = cv2.erode((w2 > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
                z = 0
                for w, (m1, s1) in zip(windows, st):
                    m2, s2 = stats(w2, w)
                    z = z + (cv2.blur(g1 * w2, (w, w)) - m1 * m2) / (s1 * s2)
                scores.append(np.where(ok, z / len(windows), -.2))
            a = np.sort(np.stack(scores), 0)
            top = 3 if len(nb) > 4 else 2 if len(nb) > 2 else 1
            vol[:, :, k] = 1 - a[-top:].mean(0)
        with ThreadPoolExecutor(8) as ex:
            list(ex.map(one, range(steps)))
        S = smooth_cost(vol)
        k = S.argmin(2)
        I, J = np.indices(k.shape)
        kk = k.clip(1, steps - 2)
        a, b, c = S[I, J, kk - 1], S[I, J, kk], S[I, J, kk + 1]
        den = a - 2 * b + c
        off = np.where(den > 1e-6, .5 * (a - c) / np.maximum(den, 1e-6), 0).clip(-.5, .5)
        h = (1 / (lo + (kk + off) * (hi - lo) / (steps - 1))).astype(np.float32)
        h[(k == 0) | (k == steps - 1)] = np.nan
        return h

    def points(s, n, h):
        R, c = s.cams[n]
        u, v = np.meshgrid(np.arange(s.w), np.arange(s.h))
        ray = np.stack([(u - s.K[0, 2]) / s.f, (v - s.K[1, 2]) / s.f, np.ones(u.shape)], -1) @ R
        return c + ray * (h / -ray[..., 2])[..., None]

    def fuse(s, agree=3, tol=.35, max_range=42., voxel=.06, others=22, log=print):
        """Run every photo, keep points that `agree` other photos place within `tol` metres."""
        X, e = {}, 8
        for j, n in enumerate(s.cams):
            if len(s.neighbours(n)) < 2:
                continue
            p = s.points(n, s.depth(n)).astype(np.float32)
            p[np.hypot(p[..., 0] - s.cams[n][1][0], p[..., 1] - s.cams[n][1][1]) > max_range] = np.nan
            X[n] = p
            if j % 20 == 0:
                log(f"depth {j + 1}/{len(s.cams)}")
        P, Q, A = [], [], []
        for n in X:
            ok = np.isfinite(X[n][..., 2])
            ok[:e] = ok[-e:] = False
            ok[:, :e] = ok[:, -e:] = False
            x, cnt = X[n][ok].astype(float), np.zeros(int(ok.sum()), int)
            for m in sorted((m for m in X if m != n), key=lambda m: np.linalg.norm(s.cams[m][1] - s.cams[n][1]))[:others]:
                R, c = s.cams[m]
                q = (x - c) @ R.T
                z = np.where(q[:, 2] > 1, q[:, 2], 1)
                u = np.rint(q[:, 0] / z * s.f + s.K[0, 2])
                v = np.rint(q[:, 1] / z * s.f + s.K[1, 2])
                i = np.nonzero((q[:, 2] > 1) & (u >= e) & (u < s.w - e) & (v >= e) & (v < s.h - e))[0]
                d = np.linalg.norm(X[m][v[i].astype(int), u[i].astype(int)] - x[i], axis=1)
                cnt[i] += d < tol
            k = cnt >= agree
            P.append(x[k]); Q.append(s.image(n)[ok][k][:, ::-1]); A.append(cnt[k])
        P, Q, A = map(np.concatenate, (P, Q, A))
        o = np.argsort(-A, kind="stable")
        P, Q, A = P[o], Q[o], A[o]
        _, ix = np.unique(np.floor(P / voxel).astype(np.int64), axis=0, return_index=True)
        return P[ix], Q[ix], A[ix]

"""Plane-sweep stereo for steep sites and tilted photos, taken 60 to 110 m up.

The same idea as dense.py, with four changes:
- photos are paired by the angle between their views of the ground, not by distance flown
- only heights from 2.5 m below to `max_tree` above the known ground are tested at each pixel
- only the part of each photo that shows the wanted box is processed, which saves memory
- each kept point is the mean of the places the agreeing photos put it
"""
import re
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

NAME = re.compile(r"dji_fly_\d{8}_\d{6}_(\d{4})_[^/]*\.jpe?g$", re.I)


def find_photos(folders):
    """{dji_number: (zip or None, name)}: the largest copy of each photo, loose or zipped."""
    best = {}
    for d in folders:
        for p in Path(d).rglob("*"):
            if p.name.startswith(".") or not p.is_file():
                continue
            if p.suffix.lower() == ".zip":
                items = [(i.file_size, str(p), i.filename) for i in zipfile.ZipFile(p).infolist()]
            else:
                items = [(p.stat().st_size, None, str(p))]
            for size, z, name in items:
                m = NAME.search(name)
                if m and "__MACOSX" not in name and size > best.get(int(m[1]), (0,))[0]:
                    best[int(m[1])] = (size, z, name)
    return {k: v[1:] for k, v in best.items()}


def read_photo(entry):
    z, name = entry
    b = zipfile.ZipFile(z).read(name) if z else Path(name).read_bytes()
    return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)


def smooth_cost(cost, p1=.05, p2=.6):
    """As dense.smooth_cost, one direction at a time so that only one extra volume is needed."""
    out = np.zeros_like(cost)

    def path(c, o):
        L = c[0].copy()
        o[0] += L
        a, b = np.full_like(L, 1e3), np.full_like(L, 1e3)
        for i in range(1, len(c)):
            m = L.min(1, keepdims=True)
            np.add(L[:, :-1], p1, out=a[:, 1:])
            np.add(L[:, 1:], p1, out=b[:, :-1])
            np.minimum(L, a, out=L)
            np.minimum(L, b, out=L)
            np.minimum(L, m + p2, out=L)
            L += c[i]
            L -= m
            o[i] += L
    ct, ot = cost.transpose(1, 0, 2), out.transpose(1, 0, 2)
    for c, o in ((cost, out), (cost[::-1], out[::-1]), (ct, ot), (ct[::-1], ot[::-1])):
        path(c, o)
    return out


class Sweep:
    """cams: {number: (R world->camera, centre)}; K, dist: OpenCV lens for full-size photos;
    photos: {number: entry for `read`}; ground: function (x, y) -> height; box: (x0, x1, y0, y1).
    All coordinates are relative to one local origin."""

    def __init__(s, cams, K, dist, size, photos, ground, box, scale=.4, max_tree=42., max_range=170.,
                 threads=4, read=read_photo):
        s.cams, s.photos, s.ground, s.box = cams, photos, ground, box
        s.max_tree, s.threads, s.read = max_tree, threads, read
        s.size, s.w, s.h = tuple(size), int(size[0] * scale), int(size[1] * scale)
        K = np.asarray(K, float)
        s.f = K[0, 0] * scale
        s.K = np.array([[s.f, 0, s.w / 2], [0, s.f, s.h / 2], [0, 0, 1.]])
        s.maps = cv2.initUndistortRectifyMap(K, np.asarray(dist, float), None, s.K, (s.w, s.h), cv2.CV_32FC1)
        s.blur, s._cache = max(.5, .35 / scale), {}
        x, y = [a.ravel() for a in np.meshgrid(np.linspace(box[0], box[1], 21), np.linspace(box[2], box[3], 21))]
        g = ground(x, y)
        s.zmin, s.zmax = g.min() - 2.5, g.max() + max_tree
        pts = np.r_[np.c_[x, y, g - 2], np.c_[x, y, g + 25]]
        s.roi, s.aim = {}, {}
        for n, (R, c) in cams.items():
            q = (pts - c) @ R.T
            z = np.maximum(q[:, 2], 1)
            u, v = q[:, 0] / z * s.f + s.w / 2, q[:, 1] / z * s.f + s.h / 2
            ok = (q[:, 2] > 5) & (np.linalg.norm(q, axis=1) < max_range) & (u > 0) & (u < s.w) & (v > 0) & (v < s.h)
            if n not in photos or ok.mean() < .04:
                continue
            r = (max(0, int(u[ok].min()) - 12), min(s.w, int(u[ok].max()) + 12),
                 max(0, int(v[ok].min()) - 12), min(s.h, int(v[ok].max()) + 12))
            if min(r[1] - r[0], r[3] - r[2]) < 80:
                continue
            s.roi[n] = r
            low = ok & (np.arange(len(pts)) < len(x))
            s.aim[n] = pts[low if low.any() else ok].mean(0)        # middle of the ground it shows

    def image(s, n):
        if n not in s._cache:
            im = s.read(s.photos[n])
            if im.shape[1::-1] != s.size:
                raise ValueError(f"photo {n} is {im.shape[1::-1]}, expected {s.size}")
            s._cache[n] = cv2.remap(cv2.GaussianBlur(im, (0, 0), s.blur), *s.maps, cv2.INTER_LINEAR)
        return s._cache[n]

    def neighbours(s, n, most=6):
        """Photos that see the same ground from 4 to 24 degrees away, best near 10."""
        a, c = s.aim[n], s.cams[n][1]
        d1, out = np.linalg.norm(c - a), []
        for m in s.roi:
            R, k = s.cams[m]
            q = R @ (a - k)
            if m == n or q[2] < 5 or abs(q[0] / q[2] * s.f) > s.w * .5 or abs(q[1] / q[2] * s.f) > s.h * .5:
                continue
            d2 = np.linalg.norm(k - a)
            ang = np.degrees(np.arccos(np.clip((c - a) @ (k - a) / d1 / d2, -1, 1)))
            if 4 < ang < 24 and .6 < d2 / d1 < 1.65:
                out.append((abs(np.log(ang / 10)), m))
        return [m for _, m in sorted(out)[:most]]

    def depth(s, n, steps=240, windows=(5, 9, 17)):
        """World points (h, w, 3) for the used part of photo n; NaN where unknown."""
        nb = s.neighbours(n)
        R1, c1 = s.cams[n]
        x0, x1, y0, y1 = s.roi[n]
        H, W = y1 - y0, x1 - x0
        lo, hi = 1 / (c1[2] - s.zmin), 1 / max(c1[2] - s.zmax, 12.)
        inv = np.linspace(lo, hi, steps)
        Ki = np.linalg.inv(s.K - np.array([[0, 0, x0], [0, 0, y0], [0, 0, 0]]))
        u, v = np.meshgrid(np.arange(W), np.arange(H))
        ray = np.stack([u, v, np.ones_like(u)], -1) @ Ki.T @ R1
        with np.errstate(invalid="ignore"):
            ray = ray / np.where(ray[..., 2] < -.02, -ray[..., 2], np.nan)[..., None]      # per metre of drop

        def gray(k):
            return cv2.cvtColor(s.image(k), cv2.COLOR_BGR2GRAY).astype(np.float32)

        def stats(g, w):
            m = cv2.blur(g, (w, w))
            return m, np.sqrt(np.maximum(cv2.blur(g * g, (w, w)) - m * m, 1.))
        g1 = gray(n)[y0:y1, x0:x1].copy()
        st, gs = [stats(g1, w) for w in windows], [gray(m) for m in nb]
        nv = np.array([0, 0, 1.]) @ R1.T
        vol = np.empty((H, W, steps), np.float32)
        top = 3 if len(nb) > 4 else 2 if len(nb) > 2 else 1
        q8 = np.nan_to_num(cv2.resize(ray, (W // 8 + 1, H // 8 + 1), interpolation=cv2.INTER_LINEAR), nan=1e3)

        def one(k):
            scores = []
            for m, g in zip(nb, gs):
                R2, c2 = s.cams[m]
                R, t = R2 @ R1.T, R2 @ (c1 - c2)
                M = s.K @ (R + np.outer(t, -nv * inv[k])) @ Ki
                w2 = cv2.warpPerspective(g, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=-1.)
                ok = cv2.erode((w2 > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
                z = 0
                for w, (m1, s1) in zip(windows, st):
                    m2, s2 = stats(w2, w)
                    z = z + (cv2.blur(g1 * w2, (w, w)) - m1 * m2) / (s1 * s2)
                scores.append(np.where(ok, z / len(windows), -.2))
            a = np.sort(np.stack(scores), 0)
            p = c1 + q8 / inv[k]
            hh = p[..., 2] - s.ground(p[..., 0].ravel(), p[..., 1].ravel()).reshape(p.shape[:2])
            bad = cv2.resize(((hh < -2.5) | (hh > s.max_tree)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
            vol[:, :, k] = 1 - a[-top:].mean(0) + 1.5 * bad
        with ThreadPoolExecutor(s.threads) as ex:
            list(ex.map(one, range(steps)))
        S = smooth_cost(vol)
        k = S.argmin(2)
        I, J = np.indices(k.shape)
        kk = k.clip(1, steps - 2)
        a, b, c = S[I, J, kk - 1], S[I, J, kk], S[I, J, kk + 1]
        den = a - 2 * b + c
        off = np.where(den > 1e-6, .5 * (a - c) / np.maximum(den, 1e-6), 0).clip(-.5, .5)
        d = 1 / (lo + (kk + off) * (hi - lo) / (steps - 1))
        d[(k == 0) | (k == steps - 1) | (vol[I, J, k] > .75)] = np.nan
        return (c1 + ray * d[..., None]).astype(np.float32)

    def colour(s, n):
        x0, x1, y0, y1 = s.roi[n]
        return s.image(n)[y0:y1, x0:x1, ::-1]

    def fuse(s, X, agree=3, tol=.6, voxel=.1, others=30, e=8):
        """X: {number: depth(number)}. Keep points that `agree` other photos put within `tol` metres."""
        P, Q, A = [], [], []
        for n, x in X.items():
            ok = np.isfinite(x[..., 2])
            ok[:e] = ok[-e:] = False
            ok[:, :e] = ok[:, -e:] = False
            with np.errstate(invalid="ignore"):
                ok &= (x[..., 0] > s.box[0]) & (x[..., 0] < s.box[1]) & (x[..., 1] > s.box[2]) & (x[..., 1] < s.box[3])
            x = x[ok].astype(float)
            cnt, tot = np.zeros(len(x), int), x.copy()
            for m in sorted((m for m in X if m != n), key=lambda m: np.linalg.norm(s.cams[m][1] - s.cams[n][1]))[:others]:
                R, c = s.cams[m]
                r = s.roi[m]
                q = (x - c) @ R.T
                z = np.maximum(q[:, 2], 1)
                u = np.rint(q[:, 0] / z * s.f + s.w / 2) - r[0]
                v = np.rint(q[:, 1] / z * s.f + s.h / 2) - r[2]
                i = np.nonzero((q[:, 2] > 1) & (u >= e) & (u < r[1] - r[0] - e) & (v >= e) & (v < r[3] - r[2] - e))[0]
                y = X[m][v[i].astype(int), u[i].astype(int)]
                g = np.linalg.norm(y - x[i], axis=1) < tol
                cnt[i[g]] += 1
                tot[i[g]] += y[g]
            k = cnt >= agree
            P.append(tot[k] / (1 + cnt[k])[:, None])
            Q.append(s.colour(n)[ok][k])
            A.append(cnt[k])
        P, Q, A = map(np.concatenate, (P, Q, A))
        o = np.argsort(-A, kind="stable")
        P, Q, A = P[o], Q[o], A[o]
        _, ix = np.unique(np.floor(P / voxel).astype(np.int64), axis=0, return_index=True)
        return P[ix], Q[ix], A[ix]

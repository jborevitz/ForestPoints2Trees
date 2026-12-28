"""Plane-sweep stereo for steep sites and tilted photos, taken 60 to 110 m up.

The box can be 100 m or 1 km across: test heights, and the part of each photo used, come from
the ground that photo sees, not from the whole box.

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
from threading import Lock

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


def smooth_cost(cost, p1=.05, p2=.6, threads=1):
    """As dense.smooth_cost, one direction at a time so that only one extra volume is needed.
    Lines along a direction do not affect each other, so they are shared between threads."""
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
    with ThreadPoolExecutor(threads) as ex:
        for c, o in ((cost, out), (cost[::-1], out[::-1]), (ct, ot), (ct[::-1], ot[::-1])):
            cut = np.linspace(0, c.shape[1], (4 * threads if threads > 1 else 1) + 1).astype(int)
            list(ex.map(lambda i: path(c[:, cut[i]:cut[i + 1]], o[:, cut[i]:cut[i + 1]]), range(len(cut) - 1)))
    return out


class Sweep:
    """cams: {number: (R world->camera, centre)}; K, dist: OpenCV lens for full-size photos;
    photos: {number: entry for `read`}; ground: function (x, y) -> height; box: (x0, x1, y0, y1).
    wanted: optional function (x, y) -> bool, True where points are needed inside the box.
    All coordinates are relative to one local origin."""

    def __init__(s, cams, K, dist, size, photos, ground, box, scale=.4, max_tree=42., max_range=170.,
                 threads=4, read=read_photo, wanted=None, keep_images=60):
        s._lock = Lock()
        s.cams, s.photos, s.ground, s.box = cams, photos, ground, box
        s.max_tree, s.threads, s.read = max_tree, threads, read
        s.size, s.w, s.h = tuple(size), int(size[0] * scale), int(size[1] * scale)
        K = np.asarray(K, float)
        s.f = K[0, 0] * scale
        s.K = np.array([[s.f, 0, s.w / 2], [0, s.f, s.h / 2], [0, 0, 1.]])
        s.maps = cv2.initUndistortRectifyMap(K, np.asarray(dist, float), None, s.K, (s.w, s.h), cv2.CV_32FC1)
        s.blur, s._cache, s.keep_images = max(.5, .35 / scale), {}, keep_images
        # points about 5 m apart over the box
        gx, gy = [np.linspace(a, b, max(2, round((b - a) / 5) + 1)) for a, b in (box[:2], box[2:])]
        x, y = [a.ravel() for a in np.meshgrid(gx, gy)]
        each = (box[1] - box[0]) * (box[3] - box[2]) / len(x)       # m2 that one point stands for
        if wanted is not None:
            k = np.asarray(wanted(x, y), bool)
            x, y = x[k], y[k]
        g = ground(x, y)
        gg = np.r_[g, g]
        pts = np.r_[np.c_[x, y, g - 2], np.c_[x, y, g + 25]]
        s.roi, s.aim, s.zrange = {}, {}, {}
        for n, (R, c) in cams.items():
            q = (pts - c) @ R.T
            z = np.maximum(q[:, 2], 1)
            u, v = q[:, 0] / z * s.f + s.w / 2, q[:, 1] / z * s.f + s.h / 2
            ok = (q[:, 2] > 5) & (np.linalg.norm(q, axis=1) < max_range) & (u > 0) & (u < s.w) & (v > 0) & (v < s.h)
            if n not in photos or ok.sum() / 2 * each < 400:       # sees under 400 m2 of it
                continue
            r = (max(0, int(u[ok].min()) - 12), min(s.w, int(u[ok].max()) + 12),
                 max(0, int(v[ok].min()) - 12), min(s.h, int(v[ok].max()) + 12))
            if min(r[1] - r[0], r[3] - r[2]) < 80:
                continue
            s.roi[n] = r
            s.zrange[n] = gg[ok].min() - 2.5, gg[ok].max() + max_tree
            low = ok & (np.arange(len(pts)) < len(x))
            s.aim[n] = pts[low if low.any() else ok].mean(0)        # middle of the ground it shows

    def image(s, n):
        with s._lock:
            return s._image(n)

    def _image(s, n):
        if n not in s._cache:
            im = s.read(s.photos[n])
            if im.shape[1::-1] != s.size:
                raise ValueError(f"photo {n} is {im.shape[1::-1]}, expected {s.size}")
            while len(s._cache) >= s.keep_images:
                s._cache.pop(next(iter(s._cache)))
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

    def heights(s, n, least=240, most=400, step=.0123):
        """(lo, hi, steps) of 1/drop for photo n. A step is at most `step` of the drop to the ground,
        the median of the approved 100 m patch, unless that needs more than `most` steps."""
        c, (z0, z1) = s.cams[n][1][2], s.zrange[n]
        lo, hi = 1 / (c - z0), 1 / max(c - z1, 12.)
        drop = c - s.aim[n][2]
        return lo, hi, int(np.clip(np.ceil((hi - lo) * drop / step) + 1, least, most))

    def depth(s, n, steps=None, windows=(5, 9, 17)):
        """World points (h, w, 3) for the used part of photo n; NaN where unknown."""
        nb = s.neighbours(n)
        R1, c1 = s.cams[n]
        x0, x1, y0, y1 = s.roi[n]
        H, W = y1 - y0, x1 - x0
        lo, hi, auto = s.heights(n)
        steps = steps or auto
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

        ys, xs = [np.linspace(0, m, k) for m, k in ((H, q8.shape[0]), (W, q8.shape[1]))]

        def one(k):
            """Cost of plane k where its height is possible; 2.5 elsewhere."""
            out = np.full((H, W), 2.5, np.float32)
            p = c1 + q8 / inv[k]
            hh = p[..., 2] - s.ground(p[..., 0].ravel(), p[..., 1].ravel()).reshape(p.shape[:2])
            bad = (hh < -2.5) | (hh > s.max_tree)
            i, j = np.nonzero(~bad)
            if not len(i):
                return out
            r0, r1 = max(0, int(ys[i.min()]) - 24), min(H, int(ys[i.max()]) + 24)
            c0, c3 = max(0, int(xs[j.min()]) - 24), min(W, int(xs[j.max()]) + 24)
            cut, size = np.s_[r0:r1, c0:c3], (c3 - c0, r1 - r0)
            a1, best = g1[cut], []
            for m, g in zip(nb, gs):
                R2, c2 = s.cams[m]
                R, t = R2 @ R1.T, R2 @ (c1 - c2)
                M = s.K @ (R + np.outer(t, -nv * inv[k])) @ Ki @ np.array([[1, 0, c0], [0, 1, r0], [0, 0, 1.]])
                w2 = cv2.warpPerspective(g, M, size, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=-1.)
                ok = cv2.erode((w2 > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
                z = 0
                for w, (m1, s1) in zip(windows, st):
                    m2, s2 = stats(w2, w)
                    z = z + (cv2.blur(a1 * w2, (w, w)) - m1[cut] * m2) / (s1[cut] * s2)
                z = np.where(ok, z / len(windows), np.float32(-.2))
                for q in range(len(best)):                 # keep the `top` best scores, best first
                    best[q], z = np.maximum(best[q], z), np.minimum(best[q], z)
                if len(best) < top:
                    best.append(z)
            bad = cv2.resize(bad.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)[cut]
            out[cut] = 1 - sum(best) / top + 1.5 * bad
            return out

        def block(k):
            """16 planes at a time: writing them one by one into `vol` is slow."""
            vol[:, :, k:k + 16] = np.stack([one(i) for i in range(k, min(k + 16, steps))], -1)
        with ThreadPoolExecutor(s.threads) as ex:
            list(ex.map(block, range(0, steps, 16)))
        S = smooth_cost(vol, threads=s.threads)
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

    def agreed(s, X, n, agree=3, tol=.6, others=30, e=8):
        """Points of photo n that `agree` other photos put within `tol` metres: (P, rgb, count)."""
        x = np.asarray(X[n])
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
        return tot[k] / (1 + cnt[k])[:, None], s.colour(n)[ok][k], cnt[k]

    @staticmethod
    def thin(P, Q, A, voxel=.1):
        """One point per voxel: the one most photos agree on, the earliest if several tie."""
        o = np.argsort(-A, kind="stable")
        P, Q, A = P[o], Q[o], A[o]
        _, ix = np.unique(np.floor(P / voxel).astype(np.int64), axis=0, return_index=True)
        return P[ix], Q[ix], A[ix]

    def fuse(s, X, voxel=.1, keep=None, **kw):
        """X: {number: depth(number)}. One cloud of the agreed points. keep: optional function
        (x, y) -> bool. Each photo is thinned as it is done, which saves memory on a large box
        and leaves the same points as thinning once at the end."""
        parts = []
        for n in X:
            a = s.agreed(X, n, **kw)
            if keep is not None:
                k = keep(a[0][:, 0], a[0][:, 1])
                a = tuple(v[k] for v in a)
            parts.append(s.thin(*a, voxel))
        return s.thin(*map(np.concatenate, zip(*parts)), voxel)

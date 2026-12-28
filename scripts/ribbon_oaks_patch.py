"""Review file for the 100 m test patch: LiDAR and drone cloud, cropped to the same square."""
import json

import numpy as np

import ribbon_oaks as ro
import standalone
from fp2t import trees, web

C = np.array(ro.CENTRE)


def review(site, box, P, rgb, h, out, data, n_tall=380_000, n_low=140_000):
    """P: drone points relative to ro.CENTRE; h: height above the LiDAR ground."""
    L = site.P - C
    lh = site.P[:, 2] - site.ground(site.P[:, 0], site.P[:, 1])
    k = (L[:, 0] > box[0]) & (L[:, 0] < box[1]) & (L[:, 1] > box[2]) & (L[:, 1] < box[3]) & (lh > -1) & (lh < 45)
    L, lh = L[k], lh[k]
    rows = [r for r in site.rows() if box[0] < r[1] < box[1] and box[2] < r[2] < box[3]]
    g = lambda xy: site.ground(xy[:, 0] + C[0], xy[:, 1] + C[1]) - C[2]
    x, y = (box[0] + box[1]) / 2, (box[2] + box[3]) / 2
    kw = dict(centre=(0, 0, 0), ground=g, epsg=28355, height_step=1 / 6, height_max=35, dist=150, max_dist=600,
              focus=(x, y, float(g(np.array([[x, y]]))[0]) + 6))
    web.export(data, "ribbon-oaks_2018-02", L, np.full((len(L), 3), 190, np.uint8), lh, C, rows, gap=.75, colour=False,
               shade=np.where(lh < .6, site.hillshade(L[:, 0] + C[0], L[:, 1] + C[1]), 1), **kw)
    web.export(data, "ribbon-oaks_2026-12-27", P, rgb, h, C, rows, n_tall=n_tall, n_low=n_low, gap=.2, **kw)
    s = json.loads((ro.SITE / "site.json").read_text())
    s["name"] = "Ribbon Oaks test patch"
    s["surveys"].append(dict(date="2026-12-27", label="Drone, 27 December 2026", note="Test patch, 100 m across, from 78 photos."))
    names = {r["tree"]: r for r in ro.csv.DictReader(open(ro.SITE / "species_names.csv"))}
    s["trees"] = {}
    for t, a, b, H, w in rows:
        n = names.get(t, {})
        inside = min(a - box[0], box[1] - a, b - box[2], box[3] - b) > w / 2
        m = trees.measure(P, h, a, b, w) if inside else {}
        e = dict(type=n.get("species", ""), basis=n.get("basis", ""), notes=n.get("note", ""), crown="",
                 h={ro.LIDAR: H}, cover={}, points={ro.LIDAR: int(site.crowns.returns[int(t)])})
        if m and np.isfinite(m["height_m"]):
            e["h"]["2026-12-27"], e["points"]["2026-12-27"] = m["height_m"], m["points"]
        s["trees"][t] = e
    return standalone.pack(out, s, data), s

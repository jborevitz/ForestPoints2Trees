#!/usr/bin/env python3
"""Example: an overhead grid plus an inward-looking angled loop over a rectangle.

  python scripts/make_mission.py DUMMY.kmz OUT.kmz --center -35.2610 149.1542 --size 72 50 --height 38 --max-height 45
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fp2t import mission as m  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("template"); ap.add_argument("out")
ap.add_argument("--center", type=float, nargs=2, required=True, metavar=("LAT", "LON"))
ap.add_argument("--size", type=float, nargs=2, default=(72, 50), metavar=("EAST_M", "NORTH_M"))
ap.add_argument("--height", type=float, required=True, help="metres above take-off; FLAT GROUND ONLY")
ap.add_argument("--max-height", type=float, required=True, help="your legal or site limit")
ap.add_argument("--line-gap", type=float, default=7.)
ap.add_argument("--speed", type=float, default=2.)
ap.add_argument("--photo-every", type=float, default=2., help="seconds, for the overlap estimate")
ap.add_argument("--tree", type=float, default=15., help="tree height for the overlap estimate")
a = ap.parse_args()

lat0, lon0 = a.center
w, h = a.size[0] / 2, a.size[1] / 2
ll = lambda x, y: (lon0 + x / (111_320 * math.cos(math.radians(lat0))), lat0 + y / 110_950)
pts = m.add_helpers(m.lawnmower(-w, w, -h, h, a.line_gap) + m.inward_ring(-w, w, -h, h))
pts = [(x, y, a.height, *r) for x, y, *r in pts]
print(m.write_kmz(a.out, a.template, pts, ll, a.speed, a.max_height))
f, s = m.overlap(a.height, a.speed * a.photo_every, a.line_gap, a.tree)
print(f"overlap at the top of a {a.tree:g} m tree: {f:.0%} forward, {s:.0%} side")

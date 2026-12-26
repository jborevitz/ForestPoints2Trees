"""Plan repeatable flights and write them into a DJI Fly waypoint file (.kmz).

DJI Fly has no import button. Save a dummy waypoint plan in the app, use its .kmz as
`template`, then put the new file back under exactly the same name. See docs/FLIGHTS.md.
"""
import re
import zipfile
import xml.dom.minidom as minidom

import numpy as np

DOWN, ANGLED = -90, -60


def footprint(height, width_px=4096, height_px=3072, focal_px=2736.):
    """Ground covered by one straight-down photo: (across, along) in metres."""
    return width_px / focal_px * height, height_px / focal_px * height


def overlap(height, photo_gap_m, line_gap_m, tree=0., **cam):
    """(forward, side) overlap at the top of a tree of height `tree`."""
    across, along = footprint(height - tree, **cam)
    return 1 - photo_gap_m / along, 1 - line_gap_m / across


def lawnmower(x0, x1, y0, y1, gap=7., heading=90, pitch=DOWN):
    """East-west lines from north to south, camera always facing `heading`."""
    out = []
    for i, y in enumerate(np.arange(y1, y0 - 1e-6, -gap)):
        for x in ((x0, x1) if i % 2 == 0 else (x1, x0)):
            out.append((float(x), float(y), heading, pitch))
    return out


def inward_ring(x0, x1, y0, y1, pitch=ANGLED, inset=5.):
    """One loop with the camera tilted and looking in from each side."""
    return [(x0, y0 + inset, 90, pitch), (x0, y1, 90, pitch), (x0 + inset, y1, 180, pitch), (x1 - inset, y1, 180, pitch),
            (x1, y1 - inset, -90, pitch), (x1, y0, -90, pitch), (x1 - inset, y0, 0, pitch), (x0 + inset, y0, 0, pitch)]


def add_helpers(points, step=20.):
    """Split long legs. DJI Fly rounds corners and bowed 72 m legs by up to ~12 m in our
    26 Dec 2026 flight; helper points should hold the line. Not yet flight-tested."""
    out = [(*points[0], False)]
    for a, b in zip(points, points[1:]):
        n = int(np.hypot(b[0] - a[0], b[1] - a[1]) // step)
        same = a[2] == b[2] and a[3] == b[3]
        for k in range(1, n + 1) if same else ():
            t = k / (n + 1)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, b[2], b[3], True))
        out.append((*b, False))
    return out


def follow_ground(points, ground, takeoff_xy, agl):
    """Heights above take-off that keep `agl` metres above `ground(x, y)`."""
    g0 = ground(*takeoff_xy)
    return [(x, y, round(float(agl + ground(x, y) - g0), 1), *rest) for x, y, *rest in points]


def write_kmz(path, template, points, to_lonlat, speed=2., max_height=None):
    """points: (x, y, height_above_takeoff, heading, pitch[, is_helper]). Max 200 points."""
    if len(points) > 200:
        raise ValueError("DJI Fly allows 200 waypoints per mission")
    top = max(p[2] for p in points)
    if max_height is not None and top > max_height:
        raise ValueError(f"highest waypoint is {top} m, above the {max_height} m you set")
    z = zipfile.ZipFile(template)
    tpl, way = z.read("wpmz/template.kml").decode(), z.read("wpmz/waylines.wpml").decode()
    t = lambda n, v: f"<wpml:{n}>{v}</wpml:{n}>"

    def action(gid, a, b, trigger, aid, func, params):
        return ("<wpml:actionGroup>" + t("actionGroupId", gid) + t("actionGroupStartIndex", a) + t("actionGroupEndIndex", b)
                + t("actionGroupMode", "parallel") + "<wpml:actionTrigger>" + t("actionTriggerType", trigger)
                + "</wpml:actionTrigger><wpml:action>" + t("actionId", aid) + t("actionActuatorFunc", func)
                + "<wpml:actionActuatorFuncParam>" + "".join(t(*p) for p in params)
                + "</wpml:actionActuatorFuncParam></wpml:action></wpml:actionGroup>\n")
    marks = ""
    for i, (x, y, h, head, pitch, *rest) in enumerate(points):
        lon, lat = to_lonlat(x, y)
        turn = "toPointAndPassWithContinuityCurvature" if rest and rest[0] else "toPointAndStopWithDiscontinuityCurvature"
        marks += f"<Placemark><Point><coordinates>{lon:.7f},{lat:.7f}</coordinates></Point>" + t("index", i) + t("executeHeight", h) + t("waypointSpeed", speed)
        marks += ("<wpml:waypointHeadingParam>" + t("waypointHeadingMode", "smoothTransition") + t("waypointHeadingAngle", head)
                  + t("waypointPoiPoint", "0.000000,0.000000,0.000000") + t("waypointHeadingAngleEnable", 1)
                  + t("waypointHeadingPathMode", "followBadArc") + t("waypointHeadingPoiIndex", 0) + "</wpml:waypointHeadingParam>")
        marks += "<wpml:waypointTurnParam>" + t("waypointTurnMode", turn) + t("waypointTurnDampingDist", 0) + "</wpml:waypointTurnParam>" + t("useStraightLine", 1) + "\n"
        if i == 0:
            marks += action(0, 0, 0, "reachPoint", 0, "gimbalRotate", [
                ("gimbalHeadingYawBase", "aircraft"), ("gimbalRotateMode", "absoluteAngle"), ("gimbalPitchRotateEnable", 1),
                ("gimbalPitchRotateAngle", pitch), ("gimbalRollRotateEnable", 1), ("gimbalRollRotateAngle", 0),
                ("gimbalYawRotateEnable", 0), ("gimbalYawRotateAngle", 0), ("gimbalRotateTimeEnable", 0),
                ("gimbalRotateTime", 0), ("payloadPositionIndex", 0)])
        if i < len(points) - 1:
            marks += action(1, i, i + 1, "betweenAdjacentPoints", i + 1, "gimbalEvenlyRotate", [
                ("gimbalPitchRotateAngle", points[i + 1][4]), ("gimbalRollRotateAngle", 0), ("payloadPositionIndex", 0)])
        marks += "<wpml:waypointGimbalHeadingParam>" + t("waypointGimbalPitchAngle", pitch) + t("waypointGimbalYawAngle", 0) + "</wpml:waypointGimbalHeadingParam></Placemark>\n"
    a, b = way.index("<Placemark>"), way.rindex("</Placemark>") + len("</Placemark>")
    way = re.sub(r"(autoFlightSpeed>)[\d.]+", rf"\g<1>{speed}", way[:a] + marks + way[b:])
    minidom.parseString(way)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr("wpmz/template.kml", tpl)
        out.writestr("wpmz/waylines.wpml", way)
    d = sum(np.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(points, points[1:]))
    return dict(waypoints=len(points), length_m=round(float(d)), minutes_flying=round(float(d) / speed / 60, 1), highest_m=top)

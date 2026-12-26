"""Read DJI photo metadata: position, height, camera angle, exposure."""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pyproj
from PIL import Image


def inventory(folder, epsg=32755):
    """One row per JPG in `folder`. Easting/northing are in `epsg` (default UTM 55S)."""
    rows = []
    for p in sorted(Path(folder).iterdir()):
        if p.suffix.lower() not in (".jpg", ".jpeg") or p.name.startswith("."):
            continue
        with open(p, "rb") as fh:
            d = dict(re.findall(r'drone-dji:(\w+)="([^"]*)"', fh.read(600_000).decode("latin1")))
        im = Image.open(p)
        exif = im.getexif()
        x = exif.get_ifd(0x8769)
        num = lambda k: float(d[k]) if k in d else np.nan
        rows.append(dict(
            file=p.name, width=im.width, height=im.height, model=exif.get(272),
            time=x.get(36867), exposure_s=float(x.get(33434) or 0), iso=x.get(34855),
            f35=x.get(41989), lat=num("GpsLatitude"), lon=num("GpsLongitude"),
            alt_abs=num("AbsoluteAltitude"), alt_rel=num("RelativeAltitude"),
            pitch=num("GimbalPitchDegree"), yaw=num("GimbalYawDegree")))
    df = pd.DataFrame(rows)
    if len(df):
        t = pyproj.Transformer.from_crs(4326, epsg, always_xy=True)
        df["E"], df["N"] = t.transform(df.lon.values, df.lat.values)
        df["time"] = pd.to_datetime(df.time, format="%Y:%m:%d %H:%M:%S")
        df["gap_s"] = df.time.diff().dt.total_seconds()
    return df

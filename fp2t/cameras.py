"""Solve camera positions with COLMAP and place them on the map using GPS."""
import shutil
from pathlib import Path

import numpy as np


def focal_px(width, height, f35=24.0):
    """Focal length in pixels from the 35 mm equivalent (diagonal definition)."""
    return float(np.hypot(width, height) * f35 / 43.27)


def solve(photo_dir, inv, out_dir, origin, refine_focal=True, max_px=2800, max_features=8000):
    """Structure from motion for the photos in `inv` (see photos.inventory).

    refine_focal: use True only when the set includes angled photos. With straight-down
    photos alone, focal length and flying height trade off against each other and the
    vertical scale can be badly wrong (we saw 27 m instead of about 36 m).
    Returns (reconstruction, report). Coordinates are metres relative to `origin` (E, N, Z).
    """
    import pycolmap
    out = Path(out_dir)
    shutil.rmtree(out, ignore_errors=True)
    (out / "sparse").mkdir(parents=True)
    db = out / "db.db"
    w, h = int(inv.width.iloc[0]), int(inv.height.iloc[0])
    f = focal_px(w, h, float(inv.f35.iloc[0] or 24))

    ro = pycolmap.ImageReaderOptions()
    ro.camera_model = "OPENCV"
    ro.camera_params = f"{f},{f},{w / 2},{h / 2},0,0,0,0"
    eo = pycolmap.FeatureExtractionOptions()
    eo.use_gpu, eo.max_image_size = False, max_px
    eo.sift.max_num_features = max_features
    pycolmap.extract_features(db, photo_dir, image_names=sorted(inv.file),
                              camera_mode=pycolmap.CameraMode.SINGLE,
                              reader_options=ro, extraction_options=eo)
    mo = pycolmap.FeatureMatchingOptions()
    mo.use_gpu = False
    pycolmap.match_exhaustive(db, matching_options=mo)
    po = pycolmap.IncrementalPipelineOptions()
    po.ba_refine_focal_length = refine_focal
    recs = pycolmap.incremental_mapping(db, photo_dir, out / "sparse", options=po)
    rec = max(recs.values(), key=lambda r: r.num_reg_images())

    ims = [i for i in rec.images.values() if i.has_pose]
    loc = inv.set_index("file").loc[[i.name for i in ims], ["E", "N", "alt_abs"]].values - np.asarray(origin, float)
    rr = pycolmap.RANSACOptions()
    rr.max_error = 4.0
    rec.transform(pycolmap.align_reconstruction_to_locations(rec, [i.name for i in ims], loc, 3, rr))
    res = np.array([i.projection_center() for i in ims]) - loc
    (out / "geo").mkdir()
    rec.write(out / "geo")
    return rec, dict(photos=len(inv), placed=len(ims), tie_points=len(rec.points3D),
                     reprojection_px=float(rec.compute_mean_reprojection_error()),
                     gps_rms_m=np.sqrt((res ** 2).mean(0)).round(2).tolist(),
                     camera=[c.params.round(4).tolist() for c in rec.cameras.values()])

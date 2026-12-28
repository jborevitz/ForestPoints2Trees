# Hand-off: compare the 2018 LiDAR with the 2026 drone data in 3D

Written 29 December 2026.

## Goal

Add **Ribbon Oaks** to the viewer in `docs/index.html`, as a tab straight after Duffy Ainslie. It should switch between **LiDAR 2018** and **Drone, 27 December 2026** while the camera stays put, the way the two Duffy Ainslie dates do. Fly around, compare, and tap a numbered tree for its details.

## Progress

**Step 1 is done** (live since 29 December 2026): the LiDAR is in its own tab, with 734 numbered crowns. **Step 2, the 100 m patch, is approved and live** (Justin, 29 December 2026). **Next is step 3, the whole area**, which he has also approved: it runs on his Mac, about 2 to 3 hours (an estimate). Show him the result, and check the photos for vehicles, before it goes public. `scripts/add_patch.py` moved the patch from the review file into the viewer.

Patch results (E 654205 to 654305, N 5966493 to 5966593, 78 photos, 6.4 million points):

- **Open ground:** drone minus LiDAR is +0.17 m (median of 245 points); 79% are within 0.3 m, and 10% to 90% runs from -0.08 to +0.38 m. Grass and litter may explain some of it. Not tested.
- **Trees 89, 240 and 112** sit under their numbers, with points over 92 to 95% of the crown circle.
- `fp2t/sweep.py` is the stereo, `scripts/ribbon_oaks_drone.py` runs it, `scripts/ribbon_oaks_patch.py` makes the review file. It took 18 minutes at 40% photo size with four threads on Justin's Mac (10 cores).
- A check of `sweep.py` on a made-up forest was started and never finished, and there is no automated test for it yet.
- Depth maps and the full patch cloud are on the Mac, in the Claude Science work folder, under `.cache`.

- `scripts/ribbon_oaks.py` holds what both surveys must share: one centre, one ground surface (LiDAR class 2), one mapped area and one tree list. Export the drone cloud with `Site(...).export("2026-12-27", ...)` and nothing will move when switching.
- Checked with a stand-in second survey: the view and labels stay put. `tests/test_core.py` covers the shared centre.
- The mapped area is where three or more photos look, 27.8 ha. The house pad, loop drive, tank and parking are cut out (E 653767 to 653884, N 5966566 to 5966658), as is a 12 m margin round LiDAR buildings. **Check the photos for vehicles parked elsewhere.**
- The LiDAR's GPS times fall on 16 February 2018 UTC, but the file header labels them as another time type. The viewer says "February 2018" until that is confirmed.
- Tree 112 has no entry in `species_names.csv`, so it shows a number only.

## What exists

| What | Where |
|---|---|
| Camera positions, 248 photos | `ribbon_oaks_cameras_2026-12-27.csv` here |
| 2018 LiDAR, clipped to the farm | [pylidarterrain](https://github.com/jborevitz/pylidarterrain), `data/point_clouds/avonside_Berridale201802_ELVIS_clip.laz` |
| 3,027 crowns | pylidarterrain, `examples/avonside_vegetation/data/avonside_tree_crowns_2018.csv`. **Tree number = row number, starting at 1 after the header** |
| Species names so far | `species_names.csv` here |
| Photos | Justin's Mac, `Documents/FarmDroneDec26shots` (forest) and `Documents/FarmDroneDec26shots2` (farm: loose files, plus two zips of originals for numbers 0449 to 0565) |

**Cameras.** Easting and northing are in the LiDAR frame (EPSG:28355) and heights are AHD. `r11` to `r33` is the world-to-camera rotation, so `x_cam = R (X - C)`, with x right, y down, z forward. The lens is OpenCV `k1, k2, p1, p2`, for 4096 x 3072 photos. Everything is already fitted to the LiDAR: do not solve or align it again. Match photos on `dji_number`, because Justin's Mac has two sizes of some photos.

## Suggested order

1. **LiDAR first.** Export the LiDAR alone and get the tab working. This needs no photos.
2. **Test the drone cloud on a small patch**, about 100 m across, around trees 89, 240 and 112. Show Justin before doing more.
3. **Then the whole area**, if the patch looks good.

## Things that will catch you out

- **Use one shared centre for both surveys.** `fp2t/web.py` centres each survey on its own points, so the trees would jump when switching. Pass in a common centre and check a tree stays put.
- **Keep the frame.** Work in EPSG:28355 and AHD. The rest of this repository uses EPSG:32755 for GPS positions, which differs by a metre or two.
- **Ground:** use LiDAR ground returns (class 2) for both surveys. `cloud.ground_surface` was tuned for flat parkland and this site is steep.
- **`fp2t/dense.py` is tuned for 38 m above ground.** These flights are at about 66 m (farm) and 99 m (forest). `max_range=42`, `max_tree=22`, `tol`, `voxel` and the photo spacing in `neighbours` all need to grow. The tallest crown here was 37 m in 2018, and `cloud.clean` drops everything above 24 m.
- **`Survey.neighbours` needs each photo's pitch and yaw.** Work them out from the rotation. The recorded yaw is about 16 degrees off in the forest.
- **Memory:** the Mac has about 16 GB. Ten threads at full size ground to a halt; four threads at half size ran well.
- **The LiDAR has no colour.** Offer height colouring for both. Photo colour on the LiDAR would be 2026 colour on 2018 shapes, so label it if you add it.
- **LiDAR dates:** the tile name says February 2018. The viewer expects a full date, so give it a label rather than inventing a day.
- **`build_index.py` needs** `site.json`, `trees.csv` and `measurements.csv`. Do not add `site.json` until the data files are ready, or the viewer lists an empty tab.
- **File size:** the Duffy file is 13 MB. Aim for about that per survey.

## Do not claim growth yet

The LiDAR has about 0.6 returns per square metre and often misses the treetop. The drone cloud will be far denser. A taller tree in 2026 may just be better sampled. Say so in the viewer, and show heights side by side without calling the difference growth.

## Before publishing

- The page is public. **Crop out the house pad, sheds and vehicles.** Ask Justin before anything goes live.
- Credit the LiDAR: (c) State of New South Wales (Spatial Services), through ELVIS. It is not covered by this repository's MIT licence. Check the terms allow publishing a thinned copy.

## Done when

- Switching dates keeps the same view, and open ground in the two surveys agrees within about 0.3 m.
- Trees 89, 240 and 2251 sit under their labels in both.
- It works on a phone.

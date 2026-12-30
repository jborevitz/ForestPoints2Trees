# Hand-off: Ribbon Oaks, 2018 LiDAR against the 2026 drone photos

Updated 29 December 2026, 11:05 am. Everything is on `main`. **The whole-area drone cloud is finished and live.**

## Done: whole-area drone cloud, live 29 December 2026

- 58.0 million points, 1.1 million shown, from 248 photos. 194 of the 734 numbered trees are measured in `measurements.csv`; the rest have no 2026 height.
- Checked before publishing (Justin approved the push): nothing north of the fence, nothing in the neighbour or vehicle boxes, tree labels identical to the LiDAR tab. On open ground the shown points sit 0.03 m above the LiDAR (median), 92% within 0.3 m, n = 24,463 LiDAR returns.
- The house pad, slab and site cut are shown, as Justin allowed on 29 December. Vehicles beside the slab are cut out.
- The 1 m ground model made from this cloud and the 2018 LiDAR is in pylidarterrain, `data/dem`.
- Still to do: the photo clean-up, and the missing photos listed below. No drone photos reach the lower creek.

Everything under this line was written before the run finished.

## Older notes: whole-area run, paused at 11:01 am on 29 December 2026

Justin stopped it to board a flight. **99 of 248 photos are done** (192 of 479 million pixels), all checked as complete. About 1 hour of depth maps is left, then joining the points, which has not been timed on the whole area. **Nothing new is on the public page.**

### To carry on

1. **Use the same Claude chat.** The finished depth maps are in its Claude Science work folder on RSB-077038 (name ends `55b294887c72`), in `.cache/ribbon/whole/depth`. A new chat gets a different folder and could not open that one the usual way.
2. Reconnect the Mac, plugged in and awake. Files on disk are kept; anything in memory may be gone.
3. The new photos (`part5`, 27 of 0660 to 0693) are already in the master folder. They have no solved cameras, so they do not go into this run.
4. Use the master photo folder as the only photo source, because Justin may have deleted the two old ones. It holds all 248 solved photos.
5. Run `scripts/ribbon_oaks_drone.py` with the output folder `.cache/ribbon/whole`, four threads and `cv2.setNumThreads(1)`. It skips what is done. **Do not change `fp2t/sweep.py` before it finishes**, or old and new depth maps will be mixed. Leave the Mac alone while it runs: other work slowed it by about a quarter.
6. Run `scripts/ribbon_oaks_whole.py` for the checks and a private review file. It has only been tried on a stand-in cloud. The review file may be about 15 MB.
7. Check open ground across the whole site, and trees 89, 240 and 2251. Look at the cloud from above for vehicles and people. Then show Justin.

### Done and checked

- **`fp2t/sweep.py` is fixed:** test heights come from the ground each photo sees, points are 5 m apart, and a photo is used if it sees 400 m2 or more. The old rule (4% of the box) would have used **no photos** on the whole area. `tests/test_sweep.py` tests it on a made-up steep forest.
- **It matches the approved patch.** Rebuilt from 77 of the 78 photos: trees 89, 112 and 240 are 26.3, 24.5 and 22.3 m, as before. 98% of the live patch's ground points and 96% of its tree points have a new point within 0.3 m. The ground is about 0.06 m lower than before.
- Photos 558 and 938 are skipped: fewer than two others see the same ground from a useful angle.
- **Cut at the north fence (Justin, 29 December):** the 2026 cloud stops at `NORTH_FENCE`, so the neighbour's house and shed are not shown. The line was traced on the photos to about 2 m. It removes 3.8 ha and 1 of the 734 numbered trees, none of them named. West of the road it is carried on straight; east of E 654160 the fence is lost under the trees and nothing is cut. **Justin approved this cut on 29 December.** Vehicles beside the slab are cut too. The LiDAR tab, already live, is not trimmed. No people were seen in a stitched overhead picture; the photos were not checked one by one.

### Ask Justin

- Should the public cloud show the house pad, slab and site cut? He said on 29 December that they need not be hidden: `Site.public_2026(pad=True)` shows them. `ribbon_oaks_whole.py` leaves them out for now.

### Photos

- **Master folder:** `RibbonOaks_photos_2026-12-27` in the same work folder. It has the largest copy of all 357 photos found, by flight, with `photo_list.csv`. Every file was checked against its source. **Clean-up is for the next session:** move the master to Documents, then Justin deletes `FarmDroneDec26shots` and `FarmDroneDec26shots2`. Everything in both, including `part5`, is in the master. Leave `DroneCardDec26` alone: it is another farm.
- **Still missing:** 0618, 0620 to 0659, 0680 to 0683, 0686, 0688, 0689, 0696 to 0698, 0724, 0739 to 0823, 0826, 0851 to 0856, 0946.
- **Only small copies:** 94 photos from 0566 to 0738.

Bare soil and erosion is a separate job, not started: [HANDOFF_GROUND.md](HANDOFF_GROUND.md).

The rest of this page was written before the run.

## Where it is up to

| Step | State |
|---|---|
| 1. 2018 LiDAR in its own viewer tab | Done and live: 734 numbered crowns, 27.8 ha |
| 2. Drone cloud for 100 m around trees 89, 240 and 112 | Done, approved by Justin, live |
| 3. Drone cloud for the whole area | **Approved by Justin, 99 of 248 photos done.** Show him the result before it goes public |

## Rules from Justin

- **Do not solve or align the cameras again.** They are already fitted to the LiDAR.
- The view must stay put when switching surveys, with the same tree numbers in both.
- Label trees with the names in `species_names.csv`, with how sure each one is.
- **Do not call height differences growth.** The LiDAR is sparse and misses treetops.
- Ask before anything new goes on the public page. Leave out the house pad, sheds and vehicles.

## Step 3: what to do

1. Connect to Justin's Mac (RSB-077038), plugged in, awake and online.
2. Open his two photo folders, read-only: `Documents/FarmDroneDec26shots` and `Documents/FarmDroneDec26shots2`. All 248 solved photos are there, some only inside the two zips. `sweep.find_photos` picks the largest copy of each.
3. The Mac cannot clone the repositories from a cell. Open `raw.githubusercontent.com` and download the files needed from this repository and pylidarterrain (it is public).
4. **Change `fp2t/sweep.py` first. It is only right for a small box:**
   - `depth` spreads its 240 test heights over the height range of the whole box. That is fine for 100 m, but the whole site has about 170 m of relief. Use the range of the ground each photo sees.
   - The 21 x 21 grid that finds each photo's useful part is too coarse for a box 1 km long. Use points about 5 m apart.
   - Try it on the patch again and compare with the results below before running everything.
5. Run all 248 photos with four threads. Depth maps are saved as they finish, so a stopped run carries on. Expect about 2 to 3 hours: the patch took about 12 seconds per million pixels, and the whole set is about 500 million. This is an estimate.
6. Keep only points where `Site.inside` is true. That crops the house pad and buildings.
7. **Look through the photos for vehicles and people** outside the cropped area, and crop those too.
8. Make the survey with `Site.export("2026-12-27", ...)`, about 13 MB. It uses the shared centre, ground and tree list, so nothing will jump.
9. Check it (below), show Justin, and only then replace the patch and change its note in `site.json`.

**Getting the result off the Mac.** Files copied from the Mac go to Justin, not to the workspace that pushes to GitHub. For the patch, `scripts/ribbon_oaks_patch.py` made one .html file, Justin attached it to the chat, and `scripts/add_patch.py` took the data out again. A 16 MB copy timed out on a slow connection and 7.5 MB worked.

## Results from the patch

E 654205 to 654305, N 5966493 to 5966593 (EPSG:28355). 78 photos, 6.4 million points, 520,000 shown.

- **Open ground:** drone minus LiDAR is +0.17 m (median of 245 points), 79% within 0.3 m, 10th to 90th percentile -0.08 to +0.38 m. Grass and litter may explain some of it. Not tested.
- **Trees sit under their numbers**, with points over 92 to 95% of the crown circle for these three:

| Tree | LiDAR 2018 | Drone 2026 (99th percentile) |
|---|---|---|
| 89 | 25.0 m | 26.3 m |
| 240 | 20.9 m | 22.3 m |
| 112 | 23.9 m | 24.5 m |

The two heights are measured differently, which is another reason not to read a change into them.

## Files

| What | Where |
|---|---|
| Shared centre, ground, mapped area, tree list; LiDAR export | `scripts/ribbon_oaks.py` |
| Stereo for steep ground and tilted photos | `fp2t/sweep.py` |
| Runs the stereo on a box | `scripts/ribbon_oaks_drone.py` |
| Review file, and moving it into the viewer | `scripts/ribbon_oaks_patch.py`, `scripts/standalone.py`, `scripts/add_patch.py` |
| Cameras, 248 photos | `ribbon_oaks_cameras_2026-12-27.csv` |
| LiDAR and crown table | [pylidarterrain](https://github.com/jborevitz/pylidarterrain), `data/point_clouds/` and `examples/avonside_vegetation/data/`. **Tree number = row number, from 1 after the header** |
| Full patch cloud and depth maps | On the Mac only, in the Claude Science work folder, under `.cache`. Can be rebuilt |

**Cameras.** Easting and northing are EPSG:28355, heights are AHD. `x_cam = R (X - C)`, with x right, y down, z forward. The lens is OpenCV `k1, k2, p1, p2`, for 4096 x 3072 photos. Match photos on `dji_number`.

## Done when

- Open ground agrees within about 0.3 m across the site, not only in the patch. The forest is less certain, with few open spots.
- Trees 89, 240 and 2251 sit under their labels in both surveys.
- It works on a real phone. So far it has only been tried at phone size in a desktop browser.

## Still open

- **LiDAR terms:** Spatial Services licenses its website material under CC BY 4.0 unless stated otherwise. Nothing specific to this tile was found, so check the terms that came with the download.
- **LiDAR date:** GPS times fall on 16 February 2018 UTC, but the file header is inconsistent. The viewer says February 2018.
- **Tree 112** has no entry in `species_names.csv`. No name has been checked on the ground.
- **Tests:** `fp2t/sweep.py` has no automated test. A check on a made-up forest was started and never finished.
- **Photos** 0620 to 0693 and 0739 to 0856 may still be on the drone. They have no solved cameras.

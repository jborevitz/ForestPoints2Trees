# Hand-off: bare soil, erosion and regrowth on the top farm

Written 29 December 2026. **A separate job from the tree work in [HANDOFF.md](HANDOFF.md). Not started.**

## Why

Justin Borevitz wants to follow ground cover and erosion where the soil has been disturbed. The site cut is shedding sand. The septic system went in last year and the ground is still badly disturbed. Salvation Jane (purple flowers) is coming up there and helps some, but it is not yet grass. There are no trees to measure here.

## Where

EPSG:28355, read off the 27 December photos to within a few metres.

| Area | Easting | Northing | What the photos show |
|---|---|---|---|
| Site cut and slab | 653823 to 653878 | 5966572 to 5966626 | Bare sandy soil, rock edge on the east and north, fine runoff lines in the south-east |
| Bare strip, below the septic tank or its trench | 653820 to 653840 | 5966670 to 5966692 | Pale, patchy bare ground |
| Septic trenches | 653808 to 653832 | 5966696 to 5966722 | Rows of pale bare soil with growth between; green lid near 653826, 5966693 |
| Loop drive and its drains | 653767 to 653836 | 5966594 to 5966660 | Gravel road, side drains, a channel through the middle |

The labels for the septic parts are a reading of the photos. Ask Justin to confirm them.

## What there is

- **27 December 2026 cloud:** the whole-area run keeps the pad, slab and septic area in its tiles (`scripts/ribbon_oaks_drone.py`, `Site.mapped`). Tiles `-3_0`, `-4_0`, `-3_1` and `-4_1` cover it. They are on the Mac only.
- **16 February 2026 drone cloud:** `data/point_clouds/avonside_drone_2026-02-16_10cm.laz` in pylidarterrain. **It covers these areas**, at about 80 to 120 points per square metre, except the last 2 to 3 m of the trenches (it stops at N 5966719.5). So two surveys ten months apart already exist. How well it lines up with the 2018 heights is not checked.
- **February 2018 LiDAR:** the ground before the build, about 0.6 points per square metre.
- **House pad flight, 27 December:** 39 straight-down photos, 38 at 2x zoom, plus **26 more found on 29 December** (0824 to 0850 without 0826, 12:13:04 to 12:14:36, 2x zoom, 48 to 68 m above launch), in `part4-20261228T233644Z-1-001.zip` in `Documents/FarmDroneDec26shots2`. They run west over the site cut and loop drive, then back east. Closest view of the bare soil, but no solved cameras.

## First steps

1. Compare 2018, February 2026 and December 2026 heights over the site cut. Cut and fill of tens of centimetres or more should show.
2. **Measure the noise first**, on the road and the slab. Drone against LiDAR was +0.17 m on open ground in the test patch, so erosion of a few centimetres cannot be seen between these surveys. Line surveys up on the slab and road, not on GPS.
3. Class the ground from the photos: bare soil, dry grass, green growth, purple flowers, rock. Check the classes against photos taken on foot.
4. Follow the runoff lines from the site cut downhill, to see where the sand goes.

## Missing photos

These would help here most. Numbers are the four digits after the time in the file name.

- **0620 to 0659, 0680 to 0683, 0686, 0688, 0689:** rest of the angled top farm flight (27 others, 0660 to 0693, were found on 29 December)
- **0001 to 0448:** should include the straight-down top farm flight
- **0739 to 0823:** by time, more of the house pad flight. 0826 is missing too
- **0851 to 0856:** not known

They need cameras solved against the 248 fixed ones, which must not move.

## Rules

- Show nothing north of the fence, nor the vehicles by the slab, in anything public (`Site.public_2026` in `scripts/ribbon_oaks.py`).
- Do not call a height difference erosion until it is larger than the noise in step 2.
- Ask Justin before publishing.

## Repeat flights

Same plan, same launch point, straight down and angled, near midday. After heavy rain and once a season would suit both questions.

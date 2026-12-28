# Data plan: from the drone card to each tree

**Read from the card, archive the originals once, and keep only small crops for each tree.** A drape does not need a new image. It needs the original photo, its camera position and the tree's ID, so any view can be drawn again when it is wanted.

This is a plan. The scripts for it are not written yet.

## The stream

| Step | Where | What happens | Kept? |
|---|---|---|---|
| 1. Card | microSD in a card reader | Read-only check: count, gaps, camera data, flight sorting, extras | Until steps 2 and 3 are verified |
| 2. Archive | External SSD, `site/date/flight/` | Copy the originals once and verify every file | Forever |
| 3. Second copy | University or cloud storage (to be chosen) | The same files, in another place | Forever |
| 4. Working space | Temporary folder on the computer | Line up photos, build 3D for chosen trees only | Deleted after each run |
| 5. Tree record | Small folder per date | Camera positions, a few crops per crown, measurements | Forever |
| 6. GitHub | This repository | Tables, camera positions, code, a small viewer sample | Forever, no photos |

Never wipe the card until both copies have been checked. New leaves and peeling bark on a given date cannot be photographed again. Everything after step 3 can be rebuilt.

## How big it gets

The originals from 27 December 2026 average 15.7 MB each.

| | Per visit | Monthly for a year |
|---|---|---|
| Routes like 27 December (about 950 photos) | 15 GB | 180 GB |
| Circling 50 trees, 40 photos each (a guess) | 31 GB | 375 GB |
| Crops: 875 crowns, 6 views each, 0.1 MB each (a guess) | 0.5 GB | 6 GB |

About 550 GB a year for one copy. Circling trees every three months instead of monthly brings it to about 305 GB.

## Keeping it small

- No whole-farm point cloud every visit. Build 3D for the circled trees, and perhaps one full survey a year.
- Set hovering, take-off and landing photos aside before archiving.
- Use JPEG. Take a few raw photos with a grey card only if leaf colour has to be exact.
- Fly the routes often for leaves and bark. Circle trees a few times a year.

## Keep the camera data

Copy original files with a card reader. On 27 December one batch of photos moved another way lost DJI's camera angle and height above launch. See [FLIGHTS.md](FLIGHTS.md#storage).

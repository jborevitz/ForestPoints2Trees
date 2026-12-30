# ForestPoints2Trees

Turn repeat drone flights over forests into individual trees, and follow each tree through time.

**[Open the 3D viewer](https://jborevitz.github.io/ForestPoints2Trees/)** (works once GitHub Pages is switched on, see below)

## The goal

We want to fly the same forests regularly and, for every tree, measure:

- **where it is** and which tree it is, matched from flight to flight
- **its crown**: size, shape and height
- **its phenology**: leaf cover, greenness, new growth, flowering, bark shedding, browning and dieback

We then want to relate those changes to the **daily environmental conditions in the days and weeks before each flight**, and to the **genetics** of the trees.

This work is part of an ARC Discovery Grant (DP27) to Borevitz, Bragg, Andrew and Yebra, starting in 2027.

## Sites

| Site | Surveys | What it shows |
|---|---|---|
| **Duffy Ainslie**, Canberra | 23 and 26 December 2026 | Eucalypt woodland. The same trees before and after we improved the flight plan |
| **Ribbon Oaks**, Avonside NSW | 27 December 2026 | Farm and forest. Photos [lined up with 2018 LiDAR](sites/ribbon-oaks/README.md), which is in the viewer beside the whole-area drone cloud |
| **ANU South Oval**, Canberra | 23 December 2026 | Large trees beside a pond, including the blue-painted tree |

More sites will be added. Each one gets its own folder in `sites/` and its own tab in the viewer.

### What better flying did

Same trees, three days apart. "Crown circle with points" is the share of each crown outline that has 3D points.

| | 23 December | 26 December |
|---|---|---|
| Photos | 25, all straight down | 134, of which 42 angled |
| Drone | DJI Mini 4 Pro, about 55 m up | DJI Mini 5 Pro, about 38 m up |
| Crown circle with points, D4 | 33% | 78% |
| Crown circle with points, D9 (very open crown) | 16% | 61% |

The drone, height, overlap and camera angles all changed at once, so this does not show which change mattered most.

## How it works

1. **Fly** a planned route with high overlap, plus a loop with the camera tilted inwards ([docs/FLIGHTS.md](docs/FLIGHTS.md))
2. **Solve** where each photo was taken (COLMAP, placed on the map with the drone's GPS)
3. **Build** a dense coloured point cloud with stereo matching written for tree crowns
4. **Clean** it, find the ground and measure height above ground
5. **Measure** each tree and wrap its crown in a 3D object
6. **View** and compare surveys in the browser

Details, settings and known problems: [docs/METHODS.md](docs/METHODS.md). What to do next: [docs/NEXT_STEPS.md](docs/NEXT_STEPS.md). The overall plan, as a flow chart: [docs/APPROACH.md](docs/APPROACH.md). Where the photos and data go: [docs/DATA.md](docs/DATA.md).

## Try it

```bash
git clone https://github.com/jborevitz/ForestPoints2Trees
cd ForestPoints2Trees
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest tests                # about 2 minutes; checks a made-up forest with known answers

# the viewer, on your own computer
python -m http.server -d docs 8000    # then open http://localhost:8000

# process a new survey (about an hour for 130 photos on a laptop, no graphics card needed)
python scripts/run_survey.py PHOTO_FOLDER --site duffy-ainslie --date 2027-01-15 --work work/duffy_0115
```

To put the viewer online: repository **Settings → Pages → Deploy from a branch → `main`, `/docs`**.

## What is here

| Folder | Contents |
|---|---|
| `fp2t/` | The Python package: photos, cameras, dense cloud, clean-up, trees, web export, flight planning |
| `scripts/` | `run_survey.py`, `make_mission.py`, `build_index.py` |
| `sites/<site>/` | `site.json` (surveys), `trees.csv` (one row per tree), `measurements.csv` (one row per tree per survey) |
| `docs/` | The viewer, its data and the documentation |
| `tests/` | End-to-end checks |

Original photos and full point clouds are too big for GitHub and are kept elsewhere.

## Please read before using the numbers

- **No height has been checked on the ground yet.**
- Tree types are guesses from photos taken above. None has been confirmed.
- Crown state and phenology notes were judged by eye, from the December 2026 photos.
- Trees were outlined by hand. They are the clearer ones, not a full count.

## Licence

MIT. See [LICENSE](LICENSE).

# Next steps

Notes for whoever (or whichever chat) picks this up next. Read [METHODS.md](METHODS.md) first.

## Start here: meshing and measurements

The 26 December Duffy cloud (13.7 million points) is by far the best data. It shows trunks and limbs, and has not been meshed yet.

1. **Re-run it through `scripts/run_survey.py`** and check it matches the published numbers. That tests the packaged code on real photos.
2. **Find trees automatically.** Try starting from trunks 1 to 3 m above ground, then growing each tree upwards. Splitting the canopy from above broke big spreading eucalypts into pieces.
3. **Separate touching crowns** properly. `trees.assign` only uses distance to hand-placed centres.
4. **Mesh the 26 December crowns**, then measure width in several directions, projected area, crown base height, crown depth, lean and volume, each with an error estimate.
5. **Trunk diameter** where trunks are clear enough.

## Check it against the real world

- Measure the height of 5 to 10 trees on the ground, and one fixed object such as a light pole.
- Tag trees and confirm species.
- Fly the same plan twice on one day. The differences are the noise floor for any claim about change.

## Tracking trees through time

- Give each tree a permanent ID, and match by trunk position rather than crown centre.
- Line up surveys on stable ground such as paths, not on GPS alone.
- Greenness needs the same light, fixed camera settings and ideally a colour card. GCC (green ÷ (red + green + blue)) is a simple start.
- Score flowering, new growth, bark shedding and browning from full-size photos, with ground checks.

## Environment

- For each site, a daily table: rainfall, minimum and maximum temperature, vapour pressure deficit, solar radiation, soil moisture.
- Summarise the 7, 30 and 90 days before each flight and join by `site` and `survey`.
- Many trees at one site share the same weather, so the number of flights and sites limits what can be learned, not the number of trees.

## Genetics

- Record a sample ID for each tree in `trees.csv`, so genotypes can be joined later.
- Think about relatedness and planting history before linking traits to genes.

## Adding a site

1. Make `sites/<site>/site.json` and `trees.csv` (copy an existing one).
2. Fly it, then run `scripts/run_survey.py`.
3. Add the survey to `site.json` and run `scripts/build_index.py`. The new tab appears by itself.

## Independent test: another farm, 22 November 2026

`Documents/DroneCardDec26` on Justin's Mac holds the DJI Mini 4's card. 410 of its photos (`DJI_20261122..._0001_D` onwards, 09:43 to 10:09) are from a different farm at about -36.373, 148.850, roughly 2 km south-east of Berridale by GPS. Justin was not sure of the place, so ask him.

They are a good independent test of this method: a different drone (4032 x 2268 photos), about 25 to 50 m above launch, camera at -75 to -78 degrees, five or more overlapping lines. Nothing has been solved yet. The other 54 photos are from Canberra, 23 December 2026. None of this card is Ribbon Oaks survey photos.

# Flying for trees

## Settings that worked

| Setting | Value | Why |
|---|---|---|
| Height | About 38 m above ground | Under the 45 m limit at our airport-zone site. Go higher where allowed: it is easier to get overlap at treetops |
| Lines | 7 m apart | About 79% side overlap at the top of a 15 m tree |
| Speed | 2 m/s | With a photo every 2 s, about 84% forward overlap at the top of a 15 m tree |
| Photo size | 12 MP, **4:3** | 16:9 throws away a quarter of the picture height, and so the overlap |
| Camera, pass 1 | Straight down | Crowns and ground |
| Camera, pass 2 | -60°, looking in from all four sides | Crown sides, trunks, and a reliable focal length |

Overlap at the **treetops** is what counts. They are much closer to the camera than the ground.

Before take-off set: photo mode, timed shot 2 s, 4:3, 12 MP, shutter 1/1000 s or faster, fixed white balance, manual focus once focused on the trees. Start the timed photos **before** the route. **Check the zoom reads 1x**: a house pad flight on 27 December 2026 was taken at 2x by mistake.

For phenology, repeat the same route at the same time of day, in similar light.

## Storage

An old Class 10 card could not keep up and the gap between photos grew from 2 to 5 seconds. Use a fast V30 / U3 / A2 microSD card.

**Before every flight, set the drone to save to the card, not its internal memory.** Getting files off the Mini 5 Pro's internal memory is slow and awkward (Ribbon Oaks, 27 December 2026). Take the card out and copy the original files with a card reader. Photos exported another way lost DJI's camera angle and height above launch.

## Loading a plan into DJI Fly from an iPhone

Tested with a DJI Mini 5 Pro on 26 December 2026.

1. In DJI Fly, save a dummy waypoint plan. Close the app fully.
2. In Files, open **On My iPhone → DJI Fly → wayline_mission** (the name may differ by version). The folder appears only after a first plan has been saved.
3. Copy the dummy `.kmz` out. Use it as the template for `scripts/make_mission.py`.
4. Put the new file back under **exactly** the same name.
5. Reopen DJI Fly and check the number of waypoints, the heights and the map before flying.

Heights are measured **from the take-off point** and the drone does not follow the ground. On a slope use `mission.follow_ground` and take off from the planned spot. `make_mission.py` is for flat ground only.

**DJI Fly curves the route.** On 26 December, 72 m lines bowed by up to about 12 m and corners were rounded. `mission.add_helpers` adds points along each line, which should fix this. **It has not been flown yet.**

## Rules and permission

Check these for every site. They change, and this is not legal advice.

- Use a [CASA-verified drone safety app](https://www.casa.gov.au/drones) before each flight.
- Within 5.5 km of a controlled airport, drones over 250 g may not fly. At 250 g or less the limit is 45 m, and never in approach or departure paths. Weigh the drone as flown.
- Drones are prohibited in ACT nature reserves, including Canberra Nature Park, unless you have permission.
- Stay at least 30 m from other people, never fly over them, and keep the drone in sight.
- Leave houses and gardens out of published data. `run_survey.py --box` crops to an area.

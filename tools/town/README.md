# Town kit

Makes a part of a town from public data: ground, streets, walks, lots, trees and every building, in the materials of the campus. A place is a folder here:

| Place | What it is |
|---|---|
| [`newark/`](newark/README.md) | Downtown Newark round Broad Street Station, the other end of the train ride |
| [`bloomfield/`](bloomfield) | Bloomfield, with the university's campus there, the green and the stations |

## A place's folder

| File | What it holds |
|---|---|
| `place.json` | Its `name`, its `title`, the `mark` its nodes start with, its `origin` (metres of the campus's frame) and its `box` (metres of its own frame). With `square` (metres), the place comes as one file for each square of the map |
| `plan.json` | Written by `plan.py` from the evidence |
| `far.json` | Written by `far.py`: the country round it, to 1.8 km (optional) |
| `looks.json` | What each known building looks like, by its OpenStreetMap id, with the source; of a house also `parts`, `dormers` and `chimneys` where they are known better than from the scan, `bay` (metres from window to window), `storeys`, `shutters` (their colour) and `sills` (stone over and under each window) |
| `own.py` | What is particular to the place: `OWN` (buildings the kit leaves out), `holes`, `plaza`, `stalls` and `green` (optional: painted lines of parking stalls, and where a yard of the plan is lawn), `raised`, `build`, `place` (what the viewer needs to know), `ROUTE` and `CENTRE` (where the most detail goes); if it needs them, `GROUND` and `FAR` (other colours of the ground and of the far country) |

## The kit

| File | What it does |
|---|---|
| `plan.py` | The survey and the map as one plan (needs the evidence folder) |
| `far.py` | The country round it (needs the evidence folder) |
| `build.py` | Entry point: the place's folder to one raw model |
| `looks.py` | The usual looks of buildings that `looks.json` does not hold (UNVERIFIED) |
| `roofs.py` | The planes of a sloping roof from the survey's heights: gables, hips, mansards, flat tops (pure) |
| `houseplan.py` | A house as parts, each with its own roof, from its outline and the survey (needs the evidence folder) |
| `houses.py` | A house as faces: siding, windows, doors, porches, eaves, chimneys |
| `cover.py` | Lawn, drives and yards from the aerial and the scan's brightness; a tree weakens the scan's light, so under it the strongest returns count (needs the evidence folder) |
| `verges.py` | The strip of lawn between a street's curb and its sidewalk, and the walk where the scan shows it (needs the evidence folder) |
| `brook.py` | A brook between its walls, measured on the scan (`python tools/town/brook.py PLACE EV` prints the runs for the place's `water.json`), and swimming pools |
| `forms.py` | Towers, cones, columns and pillared fronts for known buildings (pure) |
| `frame.py` | A frame of its own for one known building: walls with round-headed ways through them, bars, fences, sheets (pure) |
| `cuttings.py` | Streets over a railway or a freeway: the track's height under a bridge, and the bridge's outline (pure) |
| `bloomfield/landmarks.py`, `techcenter.py`, `westminster.py`, `collegehall.py`, `library.py`, `quad.py`, `halls.py`, `garden.py`, `gymnasium.py`, `stjohns.py`, `grounds.py`, `franklin.py`, `station.py`, `glenridge.py` | Bloomfield's towers and halls, a street side measured on a photograph (`by_hand` in `looks.json` keeps the kit's windows off sides longer than that, with `open` its wall too; measure with `tools/evidence/wall_photo.py`), and the two stations from the scan's measures; `own.py` calls them. `track` in `own.py` puts the map's tracks where the scan has them. `level` in `own.py` corrects the ground where the plan's net is too coarse (a retaining wall) |
| `bloomfield/openings.py`, `churchgreen.py` | Walls with openings of any outline (round, pointed, circles) with their glass, tracery and dressed stones; the Church on the Green from its measured drawings of 1934 |
| `facade.py` | Walls with openings: bays, floors, windows, storefronts, cornices (pure) |
| `furniture.py`, `letters.py`, `outskirts.py`, `shapes.py` | Signals and lamps; words as faces; the far country; helpers |
| `mesh.py` | Faces to a GLB file, y up (pure) |
| `tools/web-export/town_pack.mjs` | Makes the files small, writes the place's list for the viewer (`viewer/newark.json`, `viewer/bloomfield.json`): start, limits, sizes and hashes; for Bloomfield also its places and the tracks of its trains (`bloomfield/names.py`, `rails.py`) |

## Build

The plans are in the repository, so a build needs no survey data:

```sh
python3 -m venv /tmp/town && /tmp/town/bin/pip install shapely numpy matplotlib
/tmp/town/bin/python tools/town/build.py tools/town/newark /tmp/newark-raw.glb
(cd tools/web-export && npm ci)
node tools/web-export/town_pack.mjs /tmp/newark-raw.glb models/newark/newark.glb viewer/newark.json

mkdir /tmp/bloomfield && /tmp/town/bin/python tools/town/build.py tools/town/bloomfield /tmp/bloomfield
node tools/web-export/town_pack.mjs /tmp/bloomfield models/bloomfield viewer/bloomfield.json
```

To make the plans new, get the point cloud with `tools/evidence/fetch.py` and the map from `https://api.openstreetmap.org/api/0.6/map?bbox=...` into one folder (`lid/lidar.npz`, `osm/map*.osm`, `far/*.osm`), and for a town of houses also the outlines of USA Structures (`fetch.py structures`, to `st/` and `far/houses.json`), run `tools/town/plan.py PLACE FOLDER` and `tools/town/far.py PLACE FOLDER`. That folder never goes into the repository.

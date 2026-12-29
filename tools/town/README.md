# Town kit

Makes a part of a town from public data: ground, streets, walks, lots, trees and every building, in the materials of the campus. A place is a folder here:

| Place | What it is |
|---|---|
| [`newark/`](newark/README.md) | Downtown Newark round Broad Street Station, the other end of the train ride |

## A place's folder

| File | What it holds |
|---|---|
| `place.json` | Its `name`, its `title`, the `mark` its nodes start with, its `origin` (metres of the campus's frame) and its `box` (metres of its own frame) |
| `plan.json` | Written by `plan.py` from the evidence |
| `far.json` | Written by `far.py`: the country round it, to 1.8 km |
| `looks.json` | What each known building looks like, by its OpenStreetMap id, with the source |
| `own.py` | What is particular to the place: `OWN` (buildings the kit leaves out), `holes`, `plaza`, `raised`, `build`, `place` (what the viewer needs to know), `ROUTE` and `CENTRE` (where the most detail goes) |

## The kit

| File | What it does |
|---|---|
| `plan.py` | The survey and the map as one plan (needs the evidence folder) |
| `far.py` | The country round it (needs the evidence folder) |
| `build.py` | Entry point: the place's folder to one raw model |
| `looks.py` | The usual looks of buildings that `looks.json` does not hold (UNVERIFIED) |
| `facade.py` | Walls with openings: bays, floors, windows, storefronts, cornices (pure) |
| `furniture.py`, `letters.py`, `outskirts.py`, `shapes.py` | Signals and lamps; words as faces; the far country; helpers |
| `mesh.py` | Faces to a GLB file, y up (pure) |
| `tools/web-export/newark_pack.mjs` | Makes Newark's file small, writes `viewer/newark.json` (track, place of the train, start, limits, size and hash) |

## Build

The plans are in the repository, so a build needs no survey data:

```sh
python3 -m venv /tmp/town && /tmp/town/bin/pip install shapely numpy matplotlib
/tmp/town/bin/python tools/town/build.py tools/town/newark /tmp/newark-raw.glb
(cd tools/web-export && npm ci)
node tools/web-export/newark_pack.mjs /tmp/newark-raw.glb models/newark/newark.glb viewer/newark.json
```

To make the plans new, get the point cloud with `tools/evidence/fetch.py` and the map from `https://api.openstreetmap.org/api/0.6/map?bbox=...` into one folder (`lid/lidar.npz`, `osm/map*.osm`, `far/*.osm`), and run `tools/town/plan.py PLACE FOLDER` and `tools/town/far.py PLACE FOLDER`. That folder never goes into the repository.

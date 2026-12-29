# Downtown Newark

The other end of the viewer's hidden train ride: Newark Broad Street Station, Broad Street down to Military Park, the blocks round both, and the city to 1.8 km as plain bodies. Everything comes from public data and is made by these scripts, so nobody edits `models/newark/newark.glb` by hand.

## What is measured and what is not

| Part | From |
|---|---|
| Ground, tracks, platforms, stair, roofs, outlines and heights of buildings, steps in their roofs, trees (place, height, width) | USGS 3DEP point cloud, NJ NE 6-County 2023, about 13 points per m² |
| Streets, walks, lawns, parking lots, crossings, signals, names of buildings | OpenStreetMap, ODbL |
| The far ground | USGS 3DEP elevation model |
| Material, floors and form of windows of 72 known buildings, and of the station | `looks.json`, with the page each was read on: mostly the National Register of Historic Places. Descriptions and photographs were read as reference; none is copied |

UNVERIFIED, and marked so in the scripts and in `looks.json`: the look of every building that is not in `looks.json` (a usual one for its height and use), the windows of all of them, colours, lane lines, the width of streets without mapped walks, what yards are paved with, the species of trees, the form and places of street lamps, what stands on the platforms, and the heights of far buildings without a tag. In the model such parts are nodes of their own with `_UNVERIFIED` in their names (`Mesh.inferred`).

## Files

| File | What it does |
|---|---|
| `plan.py`, `plan.json` | The survey and the map as one plan of downtown (needs the evidence folder) |
| `far.py`, `far.json` | The city round it, to 1.8 km (needs the evidence folder) |
| `looks.json`, `looks.py` | What each building looks like: the table and the usual looks |
| `build.py` | Entry point: plan, far plan and looks to one raw model |
| `station.py`, `platforms.py`, `stationkit.py` | Broad Street Station: the building with its clock tower; platforms, stair, wires; frame, levels and shared parts |
| `facade.py` | Walls with openings: bays, floors, windows, storefronts, cornices (pure) |
| `furniture.py`, `letters.py`, `outskirts.py`, `shapes.py` | Signals and lamps; words as faces; the far city; helpers |
| `mesh.py` | Faces to a GLB file, y up (pure) |
| `tools/web-export/newark_pack.mjs` | Makes the file small, writes `viewer/newark.json` (track, place of the train, start, limits, size and hash) |

## Build

`plan.json` and `far.json` are in the repository, so a build needs no survey data:

```sh
python3 -m venv /tmp/nw && /tmp/nw/bin/pip install shapely numpy matplotlib
/tmp/nw/bin/python tools/newark/build.py tools/newark/plan.json tools/newark/looks.json tools/newark/far.json /tmp/newark-raw.glb
(cd tools/web-export && npm ci)
node tools/web-export/newark_pack.mjs /tmp/newark-raw.glb models/newark/newark.glb viewer/newark.json
```

To make the plans new, get the point cloud with `tools/evidence/fetch.py` and the map from `https://api.openstreetmap.org/api/0.6/map?bbox=...` into one folder (`lid/lidar.npz`, `osm/map*.osm`, `far/*.osm`), and run `plan.py FOLDER plan.json` and `far.py FOLDER far.json`. That folder never goes into the repository.

## Checks

`python3 -m unittest tests/py/test_newark.py` holds the pure parts; `node --test tests/ride-view.test.mjs tests/ride-scenes.test.mjs` holds the published file: the platform, the way down to the street and back, the trees, the triangles of the first view, and the cutscene of the train that leaves. For a change that shows, take the same view before and after.

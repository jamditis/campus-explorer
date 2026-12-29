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
| `place.json` | Its name, origin and box |
| `plan.json`, `far.json` | The survey and the map as one plan; the city round it, to 1.8 km |
| `looks.json` | What each known building looks like, with its source |
| `own.py`, `station.py`, `platforms.py`, `stationkit.py` | Broad Street Station: what the kit asks of it; the building with its clock tower; platforms, stair, wires; frame, levels and shared parts |

The kit that builds it, and the steps, are in [`tools/town/`](../README.md).

## Checks

`python3 -m unittest tests/py/test_newark.py` holds the pure parts; `node --test tests/ride-view.test.mjs tests/ride-scenes.test.mjs` holds the published file: the platform, the way down to the street and back, the trees, the triangles of the first view, and the cutscene of the train that leaves. For a change that shows, take the same view before and after.

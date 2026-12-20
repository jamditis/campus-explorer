Working scripts for the US 46 interchange (#608), as used on halo; not part of the build. `mk2.py` (which
imports `mk1.py`) holds the traced edges and heights and writes `blender/scripted/interchange/network.json`.
`build.sh` and `export.sh` build and export the area, `along.py` and `join.py` measure the built tiles.
They expect to sit in a `work/` folder beside the clone, with the LiDAR and photos in `data/us46/`.

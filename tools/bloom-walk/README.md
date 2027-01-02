# Bloomfield walk scripts (a record, not for main)

The scripts of the second walk of Bloomfield, January 2, 2027. The walk stopped before its end.

- `gen.py`: writes `points.json`, both sidewalks of every street, each 10 m, nearest to the station first.
- `poses.py FIRST LAST HH:MM TAG`: writes the poses of those points, one ahead at each and one to the front at each second point.
- `visit.mjs POSES.json OUT [--high]`: a visitor's page without `?capture`. It starts on the campus, takes the trip, sets night in the menu and walks the poses in third person. Set `PLAYWRIGHT_PATH`. Set `SITE` to a built site folder to walk that build.
- `roofwalls.mjs DIR`: upright area of faces with a roof's material name in a folder of packed squares.

Run `gen.py` and `poses.py` with `tools/town`'s Python (shapely), from a folder outside the checkout. `gen.py` first, then `poses.py` with `PYTHONPATH` set to this folder.

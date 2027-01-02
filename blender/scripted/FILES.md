# Scripted build modules

Find the module that does a thing. Names without a folder are in `blender/scripted/`. What each area
holds, the plan format and the run steps are in [README.md](README.md). A new module gets one row
here; a new area gets one row in the README's table. Run `python3 tools/ci/py_tests.py` before a PR
that touches this folder. `closed.json` keeps the plans of closed buildings out of the build and the
room list.

| File | What it does |
|---|---|
| `blender/scripted/<area>/*.json` | The digitised plan per zone: surfaces, curbs, markings, points; `footprint.json` also holds the supersede rules |
| `geom.py`, `layout.py` | Pure plan geometry (true-arc corners) and the layout shared by paint and ground |
| `terrain.py`, `ground.py`, `paint.py` | Heights (paving graded, soft ground from LiDAR, level water); one seamless ground mesh; paint sheets for road lines, stalls and the football field |
| `network.py` | The road areas' plans (`streets`, `interchange`) from their `network.json`: one carriageway from the streets' ribbons, curb returns where they meet, curbs, walks, paint (pure, tested) |
| `grades.py`, `roadworks.py` | Roads over roads (`interchange`): the ground at each road's own height, retaining walls, and bridges (girders, abutments, piers), barriers and raised paint |
| `seam.py`, `supersede.py` | Edges two areas share: the same vertices and heights in both meshes; the rules that cut other sources' ground out of each footprint (`OVERLAP` reaches 0.6 m into a neighbour) |
| `gaps.py` | The 0.1 m between two areas with tiles of their own: the area that names the neighbour (`closes_gap_to`) cuts the older ground out of it and lets its own ground reach under the neighbour's edge; where the neighbour closes the gap, the other cut spares the strip. Painted lines run up to the joint where the neighbour's line goes on (`lines_meet`) (pure, tested) |
| `stand.py`, `seating.py`, `fixtures.py`, `place.py` | Grandstands (aluminium kit, solid concrete bowl; `seating.py`: planks measured row by row, with aisles, guards and a press box) and fixtures, and where the plan puts them |
| `furniture.py`, `details.py`, `plants.py`, `leafcard.py` | What stands on the campus grounds (walk lamps, bollards, festoon lights, strap benches, directories, blue-light phones, flagpoles, café tables), the small details (railings, planters, equipment boxes, covers, signs, hydrants, pipes, shelters) and the bed plants (evergreen, red-leaved, conifer, juniper, grasses; own colours and flowers) with the twig pictures on their cards |
| `doorways.py` | Ways in for cars: paves the ground up to every garage and truck door, puts the sill of a plain garage on its drive, and stops the build at a door without a drive (pure, tested) |
| `marks.py` | Paint outlines of lane arrows, crosswalks and the wheelchair symbol, and the width and box of a pavement word (pure, tested) |
| `panelrail.py` | The Kasser Theater's panel rail along a path, level or on a slope (pure, tested) |
| `rocks.py` | Field stones and boulders, each its own shape from its place (pure, tested) |
| `letters.py` | Capitals drawn as strokes, for lettering set into paving or fixed to a wall (pure, tested) |
| `court_steps.py` | Broad steps between two levels of a plaza, and the levels as height fields (pure, tested) |
| `arcade.py` | Walls with round arches between piers, along an arc or a line, and a pavilion of four of them (pure, tested) |
| `facade/*.py` | Shapes for the outsides of buildings with a builder of their own: lines and arcs in plan, walls with arches and windows, closed shells, tiled roofs, eaves, pipes (pure, tested; the checks for closed faces are in `tests/py/solids.py`) |
| `massing.py`, `building.py` | Buildings from measured parts: roof shapes (pure, tested), walls, windows, deck levels, roof wells, ramp bays, paint on a deck roof |
| `clocks/dial.py`, `clocks/model.py` | Dials and hands of the tower clocks as flat shapes (pure, tested), and the build of each hand as an object of its own |
| `rooms.py`, `interior.py` | Interiors from floor plans: partitions with door openings, glass walls and doors, slabs, ceilings, room numbers (pure part tested) |
| `writing.py`, `handrail.py` | Words on an inside wall (capitals, or somebody's own hand from a file) and glass guards along a stair (pure, tested) |
| `fitout.py`, `office.py`, `lounge.py`, `library_furniture.py`, `library_hall.py`, `room_fittings.py`, `rounded.py`, `screen_map.py`, `auditorium.py`, `broadcast.py` | Furniture of a floor from its `fitout` list, what stands in an office and in the college's lounge, the shelves, pods and carrels of the library, its hall, front desk, computers and bust, what is fixed to a room's ceiling and walls, round and bent pieces, the map on its screens, a hall with fanned seats, a stage and a screen, and what a radio or podcast studio has on its desks, as boxes (pure, tested) |
| `adopt.py` | Carries named objects over from the release `.blend` (checked by sha256), optionally moved and corrected by a fix function under `blender/` |
| `build.py` | Entry point, run inside Blender |
| `edge.py` | Samples the ground of the published tiles along an area's footprint, so that the new ground meets it flush |
| `kit.py` | Small `bpy` helpers that the builders share: materials, meshes, boxes, tubes, placement |
| `plainhouse.py` | A plain house from a short plan: closed blocks with roofs, windows, doors, porch, dormers, chimneys, garage door (pure) |
| `restroom.py`, `studio.py` | Boxes for `fitout.py`: stalls, washbasins and urinals; what stands and hangs in a television or film studio |
| `rough.py` | Rough interiors: floors made from a building's footprint, floor levels and public evidence instead of a floor plan |

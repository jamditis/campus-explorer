# Town build

## Town build (`tools/town/build.py`, `tools/town/square.py`)

```mermaid
stateDiagram-v2
  direction LR
  reading --> drawing: plan, looks and the modules by hand read
  reading --> stopped: two modules draw one building, or a building stands in two files of looks
  reading --> stopped: a look's unverified list holds a word that no reader knows (looks.py KEYS)
  drawing --> stopped: a rule or a module places a prop that the kit does not have (KeyError from Props.put), no file written
  drawing --> dressing: ground, buildings and the modules by hand are drawn
  dressing --> closing: plain walls and bare flat roofs have their usual parts, the props are laid, trees on ground for cars go to a lawn or away (trunks.py) and the others get their foot on the drawn ground, small draws are put together
  closing --> checking: gaps.py looks for gaps at the foot of what stands on a cut, shut.py puts earth or a strip of wall before each gap it can close
  checking --> writing: each part that hangs in the air, prop or tree in the roadway, closed body inside out, crack at the town's edge, gap at the foot of a building that gaps.json does not list, and metre of track that hangs free where no street runs below is printed
  writing --> done: one square (square.py), whatever the check found
  writing --> done: the whole town, and the check found nothing
  writing --> failed: the whole town, and the check found something; all files are written, the exit code is 1
  done --> packed: town_pack.mjs, by hand
```

- **Dressing** (`sidewalls.py`, `rooftops.py`) reads the walls and roofs as they are drawn, so it also sees what a module by hand drew. All it adds is UNVERIFIED. It leaves out the buildings of `OWN`, and the sides and the roof that a look calls `plain`.
- **What each mode enforces:** the check runs in both. It ends the run with an error only in the build of the whole town (`finish`): first for loose parts (`loose.py`), then for props and trees in the roadway (`Props.in_the_road`), then for closed bodies whose faces point inward (`outward.py`), else for cracks: places where the land outside starts over the town's ground (`seam.py`). Only the build of the whole town draws that land and looks for cracks. `square.py` prints the findings and goes on.
- **Tracks that hang free** (`hanging.py`): only in the build of the whole town. Each bed of the railway stands on walls that go 1 m under the ground beside it; where a platform or another deck stands beside the bed, its wall ends at the bed. The check looks level in under the bed from both sides, at each metre of track. A street or a walk below makes the place a bridge, which stays open.
- **Bloomfield station** is in three files with one frame (`s` metres south along the tracks, `v` metres toward the street): `bloomfield/station.py` (platforms, roofs, pavilion, house), `stationbridge.py` (the bridge over Washington Street and the disused deck) and `stationstairs.py` (the four stairs, what closes the platforms' ends, the iron fences).
- **Gaps at the foot of a building** (`shut.py`): only in the build of the whole town, and after the modules by hand. Ground that ends short of a wall gets a strip of earth, a slit up to 1.1 m high gets a strip of wall. What stays open is compared with `gaps.json`; a new place ends the build with an error.
- **Windows over the last floor:** a look whose `levels` name fewer floors than its rows of windows loses the upper rows when it is drawn. `tests/py/test_town_sides.py` stops that.
- **Words on signs** (`boards.py`): both modes fit the words to their boards when all is built, before the surfaces are joined, and print each word that has no room, stands half on a face or lies over another. The build of the whole town then ends with an error that names these signs.
- **After a failed build** the raw files lie in the output folder, and nothing keeps `town_pack.mjs` from packing them: pack only after exit code 0.
- **Packing** sets faces that share a plane 8 mm apart (`settle.mjs`): walks, lawns, drives and streets stay, and what lies under them moves. Then a measured part and its guesses of one material become one mesh in each square (`twins.mjs`), whose name says UNVERIFIED.
- **Houses beside the campus** (`neighbours.py`): the same kit draws the houses of Valley Road in Montclair for the campus model, without ground, streets or trees. An area of `blender/scripted` that covers a house keeps it. The site build takes a plain far house away where one of these stands. Windows, porches and colours that no photograph shows are UNVERIFIED.
- **Dormers** end where the roof under them ends (`houses.py`, `carried`), so none hangs in the air before a gable.

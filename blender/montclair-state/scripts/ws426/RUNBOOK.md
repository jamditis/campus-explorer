# ws426: Finley Hall openings and roof, Student Center white precast, Partridge Hall closed bays

Date: 2026-12-19 (ET). Applied by sbx-cebase from hand-offs; authors named per script.

## Input
`montclair_state_ws425a.blend` (sha256 `b5f74e8ec0052680f8dd30001e75a994fc4413ff155cae14447e30f32717cd9d`, see ws425).

## Chain (one run, in this order)
1. `f426a_finley.py` (sbx-cemid): `Finley Hall walls` get 172 real openings with recessed glass in place of 90 blank
   strips, and the stucco shader's generic window row is switched off (`win_top=0`). `Finley Hall roof (LiDAR, ws409 level
   UNVERIFIED)` goes from a 2,224-face scan to a 9-face flat membrane with parapet coping. Faces 2,314 -> 1,475.
2. `f426b_studentcenter_precast.py` (sbx-cenorth): the three Student Center precast materials become plain white stucco
   (renamed `SC_precast_white_stucco_*_UNVERIFIED`, so the exporter treats them as plaster), and one glass pane closes
   the south entrance doorway.
3. `f426c_partridge.py` (sbx-cemid): the 32 old ribbon panes of `TX Partridge core: dark glazing behind frame
   (UNVERIFIED)` become cream stucco 0.15 m behind the infill, so the central bays stop reading as open rooms.
4. `f426d_finley_name.py` (sbx-cebase): `Finley Hall walls` becomes `Finley Hall walls (ws426 openings UNVERIFIED)`,
   because step 1's window layout and sill and head levels are inferred (AGENTS.md rule 2). Scripts before ws426 use
   the old name; nothing after it does.

The same PR deletes the generated interiors of the Student Center and the nursing building (`blender/scripted/
{studentcenter,nursing}/interior.json`, `models/main/sw_in_{studentcenter,nursing}_t_-1_1.glb` and their labels; sbx-cenorth).

## Replay
```bash
cd /workspace/nj-scenes/montclair-state
INF=$PWD/montclair_state_ws425a.blend CHAIN="ws426/f426a_finley.py ws426/f426b_studentcenter_precast.py ws426/f426c_partridge.py ws426/f426d_finley_name.py" OUTN="montclair_state_ws426b.blend" bash scripts/ws426/run426.sh
```
On halo, prefix with `WORKSPACE=<folder> <repo>/tools/web-export/workspace.sh`.

## Export
`ONLY="t_-1_0 t_-1_1 t_0_1" SOURCE_VERSION=ws426b bash tools/web-export/build_web.sh /workspace/nj-scenes/montclair-state/montclair_state_ws426b.blend`
Triangles: t_-1_0 2,368,635 -> 2,369,361; t_-1_1 516,561 -> 516,563; t_0_1 855,504 -> 855,508. Draw calls and textures
unchanged; two interior tiles fewer.

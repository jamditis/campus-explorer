# ws425: main model rebuilt on halo, and the Memorial Auditorium lawn holes filled again

Date: 2026-12-18 (ET), session owner sbx-cebase.

## Base
The `/workspace` export box was not reachable, so the main model was rebuilt on halo:
1. Release `model-20261217` (`montclair_state_20261217.blend`, ws413c, sha256 `a44fe25c...9987`, checked against SHA256SUMS.txt).
2. Replayed in order with `ws208/merge208.py`, one Blender 4.5.18 LTS run per session, each saved under its own name:
   ws414 (`f414a f414b f414c`), ws415 (`f415a f415b f415c`), ws416 (`f416a`), ws417 (`f417a`), ws418 (`f418a`), ws419 (`f419a`),
   ws420 (`f420a`), ws422 (`f422b`), ws423 (`f423c`), ws424 (`f424b`).
   Output `montclair_state_ws424b.blend` (sha256 `d4389c3965d4a3180de183f51ee407bd1ae822b3319482306f1fe8943bcec5a2`).
   Its export of `t_-2_-1` matches the published tile in size (10,636,560 B); the only differences are tree-instance
   floats in the 7th to 9th significant digit.
3. ws421 was not replayed: its `f421a.py` (and `dump_holes.py`) were never committed. `f425a` below does the same job.

## f425a_memorial_holes.py
`QM_terrain_band_to_DTM_cut` on `Terrain_LiDAR_DTM_1m` leaves black voids on the lawn south-east of Memorial Auditorium
(strips across x 69..97, y 64..99) and in two pockets near (61, 128) and (57, 146), where
`QM_terrain_band_underlay_UNVERIFIED` does not reach. The script samples a 0.5 m grid in three boxes with the two objects'
modifiers on, fills every cell with no terrain or underlay surface and nothing else below it (a courtyard floor or a
slab is not a void; render-hidden helpers and trees do not count), with a smooth quad in the underlay (slot 0, `Ground_ortho_grass`),
1.5 cm under the surrounding ground, heights solved by Laplace from that ground, UVs fitted to the nearby underlay UVs
(max fit error 2.7e-3). It checks again after the fill and fails if any cell is still open.
Result on ws424b: lawn 1517 cells, pocket128 122, pocket146 91; 1730 quads added; 0 holes left.

## Replay
```bash
cd /workspace/nj-scenes/montclair-state
INF=$PWD/montclair_state_ws424b.blend CHAIN="ws425/f425a_memorial_holes.py" OUTN="montclair_state_ws425a.blend" bash scripts/ws425/run425.sh
```
On a host with no `/workspace` (halo), prefix the command with
`WORKSPACE=<folder holding nj-scenes/ and opt/> <repo>/tools/web-export/workspace.sh`.
Output `montclair_state_ws425a.blend` (338,474,871 B, sha256 `b5f74e8ec0052680f8dd30001e75a994fc4413ff155cae14447e30f32717cd9d`).

## Export
`ONLY=t_0_0 SOURCE_VERSION=ws425a bash tools/web-export/build_web.sh /workspace/nj-scenes/montclair-state/montclair_state_ws425a.blend`
(through workspace.sh on halo). The plan comes from
plan_chunks.py plus `tools/web-export/plan_pins.json` (the hand moves sessions made on the export box; without it the
Speech step parapets landed in t_0_0 as well as context). t_0_0: 1,421,666 -> 1,423,918 triangles, 116 draw calls and
3 textures before and after.

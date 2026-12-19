# ws433: Cole portico and Segal plaza, Bohn Hall windows, Partridge east front, closed CELS and Feliciano doorways, cream walls in the Heights, Hawk Crossings and the Village; Reid Hall windows

Date: 2026-12-19 (ET). Applied by sbx-cebase from hand-offs; authors named per script.

## Main model
Input `montclair_state_ws432a.blend` (see ws432). Chain, one run, in this order (`ws433a`, an earlier run of steps 1 and 2
only, was withdrawn):
1. `f433a_bohn_windows.py` (sbx-cenorth n11): Bohn Hall's east, north and south faces were blank white walls. One dark
   pane per bay and storey at the west face's row heights, 4 cm proud (485 panes, 970 triangles), appended into the
   existing `VW_Bohn_W_glass_UNVERIFIED` (no new material or draw call). Bay layout UNVERIFIED.
2. `f433b_cole_arcade_round_arches.py` (sbx-cesouth S10): the 7 arches of Cole Hall's west portico arcade had stepped
   soffits; the bottoms of their 168 stucco slices move onto the true semicircle (672 vertices), and the portico floor's
   outer face is pulled flush with the pier fronts in the plaza curb material (the pale torn wedge at the first pier).
   No faces added.
3. `f433c_segal_plaza_pavers.py` (sbx-cesouth S11): the real plaza inside the Segal arc is all brick (Commons photo
   9696959316). `COLE_plaza_deck_bs` is cut along the two radial lines through the arc's ends (+149 faces) and the
   sector inside the arc (912 faces) takes `S11_Segal_plaza_clay_pavers_red_UNVERIFIED`, which the viewer draws with its
   shared paver texture. ws427's brick bands (S02) are removed.
4. `f433d_close_cels_feliciano_doorways.py` (sbx-cenorth n14): dark glass 0.25 m inside the four entrance openings the
   removed CELS and Feliciano interiors left open (CELS west; Feliciano north, west and east). Pane sizes UNVERIFIED.
5. `f433e_partridge_front2.py` (sbx-cemid): Partridge Hall's east arcade rebuilt on a new back wall: 7 bays with
   24-segment arches on 0.75 x 0.9 m piers, the shed roof, bronze-framed doors in bays 1, 3 and 5 with windows between,
   the centre arched window, a paved floor at 140.23 m and one walk to the Student Center plaza. ws427's four arcade
   objects and the old entrance pieces under the roof go. Existing materials only. Layout UNVERIFIED.

```bash
cd /workspace/nj-scenes/montclair-state
INF=$PWD/montclair_state_ws432a.blend CHAIN="ws433/f433a_bohn_windows.py ws433/f433b_cole_arcade_round_arches.py ws433/f433c_segal_plaza_pavers.py ws433/f433d_close_cels_feliciano_doorways.py ws433/f433e_partridge_front2.py" OUTN="montclair_state_ws433b.blend" bash scripts/ws433/run433.sh
```
Export: `ONLY="t_-2_-1 t_1_2 t_0_1 t_-1_1 t_-2_1" SOURCE_VERSION=ws433b bash tools/web-export/build_web.sh <that file>`.

## Scripted tiles (no evidence data for a rebuild on any host; the published tile is the source)
`n12_sw_cream_walls.mjs` (sbx-cenorth): 16 materials in 9 `sw_` tiles take the colours in the photos: Dinallo and
Machuga Heights brick to cream plaster, Machuga's shed roofs to tile red; Hawk Crossings brown brick to cream plaster
with maroon trim; the Village halls, Sinatra and Abbott and Costello from grey stone block to cream plaster. Colours
UNVERIFIED. It rewrites each tile with gltf-transform, which re-encodes the geometry (+80 KB a tile), so
`matcarry.mjs` then copies only the material edits back onto the original tile's JSON chunk and keeps the binary chunk
as published:

```bash
for t in sw_t_0_3 sw_t_1_4 sw_t_-2_3 sw_t_-2_4 sw_t_-2_5 sw_t_-2_6 sw_t_-2_7 sw_t_-1_6 sw_t_-1_7; do cp models/main/$t.glb /tmp/$t.orig.glb; done
NM=tools/web-export/node_modules node blender/montclair-state/scripts/ws433/n12_sw_cream_walls.mjs models/main
for t in sw_t_0_3 sw_t_1_4 sw_t_-2_3 sw_t_-2_4 sw_t_-2_5 sw_t_-2_6 sw_t_-2_7 sw_t_-1_6 sw_t_-1_7; do
  node blender/montclair-state/scripts/ws433/matcarry.mjs /tmp/$t.orig.glb models/main/$t.glb models/main/$t.glb; done
```
`n13_reid_tile.mjs` (sbx-cenorth) on `sw_t_0_1` and `sw_t_0_2`: a dark frame behind each of Irvin D. Reid Hall's 303
panes (+606 triangles, into a Reid-only primitive) and a 3.2 m framed glass entrance under the east canopy (+8). It adds
geometry, so it is kept as written (the two tiles grow 68 KB and 30 KB). A second run refuses.
`NM=tools/web-export/node_modules node blender/montclair-state/scripts/ws433/n13_reid_tile.mjs models/main`

The same changes are in the plans, so a scripted rebuild keeps them: sbx-cenorth's commits on `blender/scripted/building.py`
(optional `wall_kind`), `northeast/ne_buildings.json` (n5), `village/v_buildings.json` (n9, n10) and
`webster/wb_buildings.json` (n6: Reid's recessed, framed windows and the canopy entrance; a rebuild draws the windows
recessed, where n13 adds frames to the published tile).

# ws427: Segal arcade and plaza, Partridge east front, Cole north gable; University Hall and Reid Hall colours; three interiors removed

Date: 2026-12-19 (ET). Applied by sbx-cebase from hand-offs; authors named per item.

## Main model
Input `montclair_state_ws426b.blend` (sha256 `c8996966f7fe52ef5591ba7f2f0daf0ec1d88d84f787144a7e1c79cc00423a8f`).
Chain, one run, in this order:
1. `f427a_segal_arcade.py` (sbx-cesouth): the Segal arcade and pavilion slots (`Plaza_cast_stone_*`, which the exporter
   drew as tan pavers) become white stucco, as in Joe's Dec. 1 photo of Segal.
2. `f427b_segal_plaza_bricks.py` (sbx-cesouth): brick paver bands on `COLE_plaza_deck_bs` from the same photo
   (850 quads in one new object; band spacing UNVERIFIED).
3. `f427c_partridge_front.py` (sbx-cemid): Partridge Hall's east arcade (7 bays) with its red tile shed roof, the centre
   arched window and the north entrance glass doors; existing materials only.
4. `f427d_cole_north_gable.py` (sbx-cesouth): Cole Hall's north addition gets a clay tile roof slot, an oxblood rake board,
   18 oxblood brackets under both rakes and two copies of the WS6 arched window along the gable.

```bash
cd /workspace/nj-scenes/montclair-state
INF=$PWD/montclair_state_ws426b.blend CHAIN="ws427/f427a_segal_arcade.py ws427/f427b_segal_plaza_bricks.py ws427/f427c_partridge_front.py ws427/f427d_cole_north_gable.py" OUTN="montclair_state_ws427b.blend" bash scripts/ws427/run427.sh
```
Export: `ONLY="t_-2_-1 t_-1_1 t_-1_-1" SOURCE_VERSION=ws427a bash tools/web-export/build_web.sh <that file>`.
The tiles here were exported from `ws427a`, the same chain run on `ws426a`; it differs from `ws427b` only in the name of
`Finley Hall walls` (ws426 step 4), which sits in `t_-1_0`, a tile this batch does not export.

## Tiles with no source .blend on this host (edited by script, tile as source)
- `n_t_-1_1` (sbx-cenorth): `n3_universityhall_colours.mjs` turns University Hall's 0.41 grey walls white stucco
  (0.78, 0.76, 0.70) and gives the courtyard hip band's near-black eave course its own tile red
  (`UH_eave_course_tile_red_UNVERIFIED`). Run from the repo root: `NM=tools/web-export/node_modules node
  blender/montclair-state/scripts/ws427/n3_universityhall_colours.mjs models/main/n_t_-1_1.glb`.
- `sw_t_0_1`, `sw_t_0_2` (sbx-cenorth): Irvin D. Reid Hall's wall tint goes from #d6cbb5 to #e0906f in
  `blender/scripted/webster/wb_buildings.json` (10 parts), and the published tiles get the same change in their JSON
  chunk only (geometry bytes unchanged): `node blender/montclair-state/scripts/ws427/retint_material.mjs
  SW_brick_wall_d6cbb5 SW_brick_wall_e0906f e0906f models/main/sw_t_0_1.glb models/main/sw_t_0_2.glb`.

## Interiors removed (coordinator, through sbx-cemid)
The generated interiors of CCIS, CELS and Feliciano: `blender/scripted/{ccis,cels,feliciano}/interior.json`,
`models/main/sw_in_{ccis_t_0_1,cels_t_0_1,feliciano_t_-2_1}.glb` and their labels. The windows close with dark glass.
`viewer/rooms.json` is built from the remaining interior plans when the site is built.

## Cost
Triangles: t_-2_-1 1,251,271 -> 1,252,971; t_-1_1 516,561 -> 517,023; t_-1_-1 1,038,769 -> 1,041,554;
n_t_-1_1, sw_t_0_1 and sw_t_0_2 unchanged. Draw calls +1, +6 and +1 in the three main tiles; textures unchanged;
three interior tiles fewer.

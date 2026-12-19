# ws438: CCIS windows read as glass, Dickson step wall, clay tile roofs, Feliciano eaves, Kasser cap, Richardson colours

Chain on `montclair_state_ws437b.blend` (release model-20261219), saved as `montclair_state_ws438a.blend`:

1. `f438a_ccis_window_voids.py` (sbx-cenorth n18): the CCIS window units copied from Calcia carried a dark interior box
   and a tinted pane that never reaches the export, so many openings read as black holes. Those faces take the CCIS
   glass. 168 faces change material; no geometry change.
2. `f438b_dickson_stepwall.py` (sbx-cemid): the wall where Dickson's tall wing rises above the low east roof was 352
   LiDAR triangles facing different ways (tan spikes in the sun); it becomes one flat brick quad.
3. `f438c_roof_tile.py` (sbx-cemid): the CELS L2 hip ring takes the clay tile of Partridge and CCIS, rows level with
   the eave. It also looks for flat-red University Hall roofs; it found none in this file.
4. `f438d_feliciano_eaves.py` (sbx-cemid): Feliciano's stitched eave boards (525 faces) become one straight band per
   roof edge (105 faces).
5. `f438e_kasser_cap_roughness.py`: the Kasser tower cap's maroon metal goes matte (roughness 0.8) so it no longer
   glares pink; the tower window frames share the material.
6. `f438f_richardson_brick_white_towers.py`: Richardson's brick exports at about sRGB 175,115,80; the corner towers are
   plain white (their grey precast texture is unlinked).
7. `f438g_cels_west_door_wall.py`: the CELS west door pane that sat half behind two windows takes the reveals' light
   masonry, so the wall reads whole.

```sh
B=~/hlo-workers/ce-base
CHAIN='ws438/f438a_ccis_window_voids.py ws438/f438b_dickson_stepwall.py ws438/f438c_roof_tile.py'
CHAIN="$CHAIN ws438/f438d_feliciano_eaves.py ws438/f438e_kasser_cap_roughness.py"
CHAIN="$CHAIN ws438/f438f_richardson_brick_white_towers.py ws438/f438g_cels_west_door_wall.py"
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws437b.blend "ws438a:$CHAIN"
```

`merge208.py` now runs the chain scripts in one namespace separate from its own: cm_dickson_stepwall's top-level `S` broke
the loop, as cm_finley_walk2's names did in ws434.

Export: `ONLY="t_0_1 t_-1_0 t_-2_1 t_-2_-1 t_-2_0" SOURCE_VERSION=ws438a bash tools/web-export/build_web.sh <that
file>` with `/workspace/opt/py/bin` first on PATH (supersede.py needs numpy), then restore `models/main/n_t_-1_1.glb`
from git and run the tile script on it:

```sh
NM=$PWD/tools/web-export/node_modules node blender/montclair-state/scripts/ws438/t438_uh_gable_floating_caps.mjs models/main/n_t_-1_1.glb
```

`t438_uh_gable_floating_caps.mjs` (sbx-cenorth n17) removes the two University Hall roof caps that floated beside the
east gable and clips the hip band where it stuck out in front of the clock tower.

## ws438b

Then on `montclair_state_ws438a.blend`, saved as `montclair_state_ws438b.blend` (the file exported in #539 and
released as model-20261219b):

8. `f438h_feliciano_eastwall.py` (sbx-cemid): the Feliciano east wall's faces go onto one fitted plane, so its seams
   no longer read as cracks (58 vertices, at most 0.39 m).
9. `f438i_calcia_roof_patches.py` (sbx-cemid): Calcia's 218 sloped parapet faces take a plain grey deck membrane.

```sh
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws438a.blend \
  "ws438b:ws438/f438h_feliciano_eastwall.py ws438/f438i_calcia_roof_patches.py"
```

Export as above with `SOURCE_VERSION=ws438b`.

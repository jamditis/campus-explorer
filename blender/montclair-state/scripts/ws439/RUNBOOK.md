# ws439: Richardson tone, CCIS frames, CELS west wall, glass that never reached the web, Student Center front, plain roof materials

Chain on `montclair_state_ws438b.blend` (release model-20261219b), saved as `montclair_state_ws439b.blend`:

1. `f439a_richardson_saturation.py`: Richardson's brick 15 % less saturated at the same lightness (export about
   sRGB 168,117,87).
2. `f439b_ccis_uniform_frames.py`: every CCIS window gets the same flat red frame (surround and centre cross); the
   piecemeal copied frame faces over the glass go (115 windows, 4,854 faces out, 805 in).
3. `f439c_cels_west_door_flush.py`: the CELS west door infill becomes the wall's stucco, flush with the wall, and
   closes the slots under the two window sills.
4. `f439d_unexported_glass.py` (sbx-cenorth n18b): pane materials that reach no tile (Dickson east, Calcia slots,
   the Cole addition, Feliciano) become `Dark_glass`, which exports.
5. `f439e_sc_front.py` (sbx-cenorth n22, sha aa3150c2): Student Center steps neutral grey, plaza pavers, bronze
   letters (rails stay black), letters 0.6 as tall (the letter object exports in `t_-1_1`: about 0.87 m to 0.53 m).
6. `f439f_roof_plain_materials.py` (sbx-cemid, sha 03fb0316, limited by the coordinator's ruling on #545): Schmitt's
   and Calcia's roofs, whose materials chose their look per face in Blender, get plain materials (4,227 faces);
   steep tile faces take a plain clay red. Every other roof keeps its exported look; replaces
   `cm_schmitt_mansard_tile.py`.
7. `f439g_clay_tile_plain.py`, on `montclair_state_ws439b.blend` saved as `ws439c`: `MSU_Clay_Tile_Red` becomes plain
   clay red; its noise-built colour exported grey.

```sh
B=~/hlo-workers/ce-base
CHAIN='ws439/f439a_richardson_saturation.py ws439/f439b_ccis_uniform_frames.py ws439/f439c_cels_west_door_flush.py'
CHAIN="$CHAIN ws439/f439d_unexported_glass.py ws439/f439e_sc_front.py ws439/f439f_roof_plain_materials.py"
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws438b.blend "ws439b:$CHAIN" "ws439c:ws439/f439g_clay_tile_plain.py"
```

Export: `ONLY="t_-1_-1 t_-1_-2 t_-1_0 t_-1_1 t_-2_-1 t_-2_0 t_-2_1 t_0_0 t_0_1 t_-2_5" SOURCE_VERSION=ws439c bash
tools/web-export/build_web.sh <that file>` with `/workspace/opt/py/bin` first on PATH. The run re-encodes
`n_t_-1_1.glb` without changing it; restore it from git.

From this session on, a fix applied to an exported tile is listed in `tools/web-export/tile_scripts.json`, and
`build_web.sh` runs it on every fresh export of that tile (#542). `n_t_-1_1` lists n7 and ws438's
`t438_uh_gable_floating_caps.mjs`.

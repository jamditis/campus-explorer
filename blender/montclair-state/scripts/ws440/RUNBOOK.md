# ws440: University Hall, Feliciano, CCIS, CELS, Partridge, Sprague, Student Center door, clay roofs

Chain on `montclair_state_ws439c.blend` (ws439 plus `ws439/f439g_clay_tile_plain.py`), saved as
`montclair_state_ws440d.blend`. Each script's author is in its header; the first 8 hex digits of its sha256 follow
the name.

1. `f440q_cels_rebuild.py` (hlo-cecels, 0edc0751): CELS rebuilt from the photos (260 objects out, 9 in, 25,797
   triangles), the old curb off University Promenade and its east strip paved. It runs first: it wants `Roof_vent`
   where the release has it, and `f440z` moves that object.
2. `f440a_uh_exterior.py` (hlo-ceuh, bf1ed77c) and `f440b_uh_court.py` (7a7b0911): University Hall's exterior and
   its front court. The north scene's old University Hall comes off its tiles with `t440_uh_strip_old.mjs`.
3. `f440c_feliciano.py` (hlo-cefel, d2a52e36) and `f440d_feliciano_walk.py` (aee6419a, reads `feliciano_walk.json`,
   89b5d415): Feliciano rebuilt, its east walk and beds, no joint lines on the lawn.
4. `f440e_ccis_building.py` (hlo-ceccis, 795c8d5b) and `f440e2_ccis_north_walk.py` (89c257e9): CCIS as one
   building object and the paved walk at its north door.
5. `f440f_sc_entrance.py` (sbx-cenorth n25, 00ec21ba): the Student Center entrance doors.
6. `f440g_morehead_s_entrance.py` (sbx-cesouth, 9220248d): Morehead's south door gets a landing and a walk.
7. `f440h_cafe_diem_storefront.py` (sbx-cesouth, db365ed4): Café Diem's storefront glass with a dark room behind.
8. `f440i_sprague_exterior.py` (hlo-cespr, a999b10b): Sprague's exterior rebuilt; `blender/scripted/green/
   g_sprague_foot.json` is its planting on the scripted side.
9. `f440j_life_roof_plain.py` (sbx-cemid, d7413131): Life Hall's roof as plain tile and membrane with straight
   borders.
10. `f440k_roof_clay.py` (sbx-cebase, 76ec32e8): `MSU_Clay_Tile_Red` and `CM_roof_tile_plain_red` take the
    clay of `roof_tile()`, (0.41, 0.13, 0.068).
11. `f440z_roof_coplanar.py` (sbx-cemid, 4b60426a): roof faces that lie on another roof face lift or go.
12. `f440p_partridge_exterior.py` (hlo-cepar, d0b6f805): Partridge Hall rebuilt, with the wall at the plaza lawn's
    edge.

`fronts.py` (5dd3419c) is the shared front builder the rebuild scripts load from beside themselves.
`merge208.py` now gives each chain script its own `__file__` and skips objects a script deleted when it restores
modifiers.

```sh
B=~/hlo-workers/ce-base
C=ws440/f440q_cels_rebuild.py
for f in f440a_uh_exterior f440b_uh_court f440c_feliciano f440d_feliciano_walk f440e_ccis_building \
  f440e2_ccis_north_walk f440f_sc_entrance f440g_morehead_s_entrance f440h_cafe_diem_storefront \
  f440i_sprague_exterior f440j_life_roof_plain f440k_roof_clay f440z_roof_coplanar f440p_partridge_exterior; do
  C="$C ws440/$f.py"; done
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws439c.blend "ws440d:$C"
```

Export: `ONLY="context t_-1_-1 t_-1_0 t_-1_1 t_-1_6 t_-2_0 t_-2_1 t_-2_5 t_0_0 t_0_1" SOURCE_VERSION=ws440d bash
tools/web-export/build_web.sh <that file>` with `/workspace/opt/py/bin` first on PATH.

Tile scripts (`tools/web-export/tile_scripts.json`): `n_t_-1_1` and `n_t_-2_1` take `t440_uh_strip_old.mjs`
(it replaces n7 and ws438's gable caps, whose objects it removes); `sw_t_-2_1` takes `t440_feliciano_lawn.mjs`.
The two north tiles were not re-exported: the strip ran once on the published files.

The scripted side was built whole (every area but `streets`) from this branch, with #533 (CCOM floor 1), the Cole
plaza, #561 (Science Quad) and #569 (brick courses), then exported with `SCENE=sw`.

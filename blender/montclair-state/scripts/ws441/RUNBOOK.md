# ws441: last round — University Hall glass, Student Center front, Cole Hall gable, Feliciano material names

Chain on `montclair_state_ws439c.blend`, saved as `montclair_state_ws441c.blend`: the ws440 chain
(`../ws440/RUNBOOK.md`) with four steps added. The first 8 hex digits of each sha256 follow the name.

- after `f440a_uh_exterior.py`: `f441a_uh_glass_split.py` (hlo-ceuh, 2c302860). University Hall gets its own opaque
  dark glass, as CCIS has, so lawn no longer shows through the arcade and door glass. The building is cut into
  three pieces under 11,000 faces.
- after `f440d_feliciano_walk.py`: `f441e_feliciano_material_names.py` (sbx-cebase). The exporter takes a
  material's category from its name. Feliciano's windows become `Feliciano_glass_window_dark` (category glass), and
  its plant leaves are no longer named `bed_` (which reads as mulch).
- after `f440f_sc_entrance.py`: `f441b_sc_front2.py` (sbx-cenorth n28, afb384e2; it replaces n23 and n26) and
  `f441c_sc_umbrellas.py` (n24 0286d25c; here 5252bee5: the umbrellas are named `_UNVERIFIED`, since a clearance grid places them, and the header says three, because the east side has room for one). The n28 changes:
  - the tower ledges;
  - the wider sign;
  - double-sided banners;
  - no louver;
  - the court underlay;
  - the glass foot strip;
  - darker risers.
- after `f440p_partridge_exterior.py`: `f441d_cole_gable_front.py` (sbx-cecole df0363b2; here 408ffda7, one comment without an unsourced credit). Changes:
  - the north gable front;
  - both long sides of the arched wing;
  - the north side's bays;
  - all of Cole's roof in `roof_tile()` clay.

  It loads `fronts.py` (5dd3419c) from beside itself.

A generic step was tried as well: it cut every building part over 12,000 faces (Life Hall's and the School of
Communication and Media's roofs and eave courses, Kasser Theater's roof) into pieces the export draws whole.
Pictures from the walk and the air showed no visible gain, so by the coordinator's rule those roofs stay halved and
the step is not in the chain. University Hall is cut by `f441a`.

```sh
B=~/hlo-workers/ce-base
C="ws440/f440q_cels_rebuild.py ws440/f440a_uh_exterior.py ws441/f441a_uh_glass_split.py"
for f in f440b_uh_court f440c_feliciano f440d_feliciano_walk; do C="$C ws440/$f.py"; done
C="$C ws441/f441e_feliciano_material_names.py"
for f in f440e_ccis_building f440e2_ccis_north_walk f440f_sc_entrance; do C="$C ws440/$f.py"; done
C="$C ws441/f441b_sc_front2.py ws441/f441c_sc_umbrellas.py"
for f in f440g_morehead_s_entrance f440h_cafe_diem_storefront f440i_sprague_exterior f440j_life_roof_plain \
  f440k_roof_clay f440z_roof_coplanar f440p_partridge_exterior; do C="$C ws440/$f.py"; done
C="$C ws441/f441d_cole_gable_front.py"
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws439c.blend "ws441c:$C"
```

Export: first `ONLY="t_-1_-1 t_-1_1 t_-2_1 t_0_1" SOURCE_VERSION=ws441c bash
tools/web-export/build_web.sh <that file>`. In this branch, `t_-1_1` and `t_0_1` come from `ws441c`. `t_-1_-1` and `t_-2_1` come from
`ws441a` and `ws441b`, which differ from `ws441c` only in steps that do not touch those tiles. Then do the scripted
side:
1. a full build of every area except `streets`;
2. the `SCENE=sw` export of all its tiles, which also cuts the fresh main tiles inside its footprints again.

Only `sw_t_-1_-1` changed on the scripted side (the ALUMNI GREEN letters are named `_UNVERIFIED` again). The other
sw tiles came out with the same content but different bytes, so they stay as they are on main.

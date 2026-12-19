# ws437: Dickson Hall golden tan, Feliciano doors closed, Kasser Theater's name, tower window and loggia roof

Chain on `montclair_state_ws436c.blend` (from the ws436 runbook), saved as `montclair_state_ws437b.blend` (`ws437a`
was the same without steps 5 and 6):

1. `f437a_dickson_tan.py` (sbx-cemid, `cm_dickson_tan.py`): Dickson Hall's brick is light golden tan (photo sun sample
   about sRGB 212,157,109); terracotta only around the entrance bay and in the accent squares; bronze-gold letters;
   grey-green steel arch, frames and spandrels (the frames move from `Window_Frame_Maroon_Feliciano` to
   `Window_Frame_DarkGreen_Dickson`). The slanted top row was window units standing inside the low block and over the
   low roof on the wing's east face; they go, plain brick stays. 2,074 faces fewer, no new material or texture.
2. `f437b_feliciano_doors.py` (sbx-cemid, `cm_feliciano_doors.py`): Feliciano's N, E and W entrances were open holes.
   Each opening is ray-cast and closed with a pair of doors (`CM_Feliciano_entrance_doors_closed_UNVERIFIED`, 48
   faces, existing storefront glass and maroon frame); the old one-face panes go.
3. `f437c_kasser_name_letters.py` (sbx-cesouth S16): ALEXANDER KASSER THEATER in flat maroon letters over the front
   window row (273 triangles, one new object, existing material). Size UNVERIFIED.
4. `f437d_kasser_tower_centre_bar.py` (sbx-cesouth S17): the tower's big front window gets a 0.24 m maroon centre bar
   and a thin mullion in each half, as in Joe's and the Commons photos.
5. `f437e_kasser_tower_window_tall.py` (sbx-cesouth S18): that window stretched to 4.3 x 4.92 m, up to 0.25 m under the
   cornice band, and the square window copied to its left.
6. `f437f_kasser_loggia_roof_deep.py` (sbx-cesouth S19): the loggia roof re-pitched by its own depth from under the
   front sills to the eave, the eave 0.6 m further out, and 11 maroon brackets under it.

```sh
B=~/hlo-workers/ce-base
CHAIN='ws437/f437a_dickson_tan.py ws437/f437b_feliciano_doors.py ws437/f437c_kasser_name_letters.py'
CHAIN="$CHAIN ws437/f437d_kasser_tower_centre_bar.py ws437/f437e_kasser_tower_window_tall.py"
CHAIN="$CHAIN ws437/f437f_kasser_loggia_roof_deep.py"
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws436c.blend "ws437b:$CHAIN"
```

Export: `ONLY="t_-1_0 t_-2_0 t_-2_1 t_-2_-1" SOURCE_VERSION=ws437b bash tools/web-export/build_web.sh <that file>`,
then restore `models/main/n_t_-1_1.glb`. `t_-2_-1` also carries ws436's Kasser tower cap. Step 1 moved the centres of
`PX_Dickson_fullheight_toprow_windows_UNVERIFIED` and its blinds across the tile edge into `t_-2_0`, which brought ten
more draw calls there; `tools/web-export/plan_pins.json` pins both to `t_-1_0`. Check that no mesh or instance stands
above 200 m.

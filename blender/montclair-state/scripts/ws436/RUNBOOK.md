# ws436: the CELS entry pane out of the sky, Partridge Hall's north-end slots glazed, Kasser tower cap

Chain on `montclair_state_ws435c.blend` (from the ws435 runbook), saved as `montclair_state_ws436c.blend`
(`ws436a` and `ws436b` were trials without the pane fix):

1. `f436a_partridge_north_slot_glass.py` (sbx-cenorth n15): the 16 punched slots in Partridge Hall's north end ("TX
   Partridge precast frame") showed the core object behind them, whose north face WS25 had retinted to the walls' cream
   stucco: cream wall 0.15-0.45 m behind cream wall, read from the University Hall gable as loose slanted slivers. A
   pane of `WS26_Partridge_window_glass` now sits 2 cm in front of the core in each slot (appended to that object: no
   new material, texture or object). Expect `FNORTH15 glazed 16 Partridge north-end openings (+32 tris)`. A second run
   refuses. The thin hairlines at the frame's band joints are not fixed.
2. `f436b_segal_plaza_footpath_cut.py` (sbx-cesouth S14): cuts the 41 `Footpaths_OSM` faces inside the Segal arc.
   Expect `FSOUTH14 ... Footpaths_OSM faces removed 41 of 15513`. No visible change on main's concrete; kept so the
   chain is complete.
3. `f436c_kasser_tower_cap_maroon.py` (sbx-cesouth S15): the Kasser stair tower's low cap carried terracotta tile; the
   Commons photo shows dark maroon metal over the clerestory. Its 5 roof faces take the existing slot
   `Kasser_window_frame_maroon_cj`. Expect `FSOUTH15 tower cap faces to maroon 5 area 220.7`. No new material. Its tile goes out with ws437 (below).
4. `f436d_cels_pane_out_of_window_family.py` (sbx-cebase): ws433's f433d linked `CELS_entry_W_pane_UNVERIFIED` into
   the collection `CELS_Win_Ground_4lite`, which the web export instances as one window family, so the pane's mesh went
   out as that family's instances: dark quads at about 276 m, floating in the sky over every CELS ground window. The
   pane moves to `Buildings_context`, where the Feliciano entry panes are. Expect `FCB_CELS_PANE moved from
   ['CELS_Win_Ground_4lite'] to ['Buildings_context']`.

```sh
B=~/hlo-workers/ce-base
CHAIN='ws436/f436a_partridge_north_slot_glass.py ws436/f436b_segal_plaza_footpath_cut.py'
CHAIN="$CHAIN ws436/f436c_kasser_tower_cap_maroon.py ws436/f436d_cels_pane_out_of_window_family.py"
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws435c.blend "ws436c:$CHAIN"
```

Export: every main tile (the window family spans several),
`ONLY="$(ls models/main/t_*.glb | xargs -n1 basename | sed 's/\.glb$//' | tr '\n' ' ')" SOURCE_VERSION=ws436c bash
tools/web-export/build_web.sh <that file>`, then restore `models/main/n_t_-1_1.glb` and only the tiles whose
geometry and materials both match main (a material-only change keeps the triangle count). Check that no mesh or
instance sits above 200 m.

Not in this PR's tiles: step 3's Kasser cap is in the .blend, but `t_-2_-1` was restored by a triangle-count rule
that missed this material-only change. The next export (`ws437`) carries it.

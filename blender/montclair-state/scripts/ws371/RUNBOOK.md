# ws371 RUNBOOK (Dec 12 2026, Void): stair tower top wall kept in its own web mesh (issue #38); brick block NW roof-end gap closed
Evidence (read-only): #38 readback (fleet, Dec 12 12:02 AM ET): the served t_0_1 kept 2 of the 12 ws370 wall triangles; rooms_cut cut the
`OR_skirt_win_Center for Computing... / Wall_stucco_mission` primitive. Cause: the ws370 infill used QE_CCIS_stucco_no_shader_windows_UNVERIFIED,
which `gltf-transform optimize` dedups with Wall_stucco_mission (equal properties; names ignored), then `--join` puts every no-UV primitive of that
material into the first mesh of the group (OR_skirt_win..., ground by name). The old name also matched the ground pattern ('fill' in 'infill').
Close-up probe371a.out (camera wip371.sh view 4): the brick block's roof membrane triangle (-7.82,22.01) (-7.72,22.50) (-8.56,22.50) at 154.62 runs
past the block's NW corner over the stucco bay's eave (153.92), open along the facade line; rays pass into the building (u 7.5, v 41).
insp371a/b.out: faces and exact corners there.
1. Build: CHAIN="ws371/f371a.py ws371/f371b.py" OUTN=montclair_state_ws371a.blend IDS=none INF=$PWD/montclair_state.blend bash scripts/ws371/run371.sh
   (from ws370b; ws371a = MAIN). f371a: rename the ws370 infill to WS370_CCIS_N_stair_tower_top_wall_UNVERIFIED (object + mesh) and give it its own
   material copy WS370_CCIS_stair_tower_top_wall_stucco with custom prop own_mesh (exported as a material extra, so dedup/join cannot merge it).
   f371b: WS371_CCIS_brick_block_NW_end_wall_UNVERIFIED (0.10 m stucco wall on the facade line (-7.82,22.01)-(-8.56,22.50), z 153.89..154.60,
   material WS371_CCIS_NW_end_wall_stucco with own_mesh; tan brick return (-8.01,21.99)-(-7.943,22.091), z 153.87..154.45).
2. WIPs: TAGM=ws371a ONLY=1564 bash scripts/ws371/wip371.sh (view 4 = new close-up of the brick block NW roof end from the SW, u -20 v 8 z 158).
   Before: EP=$PWD/scripts/ws370/extra370.json TAGM=ws370b F=montclair_state.blend D=test ONLY=4 (renders/test 20261212-0038). Renders after this
   session use extra371.json (new names).
3. Tile t_0_1: chunks.json t_0_1 WS370 name replaced + WS371 name (464 -> 465; backup chunks.json.bak_ws371); KEEP_RAW=1 tools/web-export/build_web.sh
   SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws371a GATE=3000 (.lock moved aside, restored). Raw: WS370 wall mesh 12 tris on its own material (extras
   own_mesh + cat plaster); optimized tile: mesh WS370_CCIS_N_stair_tower_top_wall_UNVERIFIED 12 tris, OR_skirt_win stucco 2841 -> 2829.
   Ground pattern check: both new mesh names classify as not ground.
Open: the W-lawn eye-view coping notch (ws367 item) is NOT at the NW end: probe371b.out puts it at u -0.4..-1.7, v 8.0..9.0 (block's south end,
where the coping meets the south section's eave and the old 'el coping strips' object). Not fixed.
Revert: copy montclair_state_pre_20261212ws371.blend back to montclair_state.blend and restore chunks.json.bak_ws371.

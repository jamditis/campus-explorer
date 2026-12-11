# ws358 — CCIS E face first bay: stucco wall band above the 4th-floor heads, eave raised 0.25 m (photo 09)
Start: main ws357b (a9461449…dcf3). Backup montclair_state_pre_20261210ws358.blend = ws357b (cmp checked).
1. Probe (lowload328, raw): insp358a — what sits near the bay's wall top and eave (u 16.0-18.7, v 8-20.6, z 153.9-155.3): skin top 154.22 (154.32 at the bay ends),
   ws356 eave soffit 154.20, LiDAR roof eave 154.07-154.32 under the slab, coping caps/strips 154.26-154.37 out to u 17.87, downpipe top 154.42.
2. Build: CHAIN="ws358/f358a.py" OUTN=montclair_state_ws358a.blend IDS=none bash scripts/ws358/run358.sh   (ws358a = MAIN)
   f358a: ws356 eave object +0.25 m (soffit 154.45); new WS358_CCIS_E_bay_wall_band_above_heads_PH09_UNVERIFIED (closed stucco box u 16.93..wall face+4 mm, v 8.40-20.30, z 154.215-154.47, skin stucco material);
   LiDAR roof eave verts ramped up (smoothstep over u 16.2-17.2) and overhang verts kept inside the raised slab; coping caps/strips over the old eave lifted 0.25 m (insp358b: the south-end coping run from u 15.6 now slopes 0.25 m over ~2 m);
   downpipe top lifted into the slab. UNVERIFIED: the 0.25 m band height (photo proportion).
3. WIPs: TAGM=ws358a bash scripts/ws358/wip358.sh (same 4 views as ws357; extra358.json = extra357 + the band).
4. Tile t_0_1: chunks.json t_0_1 + WS358 band name (452 -> 453), then SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_0_1" SOURCE_VERSION=ws358a GATE=3000 tools/web-export/build_web.sh
Not done: the 4th-floor arch crown rising ~0.5 m above the neighbouring heads (photo 09); keystones.
Revert: copy montclair_state_pre_20261210ws358.blend back to montclair_state.blend.

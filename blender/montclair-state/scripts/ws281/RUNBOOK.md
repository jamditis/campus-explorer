# ws281 runbook (Sun Nov 29, 2026, ~12:30 → PM ET): CCOM east, Life Hall's low wing at its LiDAR roof with the yellow rail

Session by lgn-cemain2 (Legion WSL). Main before: ws280a (sha256 4fa0828a…; #190). Standalone: no door work in its tiles.

1. Ask: Joe's phone shots from CCOM's east lounge (Nov 28): the platform with the yellow railing stands on the low roof to the
   left of the window, facing south-east; the main model draws that roof as part of a taller block. #175 (ccomrail) already
   drops the main model's misplaced railed deck in front of the bay from the published tiles.
2. Evidence (`/workspace/data/ccom/lidar.npz`, 2017 3DEP returns; CCOM building frame, 13.66° off model x):
   - a flat roof at 141.30 (268 returns, p10..p90 141.29..141.34) over u 30.0..35.0, v 13.0..34.2, ground 134.5 east of it;
   - Life Hall's roofs at 144.4..145.1 west of it and 144.8 north of it; CCOM south of it (the scripted shell).
   - Probe (`probe_ccomE`, kept off the repo): the main model runs 'Life Hall roof (LiDAR)' at 147.7 and 'Life Hall walls'
     over the whole wing; nothing in it at 141.3. Life Hall's east wall stands at u 34.57 (the LiDAR edge at 35.0 is its coping).
3. `f281a.py` (run281.sh = merge208 CHAIN) → ws281a.
   - Every rendered Life Hall object, the shared gutters, downspouts and streak decals, and the main model's CCOM eave pieces that
     ran on under Life Hall's roof (barrel tile course 336 faces, fascia, coping strips, 143.1..143.5; the ccom volumes end at
     v 13.7 here), bisected on the wing's planes; faces
     inside u 30.0..36.2 (eave overhang included), v 13.0..34.2 above 141.30 go (roof 990 faces, walls 55, eave course, soffit,
     hips, gutters). The upper window row's reveals and sills go whole above 139.5 (cut at the roof they read as sliced windows).
     No vertex outside the prism moves (checked).
   - The taller block's roof comes down to an eave on its new edges (u 30.0, and v 34.2 as far east as the wing's east wall):
     a hip from 145.35 at the edge at Life Hall's own pitch (0.47, 147.7 within 5 m), in clay tile like its other hips; the long
     roof faces are split every 0.5 m first. Step walls in Life Hall's stucco from the eave down to 141.30, Life Hall's cornice
     (soffit and fascia 0.5 m out) on them and a white stucco band at their foot. Windows in that wall, the eave line and the
     hip: UNVERIFIED (no photo of the wall found; Joe has none). The first cut stopped the taller block with a 6 m blank wall
     and clipped hips (coordinator's look at the renders).
   - Campus-wide roof pieces over the wing and the hip (Roof_parapet, Roof_coping, Roof_pent in context.glb, Roof_hvac in
     t_-1_0; only Roof_hvac had faces there: 22) go above 145.4 inside RING, the wing, its hip zone and 1.5 m more.
     blender/scripted/ccomeast holds a supersede volume with the same ring and level, so the published context.glb and t_-1_0
     lose the same faces without a re-export (36 triangles in t_-1_0).
   - Roof: object WS281_LifeHall_low_roof_141.30_LiDAR, a membrane face at 141.30 over u 30.0..34.63, v 13.0..34.2 (new
     material WS281_LifeHall_low_roof_membrane_UNVERIFIED, a copy of the seamed membrane) and a 0.3 m metal coping on the east
     edge lapping the wall by 5 cm.
   - Rail: object WS281_LifeHall_low_roof_rail_yellow_UNVERIFIED (line and pitch UNVERIFIED), 13 yellow posts 0.15 m in from the east edge, top rail 1.07 m, mid rail 0.53 m, in the
     main model's deck rail material CCOM_rail_yellow_20261014jf.
   - Three new objects: WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED (the hip, out of 'Life Hall roof (LiDAR)', with the
     step walls, cornice and band), WS281_LifeHall_low_roof_141.30_LiDAR and WS281_LifeHall_low_roof_rail_yellow_UNVERIFIED.
     None is in the chunk plan a one-tile export reuses: all three names were added to t_0_0's list in
     web/build/main/chunks.json (a full plan places them by position). The subset
     renders' object list was rebuilt (`BBF=ws281a.blend` ws205/bbox205.py), or they would not render.
   - The misplaced deck's 29 objects (CCOM_rb_rail_*, CCOM_raisedbox*) leave the file; #175's ccomrail volume stays, as the
     published t_0_-1 was cut by it.
4. Renders (`cams281.sh`, blender/srun.sh): eye from the east lawn, high oblique from the south-east, close-up over the roof;
   before on ws280a, after on ws281a. Blender draws the main model's CCOM (the tiles carry the scripted shell) and Life Hall's
   shader windows (not in the tiles).
5. Tiles: `SCENE=main SKIP_PLAN=1 ONLY="t_0_0 t_-1_-1" build_web.sh` on ws281a = MAIN (sha256 10f43e3c…), with the export's
   stand-in colour step.
   - t_0_0 3,654,548 → 3,618,324 B, 341,126 → 336,895 triangles; 185 materials same colour as published, CCOM_hatch gone with the
     deck. The rail is in it whole (180 triangles): of the supersede volumes only ccom's band reaches the wing, a 0.7 m strip
     along v 13.0..13.7 under CCOM's own north wall.
   - t_-1_-1 (Life Hall's streak decals) 5,072,944 → 5,049,216 B, 363,942 → 363,841 triangles; 201 materials same colour.
   - Both carry the ws252…ws274 main work inside them for the first time. Paint layers restored from main.
   - Final figures after the hip (step 3): in the PR body.
6. Review (one Codex pass, two P2s, fixed): the main model's CCOM eave pieces over the wing were left floating (now cut); the
   UNVERIFIED rail sat in an object named for LiDAR (now objects of its own).

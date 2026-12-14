# ws398 runbook (Dec 14 2026, 4:29-~6:05 PM ET, Void)
Direction (Joe, Dec 14 4:21 PM ET; source: coordinator log PARENT_NOTES.md on Void's box (not in the repo), entry "(parent Dec 14 4:21 PM ET) TOP RULE FROM JOE", which quotes Joe): judge by "does it look like
the real thing"; replace ragged scan shapes with clean believable forms; campus-wide shapes first. Picking Memorial Auditorium
and the block layout below are Void's own choices (UNVERIFIED). The queued CCIS south-wall 0.8 m move (prep/ws398_south_face) was deprioritised.
1. Survey: overviews renders/test/20261214-1630 (core from SSE high), 1631 (west from SW high), 1633 (Memorial/Speech/Life
   from SE high; Life/SCM from SW high), Dickson 1644/1645, Kasser 1645/1646. Labels: proj398.py (projects roof bbox centres).
   Scanned-roof stats: insp398c.py -> insp398c.out (step-wall area per roof).
2. Pick (Void's choice, UNVERIFIED): Memorial Auditorium. Its roof mesh was a raster drape: three flat levels (145.57 wings, 150.32 house, 156.07 stage
   tower) joined by stair-stepped outlines and ragged step walls; outer walls stopped at 137-148 under a 145.57 roof (black
   voids under the roof edge from the N). Reference: refs/msu_digitalcommons/memorial_auditorium_1970_slide1088_preview.jpg
   (plain box stage tower, house wall curved in plan with a flat top, low wing), refs/loc1958_studentlife_* (1958).
3. Build: insp398b.py dumps the meshes (/workspace/ws398tmp/ma398.json); geo398a.py (geo python + shapely) builds clean
   prisms (outlines inferred, UNVERIFIED; heights from the scan) on the building axes (U = 0.972,-0.236): footprint at 145.57, house block (u -24.9..5.0, north part to v 26.6,
   keeps the bowed north wall) to 150.32, stage tower box (u 5.0..16.9, v 2.7..26.4) to 156.07, coping on open edges,
   wall-top targets. f398a.py applies (ws398a); f398b.py rescales the wall 'facade' UVs on moved tops so the window texture
   does not stretch (ws398b); geo398c.py + f398c.py split the 4 wall quads that straddled two levels into a vertical step
   (ws398c). Build: CHAIN=ws398/f398X.py [INF=...] OUTN=montclair_state_ws398X.blend IDS=none bash scripts/ws398/run398.sh.
   Trial f398d.py (uniform 'roofc' on Life Hall/SCM/Speech flat roofs) did not remove the dark roof blotches; dropped
   (ws398d deleted, not promoted).
4. Main = ws398c (promoted 4:44:14 PM ET); then ws398e (f398e.py, Codex P1: roof object renamed
   'Memorial Auditorium roof (LiDAR levels, blocks UNVERIFIED)'; chunks.json, objects.json and bbox205.json renamed to match,
   plan copy scripts/ws398/chunks_ws398_used.json), promoted 4:59:33 PM ET. Backup montclair_state_pre_20261214ws398.blend = ws397a.
5. Renders: before renders/test/20261214-1636 (NE above, N walk), 1637 (SW above, SE eye); trials 1639-1643;
   WIPs renders/wip/20261214-1648/1649/1650 (ma398.sh, ov398.sh; TAGM=ws398c_main D=wip).
6. Tile t_0_0: KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_0 SOURCE_VERSION=ws398c GATE=3000 bash tools/web-export/build_web.sh
   in /workspace/repos/ce-ws339 (.lock moved aside during the run), chunk plan = scripts/ws387/chunks_ws387_used.json.
Revert: copy montclair_state_pre_20261214ws398.blend (= ws397a) back.

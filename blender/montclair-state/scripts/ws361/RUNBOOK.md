# ws361 — CCIS E face first bay: snow-guard rails (photo 09) and the faint line above the left windows
Start: main ws360a (7aa5d0c6…de94). Backup montclair_state_pre_20261211ws361.blend = ws360a (cmp checked). PR #414 (ws360) merged 4:31 AM ET first.
Evidence: photo 09 (/tmp/ws356/p09_eave_full.jpg) shows dark-red snow-guard rails with posts a little up the tiles behind both fascias (upper and left eaves).
The ws360 close-up (0235) showed a light line just above the left 4th-floor heads; insp361b: a proud head band box in the window object (~0.12 m out). The photo shows plain stucco there.
1. Build: CHAIN="ws361/f361a.py" OUTN=montclair_state_ws361a.blend IDS=none bash scripts/ws361/run361.sh   (promoted 4:37 AM ET)
   f361a: new WS361_CCIS_E_bay_snow_guard_rails_PH09_UNVERIFIED: 2 cm posts every ~0.5 m, two 2.4 cm tubes at 0.07 and 0.16 m over the tiles;
   upper rail on the ws360 hip front at u 18.25 (0.30 m behind the eave), v 16.50-19.95, 8 posts; left rail on the ws356 eave top at u 18.05 (0.50 m behind the fascia),
   v 8.60-15.95, 16 posts. Feet sink 1 cm (ray cast on the eave objects). 176 faces, 0 non-manifold.
2. Build: CHAIN="ws361/f361b.py" OUTN=montclair_state_ws361b.blend IDS=none bash scripts/ws361/run361.sh   (from ws361a; ws361b = MAIN)
   f361b: the head band's 4 front verts pulled back to 7 mm in front of the wall line (the ws358 band is at 4 mm), so no ledge or lit top face remains.
3. WIPs: TAGM=ws361b bash scripts/ws361/wip361.sh (extra361.json = extra360 + WS361; view 4 is a new close-up from above the east lawn looking at both rails).
4. Tile t_0_1: chunks.json t_0_1 + WS361 (455 -> 456), build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws361b GATE=3000.
UNVERIFIED: post spacing, rail heights, rail offsets from the fascias. Not done: the lightning-rod spikes at the rail ends; the left eave top is still a flat slab, not tiles.
Revert: copy montclair_state_pre_20261211ws361.blend back to montclair_state.blend.

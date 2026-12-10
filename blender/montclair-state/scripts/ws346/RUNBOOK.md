# ws346 — Cole court row bow + thinner/dry plants; gravel strip wet line fades out, rougher cobbles; #245 walk bed shrubs spread
Start: main ws345c (ef4edbc5…2e35). Balloon probe first (MemAvailable 7.1 GB at start; probe ran to 1.7 GB held, released to 6.7 GB).
1. Backup montclair_state_pre_20261209ws346.blend = ws345c. Read-only: insp346a-d via scripts/ws344/iwrap.py
   (walk beds/shrubs, court plant islands and materials, strip wet/cobble faces, which objects place the #245 shrubs, dry ramp wiring).
2. Builds (scripts/ws346/run346.sh = run345 with F346 tags):
   CHAIN="ws346/f346a.py" OUTN=montclair_state_ws346a.blend IDS=none bash scripts/ws346/run346.sh
   CHAIN="ws346/f346b.py" INF=$PWD/montclair_state_ws346a.blend OUTN=montclair_state_ws346b.blend IDS=none bash scripts/ws346/run346.sh
   CHAIN="ws346/f346c.py ws346/f346d.py" INF=$PWD/montclair_state_ws346b.blend OUTN=montclair_state_ws346c.blend IDS=none bash scripts/ws346/run346.sh  (= MAIN)
   f346c adds linked-duplicate WS13 shrubs; it appends their modifiers to merge208's _OFF list so POKE208 restores them.
3. WIPs: F=montclair_state_ws346c.blend TAGM=ws346c ONLY=12345 bash scripts/ws346/wip346.sh
   (cameras 1-4 = ws345; 5 = #245 eye check from the E into renders/test; keep346.json/extra346.json add the two new shrubs).
4. Tile t_-1_-1: web/build/main/chunks.json t_-1_-1 gets the 2 WS346 shrub names (backup /tmp/chunks_pre_ws346.json, deleted after);
   rm the scene lock while build_web runs; ground_check Cole box -115,-100 to -75,-55 before/after.
Revert: copy montclair_state_pre_20261209ws346.blend back to montclair_state.blend.

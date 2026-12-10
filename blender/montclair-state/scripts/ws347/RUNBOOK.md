# ws347 — Cole court dry plants greyer + bare stems; gravel strip cobble sizes varied; #245 walk-bed shrubs get their own shapes
Start: main ws346c (0b27d423…8460). Balloon probe first (MemAvailable 3.1 GB at start; probe held 3.0 GB, released to 5.3 GB; 7-13 GB later).
1. Backup montclair_state_pre_20261210ws347.blend = ws346c. Read-only: insp347a-d via scripts/ws344/iwrap.py
   (dry plants, dry material nodes, cobble sizes, walk-bed shrub meshes/modifiers, leaf scatter inputs, stem clusters).
2. Builds (scripts/ws347/run347.sh = run346 with F347 tags):
   CHAIN="ws347/f347a.py" OUTN=montclair_state_ws347a.blend IDS=none bash scripts/ws347/run347.sh
   CHAIN="ws347/f347b.py" INF=$PWD/montclair_state_ws347a.blend OUTN=montclair_state_ws347b.blend IDS=none bash scripts/ws347/run347.sh
   CHAIN="ws347/f347c.py" INF=$PWD/montclair_state_ws347b.blend OUTN=montclair_state_ws347c.blend IDS=none bash scripts/ws347/run347.sh  (= MAIN)
   f347a was tuned twice (stems first too short to show, then 30 cm straws); f347c lobes strengthened once. All seeded, so re-runs match.
3. WIPs: F=montclair_state_ws347c.blend TAGM=ws347c ONLY=1234 bash scripts/ws347/wip347.sh
   (1 high NE oblique, 2 eye from the court at the addition face, 3 eye #245 walk beds from the E, 4 close-up dry plants with stems
   using V4="-89.95,-77.55,133.8,-90.22,-78.56,133.2,35"; 5 = cobble close-up into renders/test).
4. Tile t_-1_-1 (no new objects, chunks.json unchanged): rm the scene lock while build_web runs; ground_check Cole box -115,-100 to -75,-55 before/after.
Revert: copy montclair_state_pre_20261210ws347.blend back to montclair_state.blend.

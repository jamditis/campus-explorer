# ws345 — daily release model-20261209 (from ws344c); Cole court soil lines/gaps/edge plants; gravel strip wet line + cobbles
Start: main ws344c (8868606a…5d81). Balloon probe first (3.5 -> 5.4 GB).
1. Release: byte copy of main, batcheck334.py (0 libs, 184/184 packed, 0 strip hits) + ver244_lowmem.py open check (ver345.out),
   gh release create model-20261209 --title "Model 2026-12-09 (ws344c)" --notes-file exports/model-20261209/NOTES.md (asset + SHA256SUMS.txt).
2. Backup montclair_state_pre_20261209ws345.blend = ws344c. Read-only: insp345a-d via scripts/ws344/iwrap.py.
3. ws345c (= MAIN) from main in one run (ws345a/b were earlier tries of f345b's wet-line placement):
   CHAIN="ws345/f345a.py ws345/f345b.py" OUTN=montclair_state_ws345c.blend IDS=none bash scripts/ws345/run345.sh
   f345b ray-casts only render-visible wall objects (the hidden LiDAR twin of the 2020 addition put the line 12 cm off the wall).
4. WIPs: F=montclair_state_ws345c.blend TAGM=ws345c bash scripts/ws345/wip345.sh (cameras 1-3 = ws344, 4 = new wall-foot close-up).
5. Tile t_-1_-1 (rm the scene lock while build_web runs), ground_check Cole box -115,-100 to -75,-55 before/after.
Revert: copy montclair_state_pre_20261209ws345.blend back to montclair_state.blend.

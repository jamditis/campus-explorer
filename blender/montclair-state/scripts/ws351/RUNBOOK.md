# ws351 — Schmitt-CCIS link / CCIS tan block base from Joe's photo 09 (Dec 3 leftover 1): warmer coursed tone, base band continued right of the link pier
Start: main ws350c (14e08f63…0b6c). MemAvailable 13.6 GB (nothing large running). Backup montclair_state_pre_20261210ws351.blend = ws350c.
1. Read-only probes (scripts/ws328/lowload328.py, modifiers off): insp351a (QF_CCIS_plinth_tan_ashlar_photo: flat (0.50,0.46,0.38),
   4 users), insp351b/c/d (CCIS faces/ground/windows around the link; camera rays from the photo-09 spot), insp351e (what hid the
   first band try). Photo 09 samples (sRGB median): link pier base (194,177,145), CCIS base right of it (213,198,163).
2. Builds (scripts/ws350/run350.sh; its grep shows only F350 tags, so F351 prints are silent):
   CHAIN="ws351/f351a.py" OUTN=montclair_state_ws351a.blend IDS=none bash scripts/ws350/run350.sh
   CHAIN="ws351/f351b.py" INF=$PWD/montclair_state_ws351a.blend OUTN=montclair_state_ws351c.blend IDS=none bash scripts/ws350/run350.sh  (= MAIN)
   ws351b (on disk, not kept) = the first f351b try with the band at u=14.43, ~0.13 m behind the CCIS stucco skin (hidden).
   f351b: DRY=1 via lowload328 prints frames/ground without building; it flips modifiers on near the link only while sampling ground.
3. WIPs: bash scripts/ws351/wip351.sh (wip325 views + close-up; extra351.json = extra328 + the WS351 name).
4. Tile t_0_1: /workspace/nj-scenes/web/build/main/chunks.json t_0_1 objects + WS351 name (448 -> 449; backup /tmp/chunks_pre_ws351.json).
   From the clone: SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_0_1" SOURCE_VERSION=ws351c GATE=3000 tools/web-export/build_web.sh ; git checkout models/main/skirt.glb
Revert: copy montclair_state_pre_20261210ws351.blend back to montclair_state.blend and drop the WS351 name from chunks.json.

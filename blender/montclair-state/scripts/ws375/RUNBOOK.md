# ws375 RUNBOOK (Dec 12 2026, Void): CCIS high block rebuild step 4 cleanup, slot closure, eave trim, hip cheek, stray window bits
Evidence (read-only): insp375a.out (old faces vs the WS374 roof/walls), insp375c.out (buried lower-storey parts at u ~17), insp375e (ws368 hip
heights), insp375f (E bay skin face u 17.23 stops at v 20.47 / 21.97), insp375g.out (window islands).
1. Build: CHAIN="ws375/f375a.py ws375/f375b.py ws375/f375c.py ws375/f375d.py" OUTN=montclair_state_ws375d.blend IDS=none INF=$PWD/montclair_state_pre_20261212ws375.blend bash scripts/ws375/run375.sh
   (from ws374c; ws375d = MAIN 9:08:46 AM ET; ws375c = a+b+c was main 8:53:57-9:08 AM ET, deleted). f375a: delete diagonal cover wall, QH junction panel, WS364 eave; window parts within 0.8 m of the diagonal;
   low-roof/diagonal-eave faces inside the block; old faces standing proud of the new east wall; east wall bottom 137.4 -> 140.6.
   f375b: slot closure boxes in the WS374 walls mesh (v 20.45..23.35); new WS375_CCIS_high_block_eave_trim_hip_cheek_UNVERIFIED.
   f375c: delete window groups without glass on the WS374 east/north walls (3 + 3).
   f375d: delete the old QF skin window column (v 39.87..42.57) faces standing proud of the new wall above the lower storey (probe375h, insp375i).
   merge208 note: removing objects that had modifiers must also drop them from _OFF (done in f375a).
2. WIPs: TAGM=ws375d_main ONLY=1364 V4=60.49,239.08,163.0,36.58,226.5,155.0,35 CB4X=-20,80,165,310 bash scripts/ws375/wip375.sh (extra375.json).
3. Tile t_0_1: chunks.json t_0_1 -3 deleted names +1 WS375 name (469 -> 467; backup chunks.json.bak_ws375); KEEP_RAW=1 SKIP_PLAN=1 ONLY=t_0_1
   SOURCE_VERSION=ws375d GATE=3000 bash tools/web-export/build_web.sh (.lock moved to .lock.ws375aside, restored); export375c.log (first commit), export375d.log (second).
Revert: copy montclair_state_pre_20261212ws375.blend back and restore chunks.json.bak_ws375.

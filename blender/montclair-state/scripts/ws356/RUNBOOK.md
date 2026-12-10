# ws356 — CCIS E face first bay: deep red eave from Joe's photo 09
Start: main ws355c (09ed3016…4ae07). Backup montclair_state_pre_20261210ws356.blend = ws355c (cmp checked). MemAvailable ~11.3 GB at start.
1. Check (not just the subset look): insp356a (modifiers off) and insp356b/c (EVALUATED, modifiers re-enabled on the CCIS objects only) through scripts/ws328/lowload328.py:
   INF=$PWD/montclair_state.blend CHAIN="ws356/insp356b.py" /workspace/opt/blender/blender -b --factory-startup --python scripts/ws328/lowload328.py
   Result: the LiDAR roof eave over the first bay ends at u 17.84 (wall skin front u 17.20-17.23), i.e. ~0.6 m overhang, fascia 153.98-154.19 (~0.2 m), no soffit; eave only over v ~8-20.
   Photo 09 full-res crop x 2600-3600, y 250-1000: deep dark-red soffit (~75 px) and fascia (~30 px) against a 2.70 m opening = ~350 px, view ~31 deg up -> overhang ~1.1-1.4 m, fascia ~0.27 m, curved brackets at the bay ends.
2. Build (run356.sh = run355.sh printing F356A):
   CHAIN="ws356/f356a.py" OUTN=montclair_state_ws356a.blend IDS=none bash scripts/ws356/run356.sh   (= MAIN, promoted 6:38:59 PM ET)
   f356a: new WS356_CCIS_E_bay_deep_eave_PH09_UNVERIFIED (collection of the CCIS skin): closed slab u 17.80-18.55, v 8.40-20.30, soffit 153.90, fascia front 153.90-154.24, tile top sloping to 154.42 at u 17.80
   (dark-red bracket material on soffit/fascia/ends, Eave_tile_top_soffit_under on the top); two curved brackets (v 9.00 and 19.95, 0.22 m wide, 0.70 m down the wall, 1.10 m out). 0 non-manifold edges.
3. WIPs: F=montclair_state_ws356a.blend TAGM=ws356a bash scripts/ws356/wip356.sh (views 1 oblique, 2 eye photo-09 spot, 3 eye NE lawn, 4 close-up of the eave; extra356.json = extra355 + WS356 name).
4. Tile t_0_1: /workspace/nj-scenes/web/build/main/chunks.json t_0_1 objects + WS356 name (451 -> 452; backup /tmp/ws356/chunks_pre_ws356.json).
   From the clone: SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_0_1" SOURCE_VERSION=ws356a GATE=3000 tools/web-export/build_web.sh  (scene lock moved aside during the export)
Revert: copy montclair_state_pre_20261210ws356.blend back to montclair_state.blend and drop the WS356 name from chunks.json.

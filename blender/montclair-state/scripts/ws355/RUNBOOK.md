# ws355 — CCIS E face first bay (N of the Schmitt-CCIS link): arched window heads from Joe's photo 09
Start: main ws352b (e901707d…670b). Backup montclair_state_pre_20261210ws355.blend = ws352b (cmp checked). MemAvailable ~11.6 GB at start.
1. Photo 09 measured on a full-res crop (x 2550-3550, y 480-1600 of the 4000x3000 original): left opening of the bay = rectangular 2nd and 4th floor,
   two round-arched windows with a pier on the 3rd floor under a large arch moulding (apex just under the 4th-floor sill band);
   right opening = tall red group whose 4th-floor row sits under one wide, flatter arch.
2. Read-only probes (scripts/ws328/lowload328.py): insp355a (CCIS objects on the bay, z > 139.5), insp355b (per opening: skin/frame/glass levels;
   openings v 11.05-13.75 and 16.43-19.13, floors 139.38-142.35 / 143.35-146.31 / 147.31-150.27 / 151.27-154.22), insp355c (frame/glass/downpipe verts
   above each arc with u > 17.2: none; frames max u 17.10 under the infill front 17.22-17.25).
   INF=$PWD/montclair_state.blend CHAIN="ws355/insp355b.py" /workspace/opt/blender/blender -b --factory-startup --python scripts/ws328/lowload328.py
3. Builds (run355.sh = run352.sh printing F355A-C):
   CHAIN="ws355/f355a.py" OUTN=montclair_state_ws355a.blend IDS=none bash scripts/ws355/run355.sh
   CHAIN="ws355/f355b.py" INF=$PWD/montclair_state_ws355a.blend OUTN=montclair_state_ws355b.blend IDS=none bash scripts/ws355/run355.sh
   CHAIN="ws355/f355c.py" INF=$PWD/montclair_state_ws355b.blend OUTN=montclair_state_ws355c.blend IDS=none bash scripts/ws355/run355.sh  (= MAIN, promoted 4:59:41 PM ET)
   f355a: new WS355_CCIS_E_bay_arched_window_heads_PH09_UNVERIFIED: stucco infill above each arch (front 1.5 cm proud of the wall, 1 cm into reveals/head),
   3rd-floor pier v 12.23-12.57, red arch frame strips (6 cm). Arches: 3rd floor two semicircles r 0.59 (spring 149.68), 4th floor segmental span 2.70 rise 0.75 (spring 153.47).
   f355b: cream arch moulding over the 3rd-floor pair (centre v 12.40, spring 149.68, r 1.38-1.48, 4 cm proud). 0 non-manifold edges.
   f355c (review fix, insp355d): the two 3rd-floor mullions of the left opening (separate 8-vert boxes) moved to the centres of the new arched windows (v 11.64 and 13.16).
4. WIPs: F=montclair_state_ws355b.blend TAGM=ws355b (views 1-3) and F=montclair_state_ws355c.blend TAGM=ws355c ONLY=4 bash scripts/ws355/wip355.sh (views 1 oblique, 2 eye photo-09 spot, 3 eye NE lawn, 4 close-up; extra355.json = extra352 + WS355 name).
5. Tile t_0_1: /workspace/nj-scenes/web/build/main/chunks.json t_0_1 objects + WS355 name (450 -> 451; backup /tmp/ws355/chunks_pre_ws355.json).
   From the clone: SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_0_1" SOURCE_VERSION=ws355c GATE=3000 tools/web-export/build_web.sh  (scene lock moved aside during the export; skirt.glb came out unchanged)
Revert: copy montclair_state_pre_20261210ws355.blend back to montclair_state.blend and drop the WS355 name from chunks.json.

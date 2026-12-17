# ws411 runbook (Dec 17, 12:29 PM ET onward)
Rule from Joe (Dec 14 4:21 PM ET, source: coordinator log PARENT_NOTES.md on Void's box (not in the repo), entry "(parent Dec 14 4:21 PM ET) TOP RULE FROM JOE"): does it look like the real thing from eye level and from above.
Closeout of ws410 first: Codex P1 on PR #472 asked for the inferred Speech roof geometry to be marked UNVERIFIED.
0. Backup montclair_state_pre_20261217ws411.blend = ws410c (main at start, sha256 54d239aa...878de, cmp OK).
1. f411a.py -> ws411a (no geometry change):
   - object and mesh 'Speech Building roof (LiDAR)' renamed 'Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)'; notes mx_note_ws410 / mx_note_ws411 say the step lines are inferred (UNVERIFIED).
   - the two straight step parapet boxes f410c added to the scene-wide 'Roof_parapet' (south step u 16.5-29.47, east edge u 39.9-40.27) moved unchanged into their own object 'WS410_Speech_step_parapets_UNVERIFIED' (same collection and material).
   - the coping strips object already says UNVERIFIED; its mesh (which repeated the old roof name) is now 'el_coping_Speech Building roof (ws410 lines UNVERIFIED)'.
   Check: insp411a.py (names, notes, collections, face counts).
   Main = ws411a, promoted 12:32:21 PM ET, sha256 1598205d450b8d68b67a2c25d1ab87bd3c82e72b8bb107c6427544022d4aa300, 339,375,788 B.
Chain: CHAIN="ws411/<f>.py" INF=<previous> OUTN=<next> bash scripts/ws411/run411.sh (run411.sh = run410.sh with F411 in the log filter). Inspect: insp411.sh <script> <file> <out>.
Tiles: web/build/main/chunks.json (= chunks_ws411_used.json on Void's box): the roof's new name in t_0_0, the new parapet object added to context (where Roof_parapet is). objects.json entries renamed to match (also the ws409 Finley rename, which ws410 had not carried over), and the render bbox list (ws205/bbox205.json, box only) too, so subset renders still find both roofs.
From the clone: KEEP_RAW=1 SKIP_PLAN=1 ONLY="t_0_0 context" SOURCE_VERSION=ws411a GATE=3000 bash tools/web-export/build_web.sh (export411a.log EXIT 0; .lock moved aside during the run); then restore the paint files the export drops: git checkout -- $(git ls-files -d models/main) models/main/paint.json.

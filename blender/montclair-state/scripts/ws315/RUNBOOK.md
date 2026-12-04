# ws315 — Student Center Annex sunken walk: west stair, flat concrete floor, cap-rail guards (Joe's Dec 3 photos 05–07)

Start: main ws314c (fe1a7396…). Backup montclair_state_pre_20261204ws315.blend = ws314c. Result ws315d = MAIN (saved 3:17:13 AM ET
Dec 4, promoted 3:18:00 AM ET, sha256 255e989fa827627968f9a9aa066f9b4dd91befc6d5c42b6f8c647365fa0db6c0). ws315c (2:57 AM ET, 66d54861…) superseded.

## Steps (merge208 CHAIN via run315.sh; IDS=none)
- probe315.py (libraries.load, base meshes): the old draped paving (QXP 313024781 / SA / RZ2) slopes 139.2 -> 137.5 over s 0..7
  (an interpolated stair) and falls ~0.5 m across the walk toward the facade; flat middle ~137.4 at s 8..12.
- f315a.py -> ws315a: W stair (12 risers x 0.152, treads 0.34 from s 1.15 to the foot at s 4.89, granite top step, charcoal nosings);
  flat concrete slab (WS248 UV-joint material) at 137.43 with 1 % cross-fall to the facade, following the old max profile east of s 19
  (rises to ~138.2 at the E riser); old QXP/SA/RZ2 faces inside the walled footprint cut (they sloped through stair and slab);
  white cap rails on posts both stair sides and along the S wall coping; ws314 door kit lifted +0.272 m onto the slab.
- probe315b.py (evaluated, culled to the walk box): QW_DTM_north_edge_ramp and QY_plaza_rim_band poked through the S edge of the
  stair and slab W end (the "wedge" treads in the first test close-up). f315b.py -> ws315b: those two + Terrain (0 faces there) cut
  inside the footprint; 222 QXP_band_refill grass points inside removed.
- f315c.py -> ws315c: S wall/coping/reveals rebuilt with a continuous sloped top (was stepped per 1.5 m panel); slab sawcut joints
  as thin dark strips (1.5 m bays + one longitudinal joint).
- WIPs wip315.sh (subrend305, terrain GN on, extra315.json), GATE 7000; peak VmHWM ~6.4 GB.
- Tiles: t_-1_1 (cut QXP/SA/RZ2/QY), t_0_1 (QW cut, 7 new WS315 names added to chunks.json; backup /tmp/chunks_pre_ws315.json).

UNVERIFIED: riser count/height and floor level (model levels; no 2023 LiDAR north of y ~211), joint spacing, rail heights/post
spacing, the S-wall guard's full length (photos 05/07 show cap rails at the stair and along the ramp), door kit height.
Not built: photo 07's E-end ramp/second path along the S side, hex pavers at the stair top, the SC overhang soffit over the walk.

## ws315d (Codex P2 on PR #369)
The slab jumped from the level floor (137.43) to the old east profile at s 19: a 14 cm ridge across the walk, through the door
opening (s 17.2..19.4). f315a now keeps the floor level to s 19.6 (past the door), then one straight ramp to the E end's old grade
(138.22 at s 27.1, ~10.6 %, UNVERIFIED). Chain f315a+f315b+f315c re-run from the backup -> ws315d; probe315b (PS=17..26.8) shows only
the slab under the walk. t_0_1 re-exported (SOURCE_VERSION=ws315d); t_-1_1 is unchanged from the ws315c export.

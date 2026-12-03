# ws301 — Kasser lower plaza: the rule-6 route for #354 (terrain back to the LiDAR DTM, paving raised instead)

Start: main ws299d (sha256 be7b1949…). Backup montclair_state_pre_20261202ws301.blend = ws299d. Session by Void, Dec 2 ~10:37 → ~11:50 PM ET.

## Why
Codex P1 on #354: the context tile published the f297b/f298a clamp, which pushed `Terrain_LiDAR_DTM_1m` 8 cm under the regraded
lower-plaza deck. AGENTS.md rule 6: keep the LiDAR terrain and fix grade mismatches by raising paving, never by lowering.

## Evidence
- `probe301a.py` (only the terrain and deck appended into an empty file): restoring the 235 terrain vertices that differ from
  the pre-ws297 file (`montclair_state_ws296.blend` = release model-20261202, all inside x −197.9…−187.5, y −69.8…−61.1, up to
  0.68 m) leaves 198 evaluated terrain vertices above the ws299d deck, up to 0.60 m.
- `probe301b.py` (deck + Kasser stair as the top surface): 147 pokes, 138 through the deck (up to 0.31 m, the 1 m DTM smooths
  the stair's 1.4 m rise into a ramp that starts ~8 m west of the flight) and 9 through the two lowest treads (up to 0.24 m).
  Terrain under higher treads is hidden inside the flight and was left alone.

## Steps
1. `f301a.py` (first try; ws301a, not used): cone raise (8 % feather) of the deck where terrain pokes; the stair foot came out
   lumpy (test render renders/test/20261202-2246_ws301_closeup_…_ws301a).
2. `f301b.py` → ws301b: terrain vertices back to ws296; the deck heights the DTM needs in front of the flight (y −66.9…−60.5)
   are folded into one profile along x that only rises toward the stair (max 6 % grade), then the cone pass from f301a mops
   up the rest (2 passes, 0 pokes left). 468 deck vertices raised, max 0.47 m (under the buried treads). The deck now meets the
   flight at 129.19 m, flush with the third tread (129.197 m): two risers are under the paving and seven show.
   MODE=light computes in an empty file (f301b.json, not committed); MODE=apply writes it into main and lists what sits
   under the raised deck (old OSM footpaths and the plaza edge strip, already hidden; the buried treads).
3. `f301c.py` → ws301c = MAIN: removes the 8 unused packed images (.001–.003 copies, ~10 MB) that came in with the appended
   ws296 terrain mesh's materials. Geometry is the same as ws301b.
4. `cams301.sh`: four WIPs (subrend212, terrain GN on, crop259).
5. Tiles: `build_web.sh` with `SKIP_PLAN=1 ONLY="t_-2_-1 context"` on ws301c; colcmp276 against the published tiles.

UNVERIFIED: the raised lower plaza (128.7 m at x −199 rising 6 % to 129.19 m at the flight) follows the 1 m DTM, not the
0.5 m LiDAR grid (~128.7 m right up to the flight). No photo shows how many risers the flight has from the lower plaza.

# ws309 — Kasser ADA ramp re-read: an east–west ramp beside the east stair (Joe's Dec 3 photos 01/02)

Start: main ws308b (sha256 de01fbfa…, saved 12:45 PM ET). Backup montclair_state_pre_20261203ws309.blend = ws308b.
Result ws309e = MAIN (saved 3:23:43 PM ET Dec 3, promoted 3:23:44 PM ET, sha256 024d208a…) = ws309d (3:17:17 PM ET, 0da1ecb1…) with the
ramp floor renamed to 60 characters so the UNVERIFIED marker is not truncated (f309e.py, Codex P1 on #366). Intermediates ws309a/b/c/d kept.

## Evidence and decision
- Photos 01 and 02 (refs/joe/0[12]_*_joe_20261203.jpg, never committed) both have the sunset glow at the left. On Dec 3 the sun
  sets at ~238 deg, so both look roughly WEST, not north. elevE309.py (model faces seen from the east) and the test render
  renders/test/20261203-1444_ws309_test_eye_from_E_looking_WNW_photo02_hypothesis_ws308b_main_sub.jpg show photo 02's layout from
  the east plaza: the tower with the tall two-storey maroon window at left, the tile-roofed round-arch porch to its right, the
  Kasser mesh's own EAST stair in front. So photo 02 shows the east stair, and the porch/tower are already where they belong.
  The ws306 to ws308 south-facing "front stair" and north–south ramp came from reading the photos as views facing north.
- 2023 LiDAR in the facade frame (las309.py max z, las309min.py min z, 1 m): ramp walls with tops ~132.1 at d ~0..2 over
  s ~0..12.5; floor rising west from ~130.2 (s 7) to a ~130.8 landing (s -1..2); flat plaza 130.2 with no walls at s 0..2,
  d 4..9 (where ws306 put the N-S ramp); terrace 131.9 west of s -1.5; east stair treads at s 9.3..12.7 (sampled from the mesh).
- Photo 01: the ramp mouth (drain grate) is on the same brick band as the stair foot; the stair's treads run right up to the
  ramp's north wall; diagonal-bar guards stand on the terrace edges round the landing.

## Steps (merge208 CHAIN via run309.sh)
1. f309a.py on ws308b -> ws309a: remove the ws306/ws307/ws308 front stair, rails, N-S ramp, parapets, grate and ws307 landing
   guards (19 objects); cut the Kasser mesh in the lane s -1.2..8.8, d -1.40..2.75; first E-W ramp build + guards.
2. f309b.py -> ws309b: no cap block; east-stair treads continued south to the ramp's north wall (heights from the mesh).
3. f309c.py -> ws309c: walls to the mouth at s 12.5, floor 130.80 (s 1.5) -> deck level at the mouth (4.6 %), rails from the
   mouth with hooked returns, grate at the mouth. Checks: 0 terrain/deck/Kasser hits inside the lane.
4. Renders cams309.sh (subrend305.py, terrain GN on, CROPM 5, extra309.json).
5. Tiles: WS309 objects replace the removed names in t_-2_-1 (web/build/main/chunks.json, backup /tmp/chunks_pre_ws309.json);
   SITE=<worktree> SCENE=main SKIP_PLAN=1 ONLY="t_-2_-1" SOURCE_VERSION=ws309e tools/web-export/build_web.sh; skirt.glb restored.

UNVERIFIED: ramp run 2 (photo 01 shows a narrow run beyond the landing; LiDAR shows no slope there, not built); lane widths
(+-0.3 m); wall heights; mouth position (+-0.5 m); a ~131.8 platform between the ramp and the east stair over s 1.5..9.3 where
LiDAR reads ~131.3 with a guard at d -2. The narrow LiDAR flight west of the landing (s -3..-1) is kept: photo 01 looks west
past it and cannot rule it out, and LiDAR has the lower-to-upper plaza rise there.

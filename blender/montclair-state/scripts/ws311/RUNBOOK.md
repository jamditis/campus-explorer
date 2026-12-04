# ws311 — straight brick band at the Kasser east-stair foot (self-review + Codex fix of ws310), slab holes filled

Start: main ws310a (sha256 1325e861…, saved 5:14 PM ET). Backup montclair_state_pre_20261203ws311.blend = ws310a.
Result ws311e = MAIN (saved 7:14:54 PM ET Dec 3, promoted 7:15 PM ET, sha256 21147287…).

## Why
ws310's band (f310a.py) was built row by row from the 0.5 m stair-foot cells: it zigzagged in plan, had no UVs (rendered flat grey)
and a lawn cell showed through a hole in the slab at the stair foot (ws310 close-up WIP). Codex P1 on PR #367 asked for the same:
fit straight runs, use the surface only for height (AGENTS.md "No wobbles"). Joe's photo 02 shows one straight brick band along the
whole stair foot, up to the ramp wall.

## Steps (merge208 CHAIN via run311.sh)
- f311a.py on ws310a -> ws311a (first try): least-squares fit of the stair foot from grid310b (diagonal run d -24..-10.83:
  s = 7.442 + 0.679 (d + 17.75); straight run s = 12.143 from d -10.83 to -4), band 0.8 m, UVs in metres (material has UVMAP +
  TEX_BRICK). Replaced WS310_Kasser_E_stair_foot_brick_band_PH02_UNVERIFIED.
- Final chain from the backup: f311c.py (WS311_Kasser_E_stair_foot_slab_hole_patch_UNVERIFIED: 56 cells of 0.25 m filling slab
  holes 0.5 m inside to 2 m outside the foot, corner heights by inverse distance from slab hits, never below ground + 0.03) then
  f311b.py (band WS311_Kasser_E_stair_foot_brick_band_straight_PH02_UNVERIFIED, 82 rows, 405 faces, heights from slab + patch
  + 8 mm, 0.15 m skirt on the outer edge) -> ws311d; f311d.py -> ws311e: band continued south over the Cole deck on the straight
  line from d -4.0 to d -1.7 (ramp north wall at d -1.40), 50 quads.
- Quick checks quick311.py (only slab/band/patch/deck appended, no terrain): renders/test/20261203-1903_ws311_quick_*,
  20261203-1915_ws311_quick_eye_photo02_band_ext_ws311e.png.
- WIPs wip311.sh (subrend305.py, terrain GN on, CROPM 5, extra311.json). Peak VmHWM 6.4 GB per render; the host memory balloon
  swung MemAvailable between ~3.4 and ~13 GB this session, so renders were gated at 7000 MB (two runs at ~5.4/7.5 GB start were
  killed by the watchdog).
- Tiles: t_-2_-1 (chunks.json: WS310 band name -> WS311 band, + patch).

UNVERIFIED: band width 0.8 m; the fitted foot line (±0.15 m vs the stepped LiDAR stair foot); patch heights (interpolated); a thin
sliver at the west edge of the filled hole; a small step where the band crosses from the ws310 slab to the Cole deck (d -4).

## SC Annex scouting (item 4, not built)
- NJ 2020 ortho (data/north_carry/ortho2020_north.jpg, px(x,y) = ((x+600)/820 W, (1-(y+260)/1660) H); crop with grid
  data/ws311/ortho2020_sc_annex_channel_grid.jpg, not committed) shows the sunken walk as a long straight channel with two
  parallel walls along the SC SE wing's south face, from about (-12, 266) ESE to (17, 253) — axis U = (0.913, -0.409).
  Matches photo 07 (SC box on the left, hedge on the right, tile-roofed hall beyond) and plan308_sc's walled rectangle.
- 2023 LiDAR: data/lpc_2023_J5D6.laz has no points north of y ~211 at x -30..45, and no other local tile covers it; use model
  heights (QXP plaza paving 136.6–140.6 there) or fetch the next 2023 tile. scripts/ws311/las311.py is ready (frame above).
- Model today: only draped paving over the dip (QXP_pedestrian_area_313024781, SA_ground_lower_patch, RZ2_SC_LiDAR_ground_patch);
  no walls, stairs, doors, canopy or rails.

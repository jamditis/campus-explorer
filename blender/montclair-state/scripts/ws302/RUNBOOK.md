# ws302 — Red Hawk Deck drive apron: no yellow paint down the side skirts (#347)

Start: main ws301c (sha256 b78d7c0a…). Backup montclair_state_pre_20261203ws302.blend = ws301c. Session by Void, Dec 3 ~12:29 → ~1:30 AM ET.

## Why
#347: from the College Ave walk west of the deck entrance, a large yellow triangle shows where the vehicle apron meets the
ground, and the walk's curb return beside the apron carries vertical yellow paint too.

## Evidence
- `probe302a.py`, `probe302c.py` (only the apron, the SE walk, the WS68 ground, the carriageway and the brick band appended
  into an empty file): every face of `KX_drive_apron (UNVERIFIED depth/finish)` that uses `KY_safety_yellow_paint_UNVERIFIED`
  is a vertical side skirt (14 faces, z 121.4 up to the apron edge, 124.03–124.88 m). The apron top has no yellow. On the W
  side the skirt stands 0.13 m (y −46.9) to 0.71 m (y −41.1) above the WS68 ground: that is the triangle. On the E side the
  walk covers it to within ~0.1 m.
- `WS215_RHD_SE_core_street_level_sidewalk…`: 25 W-facing curb faces along the apron carry the same paint (ws217 copied it
  there), 4–19 cm showing above the apron.
- The yellow was UNVERIFIED from the start (ws213/ws217, no photo of either face). Joe's Sep 2021 Street View of the entrance
  (refs/joe/red_hawk_deck_college_ave_streetview_sep2021_joe_20261027.png) shows no yellow at this scale.
- `probe302b.py` lists the object names near the entrance.

## Steps
1. `f302a.py` on main → ws302a = MAIN: near-vertical yellow faces (|nz| < 0.5) take the object's own concrete
   (`KX_drive_concrete` on the apron, `Kasser_apron_concrete_cm` on the walk). No geometry moves; no yellow faces are left on
   either object. The material stays in the file (unused slot).
2. `cams302.sh`: before (ws301c, renders/test) and after (ws302a, renders/wip) of the #347 camera (viewer
   [-291.09, g+1.65, 38.69] → [-277.54, g+1.65, 42.18], model (x, −z)) and the W-skirt close-up; plus oblique and eye from E.
3. Tiles: `build_web.sh` with `SKIP_PLAN=1 ONLY=t_-2_-1` on ws302a; skirt.glb restored. colcmp276 against the published
   tile: 150 same, `KY_safety_yellow_paint_UNVERIFIED` gone, nothing new.

UNVERIFIED: the W skirt above the lawn is now a plain concrete face up to 0.7 m tall; whether the real ramp has a low wall,
a curb or a graded bank there is not confirmed (no photo of that side).

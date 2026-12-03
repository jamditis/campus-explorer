# ws307 — Kasser ramp landing (wider opening, diagonal guards), Cole arcade cafe tables, Cole Hall wing cupolas (Joe's Dec 3 photos 01, 03, 04)

Start: main ws306c as rebuilt after the #363 Codex fixes (sha256 61f7f40c…, saved 9:20 AM ET). Backup montclair_state_pre_20261203ws307.blend = that file.
Result ws307c = MAIN (saved 11:08:23 AM ET Dec 3, promoted 11:08 AM ET, sha256 54c15ca7…). Intermediates ws307a (f307a, c296ae4c…), ws307b (f307a+b, 10:45:34 AM ET, 55037583…; main 10:49–11:08 AM ET).

## Steps
1. `f307a.py` on ws306c -> ws307a (`CHAIN=ws307/f307a.py OUTN=montclair_state_ws307a.blend IDS=x bash scripts/ws307/run307.sh`):
   - Codex P2 on #363: the ramp landing's opening onto the stair widened from 0.50 m to 0.90 m (d 1.70..2.60; treads beside it
     130.73 / 130.89 / 131.06 vs the 130.82 landing). East wall handrail re-cut to end at the opening.
   - Photo 01/02: tall maroon guard railings with parallel diagonal bars on the landing walls (W wall top along the terrace edge,
     d 0..2.45; E wall top between the landing and the upper treads, d 0..1.65). 1.0 m high; bar spacing/height UNVERIFIED.
   - Photo 03: four black round cafe tables (0.8 m) with three chairs each, along the ws88 arc at f 0.40..0.315 (north of the
     f 0.445 statue pair = right of the statues in the photo), 1.7-2.7 m inside the wall, seated on COLE_plaza_deck_bs by BVH ray.
2. `f307b.py` on ws307a -> ws307b: Cole Hall's two wing towers (LiDAR tops 155.72 / 155.76, centres (-137.0,-89.4) and
   (-89.1,-101.6)) rebuilt in photo 04's form: octagonal maroon skirt with copper hip strips (146.3 -> 149.83), panel stage + ledge
   (-> 150.98) with eight urn finials, belfry 3.4 m across flats with corner pilasters and recessed dark arched openings
   (-> 153.30), overhanging cornice with copper ball finials (-> 153.80), copper dome, lantern and spire (lantern top 155.75 ~ LiDAR
   top). The old box/onion-dome forms are deleted from TW_Cole_roof_towers_UNVERIFIED (536 verts); the central bell tower
   (top 157.96, the Commons "cupola and bell tower" photo) is unchanged.
2b. `f307c.py` on ws307b -> ws307c (Codex P1 on #364): the eight WS307 object names were over Blender's 63-char limit, so the
   UNVERIFIED marker was cut off; renamed (objects + meshes) to short names that keep _UNVERIFIED; f307a/f307b now create those names.
3. Renders: `cams307.sh` (subrend305.py, terrain GN on, extra307.json = ws306 extras + WS307 objects + TW towers).
4. Tiles: the eight WS307 objects added to web/build/main/chunks.json (cupolas -> t_-1_-1, guards + tables -> t_-2_-1; backup
   /tmp/chunks_pre_ws307.json), then `SITE=<clone> SCENE=main SKIP_PLAN=1 ONLY="t_-2_-1 t_-1_-1" SOURCE_VERSION=ws307c GATE=3000
   build_web.sh` (EXIT 0); skirt.glb restored. colcmp276: t_-1_-1 201/201 same, t_-2_-1 150/150 same.

UNVERIFIED: which wing cupola photo 04 shows (both rebuilt as a symmetric pair), all cupola dimensions (scaled from the photo at
~0.025 m/px with the lantern top on the LiDAR top), the openings (recessed panels, not cut through); guard rail height and bar
spacing; cafe table count (photo shows ~5-6) and spots (+-1 m).
Still open from Joe's items 1-2: stair width (photos read much wider), the ramp's second run up to the terrace, the arcade sitting
behind the stair (photo 02), and the narrow LiDAR-fitted flight west of the ramp, which photo 01 does not show (a plain walk there).

# ws308 — Kasser front stair widened east and wrapped round into the east stair (Joe's Dec 3 photo 02)

Start: main ws307c (sha256 54c15ca7…, saved 11:08 AM ET). Backup montclair_state_pre_20261203ws308.blend = ws307c.
Result ws308b = MAIN (saved 12:45:25 PM ET Dec 3, promoted 12:48 PM ET, sha256 de01fbfa…). First build ws308a (32f7cf97…,
main 12:39–12:48 PM ET) put treads over the Kasser mesh's own east stair as well (a doubled stair); superseded.

## Evidence
- Photo 02 (refs/joe/02_kasser_front_stairs_from_S_joe_20261203.jpg, never committed): one wide white stair runs in front of the
  tower bay and the arcade and wraps round its right (east) end into side treads; no wall between the front run and the side.
- las308.py (2023 LiDAR, facade frame, 1 m cells): terrace 131.8 to s ~8-9; the fall to the 130.2 plaza at s ~9..12.5 over the whole
  east side (d -24..-1.4).
- probe308a.py / plot308.py / grid308.py: plan dump of the model. The Kasser LiDAR mesh already has an EAST stair there
  (Kasser_step treads, s 3.4..12.7, d -24..-1.4, rising west, 0.164 m risers, 131.80 top) with maroon rails, and a sloped stucco
  cheek wall along its south end (d -1.5..-1.0, 130.6 -> 132.1). The WS306 front stair (s 2.2..7.14) stopped at a notch
  (plaza deck at 130.2) between it and that cheek wall.

## Steps
1. `f308a.py` on ws307c -> ws308b (`CHAIN=ws308/f308a.py OUTN=montclair_state_ws308b.blend INF=<pre_ws308> IDS=x bash scripts/ws308/run308.sh`):
   - the 13 stucco faces of the cheek wall are cut from 'Alexander Kasser Theater roof (LiDAR)';
   - new WS308_Kasser_stair_E_wrap_PH02_UNVERIFIED (in WS306_Kasser_front_stair_ramp_JOE20261203): the WS306 treads (130.24 +
     i x 0.163, fronts at d (10-i) x 0.333) continue east from s 7.13 and each wraps round the east end as a side step; each side
     riser sits where the east stair falls to the next lower level (BVH ray on the Kasser mesh), so the two meet tread for tread;
     band d -1.5 .. front; top tread at 131.87 closes the notch. Stair now ~10 m across the front (s 2.2..12.4 at the foot).
   - checks: 0 samples where the Kasser mesh stands over a tread; 0 near-coplanar (<1.5 cm) with COLE_plaza_deck_bs.
2. Renders `cams308.sh` (subrend305.py, terrain GN on, CROPM 5, extra308.json = extra307 + the WS308 object).
3. Tiles: WS308 object added to t_-2_-1 in web/build/main/chunks.json; SKIP_PLAN=1 ONLY="t_-2_-1" build_web.sh.

UNVERIFIED: the levels differ ~4-9 cm between the WS306 treads and the Kasser mesh's east-stair treads where they meet (the
WS306 stair tops out at 131.87, the mesh terrace at 131.80); the east end position (+-0.5 m); the photo-02 rails on the wrap are
not added. Still open from Joe's items 1-2: ramp run 2 up to the terrace; arcade position behind the stair; the narrow LiDAR flight
west of the ramp.

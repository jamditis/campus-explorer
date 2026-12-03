# ws310 — Kasser east stair: paving in front of the stair north of the Cole deck (Joe's Dec 3 photo 02)

Start: main ws309e (sha256 024d208a…, saved 3:23 PM ET). Backup montclair_state_pre_20261203ws310.blend = ws309e.
Result ws310a = MAIN (saved 5:14:25 PM ET Dec 3, promoted 5:24:45 PM ET, sha256 1325e861…).

## Evidence and decision
- Photo 02 (refs/joe/02_*_joe_20261203.jpg, never committed; looks roughly west at the Kasser east stair) shows concrete
  paving with a brick band along the stair foot, all the way north past the tile-roofed porch. The model had lawn there
  (Terrain material COLE_lawn_post2020_bs) between the stair foot and Susan Cole Hall, north of the Cole plaza deck.
- NJOGIS 2020 ortho (data/ortho2020.png, crop ortho310.py, not committed): grey paving from the stair foot east to Cole Hall
  and north past d -24 in the facade frame; no lawn in front of the stair.
- probe310c.py (terrain + footpaths EVALUATED, Kasser / deck / curb / Cole Hall base meshes) -> grid310b.json, 0.5 m grid.

## Steps (merge208 CHAIN via run310.sh)
f310a.py on ws309e -> ws310a:
1. Paving slab over every lawn/footpath cell from the stair foot to s 27 (s 24 north of d -18), d -24..-4 in the facade frame
   (P0 -187.0,-57.87; U 0.9662,-0.2577). Heights: Laplace grade fixed to the Cole deck (deck - 0.02, tucked under it), the stair
   foot (lowest tread - 0.15) and ground + 0.03 at the outer edges; every cell at least deck - 5 % x distance from the deck so
   it meets the deck flush; within 2 m of the stair foot capped at tread - 0.14 so the bottom riser stays visible; never below
   ground + 0.03 or footpath + 0.02 (house rule 6: raise paving, never lower ground). Skirt 0.25 m down at the outer edge.
2. Cut 90 faces of the Cole deck's north edge curb (COLE_plaza_edge_bs) where the new paving meets the deck (photo 02: flush).
3. Brick band 0.8 m wide along the stair foot, draped on the slab + 8 mm (North_Feliciano_paver_brick_red).
Renders wip310.sh (subrend305.py, terrain GN on, CROPM 5, extra310.json). Tiles: t_-2_-1 only (chunks.json + 2 names).

UNVERIFIED: exact paving extent (north edge d -24 and east edge s 27/24 are where the ortho stops being clear); band width;
paving heights (graded, not measured); the band follows the LiDAR stair foot, which steps in plan every ~0.5 m.

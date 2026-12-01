# ws294 runbook (Mon Nov 30, 2026, ~9 PM ET): the Red Hawk Deck's west entrance (#257)

Session by lgn-ce247. The Blender run and shots ran on a4000 WSL; Legion's GPU was held for Joe.
- Main before: ws293a on a4000. Main after: ws294a on a4000.

1. Ask:
   - Joe (Nov 30) says the model has the deck's car entrance too far up College Ave. His ruling, after the evidence below: keep the east entrance and add the west one (https://github.com/jamditis/campus-explorer/issues/257#issuecomment-7299058821, relayed by the coordinator).
2. Evidence for the east entrance (kept):
   - Joe's Sep 2021 Street View: the inset shows the camera looking east, with Kasser to the north-east.
   - MSU's directions: "College Avenue will bend to the left and the Red Hawk Deck entrance is located on the right".
   - The model's deck is about 100 m east-west, with College Ave along its south face, so Joe's aerial looks east.
3. Evidence for the west entrance (probes probe294a/c/e on ws293a; logs kept on Legion in lgn-ce247/run):
   - OSM aisle 232850483 at x -292 meets the deck at its south stair core (the walk to the stair door, not a drive). College Ave there is at 123.3, 1.6 m off level 1 (124.98) and 1.8 m off the ground slab (121.5).
   - At the south-west corner the ground outside is 121.1..121.7, at grade with the slab, and nearest the University Police building.
   - OSM way 287540418 (service=driveway) runs from College Avenue at (-328.2, -37.4) to the deck's outline corner (-320.6, -29.0). The scripted west area already draws it (W_road_RHD_drive).
   - The ground level there is open bays between columns, with no glass. The DTM lawn WS68_RHD_ground_northDTM runs on inside the deck and stands up to about 1.5 m over the floor as the ground rises north, so the bays showed grass hills and the drive met what looked like glass over grass.
4. `f294a.py` (run292.sh, merge208 CHAIN) → ws294a: every WS68 face whose centre lies under the ground slab goes. In the export test, WS68 in t_-2_-1 went from 26,467 to 18,207 triangles.
5. Tile:
   - A t_-2_-1 export from ws294a was not kept. The export's stand-in step can't reach WS68's published colour: the stand-in value it needs is over 1, and restore_standins clamps it, so the lawn exported much darker (0.225, 0.268, 0.128 against 0.395, 0.452, 0.216). Filed as its own issue.
   - Instead, blender/scripted/rhdground takes WS68 out of the published t_-2_-1 inside the deck's OSM outline (way 312849085), cut there: 9,093 triangles removed and 581 cut, WS68 26,467 → 17,705, colour unchanged. Only t_-2_-1 changed (supersede.mjs on a copy of all tiles).
6. Shots (a4000): sw_corner_street and sw_corner_air. After: the ground level reads as a parking floor (concrete, columns, ceiling) where the driveway meets it. No signage was added (none in any source).

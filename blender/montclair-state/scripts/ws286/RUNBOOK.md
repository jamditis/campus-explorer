# ws286 runbook (Sun Nov 29, 2026, ~3:20 → 3:45 PM ET): CCIS door 1 and CELS door 2 (the door list's open questions)

Session by lgn-cemain2 (Legion WSL). Main before: ws285a (sha256 5ce306de…). Stacked on ws284 (#207, the same tile t_0_1); the
cut is ws279's `f279a.py` (doors279.json, IDS=ccis1,cels2). Coordinator's call (Nov 29): take them, each UNVERIFIED with its
evidence.

1. CCIS door 1 (level 1, sill 138.60; campus accessibility map, the automatic door at the south-west end): the listed point
   (9.05, 199.78) is the corner of a 1.2 m jog in the outline, too short for a 2 m door. Moved to the long west face running
   south from that corner, 1.5 m from it: (8.45, 198.40), facing 293. The plan's entrance moves to the same point. UNVERIFIED.
2. CELS door 2 (level 1, sill 137.40; campus accessibility map): the main model's wall stands 0.66 m behind the listed point
   (106.12, 150.93), facing 203. Kept: the cut runs from the outer face (DOUT 0.00) to the plan's lining 0.77 in, past that wall
   (faces at -0.05 and -0.65). The terrain band outside stands 0.3 m over the sill 0.5..1.5 m out (probe279d: the only hits, at
   0.3 m), a step down into the door. UNVERIFIED.
3. `f279a.py` (run286.sh = merge208 CHAIN) → ws286a = MAIN (sha256 c5dd01d8…). CCIS 1: walls and the window/spandrel object,
   DOUT 0.66, DIN 0.55, reveals in Wall_stucco_mission. `probe279d.py`: CCIS 1 CLEAR; CELS 2 as above.
4. Renders (`cams286.sh`): before on ws285a (CCIS 1, CELS 2, and Student Center door 2 for its own question), after on ws286a.
5. Tile: `SCENE=main SKIP_PLAN=1 ONLY=t_0_1 build_web.sh` on ws286a (labels/t_0_1.json ws286a): 3,629,432 → 3,631,024 B
   (from ws284's), 306,051 → 306,120 triangles; 123 materials same colour as published.
6. Student Center door 2 is not here: the listed point is the 1.4 m west wall of a notch in the north face, facing 113 into it;
   the plan says the north face towards Quad Road. Its door goes on that face (facing 23), 2 m west of the notch, cutting objects
   in t_0_1 and t_-1_1; it follows once #207/#286 and #209 are in.

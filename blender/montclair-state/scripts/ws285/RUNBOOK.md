# ws285 runbook (Sun Nov 29, 2026, ~3:00 → 3:15 PM ET): Student Center door 1 for the rough interior

Session by lgn-cemain2 (Legion WSL). Main before: ws284a (sha256 3265daff…). Stacked on ws282 (#200), which also re-exports
t_-1_1. The cut is ws279's `f279a.py` (doors279.json, IDS=studentcenter1).

1. Ask: ofj-ceinteriors' door list, Student Center door 1 (level 2, sill 140.80, facing 203; campus accessibility map, the
   automatic door on the south face). The plan's wall is 0.5 m, so its lining lies 0.64 m in.
2. Position: the south entry is a glass curtain wall (SC entry: piers + recessed glass + band, after Joe's Oct 14 photo, u -12.5
   ..4.6 from the listed point) with framed door units. The listed point cut the east unit's frame (render before). Moved 1.45 m
   west to the middle of that unit, read off the eye render: (-7.25, 291.96). The plan's entrance moves to the same point.
   UNVERIFIED: the door position and the floor level.
3. `f279a.py` (run285.sh = merge208 CHAIN) → ws285a = MAIN (sha256 5ce306de…): the entry object and L0_low; DOUT 0.19, DIN 0.64;
   reveals in RZ2_North_SC_precast_white_plain. `probe279d.py`: CLEAR.
4. Renders (`cams285.sh`): eye 12 m out and close-up 5 m out; before on ws284a, after on ws285a.
5. Tile: `SCENE=main SKIP_PLAN=1 ONLY=t_-1_1 build_web.sh` on ws285a (with ws282's Partridge doors; labels/t_-1_1.json ws285a).
   - t_-1_1 3,580,960 → 3,584,604 B (from ws282's), 346,999 → 347,085 triangles; 113 materials same colour as published.
   - The Student Center interior tile is re-exported from the moved plan entrance by the interiors' owner.

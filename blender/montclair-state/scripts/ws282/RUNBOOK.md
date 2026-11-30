# ws282 runbook (Sun Nov 29, 2026, ~1:15 → 1:45 PM ET): Partridge Hall (School of Nursing/The Graduate School) doorways

Session by lgn-cemain2 (Legion WSL). Main before: ws281a (sha256 10f43e3c…; #196). Stacked on ws280 (#190): the cut is ws279's
`f279a.py` (doors279.json, IDS=nursing1,nursing2); the render launcher is ws280's `blender/srun.sh`.

1. Ask: ofj-ceinteriors' door list, School of Nursing doors 1 (west, facing 274) and 2 (east, facing 94), sill 140.20 (the plan's
   floor, level 1); evidence the campus accessibility map. The plan (blender/scripted/nursing/interior.json) took a 0.75 m wall
   in #180, so the lining's inner face lies 0.90 m inside the facade (doors279.json din).
2. Positions (probe279e.py, the glass of 'TX Partridge entrances at OSM footway junctions'; renders before): the listed points
   cut beside the main model's glazed entrances, under their canopies. Moved to the middle of each entrance's glass (2.6 m wide):
   door 1 +1.64 m to (-96.32, 265.05), door 2 -1.59 m to (-69.27, 262.70). The plan's two entrances move to the same points.
   UNVERIFIED, as in the plan: the door positions and the floor level.
3. `f279a.py` (run282.sh = merge208 CHAIN) → ws282a = MAIN (sha256 7607a44d…).
   - Facade objects: the precast frame, the entrance units and the dark glazing core. Door 1 DOUT 0.51, door 2 DOUT 0.14; DIN 0.90
     and 0.91. Jambs, head and threshold in TX_Partridge_precast_concrete_UNVERIFIED and Paving_concrete.
   - `probe279d.py`: both CLEAR (21 rays from 3 m outside to the lining).
4. Renders (`cams282.sh`): eye 12 m out and close-up 5 m out per door; before on ws281a, after on ws282a.
5. Tile: `SCENE=main SKIP_PLAN=1 ONLY=t_-1_1 build_web.sh` on ws282a, with the export's stand-in colour step.
   - t_-1_1 3,600,628 → 3,580,960 B; 346,523 → 346,999 triangles; 113 materials same colour as published. The tile carries
     the ws252…ws274 main work inside it for the first time. Paint layers restored from main.
   - The Nursing interior tile (sw_in_nursing_t_-1_1) is re-exported from the moved plan entrances by the interiors' owner.

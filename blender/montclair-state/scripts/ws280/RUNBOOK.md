# ws280 runbook (Sun Nov 29, 2026, ~11:45 AM → PM ET): Balance Kitchen doorway and open floor for the rough interior

Session by lgn-cemain2 (Legion WSL). Main before: ws279a (sha256 ede93946…, #188). Stacked on ws279: the door cut is ws279's
`f279a.py` (doors279.json, IDS=balancekitchen1).

1. Ask: ofj-ceinteriors' door list: Balance Kitchen door 1 at (-108.05, -235.64), sill 125.40 (the plan's floor), facing 284
   (OSM footway way/312845876 ends at the west jog); and the massing's inner vertical faces below the plan's ceiling (128.30) go.
2. `f279a.py` + `f280b.py` (run280.sh = merge208 CHAIN) → ws280a.
   - Door: facade object WS134_Balance_Kitchen_Freeman_dining_massing… (its west face stands 0.27-0.31 m outside the plan's
     outline), DOUT 0.36, DIN 0.55; jambs, head and threshold in WS134_cream_brick_modular_UV_UNVERIFIED and Paving_concrete.
   - `f280b.py`: ws134 built the massing as three closed roof-zone boxes (W wing 129.85, main 130.75, S strip 128.75), so where
     two zones meet a wall runs down to the ground inside the building. Vertical faces of the massing more than 0.3 m inside the
     plan's outline, with the building on both sides (1 m out along the normal), are bisected at 128.30 and their part below goes:
     5 faces, 438.4 m² (walls on x -95.5 and round (-103.9, -264.0)). The parts above 128.30 stay. No other vertex moves (checked).
3. `probe279d.py` on ws280a: CLEAR (21 rays from 3 m outside to the lining).
3b. `f280c.py` (run280.sh with CHAIN=ws280/f280c.py, INF=ws280a) → ws280b = MAIN (sha256 62b3cca5…). The first t_-1_-2 export greyed
   the Balance Kitchen drape: 'WS134_ortho_Natural2020_drape_8pxm' lost its ortho image in the release copy and exports its
   stand-in RGB (0.20, 0.20, 0.18). The RGB node feeds the base colour directly; it takes the published colour (0.400, 0.445, 0.402).
4. Renders (`cams280.sh`): eye 12 m out, close-up 5 m out, and a view inside past the removed walls; before on ws279a, after on
   ws280a. `cams280.sh` sources `blender/srun.sh` (new): its gate reads only real Blender processes' arguments, so a shell whose
   command text names a render script no longer holds it (ws263/srun263.sh did, twice per session on Legion).
5. Tile: `SCENE=main SKIP_PLAN=1 ONLY=t_-1_-2 build_web.sh` on ws280b.
   - t_-1_-2 4,825,584 → 4,809,612 B; 277,844 → 277,894 triangles (WS134 massing materials 220 → 252: the reveals and threshold).
   - Colours (colcmp276.mjs): 77 materials same; Ground_ortho_grass 0.002 lighter; WM_skirt_litter_UNVERIFIED 0.05 darker (its
     stand-in RGB feeds a long procedural tree, so no one node maps to the published colour; left as is).
   - Paint layers restored from main.
6. Fixes to ws279's scripts carried here: f279a.py names the sill SILL (it was S, which overwrote merge208's scripts folder `S`
   when a second CHAIN script followed); cams279.sh gives CULL as xmin,xmax,ymin,ymax (it had xmin,ymin,xmax,ymax; at Feliciano
   the box still held the building).

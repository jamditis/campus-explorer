# ws289 runbook (Sun Nov 29, 2026, ~4:05 → 4:20 PM ET): Feliciano's doorways step up to the raised plan floors

Session by lgn-cemain2 (Legion WSL). Main before: ws286a (sha256 0462c17b…). On ws279 (#188).

1. Ask (coordinator, Nov 29): the ground at the cut doors (probe279f: ground 0.5 m outside against the sill) stood over the
   thresholds at Feliciano: door 1 +0.18 (walk), door 2 +0.14 (forecourt pavers), door 3 +0.06. The LiDAR and walk surfaces are
   measured, the plan floors UNVERIFIED, so the floors move to ground + 0.02, a whole level at a time: Feliciano L2 138.80 ->
   139.00, L1 134.00 -> 134.16 (door 3 keeps a 0.10 m step up, as one level cannot fit both doors). The interiors' owner
   (a4k-ceint3) moves the plan floors (#203).
2. `f289a.py` (run289.sh = merge208 CHAIN) → ws289a = MAIN (sha256 8caecd27…): each opening's bottom is filled from the floor it
   was cut from (`plan_floor_before` in doors279.json) to the new sill: a block across the opening, top in Paving_concrete,
   risers in the wall's stucco, joined to 'Feliciano School of Business walls'. The head stays; the clear height is 2.20 m
   (door 1) and 2.24 m (doors 2, 3).
3. Checks on ws289a: probe279d from the new sills: clear up to 2.1 m (the 2.3 m rays meet the head, as the clear height says);
   probe279f (ground minus sill, 0.5 m out): door 1 -0.05..0.00, door 2 -0.02, door 3 -0.15..-0.05.
4. Renders (`ws279/cams279.sh`, blender/srun.sh): after on ws289a, renders/test/20261129-161[0-4]_ws279_*ws289a*.
5. Tile: `SCENE=main SKIP_PLAN=1 ONLY=t_-2_1 build_web.sh ws289a.blend` (labels/t_-2_1.json ws289a): 1,284,656 B, 115,854
   triangles; 37 materials same colour as published.

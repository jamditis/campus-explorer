# ws290 runbook (Sun Nov 29, 2026, ~4:20 PM ET): Life Hall's new hip in the roof's own material

Session by lgn-cemain2 (Legion WSL). Main before: ws289a (sha256 8caecd27…). On ws281 (#196).

1. The viewer shots of #196 (tools/viewer-test/shots.mjs, oblique from the south-east) drew ws281's new hip grey-blue beside
   Life Hall's pink tile roof: f281a.py gave it 'Roof_barrel_tile_course', the eave course's material. f281a.py now gives it
   'Roof_tile_or_membrane', the material of Life Hall's own roof.
2. `f290a.py` (run290.sh = merge208 CHAIN) → ws290a = MAIN (sha256 a2ddaaa9…): the hip's material slot on
   WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED swapped to 'Roof_tile_or_membrane'.
3. Tile: `SCENE=main SKIP_PLAN=1 ONLY=t_0_0 build_web.sh` on ws290a (labels/t_0_0.json ws290a): 3,665,044 B, 341,668
   triangles; 185 materials same colour as published (CCOM_hatch gone with the deck, as in ws281).

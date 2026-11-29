# ws279 runbook (Sun Nov 29, 2026, ~9:40 AM → ~11:30 AM ET): Feliciano School of Business doorways for the rough interiors

Session by lgn-cemain2 (fleet worker on Legion WSL) while Void is out of weekly usage; same tools and file layout as Void's.
Main before: ws277b (sha256 118867a5…), backup montclair_state_pre_20261129ws279.blend. Every Blender job on the main file runs
in its own memory unit (`systemd-run … -p MemoryMax=10G`), launched from a script file (the ws263/srun263.sh render gate matches
any shell whose command line names both "render" and "blender", and waits on it).

1. Ask: ofj-ceinteriors' door list (officejawn, ofj-ceinteriors data/door-list.md, Nov 28): 13 doors in 6 buildings besides
   Sprague door 1 (ws276). `doors279.json` holds all 13 with the plan level, the plan floor (= sill) and `din`: the plan's lining
   inner face, metres inside the listed centre (outline + wall 0.4 (0.5 at the Student Center) + lining 0.15, blender/scripted/rough.py).
2. Probes (no save):
   - `probe279a.py` rays, `probe279b.py` objects in a box per door, `probe279c.py` plan sections at sill + 0.3 / 1.2 / 2.2.
   - Main tiles: Balance Kitchen t_-1_-2; CCIS and CELS t_0_1; Feliciano t_-2_1; Partridge (Nursing) and Student Center t_-1_1
     (the Student Center wing rhythm object at door 2 is in t_0_1).
   - Open questions, not cut here: CCIS 1 sits on a 1.2 m jog at an outline corner; at CELS 2 the main wall stands 0.66 m inside
     the listed centre and the terrain band outside is above the sill; Student Center 2's centre lies in a 1.5 m notch of L0_low.
3. Feliciano positions (`probe279e.py`, glass faces per window bay; renders before):
   - Door 2 (level 1, facing 183): the listed centre (-213.20, 167.12) is the east pier with the "2015" date stone. Moved 2.52 m
     west to the middle of the pavilion's storefront glass (u -4.81..-0.22): (-215.72, 167.25).
   - Doors 1 (east, level 2) and 3 (north, level 1): the listed centres cut through half a window (windows 2.2 m wide on a 3.6 m
     pitch). Moved to the middle of the nearest bay: door 1 +1.15 m to (-193.22, 193.54), door 3 +1.44 m to (-219.94, 218.59).
     The window above the 2.4 m head stays as a transom.
   - The interior plan's entrances (blender/scripted/feliciano/interior.json) must move to these points.
4. `f279a.py` (run279.sh = merge208 CHAIN, base meshes, IDS=feliciano1,feliciano2,feliciano3) → ws279a = MAIN.
   - Facade objects: rendered meshes with a face square to the door across the opening; an object whose only such faces are low
     (under sill + 1 m) is ground when less than half its face area near the door stands vertical (terrain, footpaths, pavers).
   - Box: |u| ≤ 1, sill..sill + 2.4, from DOUT (the cut objects' outermost face + 0.05; a sill ledge stands proud of the wall) to
     DIN (the lining, or past the innermost wall face). Each facade object is bisected on the box planes; faces wholly in the box
     above the sill go. No vertex outside the box moves (KD check, 1 mm).
   - Jambs, head and a Paving_concrete threshold (sill + 0.01; the terrain runs on under the facade) join the wall object that
     lost the most face area, with its wall material (glass, frames and mullions excluded), 1 m = 1 UV unit.
   - Figures: door 1 DOUT 0.04 / DIN 0.55; door 2 0.14 / 0.57; door 3 0.34 / 0.54. All reveals on 'Feliciano School of Business
     walls', material PG_Feliciano_wall_stucco_plain_no_shader_windows_UNVERIFIED.
5. `probe279d.py` (modifiers on near the doors, 21 rays per door from 3 m outside to the lining): doors 1 and 3 CLEAR; door 2
   meets only the forecourt pavers 1.1 m out and the pavilion footing step 0.55 m out, at 0.1 m (ground a walker steps over).
6. Renders (`cams279.sh`, subrend234 + crop259; before on ws277b, after on ws279a): eye 12 m out and a close-up 5 m out per door.
7. Tiles: `SCENE=main SKIP_PLAN=1 ONLY=t_-2_1 build_web.sh` on ws279a.
   - t_-2_1 1,216,020 → 1,284,552 B, 105,795 → 115,836 triangles; most of the change is ws252…ws274 work inside the tile (the
     published main tiles came from ws251b).
   - Colours (colcmp276.mjs): 36 materials same, Ground_ortho_grass 0.002 lighter, 6 new materials from ws252…ws274.
   - Paint layers restored from main (paint.py drops them on a one-tile run).
8. Review (one Codex pass) found two P2s, both fixed in this PR:
   - The interior plan's entrances (blender/scripted/feliciano/interior.json) moved to the three doorways, or its lining would stand
     across them.
   - t_-2_1 now carries ws253/ws254's east recess stairs, but the terrain they replaced ships in context.glb, still from ws251b
     (0.3-0.6 m above the treads). blender/scripted/felrecess: one supersede volume drops Terrain_LiDAR_DTM_1m inside ws254's
     rectangle (x -197.6..-195.0, y 163.8..172.0) from the published tiles; delete it when context.glb is exported from ws254 or
     later. The other ws252...ws274 terrain edits only blend or skin over the terrain (no faces deleted).

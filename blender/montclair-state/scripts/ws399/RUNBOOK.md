# ws399 runbook (Dec 14 2026, 6:38-~8:05 PM ET, Void)
Direction (Joe, Dec 14 4:21 PM ET; source: coordinator log PARENT_NOTES.md on Void's box (not in the repo), entry "(parent Dec 14 4:21 PM ET) TOP RULE FROM JOE"): judge by "does it look like the real thing" from eye level and from above.
Item 1 of the ws398 ranked list (UNIFY_SWEEP.md top): dark blotches on flat membrane roofs campus-wide.
1. Inspect: insp399a.py -> insp399a.out. Roof_tile_or_membrane has 39 mesh users, Roof_tile_or_membrane__kasser_cg 1; no
   University Hall object uses either. Stain branch: Noise Texture.001 (scale 0.11) -> Map Range.001 (0.57..0.66, a sharp
   threshold) -> Math.034 x0.45 (patch) and Math.029 x0.6 (ring) -> Mix.005 brown-grey stain.
2. f399a.py: both weights 0.08, ramp 0.45..0.80 (soft). ws399a, promoted 6:43:41 PM ET.
   Blender-only: export_web.py flattens these materials to one colour (linked Mix factors count as 0.5), so no tile changes.
   Before renders/test/20261214-1633 (Life/SCM SW high, Memorial/Speech/Life SE high; ws397a, same roof shader),
   1654 (Morehead SE above, ws398c). After 1842 (Life/SCM, chain trial = ws399a), 1843 (SE high), 1844 (Morehead), 1845 eye N walk.
3. Tried and dropped: geo399b.py + f399b.py (Morehead tile band as a constant-width hip band: z from the plan distance to the
   roof outline). Trial 1845 Morehead: the inner edge still steps because the outer eave outline itself steps, and the west
   hip showed white saw-tooth faces. Needs an outline rebuild like Memorial (ws398), not a z remap. Not applied.
4. Memorial Auditorium leftovers (f399c.py, ws399b, promoted 6:51:21 PM ET):
   (a) insp399c.py -> insp399c.out lists the Roof_hvac / Roof_pent boxes over Memorial; geo399c.py -> ma399c_moves.json:
       boxes that straddled the new tower/house outline (half inside a wall, or hanging over a lower roof) move by the
       smallest plan shift (building axes and diagonals, 0.1 m steps) that puts them wholly on one roof level, 0.3 m clear of
       the taller block, inside the footprint; same level preferred within 6 m. 6 boxes moved (5 Roof_hvac, 1 Roof_pent);
       Roof_pent 16 and 32 (large precast penthouses) had no spot (16: see step 5). Positions UNVERIFIED (generic units).
   (b) the rebuilt roof mesh had no 'roofc' attribute, so the shader multiplied it by black (darker brown-grey than its
       neighbours). It gets Speech Building's lighter-half median roofc tone. Blender-only (roofc is not exported).
   Trials renders/test/20261214-1849 (f399c, a box left hanging off the wing edge -> footprint rule added), 1850 (f399c2).
5. f399d.py (ws399c, promoted 6:53:02 PM ET): lowered the large Roof_pent box north of the house (first vertex 16) under the
   wing roof. Eye check (insp399d.py ray cast, trial 1853): part of it lies outside the footprint and still showed as a grey
   slab on the north facade. f399f.py (ws399d, promoted 6:59:27 PM ET) deletes that 8-vertex box (old DSM blob, no photo of
   a penthouse there). Trial 1858 (f399f): slab gone.
6. Tried and dropped: f399e.py (split the raised house/tower wall quads at their old tops and move the upper part's facade V
   above win_top so the extra top window row goes blank). The split broke the UVs of the lower parts (smeared windows,
   trial 1858 f399ef). Not applied; needs a cleaner approach (separate plain-stucco strip object). insp399e/f.py: windows are
   procedural from object properties (win_top 16.07 m in facade V), not face attributes.
7. Tiles: Roof_hvac is in t_-1_0 and Roof_pent in context (chunk plan = scripts/ws398/chunks_ws398_used.json, unchanged).
   KEEP_RAW=1 SKIP_PLAN=1 ONLY="t_-1_0 context" SOURCE_VERSION=ws399d GATE=3000 bash tools/web-export/build_web.sh
   in /workspace/repos/ce-ws339 (.lock moved aside during the run). Log export399d.log (an earlier ws399b run was stopped
   before it wrote anything, export399b.log EXIT 143).
8. Codex review on PR 456 (3a28753): P2 Roof_hvac 40 had landed in the corner of Roof_pent 24 (f399c checked roof outlines,
   not other boxes). geo399c now refuses spots within 0.3 m of any other box (in file order, moved boxes at their new spots);
   moves v2 (ma399c_moves.json) differ from v1 (ma399c_moves_v1.json, what f399c applied) for hvac 40 (now on the stage
   tower roof, +5.75 m) and hvac 48. P1: the objects are renamed 'Roof_hvac (DSM boxes, positions UNVERIFIED)' and
   'Roof_pent (DSM boxes, positions UNVERIFIED)' (AGENTS.md rule 2); chunks.json, objects.json and bbox205.json renamed to
   match (plan copy chunks_ws399_used.json). f399g.py applies both: ws399e, promoted 7:26:48 PM ET. Tiles re-exported
   with SOURCE_VERSION=ws399e (export399e.log).
Main = ws399e. Saves: ws399a 6:43 PM, ws399b 6:51 PM, ws399c 6:52 PM, ws399d 6:59 PM, ws399e 7:26 PM ET.
Build: CHAIN=ws399/f399X.py INF=... OUTN=montclair_state_ws399X.blend IDS=none bash scripts/ws399/run399.sh
Revert: copy montclair_state_pre_20261214ws399.blend (= ws398e) back.

# ws292 runbook (Mon Nov 30, 2026, ~6 PM ET): Calcia Hall's parapet (#246), and the main-file side of #242 and #243

Session by lgn-ce247 (Legion WSL). Main before: ws290a (sha256 a2ddaaa9…; backup montclair_state_pre_20261130ws292.blend).
Main after: ws292b (sha256 53cb0b96…), built from ws290a in one run: CHAIN="ws292/f292a.py ws292/f292b.py". No Void session since Nov 28 (main's log, pinned #38).

1. Ask: Joe's phone shot 8 (#247, 10:46, walk, model (-89.3, 126.8), heading N 9°) shows flat slabs over the top of Calcia
   Hall's brick walls, apart from them, with sky between.
2. Evidence:
   - A 1972 archive slide of Calcia, digitalcommons.montclair.edu/digitizedslides/1397 (reference only, not committed). The brick runs up
     past the slot windows to a flat top with no overhanging slab: the walls are a parapet.
   - `probe292a.py` (read only) on ws290a:
     - 'Calcia Hall walls' stop at 147.25..147.37, 'PT_Calcia_wall_top_infill_UNVERIFIED' at 147.42.
     - The roof is at 147.37. 'Calcia_coping_parapet' is at 148.12..148.44.
     - The campus-wide Roof_coping lies over the same outline at 148.12..148.20 and at 148.87..149.0.
   - The probe also printed the #242 decal's node tree: Alpha <- Math <- (Attribute Fac, Map Range <- Noise), HASHED.
3. `f292a.py` (run292.sh, merge208 CHAIN) → ws292a.
   - New object WS292_Calcia_parapet_brick_UNVERIFIED, 225.4 m long. It runs from every top edge of the outer wall faces
     (both objects above, 180 edges, infill first, wall edges within 5 cm of an infill edge left out) up to 148.13, under the coping.
     It is faced both ways, in the wall's own two brick materials, on the walls' `facade` UV layer carried on from each wall face at
     that face's own rate per metre of height, so the courses continue. Parapet height: UNVERIFIED (from the coping).
   - Roof_coping: 131 faces within 0.6 m of Calcia_coping_parapet and under 148.5 go (148.12, 148.20).
   - QY_walk_junction_wear_decals_UNVERIFIED goes (5,600 faces; #242).
   - T_LondonPlane_L1_0434 (mesh Tree_TulipPoplar_LOD1, plan centre (-53.71, 69.81)) goes: the tree through the Cafe Diem
     pavilion (#243).
4. `f292b.py` (same run) → ws292b = MAIN: every Roof_coping face with its centre in Calcia's outline box above 148.0 goes (79 more,
   148.12, 148.87, 148.95), the same box and level as blender/scripted/calciacoping.
5. Tiles:
   - `SOURCE_VERSION=ws292b SCENE=main SKIP_PLAN=1 ONLY="t_-1_1" build_web.sh ws292b.blend` into a scratch site. The object was
     added to t_-1_1's list in web/build/main/chunks.json first (backup chunks.pre292.json).
   - Only t_-1_1.glb and labels/t_-1_1.json are kept: Calcia's brick 3,197 → 3,915 triangles, the tile 347,085 → 347,803.
     The run also rewrote paint.json with no layers (the one-tile paint fault) and touched skirt.glb and t_-1_0.glb; those
     stay as published.
   - context.glb: supersede.mjs with blender/scripted/calciacoping removes the 420 Roof_coping triangles over Calcia (no re-export).
6. `probe292b.py` (read only): 32 materials have a Principled Alpha linked to something other than an image (noise masks,
   stains, drips, tyre wear, soil edges, blinds, chain link). The export draws them all opaque at full strength, which is #242's
   class; filed as its own issue.
7. Review (Codex): the parapet first had only a `UVMap` layer, but Calcia's brick samples `facade`, fixed as in step 3; then the UVs went by loop order after a normal flip, now by vertex; then the height rate came from two corners and could carry a face's width, now from a least-squares fit over the face (1.0 per metre on every face, no change in U).
8. Not here: the Cole Hall beds (#245), the next session.

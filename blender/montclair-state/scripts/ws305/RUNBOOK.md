# ws305 — CCOM tower west bed: azaleas as direct copies, young tree from the Commons photo

Start: main ws304d (sha256 f4f6b499…). Result ws305b = MAIN (saved 6:53:29 AM ET Dec 3, sha256 0c60543b…).
Backup montclair_state_pre_20261203ws305.blend = ws304d. Intermediate ws305a (5e9c8e0c…, azalea copies only) kept.

## Why
ws304 found that the asset cores sit ~100 m from the origin inside their collections (Shrub_Azalea at (21, -90, 0), Shrub_Yew
(18, -90, 0), Shrub_Boxwood (12, -90, 0), Tree_HoneyLocust_LOD1_Oct_turning (100, 90, 0)). A collection-instance empty that
draws a plant in the right place therefore sits up to ~140 m away from it: subset renders that cull by the object's own bbox
drop the plant, and the chunk planner files it into the tile of the empty. `probe305a.py` / `probe305b.py` (appended objects
only) list 40 such empties: the 9 CCOM 'ef tower bed shrub' azaleas and the WS123 Chapin planter honey locust are live;
the 30 'dI2 bed' / 'dJ bed wrap' empties are not in the view layer (reported, left alone).

## Steps
1. `f305a.py` (merge208 CHAIN, `run305.sh` = run303.sh runner): each live Shrub_*/Tree_* collection-instance empty is replaced by
   a copy of the collection's core object (shared mesh, own modifiers registered in merge208's _OFF) with world matrix
   E.matrix_world @ T(-instance_offset) @ core.matrix_world, so nothing moves on screen. The copy takes the empty's name,
   collections and custom props. 10 replaced: azaleas now sit at x -21.4..-19.4, y 18.7..24.3 (they were filed by empties
   at e.g. (-109, -64) and (75, -4)); the honey locust at (-208.3, -168.6) (empty at (-214.5, -200.3), same tile t_-2_-2).
   `CHAIN=ws305/f305a.py OUTN=montclair_state_ws305a.blend IDS=x bash scripts/ws305/run305.sh`
2. `f305b.py` on ws305a → ws305b: Commons photo "School of Communications.jpg" (2021, CC BY-SA 4.0,
   refs/ccom_school_of_communications_2021.jpg) shows a small airy fine-leaved tree in the bed in front of the tower's lower
   window. New `WS305_CCOM_tower_bed_young_tree_HoneyLocust_Commons_UNVERIFIED`: copy of the honey locust core, 3.4 m tall
   (scale 0.161), at (-20.05, 23.58) between azaleas 04 and 08, base on the ef mulch bed. Collection CCOM_tower_bed_20261021ef.
3. Promote: main → montclair_state_pre_20261203ws305.blend, ws305b → main.
4. Renders: `cams305.sh` with `scripts/ws305/subrend305.py` (= ws212/subrend212.py + EXTRAJ json list with spaces + KEEPJ
   json list of objects whose modifiers stay on + de-duplicated append list; terrain GN on). bbox205.json is stale for the
   moved objects, so extra305.json names them. Before: renders/test/20261203-0641_…ws304dBEFORE… (subset drops the azaleas).
5. Tiles: the six azaleas filed elsewhere moved to t_-1_0 in web/build/main/chunks.json and the new tree added there
   (backup /tmp only; SKIP_PLAN reuses the plan), then
   `SITE=<clone> SCENE=main SKIP_PLAN=1 ONLY="t_-1_-1 t_-1_0 t_0_-1 t_0_0" SOURCE_VERSION=ws305b build_web.sh`; skirt.glb restored.
   t_-2_-2 not re-exported (the honey locust stays in it, same world place).

UNVERIFIED: the tree's species (honey locust stand-in for the photo's small fine-leaved tree), height and exact spot; azalea
species and count (as session ef).

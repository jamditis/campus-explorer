# ws348 — UNIFY #38 sweep: lawn poking through the Chapin S lot/drive asphalt, dark slot under the mulch strip edge, island curb N end
Start: main ws347c (6ab6ce8b…3354). Balloon probe first (MemAvailable 13.4 GB; probe held 3.0 GB, avail 10.4 GB, released to 13.4 GB).
Survey: campus-wide ground_check on the published tiles (-250..250): 87 holes, all but one under roofs (scripts/ws348/holecover.py);
subset eye renders of UNIFY #38 (s348.sh) showed lawn through the asphalt at the S curb foot and at the WS128 drive N curb.
1. Backup montclair_state_pre_20261210ws348.blend = ws347c. Read-only: insp348a (lot/curb/apron profiles), probe348a (evaluated
   ground vs paving on 0.25 m grid), probe348b (surface stack at the drive N curb) via scripts/ws344/iwrap.py.
2. Builds (scripts/ws348/run348.sh = run347 with F348 tags):
   CHAIN="ws348/f348a.py" OUTN=montclair_state_ws348a.blend IDS=none bash scripts/ws348/run348.sh
   CHAIN="ws348/f348b.py" INF=$PWD/montclair_state_ws348a.blend OUTN=montclair_state_ws348b.blend IDS=none bash scripts/ws348/run348.sh
   CHAIN="ws348/f348c.py" INF=$PWD/montclair_state_ws348b.blend OUTN=montclair_state_ws348c.blend IDS=none bash scripts/ws348/run348.sh  (= MAIN)
3. WIPs: bash scripts/ws348/wip348.sh (ONLY=1234; WIP 2 with CB="-250,-110,-272,-200" so Russ Hall is not culled).
4. Tile t_-2_-2 (no new objects, chunks.json unchanged): rm the scene lock while build_web runs; ground_check lot box -250,-270 to
   -180,-225 and tile box -320,-320 to -160,-160 before/after; scripts/ws348/tiletop.py at the poke points (grass -> asphalt).
Revert: copy montclair_state_pre_20261210ws348.blend back to montclair_state.blend.

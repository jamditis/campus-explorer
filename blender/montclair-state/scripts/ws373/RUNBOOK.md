# ws373 RUNBOOK (Dec 12 2026, Void): high-block east rebuild step 1 (raw LiDAR) + brick block NW corner eave end
Evidence (read-only): lid373a.py/lid373b.py (PYTHONPATH=/workspace/nj-scenes/pylib_las; 2017 B17_J5D6 tile, because the box's 2023 J5D6 tile
stops at scene y ~204), lid373b.out (1 m grid, z - 150, bay frame). insp373a.out (faces at the tower north top and the brick block NW corner).
probe373a.out (tower top close-up, ws370 camera), probe373b.out (NW corner close-up, ws371 camera).
1. Build: CHAIN="ws373/f373b.py" OUTN=montclair_state_ws373b.blend IDS=none INF=$PWD/montclair_state.blend bash scripts/ws373/run373.sh
   (from ws372a; ws373b = MAIN). f373b deletes the stucco bay's west eave soffit/fascia faces south of the bay end (v <= 22.51).
   f373a (tower-top old wall lowered to 154.30) was tried and DROPPED: it opens a black void behind the tower top (renders/test 0442).
2. WIPs: TAGM=ws373b ONLY=1564 bash scripts/ws373/wip373.sh (view 4 = ws371 NW corner close-up). Tower close-up: V4=40.8,254.1,158.0,29.0,242.0,152.5,40 CB4X=-20,80,165,310.
3. Tile t_0_1: build_web.sh SKIP_PLAN=1 ONLY=t_0_1 SOURCE_VERSION=ws373b GATE=3000 (.lock moved aside, restored); export373.log.
Revert: copy montclair_state_pre_20261212ws373.blend back to montclair_state.blend.

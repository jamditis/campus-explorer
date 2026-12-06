# ws333 — Life Hall east wall: facade step junction + moved red maple check
Start: main ws332a (bcf19ccd…728de). Backup montclair_state_pre_20261205ws333.blend. Revert: scripts/ws333/ws333_revert_all.sh.
0. Why the ws332 Life Hall views showed no tree: wip332.sh passed CULL "25,40,100,100" (= x 25..40, y 100..100; CULL is x0,x1,y0,y1),
   so the tree (x 53.6..59.6) was culled and the terrain was cropped. The renamed tree is also not in bbox205.json -> EXTRAJ extra333.json.
1. insp333.py / insp333b.py / insp333c.py (read-only): E wall runs (48.5,49.3)->(57.6,88.7); facade rows step up 1.15 m at y~70.4-73.1
   (ground ramp). The procedural window glass is driven by the 'facade' UV v (= z - local base): 4 strips at the step had drifting v
   (3.85/3.70/3.36/2.99/2.78 at z 139.09) -> notched/broken glass beside the reveals. Plinth (sill course + base moulding) stepped in 0.36 m stairs.
   insp333d.py: tree T_RedMaple_L1_0435_moved_ws332_UNVERIFIED at (56.52,69.32), crown x 53.6..59.6 (0.4 m clear of the wall).
2. CHAIN="ws333/f333a.py" INF=$PWD/montclair_state.blend OUTN=montclair_state_ws333a.blend IDS=none bash scripts/ws333/run333.sh
   f333a: strips with centre y in (70.36,73.08) -> v = max(z-136.34,-0.6) (north mapping, 8 faces); the 3 stepped plinth segments
   (9 islands, y 70.37..72.38) sheared into one ramp 134.94 -> 136.04.
2b. CHAIN="ws333/f333b.py" INF=$PWD/montclair_state_ws333a.blend OUTN=montclair_state_ws333b.blend IDS=none bash scripts/ws333/run333.sh (= main, promoted 18:52:45 ET)
   f333b: the -0.6 clamp bent the v ramp on the low wall-foot strips -> junction glass ran ~0.4 m below its sill; exact v = z-136.34 (min -1.70).
3. WIPs: F=montclair_state.blend TAGM=ws333b bash scripts/ws333/wip333.sh (CB fixed to "30,85,40,100").
   BEFORE: F=montclair_state_pre_20261205ws333.blend TAGM=ws332a_BEFORE D=test ONLY=4.
4. Tiles: t_0_0 only (Life Hall walls + sill course; no renames -> chunks.json unchanged). From the clone:
   SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_0_0" SOURCE_VERSION=ws333b GATE=3000 tools/web-export/build_web.sh ; git checkout models/main/skirt.glb

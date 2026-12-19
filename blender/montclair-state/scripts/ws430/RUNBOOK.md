# ws430: Finley Hall's north plaza as one clean slab

Date: 2026-12-19 (ET). Applied by sbx-cebase from a hand-off by sbx-cemid.

## Main model
Input `montclair_state_ws429a.blend` (see ws429). Chain, one run:
1. `f430a_finley_walk.py` (sbx-cemid `cm_finley_walk.py`): the walk north of Finley Hall was a patchwork of OSM
   footpath faces, joint strips and lawn fillets with lawn showing through. It becomes one slab,
   `CM_Finley_N_plaza_slab_UNVERIFIED` (572 faces, `WS4_Concrete_walk_broom_nogrid`), with a true-arc north edge on the
   rim of the lawn bowl (R 18 m) and a curb face to the lawn. 289 old walk faces, 573 joint faces and 149 fillet faces
   go; no terrain stands above the slab. Outline and level UNVERIFIED.

```bash
cd /workspace/nj-scenes/montclair-state
INF=$PWD/montclair_state_ws429a.blend CHAIN="ws430/f430a_finley_walk.py" OUTN="montclair_state_ws430a.blend" bash scripts/ws430/run430.sh
```
On halo, prefix with `WORKSPACE=<folder> <repo>/tools/web-export/workspace.sh`. Its tile, `t_-1_0`, is exported once,
with ws431 (see there).

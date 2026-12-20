# ws444: trees out of the buildings

`f444a_trees_out_of_walls.py` runs on `montclair_state_ws443.blend`. It removes four trees (two stood inside Russ Hall,
two lay 25 m under the ground by Stone Hall) and moves 21 trees 0.5 to 5 m, so that no crown goes through a wall.

```
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws443.blend "ws444:ws444/f444a_trees_out_of_walls.py"
```

Export: `ONLY="t_-2_-2 t_-1_-2 t_-1_-1 t_-1_0 t_-1_1 t_0_0 t_1_1 t_1_2" SOURCE_VERSION=ws444`.

`t444_cole_maple.mjs` moves one scripted tree, the red maple at Cole Hall's west end, in the published tile
`sw_t_-2_-1.glb`. Its plan point in `blender/scripted/core/core_trees.json` moved too, so a new export of that area gives
the same place. `tools/web-export/tile_scripts.json` lists the script; it leaves a tile with the moved tree alone.

`node tools/web-export/tree_walls.mjs` lists the trees with more than 2 % of their bark and leaves inside a building. The
`viewer-smoke` job runs it. Before: 15 trees. After: none.

The trees' places come from LiDAR canopy peaks, so a moved tree's new place is a guess and its name ends in
`_moved_ws444_UNVERIFIED`.

# ws431: torn branch faces out of the tree prototypes; University Hall east entrance (n_ tile)

Date: 2026-12-19 (ET). Applied by sbx-cebase; authors named per script.

## Why
Coordinator, Dec. 19: big dark flat triangles in tree crowns across the campus. In the tree prototypes (meshes used by
objects in `Trees*` collections, instanced in the tiles) a branch is a thin tube with short edges, so a bark face that
spans metres is a stitch between two branch ends that should not exist.

## Main model
Input `montclair_state_ws430a.blend` (see ws430). Chain, one run:
1. `f431a_tree_torn_faces.py` (sbx-cebase): in every prototype, bark faces in the crown (centroid above a quarter of
   the tree's height) with an edge longer than max(0.6 m, 8 x the mesh's median edge) are deleted, with any vertices
   left loose. 2,863 faces in 34 prototypes (London plane, pin oak, sugar maple, honey locust, Norway spruce, white
   pine, sweetgum, tulip poplar, American beech and their limbed variants). `DRY=1` prints the list without deleting.

```bash
cd /workspace/nj-scenes/montclair-state
INF=$PWD/montclair_state_ws430a.blend CHAIN="ws431/f431a_tree_torn_faces.py" OUTN="montclair_state_ws431a.blend" bash scripts/ws430/run430.sh
```

Export (every tile that instances one of the prototypes):
`ONLY="t_-1_0 t_-1_-1 t_-1_-2 t_-1_1 t_-2_-1 t_-2_-2 t_-2_0 t_-2_1 t_-3_-2 t_0_-1 t_0_-2 t_0_0 t_0_1 t_0_2 t_1_-1 t_1_-2 t_1_0 t_1_1 t_1_2 t_1_3 context" SOURCE_VERSION=ws431a bash tools/web-export/build_web.sh <that file>`

## North model tile (no source .blend; the published tile is the source)
`n7_universityhall_east_entrance.mjs` (sbx-cenorth, runs after ws427's n3): a closed stucco face 0.3 m in front of
University Hall's east entrance glass hid it; the script drops those 2 triangles, puts stucco jambs and a head band back
and adds a dark quatrefoil to the clock-dial primitive. +68 triangles, no new draw calls, materials or textures.
`NM=tools/web-export/node_modules node blender/montclair-state/scripts/ws431/n7_universityhall_east_entrance.mjs models/main/n_t_-1_1.glb`

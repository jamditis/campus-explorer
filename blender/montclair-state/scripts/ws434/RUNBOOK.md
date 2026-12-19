# ws434: Finley walk slab trimmed to the wall, Dickson Hall's brick

Chain on `montclair_state_ws433c.blend` (from the ws433 runbook), saved as `montclair_state_ws434a.blend`:

1. `f434a_finley_slab_trim.py` (sbx-cemid, `cm_finley_walk2.py`): rebuilds `CM_Finley_N_plaza_slab_UNVERIFIED` (same
   name, material, collection and plane, z about 138.61) with its north edge on the centre line of the scripted brick
   wall `cg_wall_student_center_quad_plaza`, so the slab edge hides inside the wall and nothing reaches the lawn. Its
   west end runs to the forecourt edge, which removes the red sliver. 572 faces to 342. Prints `FCM_FINLEY_WALK2`;
   expect "ground through the top 0" and "top points outside the outline 0". Its sample list is named `SAMP`, not `S`
   (merge208 keeps the script folder in `S`).
2. `f434b_dickson_brick.py` (sbx-cemid, `cm_dickson_brick.py`): Dickson Hall's objects move from
   `PE_Dickson_brick_buff_no_red_spandrel_UNVERIFIED`, whose shader-painted windows the export averages into a dark brown,
   to `QB_Dickson_brick_no_shader_windows_UNVERIFIED` (warm orange-tan; the windows are modelled). Expect
   `FCM_DICKSON_BRICK objects swapped 9`. No geometry changes.

```sh
B=~/hlo-workers/ce-base
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws433c.blend \
  'ws434a:ws434/f434a_finley_slab_trim.py ws434/f434b_dickson_brick.py'
```

Export: `ONLY="t_-1_0 t_-2_0" SOURCE_VERSION=ws434a bash tools/web-export/build_web.sh <that file>`, then restore
`models/main/n_t_-1_1.glb` (build_web rewrites it).

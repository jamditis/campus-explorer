# ws435: Richardson and Calcia brick, a second pass on torn tree faces, Cole gable window rings

Chain on `montclair_state_ws434a.blend` (from the ws434 runbook), saved as `montclair_state_ws435c.blend`
(`ws435a`, Richardson alone, was a trial; `ws435b`'s tree pass also took the lower trunk of the honey locust):

1. `f435a_richardson_brick.py` (sbx-cemid, `cm_richardson.py`): Richardson Hall's brick, mullions and precast band
   move from a grey brown and dark bronze to red-brown brick with red frames, as in Joe's photo of 2026-12-01 (south
   face, down the walk between CCIS and CELS) and the Montclarion entrance photo. The web export reads a Brick texture
   as the mean of its three colours and a Noise texture as 0.45 grey, so the script sets those colours and the noise
   share so the exported brick lands on about (0.33, 0.19, 0.14) linear. Materials only. Expect
   `FCM_RICHARDSON brick export estimate [0.327, 0.192, 0.142]`. Colours by eye: UNVERIFIED.
2. `f435b_calcia_brick.py` (sbx-cemid, `cm_calcia_brick.py`): as Dickson in ws434, Calcia Hall's four objects move from
   `PE_Calcia_brick_slot_windows_UNVERIFIED` (shader-painted slot windows, exported dark at 0.22, 0.18, 0.17) to
   `QB_Calcia_brick_no_shader_windows_UNVERIFIED` (0.38, 0.29, 0.24); the slot windows are modelled. Expect
   `FCM_CALCIA_BRICK objects swapped 4` and `old material users now 0`.
3. `f435c_tree_torn_faces2.py` (sbx-cebase): after ws431's f431a, bark faces above a fifth of a tree's height with an
   edge over max(0.4 m, 5 x the median edge) and an area over max(0.05 m2, 40 x the median bark face) are stitches
   between branches, not branches; they go. Trunk faces stay: any face that reaches into the bottom tenth of the tree
   (the honey locust's trunk is a few faces 13 m long) or lies within 2.5 trunk radii of the trunk's axis. Expect
   `FCB_TREES2 deleted 143 faces in 34 prototypes` (Sweetgum 49 faces of 73 m2, honey locust 33, red maple 15, sugar
   maple 5, with their limbed copies). `DRY=1` only prints.
4. `f435d_cole_gable_surround_off.py` (sbx-cesouth S12, `s12_cole_gable_window_surround_off.py`): each of Cole Hall's
   three gable arched windows carried a stucco surround ring 0.3 m wide, 10 cm proud, whose back face sat flush with the
   wall; the viewer drew only its lit side, a thin half-arc beside two arches. The ring (81 faces) goes from each mesh;
   frame, mullions, glass and keystone stay. Expect `FSOUTH12 meshes 3 faces removed 243`.

```sh
B=~/hlo-workers/ce-base
CHAIN='ws435/f435a_richardson_brick.py ws435/f435b_calcia_brick.py ws435/f435c_tree_torn_faces2.py'
CHAIN="$CHAIN ws435/f435d_cole_gable_surround_off.py"
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws434a.blend "ws435c:$CHAIN"
```

Export: all main tiles (the trees are in most of them):
`ONLY="$(ls models/main/t_*.glb | xargs -n1 basename | sed 's/\.glb$//' | tr '\n' ' ')" SOURCE_VERSION=ws435c bash
tools/web-export/build_web.sh <that file>` (ONLY takes exact tile names; `ONLY=tiles` matches none and exports
nothing), then restore the tiles whose triangle count did not change and `models/main/n_t_-1_1.glb`.

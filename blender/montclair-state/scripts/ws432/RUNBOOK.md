# ws432: Life Hall windows, Memorial and Speech brick, Sprague lawn shadow, Cole gable window meshes

Date: 2026-12-19 (ET). Applied by sbx-cebase from hand-offs; authors named per script.

## Main model
Input `montclair_state_ws431a.blend` (see ws431). Chain, one run, in this order:
1. `f432a_cole_gable_own_mesh.py` (sbx-cesouth S03b): the two arched windows ws427 copied onto Cole Hall's north
   addition gable each get their own mesh (they shared the original's). The exported tile did not change, so the thin
   half outline seen beside two arches in ws427 has another cause; it stays open.
2. `f432b_life_hall_windows.py` (sbx-cesouth S07): Life Hall's windows existed only in its stucco shader, which the web
   export flattens, so the reveals showed blank stucco. 137 windows (959 quads, existing dark glass and brown frame
   materials) go in on the shader's own grid, the shader's windows are switched off, and 466 drip-decal faces that read
   as grey wedges on its walls are deleted. Window sizes UNVERIFIED.
3. `f432c_contact_shadows_south.py` (sbx-cesouth S08): furniture contact-shadow rings south of y 60 with nothing within
   2 m above them are deleted (2 rings, 20 faces), among them the blue-grey oval on the Sprague lawn.
4. `f432d_memorial_speech_brick.py` (sbx-cemid): Memorial Auditorium and the Speech Building walls, skirts and roof-edge
   slots go from white mission stucco to the tan brick in Joe's photo 20261201_112358
   (`WS154_Freeman_cream_brick_endwall_plane_UNVERIFIED`; 8 slots, no new faces).

```bash
cd /workspace/nj-scenes/montclair-state
INF=$PWD/montclair_state_ws431a.blend CHAIN="ws432/f432a_cole_gable_own_mesh.py ws432/f432b_life_hall_windows.py ws432/f432c_contact_shadows_south.py ws432/f432d_memorial_speech_brick.py" OUTN="montclair_state_ws432a.blend" bash scripts/ws432/run432.sh
```
Export: `ONLY="t_0_0 t_-1_0 t_-1_-1" SOURCE_VERSION=ws432a bash tools/web-export/build_web.sh <that file>`.

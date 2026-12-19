# ws428: close the doorways the removed interiors left open (Sprague Library, Student Center, Partridge Hall)

Date: 2026-12-19 (ET). Applied by sbx-cebase from hand-offs; authors named per script.

## Why
#496, #497 and #498 delete the rough generated interiors. Their entrance doors came from the interior tiles, so the
doorways the main model cut for them now show the hollow shell, and the lawn inside it, from outside.

## Main model
Input `montclair_state_ws427b.blend` (sha256 `c6b977c0d67df69a7af78cc67815f39656a766a92b554ac9f40832480c2cb227`, see ws427).
Chain, one run, in this order:
1. `f428a_sprague_east_door.py` (sbx-cesouth S06): Sprague Library's east doorway (cut by ws276 f276a) gets one object,
   `S06_Sprague_east_door_closed_UNVERIFIED`: two glass door leaves 0.85 m inside the outer face, a dark bronze frame and
   mullion and an opaque dark back panel (34 faces; the existing door glass and two new flat colours). Door layout
   UNVERIFIED (no photo of this door).
2. `f428b_closed_doorways.py` (sbx-cenorth n4): one dark glass pane 0.25 m inside the facade, larger than the opening,
   behind each of three doorways: the Student Center's north entrance and Partridge Hall's east and west entrances.
   Entrance points and levels come from the removed interior plans; pane size UNVERIFIED.

```bash
cd /workspace/nj-scenes/montclair-state
INF=$PWD/montclair_state_ws427b.blend CHAIN="ws428/f428a_sprague_east_door.py ws428/f428b_closed_doorways.py" OUTN="montclair_state_ws428c.blend" bash scripts/ws428/run428.sh
```
On halo, prefix with `WORKSPACE=<folder> <repo>/tools/web-export/workspace.sh`. (`ws428a` and `ws428b` were an earlier
order of this batch, withdrawn; the Kasser step moved to ws429.)

Export: `ONLY="t_-1_0 t_-1_1 t_-1_2" SOURCE_VERSION=ws428c bash tools/web-export/build_web.sh <that file>`.

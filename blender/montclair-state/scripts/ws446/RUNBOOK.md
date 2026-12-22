# ws446: entrances at Stone Hall, Calcia and Kasser

Runs on `montclair_state_ws444.blend` (ws445 changed a published tile only, so it has no model).

```
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws444.blend "ws446:ws446/f446a_stone_hall_front.py ws446/f446b_calcia_entrance.py ws446/f446c_kasser_doors.py"
```

Export: `ONLY="t_0_1 t_-1_1 t_-2_-1" SOURCE_VERSION=ws446`.

| Script | What it does | Place (x, y) |
|---|---|---|
| `f446a_stone_hall_front.py` | Stone Hall gets white walls, dark red windows and roof edge, the main entrance with its flat roof, a south door and the hall's name. It was a set of blank tan boxes. | (139.8, 272.2) |
| `f446b_calcia_entrance.py` | White double doors between two red gates, where four black boxes stood in front of the wall. | (-98.3, 217.9) |
| `f446c_kasser_doors.py` | A glass vestibule with double doors in the arcade's second arch. The arch had a window like the others. | (-186.6, -38.2) |

The looks come from photos. Sizes, heights and exact places are guesses, so the new objects' names end in `_UNVERIFIED`.
The photo of Calcia's doors does not show which door it is: the place follows the paved pad and the mapped path that end
there.

Behind each pane stands a dark opaque one (`VC_Freeman_glass_backplane_dark_UNVERIFIED`), because the viewer's glass is
see-through and the wall behind it would show.

# ws447: six building fronts

Run on `montclair_state_ws446.blend`
in this order. `fronts.py` is a module and must stay beside the scripts.

| Batch | Building | Issue | Script | Tiles |
|---|---|---|---|---|
| 1 | Susan A. Cole Hall | #575 | `cole_south_front.py` | `t_-1_-1` |
| 1 | Life Hall | #566 | `life_entrance.py` | `t_0_0 t_-1_0 context` |
| 1 | Memorial Auditorium | #555 | `memorial_front.py` | `t_0_0` |
| 2 | Russ Hall | #562 | `russ_front.py` | `t_-1_-2 t_-2_-2` |
| 2 | Chapin Hall | #562 | `chapin_front.py` | `t_-2_-2` |
| 2 | Blanton Hall | #570 | `blender/scripted/blantonexterior/` | `sw_blantonexterior_t_0_2` |

```
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws446.blend "ws447:ws447/cole_south_front.py ws447/life_entrance.py ws447/memorial_front.py ws447/russ_front.py ws447/chapin_front.py"
ONLY="t_-1_-1 t_0_0 t_-1_0 context t_-1_-2 t_-2_-2" SOURCE_VERSION=ws447 tools/web-export/build_web.sh
SCENE=sw SW_AREAS=blantonexterior ONLY=sw_blantonexterior_t_0_2 tools/web-export/build_web.sh <southwest blend>
```

Life Hall needs `context`: its roof vents are in that tile and come down 3.1 m with the roof.

`tiles_check.py` prints the tile of each new object. `pall-poses.json` and `walk-poses.json` hold the views and the walks to
each door.

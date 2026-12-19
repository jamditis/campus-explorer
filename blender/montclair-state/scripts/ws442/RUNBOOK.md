# ws442: Cole Hall's east block closed up to the eave

`f442a_cole_north_band.py` comes from sbx-cecole (handoff `cole_north_band.py`). It runs on `montclair_state_ws441c.blend`, after
`ws441/f441d_cole_gable_front.py`:

```
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws441c.blend "ws442:ws442/f442a_cole_north_band.py"
```

Expected line: `FCOLEN north face: 19 edges (27.6 m) to the eave 142.93; east side: 14 edges (20.4 m) to the roof
over them; +33 faces of Susan A. Cole Hall walls`.

Export: `ONLY="t_-1_-1" SOURCE_VERSION=ws442`, then the `SCENE=sw` export of all its tiles (from the ws441 sw build)
so that the supersede cut runs on the fresh `t_-1_-1`. No sw tile changed in content, so all of them stay as on main.

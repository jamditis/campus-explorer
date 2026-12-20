# ws443: the passage under the bridge between Schmitt Hall and Finley Hall

`f443a_schmitt_south_passage.py` runs on `montclair_state_ws442.blend`. It takes out the three-storey neck that closed the
walk at Schmitt Hall's south end and builds a one-storey bridge over it, a continuous walk, a hipped south roof end, the
hall's south door and plain tan brick on Finley Hall's east end and the corner beside the bridge.

```
$B/bin/bw.sh $B/bin/replay.sh montclair_state_ws442.blend "ws443:ws443/f443a_schmitt_south_passage.py"
```

Expected line: it starts with `FCPASS neck out, bridge in`, and ends with the window instances it removed, all
`SCH_win_*`.

Export: `ONLY="t_-1_0" SOURCE_VERSION=ws443`. The same run makes the supersede cut on the fresh tile.
The script also drops the joint lines that lay on the two old walks. They are in the `context` tile, so they go with its
next export; the new walk covers them until then.

Sources: photos of December 1, 2026 (both ends and inside), the NJ 2020 orthophoto (the walk's outline, the flat white
roof) and the 2020s LiDAR (roof 6.6 m over the walk). Measured from pictures, so `_UNVERIFIED`: the clear height (2.8 m),
the piers' places and size, the bands' heights.

`tools/viewer-test/passages.json` lists this passage. The `viewer-smoke` job walks it both ways.

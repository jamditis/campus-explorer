# ws445: the stone band on the plaza at Cole Hall's north door

`t445_cole_plaza_band.mjs` draws the light stone band again in the published tile `sw_t_-1_-1.glb`: a square with crisp
corners and a round lobe on each side, 9 m across, 0.6 m wide, its centre 7.6 m from the wall. Before, the corners were
soft and the band read as a blob.

```
node blender/montclair-state/scripts/ws445/t445_cole_plaza_band.mjs models/main/sw_t_-1_-1.glb
node tools/web-export/inst_filter.mjs models/main/sw_t_-1_-1.glb
```

Expected line: `FTBAND pavers 1728 -> 423 triangles, band 1440 -> 280`.

`tools/web-export/tile_scripts.json` lists the script, so `build_web.sh` runs it on every fresh export of the tile. A tile
that has the band already is left as it is.

The shape's source is `band_uv` in `blender/alumni_green_fixes.py`, which the scripted build runs for the `green` area. A
new export of that area gives the same band.

Sources: the aerial photos `joe-aerial-nw` and `usgbc-aerial-day` (shape, width, direction) and Esri World Imagery
2025-05-11 (size and place). The size and place are `_UNVERIFIED` to about 0.5 m.

# ws300 runbook (Wed Dec 2, 2026, ~8:33 → ~9:40 PM ET): daily release model-20261202b, #354 Codex reaction, #326 diagnosis

Main before and after: ws299d (sha256 be7b1949775bd0aeb1d3cd557a7f24508db1e4a3746319d0d0de248b3898c961). Main was not changed.

0. Pre-release check: `m5run300.sh` runs ws264/m5check264.py through ws267/m5wrap267.py inside the ws208/merge208.py
   low-memory loader (modifiers off at load, nothing evaluated, no save), gate 3 GB. On ws299d: PASS (m5check_ws299d.out):
   0 paths outside montclair-state/ or assets/, 0 absolute, 0 missing, 0 unresolved libs, 180 packed images,
   10,487 objects (10,156 in the scene). Known: 1 NaN helper (WS113_paving_tops_proxy), 3 empty GN carriers.
1. Release: `strip300.sh` (= ws268/strip268.sh with the date and paths changed; the source is a staging copy of main,
   GATE=3000). ws244/strip244_lowmem.py removed nothing (REMOVED []): main was rebuilt in ws297 from the already
   stripped model-20261202, so no ortho/NAIP/LiDAR-raster images were left. ver244_lowmem: libs [] / unpacked [].
   montclair_state_20261202b.blend 336,204,913 B, sha256 dc61f00c60bd8ca5b0f16dbf080ee944b342c8ba7bceff94436c08a159c58e97.
   Published as tag model-20261202b (asset + SHA256SUMS.txt); the GitHub asset digest matches. Staging copies deleted.
2. PR #354 (ws299 tiles): Codex's P1 (AGENTS.md rule 6, the terrain clamp under the plaza deck) was answered in ws299
   and the PR left open for the owner to decide. ws300 added the 👍 reaction on the Codex review (the rule citation is
   correct); no review threads exist. Not merged.
3. #326 (Lot 33 paint missing from the viewer), diagnosis only, no change made:
   - tools/web-export/export_web.py `category()` registers a paint layer only for images named `(ws\d+[a-z]?)_mask_tile_`.
     The W72 asphalt's mask images are named `ws269_lot33_paint_tile_*` and `ws274_lot33_paint_tile_0_1` /
     `ws274_lot33_hatch_yellow_tile`, so the raw sidecar `t_-3_-1.glb.paint.json` is `[]` and paint.json has no layer
     for the lot.
   - data/ws269_mask_tiles.json uses the list format paint.py reads; data/ws274_mask_tiles.json is a dict
     (`white` / `yellow`, with a yellow hatch), which paint.py does not read and has no yellow colour for.
   - Fix options: (a) export side: also match `_paint_tile_` / `_hatch_` names, teach paint.py the dict format and a
     yellow colour, and check the viewer's paint layer limit (docs say up to 8; 7 are published), then re-export
     t_-3_-1 and its neighbours; (b) main side: rename the image datablocks to `wsNNN_mask_tile_*` (no visual change)
     and convert ws274's tile list. (a) fixes it for every future mask name. Tone vs the 2020 ortho still to check.

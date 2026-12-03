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
3. #326 (Lot 33 paint missing from the viewer; tan asphalt): fixed on the export side in PR #356, main not changed.
   - `probe300a.py`: the W72 asphalt mixes ws269/ws274 world-XY paint tiles (white, then the yellow hatch) over the CC0
     Asphalt026B colour. export_web.py registered paint layers only for `wsNNN_mask_tile_*` names, so the lot had none,
     and `sock_col` counts a linked Mix factor as 0.5, so the flat colour was half white then half yellow (0.535, 0.482, 0.31).
   - PR #356: `PAINT_RX` (mask/paint/hatch tile names) registers the layer, and a Mix whose factor is fed by a paint tile
     keeps its A input; paint.py reads ws274's object-form tile list, paints yellow tiles yellow and folds a list that
     replaces another prefix's file into that prefix's layer (Lot 33 = one layer, paint_ws269.webp; 8 layers = PAINT_MAX).
     The seven existing paint layers rebuild byte-identical. `build_web.sh` (from the PR worktree, SKIP_PLAN=1
     ONLY=t_-3_-1, GATE=3000; export300.out without the colour fix, export300b.out with it) re-exported t_-3_-1 from
     ws299d; colcmp: 18/19 same, the W72 asphalt 0.535,0.482,0.31 -> 0.259,0.257,0.24. skirt.glb restored.
     The nj-scenes .lock was released during each export (build_web.sh waits on it) and retaken after.
   - `probe300b.py`: the paving's second slot (North_ground_ortho2020.001, 276 faces) is the ws270 outline skirt, a
     ~0.4 m flat band graded down to the ground with the next-door ground material on purpose. No change.
   - Tone vs the 2020 ortho (UNVERIFIED, medians, linear): shaded lot ~0.11-0.16, sunlit road ~0.42; 0.26 neutral sits
     between. The ortho's green cast was not copied.

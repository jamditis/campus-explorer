# ws357 — release model-20261210b (from ws356b); CCIS E face first bay: old eave strip and sag removed under the ws356 soffit (photo 09)
Start: main ws356b (4d471fa7…bf2641). Backup montclair_state_pre_20261210ws357.blend = ws356b (cmp checked). MemAvailable ~11.5 GB.
1. Release: byte copy of main -> exports/model-20261210b/montclair_state_20261210b.blend; check in Blender 4.5 (ver357.py = ver244_lowmem + ver215 + image name/path strip pattern):
   F=<copy> WD_MIN=1500 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python scripts/ws357/ver357.py   -> ver357.out
   0 libraries, 184/184 packed, 0 strip hits, so the strip is a no-op (asset = main ws356b byte for byte). blender_asset_tracer is no longer installed on the box, so batcheck334.py was not used.
   gh release create model-20261210b --target f63d231 --title "Model 2026-12-10b (ws356b)" --notes-file exports/model-20261210b/NOTES.md (asset + SHA256SUMS.txt). Staging copy deleted after the digest check.
2. Probe (insp357a, lowload328): the QF_CCIS_windows_red_frames_spandrels_brackets_photo islands under the new soffit: old eave slab (roof-tile mats, u 17.37-18.35, z 153.64-154.16),
   its dark-red fascia (u 18.31-18.40, z 153.55-153.81) = the thin red strip, and two old small brackets at v ~10.1 and ~15.1 (2 islands each). Photo 09: one plain dark-red soffit, brackets only at the bay ends.
3. Build: CHAIN="ws357/f357a.py ws357/f357b.py" OUTN=montclair_state_ws357b.blend IDS=none bash scripts/ws357/run357.sh   (ws357b = MAIN)
   f357a deletes the 6 islands (asserts 6). insp357b then showed the CCIS LiDAR roof eave sagging to 153.23 around v 14.2 (pale wedge + dark line in the close-up, hidden by the old strip before).
   f357b lifts the 12 roof base-mesh verts in u 16.9-17.95, v 8.45-20.25 below 154.21 into the ws356 slab (z' = 154.22 + (z-153.20)*0.05).
   ws357a (f357a only) was the first test; superseded.
4. WIPs: F=montclair_state_ws357b.blend TAGM=ws357b bash scripts/ws357/wip357.sh (same 4 views as ws356).
5. Tile t_0_1 from the clone: SITE=$PWD SCENE=main SKIP_PLAN=1 ONLY="t_0_1" SOURCE_VERSION=ws357b GATE=3000 tools/web-export/build_web.sh (scene lock moved aside during the export). No chunks.json change (no new names).
Not done: raising the bay's wall top and eave so ~0.25 m of wall shows above the 4th-floor heads (photo 09); the heads still meet the soffit.
Revert: copy montclair_state_pre_20261210ws357.blend back to montclair_state.blend.

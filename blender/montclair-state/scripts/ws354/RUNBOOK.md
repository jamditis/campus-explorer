# ws354 — CCIS E face north of the tan base (v 23.6) and the Chapin S lot sweep items: probes and renders only, main unchanged
Start and end: main = ws352b (e901707d…670b, promoted 11:00:15 AM ET Dec 10). No Blender edits, no backup, no tile export this session.
1. Read-only probes (scripts/ws328/lowload328.py, modifiers off unless the script flips them):
   insp354a (CCIS E face N of v 23.6: ground per v, horizontal rays to the face at z 138.7/139.2/140.2, opening/plinth objects),
   probe354a (objects in the Chapin S lot box), probe354b (S curb and lawn apron top z per 2 m of x), probe354c (top surface across the x -202 seam),
   probe354d (vertices at the seam), probe354e (evaluated ground grid S of the lot).
   INF=$PWD/montclair_state.blend CHAIN="ws354/insp354a.py" /workspace/opt/blender/blender -b --factory-startup --python scripts/ws328/lowload328.py
   The ground rays (insp354a, probe354c, probe354e) switch the terrain GN modifiers on first (lowload328 leaves them off); rerun after the review: crest and ground values moved by 1 cm or less except ground under the bay (138.35, from the DTM).
2. Findings: the bay's N end (v 23.6) meets a lower stucco wing: white plinth, sill 139.07 over ground 138.4, frames reach 138.7 at the corner. Photo 09 shows planting,
   tall grass and a green utility fence over that stretch, so neither a tan base nor a different sill can be read; left as is (UNVERIFIED).
   Chapin S lot: S curb top rises monotonically (WS129 0.04-0.09 m per 2 m of x, WS129e 0.10-0.22); the x -202 seam steps at most 2.4 cm (curb) and 2 cm (asphalt), in line with the slope;
   the ground S of the curb apron has a 2-6 cm crest at y -254 to -256 (LiDAR-following lawn ramp). No edit warranted without a reference.
3. WIPs: ONLY=1234 TAGM=ws352b bash scripts/ws354/wip354.sh (views 1 and 4 and 2/3 may need a rerun if the MemAvailable watchdog kills a render).

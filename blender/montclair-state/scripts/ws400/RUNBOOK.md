# ws400 resume runbook (Dec 16 2026, 10:31-~11:25 AM ET, Void)
Direction (Joe, Dec 14 4:21 PM ET; source: coordinator log PARENT_NOTES.md on Void's box (not in the repo), entry "(parent Dec 14 4:21 PM ET) TOP RULE FROM JOE"): judge by "does it look like the real thing" from eye level and from above.
1. Evidence: the 2020 ortho (/workspace/ws400tmp/ortho_mh.jpg) shows Morehead as a broad red tile hip roof around a flat grey top, so the
   "narrow tile band, flat roof behind" in prep/ws400_morehead/RESEARCH.md describes only the eye-level view. ws400b (clean hip roof,
   soffit bottom 143.60) was kept as the base from above.
2. Why ws400a/b lost the band: in ws399e the roof continued past the wall top as an outer lip sloping DOWN and outward (west: v 11.28
   z 144.30 -> v 12.18 z 143.69), barrel course at the lip, dark soffit/fascia below (z 143.19-143.37). ws400a/b ended the roof at the hip
   edge (v 11.78, z 144.10) behind a vertical fascia, so eye-level views saw only the fascia edge.
3. geo400x.py -> mh400x_geom.json: ws400a geometry + lip (LP 0.75 m out, DL 0.50 m down, soffit/fascia bottom ZS 143.25), barrel row on the
   lip, lip cut at the west entrance pavilion sides (u -5.16..0.74, pavilion body), ws400a slope tiles in front of the pavilion dropped.
   f400x.py applies it (same objects, names kept). run400x.sh = run400.sh. Lip width/drop/soffit UNVERIFIED.
4. Trials: ws400x (lip all round; band back, but crossed the pavilion face), ws400y (pavilion cut, but a bug shifted the south part of the
   west lip: dark slab at the SW eave), ws400z (fixed). Renders r400x.sh (adds east-side eye shots 6-8; the middle east side is hidden by trees).
5. ws400z promoted 10:50:24 AM ET, sha256 d5954c15...a185; backup montclair_state_pre_20261216ws400.blend = ws399e (cmp OK).
6. Tile t_-1_-1 exported (KEEP_RAW=1 SKIP_PLAN=1 ONLY="t_-1_-1" SOURCE_VERSION=ws400z), paint files restored, PR 457.

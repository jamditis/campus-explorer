# ws299 — Kasser plaza deck tiles (#313) + the lower plaza's SW edge sawtooth and the stair's top landing lip

Start: main ws298a (sha256 ed5d29cf…). Backup montclair_state_pre_20261202ws299.blend = ws298a. Session by Void, Dec 2 ~6:35 → ~7:35 PM ET.

## Tiles
1. `build_web.sh` with a fresh chunk plan on ws298a, `ONLY="t_-2_-1 context"` (GATE=3000; MemAvailable stayed > 2 GB). The plan was checked against the
   previous one: no object moves between tiles, and none is new in t_-2_-1 or context (`Terrain_LiDAR_DTM_1m`, which f297b/f298a clamped, lives in context).
2. After f299a–d, `SKIP_PLAN=1 ONLY=t_-2_-1` again on ws299d. `skirt.glb` (rewritten by the run, not exported) is left as on main.
3. Colour check (`ws276/colcmp276.mjs`, published tile vs re-export): context same 60 / 60; t_-2_-1 see the PR.

## Model (main → ws299d)
- `probe299a/b.py`: COLE_plaza_deck_bs's SW outline from (-199,-73.5) to (-195,-82) is a staircase of 0.5 × 1 m teeth.
- `f299a.py` → ws299a: deck cut along the line through the staircase's inner corners, y = -73.5 - 2(x + 198.5), and the outer pieces removed; f297b clamp
  over the edge box (0 terrain verts needed it).
- `probe299c.py`, `f299b.py` → ws299b: the top landing (Kasser_step_concrete_cm face, z 130.25) stood 2–7 cm proud of the deck along its E and N edges.
  Deck verts outside those edges within 1.5 m and within 10 cm of the top rise to max(z, 130.245 − 0.05·d) (20 verts, max 3.9 cm).
- `f299c.py` → ws299c: clamp + poke check over the S half of the deck (0 terrain pokes) — the oblique was unchanged, so the sawtooth was something else.
- `probe299f.py` (ray-cast from the close-up camera) named it: `WS40_Cole_deck_cut_fascia_concrete_UNVERIFIED`, a 0.3 m fascia on the old staircase outline.
- `f299d.py` → ws299d = MAIN: the 28 staircase fascia faces replaced by one straight 19-quad fascia along the new deck edge; top from the old fascia tops
  interpolated along the line (it stays the low retaining edge up to the College Ave verge), bottom 5 cm under the deck.
- `cams299.sh`: four WIPs (subrend212, terrain GN on, crop259).

UNVERIFIED: the fascia's height (it keeps the old one); whether the plaza really has a low wall here or meets the verge flush (no photo found this session).
